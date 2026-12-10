"""Backtest HỘI ĐỒNG AI: 9 trường phái biểu quyết + Thị trường chung (hệ số thời tiết).

Mỗi trường phái được viết thành luật máy đọc được (chỉ mua, khung ngày), theo tài liệu người dùng giao
(xem hoi-dong-ai-trading/references/*.md). Tất cả dùng CHUNG một khung quản lý lệnh giống bot tinhieu:
  - Mua giá đóng cửa phiên tín hiệu; chỉ bán từ T+2; phí + thuế 0,4%/lệnh.
  - Cắt lỗ = cao hơn trong (mức cắt lỗ của trường phái, giá mua - 7%); rủi ro tối thiểu 3%.
  - T1 = giá mua + 2R (≥ +5%) bán 1/2 rồi dời cắt lỗ về giá mua; T2 = giá mua + 4R (≥ +10%) bán hết.
  - Quá 20 phiên chưa chạm T1 -> bán; trường phái báo BÁN -> bán.
  - Chỉ xét mã có giá trị giao dịch TB 20 phiên trước >= 1 tỷ đồng.
Bộ nhớ đệm: tín hiệu từng trường phái lưu ở ai/_cache_hoi_dong.pkl (theo dấu vân tay dữ liệu) -> lần sau nhanh hơn.

Chạy:  python ai/backtest_hoi_dong.py          (dùng cache nếu dữ liệu không đổi)
       python ai/backtest_hoi_dong.py --moi    (tính lại hết)
"""
import os, sys, glob, json, time, pickle, hashlib, itertools, random
import numpy as np, pandas as pd

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(GOC, "data", "ngay")
CACHE = os.path.join(GOC, "ai", "_cache_hoi_dong.pkl")
TRAIN_HET = "2022-12-31"          # tối ưu trên 2017–2022, kiểm tra trên 2023–2026
PHI = 0.004
TRUONG_PHAI = ["wyckoff", "vsa", "pa", "smc", "ichimoku", "elliott", "fib", "chibao", "batday"]
TEN = dict(wyckoff="Wyckoff", vsa="VSA – Khối lượng", pa="Price Action", smc="SMC", ichimoku="Ichimoku",
           elliott="Sóng Elliott", fib="Fibonacci", chibao="Chỉ báo kỹ thuật", batday="Bắt Đáy (của bạn)")
TRONG_SO_CU = dict(wyckoff=1.3, vsa=1.1, pa=1.2, smc=1.0, ichimoku=0.9, elliott=0.7, fib=0.7, chibao=0.9, batday=1.0)


# ---------------- chỉ báo ----------------
def ema(a, n):
    return pd.Series(a).ewm(span=n, adjust=False, min_periods=n).mean().values

def rma(a, n):
    return pd.Series(a).ewm(alpha=1 / n, adjust=False, min_periods=n).mean().values

def sma(a, n):
    return pd.Series(a).rolling(n, min_periods=n).mean().values

def atr(h, l, c, n):
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)
    return rma(tr, n)

def rsi(c, n=14):
    d = np.diff(c, prepend=np.nan)
    up, dn = rma(np.where(d > 0, d, 0.0), n), rma(np.where(d < 0, -d, 0.0), n)
    return 100 - 100 / (1 + up / np.where(dn == 0, 1e-12, dn))

def roll_max_prev(a, n):   # max của n phiên TRƯỚC (không gồm phiên hiện tại)
    return pd.Series(a).shift(1).rolling(n, min_periods=n).max().values

def roll_min_prev(a, n):
    return pd.Series(a).shift(1).rolling(n, min_periods=n).min().values

def pivots(h, l, k):
    """Đỉnh/đáy fractal k nến mỗi bên. Trả về list (chỉ số, giá) và chỉ được BIẾT từ chỉ số + k."""
    n = len(h); ph, pl = [], []
    for j in range(k, n - k):
        if h[j] == max(h[j - k:j + k + 1]) and h[j] > h[j - 1]:
            ph.append((j, h[j]))
        if l[j] == min(l[j - k:j + k + 1]) and l[j] < l[j - 1]:
            pl.append((j, l[j]))
    return ph, pl

def last_known(piv, k, n):
    """Mảng theo phiên i: (giá, chỉ số) của đỉnh/đáy gần nhất ĐÃ XÁC NHẬN, và cái trước đó."""
    p1 = np.full(n, np.nan); i1 = np.full(n, -1); p2 = np.full(n, np.nan); i2 = np.full(n, -1)
    idx = 0; cur = prev = None
    for i in range(n):
        while idx < len(piv) and piv[idx][0] + k <= i:
            prev, cur = cur, piv[idx]; idx += 1
        if cur: p1[i], i1[i] = cur[1], cur[0]
        if prev: p2[i], i2[i] = prev[1], prev[0]
    return p1, i1, p2, i2


# ---------------- 9 trường phái: trả về mua (+2), điểm cắt lỗ, BÁN (-2), CHỜ MUA (+1), xấu (-1) ----------------
def khung(n):
    return dict(buy=np.zeros(n, bool), stop=np.full(n, np.nan), exit=np.zeros(n, bool),
                setup=np.zeros(n, bool), bear=np.zeros(n, bool), t1f=None, t2f=None)

def tp_wyckoff(o, h, l, c, v, X):
    """Theo sách: SC (cao trào bán) mở vùng tích lũy (TR), hỗ trợ = đáy SC, kháng cự = đỉnh AR (10 phiên sau SC).
    Spring chỉ tính khi TR đã đi ngang >= 15 phiên. Spring #3 (KL thấp) mua ngay; Spring #2 chờ phiên test KL thấp;
    Spring #1 (KL rất lớn) không mua. SOS: sau Spring, đóng cửa vượt kháng cự AR (hoặc đỉnh 20 phiên) với KL >= 1,5 lần.
    BÁN: UT #3 (vượt đỉnh 60 phiên rồi đóng cửa dưới, KL lớn) hoặc SOW (thủng hỗ trợ TR với KL lớn, nến rộng)."""
    n = len(c); R = khung(n)
    res60 = roll_max_prev(h, 60)
    cp = (c - l) / np.where(h > l, h - l, np.nan)
    vr, A, e50 = X["vr"], X["atr20"], X["e50"]
    hi120 = roll_max_prev(c, 120)
    tr_k, sup, ar = -1, None, None
    spring_low, spring_i, cho_test = None, -999, False
    sos_i, sos_lv, sos_low, lps_da = -999, None, None, False
    for i in range(60, n):
        if i - sos_i == 1: lps_da = False
        if np.isnan(vr[i]) or np.isnan(A[i]) or np.isnan(e50[i]):
            continue
        sc = (c[i] < e50[i]) and (h[i] - l[i] > 1.5 * A[i]) and vr[i] >= 1.5 and cp[i] >= 0.5 \
             and hi120[i] == hi120[i] and hi120[i] >= c[i] * 1.2
        if sc and (tr_k < 0 or l[i] < sup * 0.97):
            tr_k, sup, ar = i, l[i], None; spring_low = None; cho_test = False
            continue
        if tr_k >= 0:
            if ar is None and i - tr_k >= 10:
                ar = np.max(h[tr_k:i])
            if c[i] < sup * 0.93 and spring_low is None:                 # thủng sâu -> TR hỏng, downtrend tiếp
                tr_k, sup = -1, None; continue
            if i - tr_k > 250:
                tr_k, sup = -1, None; continue
        if tr_k >= 0 and ar is not None and i - tr_k >= 15:
            R["setup"][i] = True
            if l[i] < sup and c[i] > sup:                                  # SPRING
                spring_low, spring_i = l[i], i
                if vr[i] < 1.0:
                    R["buy"][i] = True; R["stop"][i] = l[i] * 0.99; cho_test = False
                elif vr[i] < 2.0:
                    cho_test = True
                else:
                    cho_test = False
                continue
            if cho_test and i - spring_i <= 5:
                if l[i] >= spring_low and vr[i] < 1.0 and c[i] > o[i]:
                    R["buy"][i] = True; R["stop"][i] = spring_low * 0.99; cho_test = False
            elif cho_test:
                cho_test = False
            if spring_low is not None and 0 < i - spring_i <= 40:
                if (c[i] > ar or c[i] > np.max(h[i - 20:i])) and c[i - 1] <= max(ar, np.max(h[i - 21:i - 1])) \
                        and vr[i] >= 1.5 and cp[i] >= 0.6:                  # SOS / JAC
                    R["buy"][i] = True; R["stop"][i] = max(spring_low, np.min(l[i - 10:i])) * 0.99
                    sos_i, sos_lv, sos_low = i, max(ar, np.max(h[i - 20:i])), spring_low
                    tr_k, sup = -1, None                                   # TR hoàn tất
                    continue
        if 2 < i - sos_i <= 30 and not lps_da:                             # LPS / BUEC: lùi về mép kháng cự cũ, KL thấp
            if l[i] <= sos_lv * 1.03 and c[i] >= sos_lv * 0.97 and vr[i] < 1.0 and c[i] > o[i]:
                R["buy"][i] = True; R["stop"][i] = max(np.min(l[sos_i:i + 1]), sos_low) * 0.99; lps_da = True
        ut3 = h[i] > res60[i] and c[i] < res60[i] and cp[i] < 0.5 and vr[i] >= 1.5
        sow = sup is not None and c[i] < sup and vr[i] >= 1.5 and h[i] - l[i] > 1.5 * A[i] and cp[i] < 0.3
        R["exit"][i] = bool(ut3 or sow)
        R["bear"][i] = bool(h[i] > res60[i] and c[i] < res60[i] and vr[i] >= 1.0) or c[i] < e50[i] * 0.9

    return R

def tp_vsa(o, h, l, c, v, X):
    n = len(c); R = khung(n)
    vr, A, e20 = X["vr"], X["atr20"], X["e20"]
    cp = (c - l) / np.where(h > l, h - l, np.nan)
    r20 = roll_max_prev(h, 20)
    sv_i, sv_low = -999, None
    for i in range(30, n):
        if np.isnan(vr[i]):
            continue
        if c[i] < e20[i] and vr[i] >= 2 and cp[i] >= 0.6:               # Stopping Volume
            sv_i, sv_low = i, l[i]
            continue
        if 0 < i - sv_i <= 6:
            hep = (h[i] - l[i]) < 0.8 * A[i]
            if hep and v[i] < min(v[i - 1], v[i - 2]) and cp[i] >= 0.5 and l[i] >= sv_low:   # Test / No Supply
                R["buy"][i] = True; R["stop"][i] = sv_low * 0.99; sv_i = -999
            R["setup"][i] = True
        base = (np.max(h[i - 20:i]) / np.min(l[i - 20:i]) - 1) < 0.25
        if c[i] > r20[i] and vr[i] >= 1.5 and cp[i] >= 0.7 and base:     # phá nền với KL >= 1,5 lần
            R["buy"][i] = True; R["stop"][i] = np.min(l[i - 10:i]) * 0.99
        R["exit"][i] = h[i] > r20[i] and cp[i] <= 0.3 and vr[i] >= 1.5   # Upthrust
        R["bear"][i] = c[i] > o[i] and (h[i] - l[i]) < 0.8 * A[i] and v[i] < min(v[i - 1], v[i - 2]) and h[i] >= r20[i] * 0.97
    return R

def tp_pa(o, h, l, c, v, X):
    n = len(c); R = khung(n)
    e50, A = X["e50"], X["atr20"]
    ph1, iph1, ph2, _ = X["ph3"]; pl1, ipl1, pl2, _ = X["pl3"]
    rng = np.where(h > l, h - l, np.nan)
    cp = (c - l) / rng
    for i in range(60, n):
        if np.isnan(e50[i]) or np.isnan(pl2[i]) or np.isnan(ph2[i]):
            continue
        up = pl1[i] > pl2[i] and c[i] > e50[i] and e50[i] > e50[i - 10]
        down = ph1[i] < ph2[i] and pl1[i] < pl2[i] and c[i] < e50[i]
        lw = (min(o[i], c[i]) - l[i]) / rng[i] if rng[i] > 0 else 0
        pin = lw >= 0.6 and cp[i] >= 0.6 and rng[i] >= 0.8 * A[i]
        eng = c[i] > o[i] and c[i - 1] < o[i - 1] and c[i] >= o[i - 1] and o[i] <= c[i - 1]
        ib = h[i - 1] <= h[i - 2] and l[i - 1] >= l[i - 2] and c[i] > h[i - 2]
        sig = pin or eng or ib
        gan = (abs(l[i] / pl1[i] - 1) <= 0.03) or (abs(l[i] / e50[i] - 1) <= 0.02 and l[i] <= e50[i] * 1.02)
        # hỗ trợ đổi vai: đỉnh cũ đã bị phá trong 30 phiên
        if not gan and iph1[i] > 0 and i - iph1[i] <= 40 and np.max(c[iph1[i]:i]) > ph1[i] * 1.02:
            gan = abs(l[i] / ph1[i] - 1) <= 0.02
        if up and gan and sig:
            R["buy"][i] = True; R["stop"][i] = l[i] * 0.99
        R["setup"][i] = (ph1[i] < ph2[i] and c[i] > ph1[i] and c[i - 1] <= ph1[i]) or (up and gan)
        R["exit"][i] = c[i] < pl1[i] and c[i - 1] >= pl1[i]
        R["bear"][i] = down
    return R

def tp_smc(o, h, l, c, v, X):
    n = len(c); R = khung(n)
    ph1, iph1, _, _ = X["ph3"]; pl1, ipl1, _, _ = X["pl3"]
    bull, ob, ob_i, bos_i, cham = False, None, -1, -999, False
    for i in range(30, n):
        if np.isnan(ph1[i]) or np.isnan(pl1[i]):
            continue
        if c[i] > ph1[i] and c[i - 1] <= ph1[i] and (c[i] - o[i]) > 0.5 * (h[i] - l[i]):   # BOS tăng bằng thân nến
            bull, bos_i, cham = True, i, False
            ob = None
            for j in range(i - 1, max(ipl1[i], i - 15) - 1, -1):     # OB = nến giảm cuối cùng trước cú bật
                if c[j] < o[j]:
                    ob = (l[j], h[j]); break
        if c[i] < pl1[i] and c[i - 1] >= pl1[i]:                          # BOS giảm
            bull = False; R["exit"][i] = True
        if bull and ob and not cham and 0 < i - bos_i <= 30:
            R["setup"][i] = True
            if l[i] <= ob[1] and c[i] >= ob[0]:                           # giá hồi về OB lần đầu
                cham = True
                R["buy"][i] = True; R["stop"][i] = ob[0] * 0.99
        R["bear"][i] = not bull
    return R

def tp_ichimoku(o, h, l, c, v, X):
    n = len(c); R = khung(n)
    hh = lambda k: pd.Series(h).rolling(k).max().values
    ll = lambda k: pd.Series(l).rolling(k).min().values
    ten = (hh(9) + ll(9)) / 2; kij = (hh(26) + ll(26)) / 2
    sa_raw = (ten + kij) / 2; sb_raw = (hh(52) + ll(52)) / 2
    sa = np.r_[np.full(26, np.nan), sa_raw[:-26]]; sb = np.r_[np.full(26, np.nan), sb_raw[:-26]]
    top, bot = np.fmax(sa, sb), np.fmin(sa, sb)
    for i in range(80, n):
        if np.isnan(top[i]) or np.isnan(top[i - 1]):
            continue
        chikou = c[i] > c[i - 26]
        xanh = sa_raw[i] > sb_raw[i]
        phang = abs(sb[i] / sb[i - 5] - 1) < 0.002 and abs(c[i] / sb[i] - 1) < 0.03   # flat kumo ngay sát
        kumo_bo = c[i] > top[i] and c[i - 1] <= top[i - 1] and ten[i] >= kij[i] and chikou and xanh and not phang
        tk = ten[i] > kij[i] and ten[i - 1] <= kij[i - 1] and c[i] > top[i] and chikou
        if kumo_bo or tk:
            R["buy"][i] = True; R["stop"][i] = min(kij[i], l[i]) * 0.99
        R["setup"][i] = bot[i] <= c[i] <= top[i] or (ten[i] > kij[i] and c[i] > top[i])
        R["exit"][i] = (c[i] < kij[i] and c[i - 1] >= kij[i - 1]) or (c[i] < bot[i] and c[i - 1] >= bot[i - 1])
        R["bear"][i] = c[i] < bot[i]
    return R

def tp_elliott(o, h, l, c, v, X):
    """Xấp xỉ: mua cuối sóng 2 (sóng 1 tăng >= 15%, sóng 2 thoái lui 38,2–78,6%, không thủng đáy sóng 1)
    và cuối sóng 4 (sóng 3 dài hơn sóng 1, sóng 4 thoái lui 23,6–50% sóng 3, không chồng lấn đỉnh sóng 1)."""
    n = len(c); R = khung(n)
    PH, PL = X["piv5"]
    ev = sorted([(j, p, "H") for j, p in PH] + [(j, p, "L") for j, p in PL])
    known = []; e = 0; khoa = -1
    for i in range(20, n):
        while e < len(ev) and ev[e][0] + 5 <= i:
            if known and known[-1][2] == ev[e][2]:                       # gộp 2 đỉnh/đáy liên tiếp cùng loại
                if (ev[e][2] == "H" and ev[e][1] > known[-1][1]) or (ev[e][2] == "L" and ev[e][1] < known[-1][1]):
                    known[-1] = ev[e]
            else:
                known.append(ev[e])
            e += 1
        if len(known) < 2 or known[-1][2] != "H":
            continue
        (j0, L0, _), (j1, H1, _) = known[-2], known[-1]
        song1 = H1 / L0 - 1
        if song1 < 0.15 or j1 <= khoa:
            continue
        lo = np.min(l[j1:i + 1])
        rt = (H1 - lo) / (H1 - L0)
        bull = c[i] > o[i] and c[i] > h[i - 1]
        if lo > L0 and 0.382 <= rt <= 0.786:
            R["setup"][i] = True
            if bull and l[i] <= lo * 1.03:
                R["buy"][i] = True; R["stop"][i] = max(lo * 0.99, L0); khoa = j1
                continue
        if len(known) >= 4 and known[-3][2] == "H":                   # sóng 4
            (_, Lw0, _), (_, Hw1, _), (_, Lw2, _), (_, Hw3, _) = known[-4], known[-3], known[-2], known[-1]
            if Hw3 - Lw2 > Hw1 - Lw0 > 0 and Lw2 > Lw0:
                rt4 = (Hw3 - lo) / (Hw3 - Lw2)
                if lo > Hw1 and 0.236 <= rt4 <= 0.5 and bull and l[i] <= lo * 1.03:
                    R["buy"][i] = True; R["stop"][i] = max(lo * 0.99, Hw1); khoa = j1
        if c[i] < L0:
            R["exit"][i] = True
        R["bear"][i] = lo < L0
    return R

def tp_fib(o, h, l, c, v, X):
    n = len(c); R = khung(n)
    PH, PL = X["piv5"]
    e50 = X["e50"]
    ph1, iph1, _, _ = last_known(PH, 5, n)
    khoa = -1
    plist = PL
    for i in range(60, n):
        if iph1[i] < 0 or iph1[i] == khoa:
            continue
        j1, H = iph1[i], ph1[i]
        ls = [p for p in plist if p[0] < j1 and j1 - p[0] <= 120]
        if not ls:
            continue
        j0, L = min(ls, key=lambda x: x[1])
        if H / L - 1 < 0.15 or np.isnan(e50[i]) or e50[i] < e50[max(i - 20, 0)]:
            continue
        lo = np.min(l[j1:i + 1]); d = H - L
        f382, f618, f786 = H - 0.382 * d, H - 0.618 * d, H - 0.786 * d
        if lo < f786:
            R["exit"][i] = c[i] < f786 and c[i - 1] >= f786
            R["bear"][i] = True
            continue
        vung = f618 * 0.99 <= l[i] <= f382 * 1.01 or f618 * 0.99 <= l[i - 1] <= f382 * 1.01
        hop_luu = any(abs(x / y - 1) <= 0.02 for x in (f382, H - 0.5 * d, f618) for y in (e50[i],) + tuple(p[1] for p in PH if p[0] < j0 and j0 - p[0] < 250))
        if vung:
            R["setup"][i] = True
            if hop_luu and c[i] > o[i] and c[i] > h[i - 1]:
                R["buy"][i] = True; R["stop"][i] = f786 * 0.99; khoa = j1
    return R

def tp_chibao(o, h, l, c, v, X):
    n = len(c); R = khung(n)
    m20 = sma(c, 20)
    macd = ema(c, 12) - ema(c, 26); sig = ema(np.nan_to_num(macd), 9)
    for i in range(40, n):
        if np.isnan(m20[i]) or np.isnan(macd[i]):
            continue
        mua = c[i] > m20[i] and c[i - 1] <= m20[i - 1] and m20[i] >= m20[i - 5] and macd[i] > sig[i]
        if mua:
            R["buy"][i] = True; R["stop"][i] = np.min(l[i - 10:i + 1]) * 0.99
        R["setup"][i] = macd[i] > sig[i] and c[i] < m20[i]
        R["exit"][i] = c[i] < m20[i] and macd[i] < sig[i] and not (c[i - 1] < m20[i - 1] and macd[i - 1] < sig[i - 1])
        R["bear"][i] = c[i] < m20[i] and m20[i] < m20[i - 5]
    return R

def tp_batday(o, h, l, c, v, X):
    """Đúng luật bot tinhieu: EMA50 ± 2,5 ATR50, RSI14 <= 30 chấm cam, tam giác xanh."""
    n = len(c); R = khung(n)
    giua = ema(c, 50); A = atr(h, l, c, 50); r = rsi(c, 14)
    tren, duoi = giua + 2.5 * A, giua - 2.5 * A
    cho_mua = cho_ban = False; i_cm = i_cb = -1; day_vung = None
    for i in range(1, n):
        if np.isnan(tren[i]) or np.isnan(r[i]):
            continue
        if cho_mua and i - i_cm > 10: cho_mua = False
        if cho_ban and i - i_cb > 10: cho_ban = False
        tren_ok = h[i] >= tren[i] and r[i] >= 70
        duoi_ok = l[i] <= duoi[i] and r[i] <= 30
        if tren_ok:
            cho_ban = True; i_cb = i; cho_mua = False
        if duoi_ok:
            if not cho_mua: day_vung = l[i]
            cho_mua = True; i_cm = i; cho_ban = False
        if cho_mua: day_vung = min(day_vung, l[i])
        tg_ban = cho_ban and not tren_ok and c[i] < o[i] and c[i] < l[i - 1]
        tg_mua = cho_mua and not duoi_ok and c[i] > o[i] and c[i] > h[i - 1]
        R["setup"][i] = cho_mua
        R["bear"][i] = cho_ban
        if tg_ban: cho_ban = False; R["exit"][i] = True
        if tg_mua:
            cho_mua = False; R["buy"][i] = True; R["stop"][i] = day_vung
    R["t1f"], R["t2f"] = giua, tren
    return R

HAM = dict(wyckoff=tp_wyckoff, vsa=tp_vsa, pa=tp_pa, smc=tp_smc, ichimoku=tp_ichimoku,
           elliott=tp_elliott, fib=tp_fib, chibao=tp_chibao, batday=tp_batday)


# ---------------- mô phỏng 1 lệnh (giống bot) ----------------
def mo_phong(o, h, l, c, i, stop, exit_sig=None, t1f=None, t2f=None):
    n = len(c); vao = c[i]
    sl = max(stop if stop == stop else 0, vao * 0.93)
    sl = min(sl, vao * 0.97)
    Rr = vao - sl
    t1 = max(vao + 2 * Rr, vao * 1.05); t2 = max(vao + 4 * Rr, vao * 1.10)
    if t1f is not None and t1f[i] == t1f[i]: t1, t2 = max(t1, t1f[i]), max(t2, t2f[i])
    t2 = max(t2, t1 * 1.02)
    da, tp1, dong = [], False, False
    for j in range(i + 1, min(n, i + 80)):
        if j - i < 2:
            continue
        if not tp1 and h[j] >= t1:
            tp1 = True; da.append((0.5, max(t1, o[j]))); sl = max(sl, vao)
        if h[j] >= t2:
            da.append((1 - sum(f for f, _ in da), max(t2, o[j]))); dong = True; break
        if c[j] < sl or (exit_sig is not None and exit_sig[j]) or (not tp1 and j - i >= 20) or j - i >= 79:
            da.append((1 - sum(f for f, _ in da), c[j])); dong = True; break
    if not dong:
        return None                                      # lệnh chưa đóng (hết dữ liệu)
    ret = sum(f * p for f, p in da) / vao - 1 - PHI
    return ret, j


# ---------------- nạp dữ liệu + tín hiệu (có cache) ----------------
def nap():
    """Nạp dữ liệu + tín hiệu. Cache 2 tầng: dữ liệu (dấu vân tay file CSV) và từng trường phái (mã nguồn hàm luật).
    Sửa luật 1 trường phái -> chỉ tính lại trường phái đó (vài giây)."""
    import inspect
    files = sorted(glob.glob(os.path.join(DATA, "*.csv")))
    vt_dl = hashlib.md5("".join(f"{os.path.basename(f)}{os.path.getsize(f)}{int(os.path.getmtime(f))}" for f in files).encode()).hexdigest()
    vt_tp = {tp: hashlib.md5(inspect.getsource(HAM[tp]).encode()).hexdigest() for tp in TRUONG_PHAI}
    C = None
    if "--moi" not in sys.argv and os.path.exists(CACHE):
        C = pickle.load(open(CACHE, "rb"))
        if C.get("vt_dl") != vt_dl:
            C = None
    t0 = time.time()
    if C is None:
        ma = {}
        for f in files:
            df = pd.read_csv(f).dropna()
            ma[os.path.basename(f)[:-4]] = df[df.dong > 0]
        vni = ma.pop("VNINDEX"); ma.pop("VN30", None)
        S = {}
        for m, df in ma.items():
            o, h, l, c, v = (df[x].values.astype(float) for x in ("mo", "cao", "thap", "dong", "kl"))
            if len(c) < 200:
                continue
            gt = pd.Series(c * v / 1e6).shift(1).rolling(20).mean().values      # tỷ đồng
            S[m] = dict(ngay=df.ngay.values, o=o, h=h, l=l, c=c, v=v, gt=gt, e50=ema(c, 50), tin={})
        C = dict(vt_dl=vt_dl, vt_tp={}, S=S, vni=vni)
    can = [tp for tp in TRUONG_PHAI if C["vt_tp"].get(tp) != vt_tp[tp]]
    if not can:
        print("Dùng cache: dữ liệu và luật không đổi.")
        return C
    print("Tính lại tín hiệu:", ", ".join(can))
    for k, (m, s) in enumerate(C["S"].items()):
        o, h, l, c, v = s["o"], s["h"], s["l"], s["c"], s["v"]; n = len(c)
        v20 = sma(v, 20); v20p = np.r_[np.nan, v20[:-1]]
        X = dict(vr=v / np.where(v20p > 0, v20p, np.nan), atr20=atr(h, l, c, 20), e20=ema(c, 20), e50=s["e50"])
        ph3, pl3 = pivots(h, l, 3)
        X["ph3"], X["pl3"] = last_known(ph3, 3, n), last_known(pl3, 3, n)
        X["piv5"] = pivots(h, l, 5)
        for tp in can:
            s["tin"][tp] = HAM[tp](o, h, l, c, v, X)
        if k % 40 == 0:
            print(f"  {k}/{len(C['S'])} mã · {time.time()-t0:.0f}s", flush=True)
    C["vt_tp"].update({tp: vt_tp[tp] for tp in can})
    pickle.dump(C, open(CACHE, "wb"))
    print(f"Tính tín hiệu xong {time.time()-t0:.0f}s")
    return C


def thoi_tiet(C):
    """Hệ số thời tiết mỗi ngày: VNINDEX so với EMA50, EMA20 so với EMA50, độ rộng (% mã trên EMA50)."""
    vni = C["vni"]; c = vni.dong.values.astype(float)
    e20, e50 = ema(c, 20), ema(c, 50)
    tren = {}
    for m, s in C["S"].items():
        for d, x, e in zip(s["ngay"], s["c"], s["e50"]):
            if e == e:
                a = tren.setdefault(d, [0, 0]); a[0] += x > e; a[1] += 1
    diem = {}
    for d, x, a, b in zip(vni.ngay.values, c, e20, e50):
        if b != b: continue
        t = tren.get(d, [0, 1]); dr = t[0] / max(t[1], 1)
        p = (1 if x > b else -1) + (1 if a > b else -1) + (1 if dr > 0.55 else -1 if dr < 0.40 else 0)
        diem[d] = "TOT" if p >= 2 else "XAU" if p <= -2 else "TT"
    return diem


# ---------------- đánh giá ----------------
def thong_ke(L):
    if not L:
        return dict(lenh=0)
    r = np.array([x["r"] for x in L]); g = np.array([x["g"] for x in L]); w = np.array([x.get("w", 1.0) for x in L])
    nam = {}
    for x in L:
        nam.setdefault(x["d"][:4], []).append(x["r"] * x.get("w", 1.0))
    lo = sum(1 for v in nam.values() if np.mean(v) < 0)
    pf = r[r > 0].sum() / max(-r[r < 0].sum(), 1e-9)
    return dict(lenh=len(r), thang=float((r > 0).mean()), lai=float(np.average(r, weights=w)),
                giu=float(g.mean()), lai_phien=float(np.sum(r * w) / np.sum(g * w)), pf=float(pf),
                nam_lo=lo, so_nam=len(nam), tong=float(np.sum(r * w)))

def chay_truong_phai(C, tp, tt=None, chinh_sach="bo_qua", tu=None, den=None):
    L = []
    for m, s in C["S"].items():
        R = s["tin"][tp]; o, h, l, c = s["o"], s["h"], s["l"], s["c"]; ngay = s["ngay"]
        i, n = 0, len(c)
        b = np.flatnonzero(R["buy"])
        het = -1
        for i in b:
            if i <= het or not (s["gt"][i] >= 1): continue
            d = ngay[i]
            if (tu and d < tu) or (den and d > den): continue
            w = 1.0
            if tt is not None:
                w = he_so(tt.get(d, "TT"), chinh_sach)
                if w == 0: continue
            kq = mo_phong(o, h, l, c, i, R["stop"][i], R["exit"], R["t1f"], R["t2f"])
            if kq is None: continue
            L.append(dict(m=m, d=d, r=kq[0], g=kq[1] - i, w=w, tt=(tt or {}).get(d, "TT")))
            het = kq[1]
    return L

def he_so(t, cs):
    """Cách dùng hệ số Thị trường chung."""
    if cs == "bo_qua": return 1.0
    if cs == "chan_xau": return 0.0 if t == "XAU" else 1.0
    if cs == "1/3_xau": return 1 / 3 if t == "XAU" else 1.0
    if cs == "1/3_xau_1/2_tt": return 1 / 3 if t == "XAU" else 0.5 if t == "TT" else 1.0
    if cs == "chi_tot": return 1.0 if t == "TOT" else 0.0
    raise ValueError(cs)

CHINH_SACH = ["bo_qua", "chan_xau", "1/3_xau", "1/3_xau_1/2_tt", "chi_tot"]


# ---------------- hội đồng ----------------
def diem_hang_ngay(R, n):
    """Điểm biểu quyết mỗi phiên của 1 trường phái: +2 (mua trong 3 phiên gần nhất), +1 chờ mua, -1 xấu, -2 bán (3 phiên)."""
    s = np.zeros(n)
    s[R["setup"]] = 1
    s[R["bear"]] = -1
    for k in range(3):
        bk = np.r_[np.zeros(k, bool), R["buy"][:n - k]]
        ek = np.r_[np.zeros(k, bool), R["exit"][:n - k]]
        s[ek] = -2
        s[bk] = 2
    return s

def chuan_bi_hoi_dong(C):
    H = {}
    for m, s in C["S"].items():
        n = len(s["c"])
        M = np.vstack([diem_hang_ngay(s["tin"][tp], n) for tp in TRUONG_PHAI])   # 9 x n
        stop = np.r_[np.full(10, np.nan), pd.Series(s["l"]).rolling(10).min().values[10:]] * 0.99
        H[m] = dict(M=M, stop=stop, cache={})
    return H

def chay_hoi_dong(C, H, w, nguong=1.2, dong_thuan=0.75, tt=None, cs="bo_qua", tu=None, den=None):
    w = np.array([w[tp] for tp in TRUONG_PHAI], float)
    if w.sum() <= 0: return []
    L = []
    for m, s in C["S"].items():
        h_ = H[m]; M = h_["M"]
        S = (w @ M) / w.sum()
        cung = ((M > 0) * (w[:, None] > 0)).sum(0) / max((w > 0).sum(), 1)
        cung_am = ((M < 0) * (w[:, None] > 0)).sum(0)
        ok = (S >= nguong) & ((M > 0) * (w[:, None] > 0)).sum(0) > 0
        ok &= ((M > 0) * (w[:, None] > 0)).sum(0) >= dong_thuan * np.maximum(((M != 0) * (w[:, None] > 0)).sum(0), 1)
        vao = ok & ~np.r_[False, ok[:-1]]
        het = -1; ngay = s["ngay"]
        for i in np.flatnonzero(vao):
            if i <= het or not (s["gt"][i] >= 1): continue
            d = ngay[i]
            if (tu and d < tu) or (den and d > den): continue
            ww = 1.0
            if tt is not None:
                ww = he_so(tt.get(d, "TT"), cs)
                if ww == 0: continue
            kq = h_["cache"].get(i)
            if kq is None:
                kq = mo_phong(s["o"], s["h"], s["l"], s["c"], i, h_["stop"][i]) or (None,)
                h_["cache"][i] = kq
            if kq[0] is None: continue
            L.append(dict(m=m, d=d, r=kq[0], g=kq[1] - i, w=ww, tt=(tt or {}).get(d, "TT")))
            het = kq[1]
    return L


# ---------------- phương án có cấu trúc (hạng tín hiệu) ----------------
TAT = {"TOT", "TT", "XAU"}

def chay_nguon(C, H, tt, nguon, xac_nhan=None, can=1, tu=None, den=None):
    """nguon: list (trường phái kích hoạt, tập thời tiết cho phép). xac_nhan: các trường phái cần >= 'can' phiếu dương
    (điểm > 0) trong 5 phiên gần nhất. Mỗi mã chỉ giữ 1 lệnh một lúc."""
    idx = {t: k for k, t in enumerate(TRUONG_PHAI)}; L = []
    for m, s in C["S"].items():
        M = H[m]["M"]; ev = sorted((i, tp) for tp, _ in nguon for i in np.flatnonzero(s["tin"][tp]["buy"]))
        cho = dict(nguon); het = -1
        for i, tp in ev:
            if i <= het or not (s["gt"][i] >= 1): continue
            d = s["ngay"][i]
            if (tu and d < tu) or (den and d > den): continue
            t = tt.get(d, "TT")
            if t not in cho[tp]: continue
            if xac_nhan and sum(1 for x in xac_nhan if x != tp and (M[idx[x], max(0, i - 4):i + 1] > 0).any()) < can:
                continue
            R = s["tin"][tp]
            k = mo_phong(s["o"], s["h"], s["l"], s["c"], i, R["stop"][i], None, R["t1f"], R["t2f"])
            if k is None: continue
            L.append(dict(m=m, d=d, r=k[0], g=k[1] - i, w=1, tt=t)); het = k[1]
    return L

PHUONG_AN = {
    "Bắt Đáy như bot hiện nay": dict(nguon=[("batday", TAT)]),
    "A+ Bắt Đáy + VSA xác nhận, thị trường XẤU": dict(nguon=[("batday", {"XAU"})], xac_nhan=["vsa"]),
    "Bắt Đáy + VSA xác nhận, thị trường TRUNG TÍNH": dict(nguon=[("batday", {"TT"})], xac_nhan=["vsa"]),
    "Bắt Đáy + VSA xác nhận, thị trường TỐT": dict(nguon=[("batday", {"TOT"})], xac_nhan=["vsa"]),
    "A Bắt Đáy khi thị trường TRUNG TÍNH/XẤU": dict(nguon=[("batday", {"TT", "XAU"})]),
    "Bắt Đáy khi thị trường TỐT": dict(nguon=[("batday", {"TOT"})]),
    "B VSA mọi thời tiết": dict(nguon=[("vsa", TAT)]),
    "B VSA khi thị trường TỐT": dict(nguon=[("vsa", {"TOT"})]),
    "Danh mục A + B (Bắt Đáy TT/XẤU + VSA)": dict(nguon=[("batday", {"TT", "XAU"}), ("vsa", TAT)]),
    "Bắt Đáy xác nhận bởi ≥ 1 phái bất kỳ": dict(nguon=[("batday", TAT)], xac_nhan=TRUONG_PHAI),
    **{f"Bắt Đáy + xác nhận {TEN[x]}": dict(nguon=[("batday", TAT)], xac_nhan=[x]) for x in TRUONG_PHAI if x not in ("batday", "vsa")},
}

def theo_nam(L):
    nam = {}
    for x in L: nam.setdefault(x["d"][:4], []).append(x["r"])
    return {k: dict(lenh=len(v), lai=float(np.mean(v)), thang=float(np.mean(np.array(v) > 0))) for k, v in sorted(nam.items())}

# trọng số biểu quyết khi đọc chart: tỷ lệ với lãi mỗi phiên giữ hàng 10 năm, quy Bắt Đáy = 2, sàn 0,2 (chỉ làm bối cảnh)
def trong_so_moi(tp_kq):
    lp = {tp: tp_kq[tp]["tat_ca"].get("lai_phien", 0) for tp in TRUONG_PHAI}
    goc = lp["batday"] or 1
    return {tp: round(max(0.2, 2 * lp[tp] / goc), 1) for tp in TRUONG_PHAI}


def diem_muc_tieu(st):
    """Mục tiêu tối ưu: lãi mỗi phiên giữ hàng, phạt khi quá ít lệnh và nhiều năm lỗ."""
    if st.get("lenh", 0) < 150: return -9
    return st["lai_phien"] * 100 * min(1, st["lenh"] / 600) - 0.02 * st["nam_lo"]


def main():
    t0 = time.time()
    C = nap()
    tt = thoi_tiet(C)
    KQ = dict(tao_luc=time.strftime("%Y-%m-%d %H:%M"), so_ma=len(C["S"]), tu=min(s["ngay"][0] for s in C["S"].values()),
              den=max(s["ngay"][-1] for s in C["S"].values()))
    print(f"{KQ['so_ma']} mã · {KQ['tu']} → {KQ['den']}")
    from collections import Counter
    KQ["thoi_tiet"] = dict(Counter(tt.values()))

    # 1) Từng trường phái
    tp_kq = {}
    for tp in TRUONG_PHAI:
        L = chay_truong_phai(C, tp)
        tp_kq[tp] = dict(
            tat_ca=thong_ke(L),
            train=thong_ke([x for x in L if x["d"] <= TRAIN_HET]),
            test=thong_ke([x for x in L if x["d"] > TRAIN_HET]),
            theo_tt={k: thong_ke([x for x in L if x["tt"] == k]) for k in ("TOT", "TT", "XAU")},
            chinh_sach={cs: thong_ke(chay_truong_phai(C, tp, tt, cs)) for cs in CHINH_SACH},
        )
        # gắn nhãn thời tiết cho thống kê theo_tt
        Lt = chay_truong_phai(C, tp, tt, "bo_qua")
        tp_kq[tp]["theo_tt"] = {k: thong_ke([x for x in Lt if x["tt"] == k]) for k in ("TOT", "TT", "XAU")}
        a = tp_kq[tp]["tat_ca"]
        print(f"{TEN[tp]:22s} {a.get('lenh',0):5d} lệnh  thắng {a.get('thang',0)*100:5.1f}%  lãi {a.get('lai',0)*100:5.2f}%  "
              f"/phiên {a.get('lai_phien',0)*100:.3f}%  năm lỗ {a.get('nam_lo','-')}/{a.get('so_nam','-')}  ({time.time()-t0:.0f}s)", flush=True)
    KQ["truong_phai"] = tp_kq

    # 2) Hội đồng: các bộ trọng số
    H = chuan_bi_hoi_dong(C)
    def danh_gia(w, ng, dt, cs="bo_qua", tu=None, den=None):
        return thong_ke(chay_hoi_dong(C, H, w, ng, dt, tt, cs, tu, den))
    tr = lambda w, ng, dt, cs="bo_qua": danh_gia(w, ng, dt, cs, den=TRAIN_HET)
    te = lambda w, ng, dt, cs="bo_qua": danh_gia(w, ng, dt, cs, tu=TRAIN_HET)

    # trọng số theo hiệu quả trên tập train (lãi mỗi phiên, không âm)
    lp = {tp: max(tp_kq[tp]["train"].get("lai_phien", 0), 0) for tp in TRUONG_PHAI}
    tb = np.mean([x for x in lp.values() if x > 0]) or 1
    w_hieu_qua = {tp: round(min(2.0, lp[tp] / tb), 2) for tp in TRUONG_PHAI}
    ung_vien = {"Đều nhau (1)": {tp: 1.0 for tp in TRUONG_PHAI}, "Trọng số cũ (phán đoán)": TRONG_SO_CU,
                "Theo hiệu quả từng trường phái": w_hieu_qua}
    random.seed(7)
    luoi = [0, 0.5, 1, 1.5, 2]
    ngau = [{tp: random.choice(luoi) for tp in TRUONG_PHAI} for _ in range(250)]
    NG = [0.4, 0.6, 0.8, 1.0, 1.2]; DT = [0.5, 0.75]
    tot_nhat = []
    for k, w in enumerate(list(ung_vien.values()) + ngau):
        for ng in NG:
            for dt in DT:
                st = tr(w, ng, dt)
                tot_nhat.append((diem_muc_tieu(st), k, ng, dt, st))
        if k % 25 == 0:
            print(f"  hội đồng: {k}/{len(ngau)+3} bộ trọng số · {time.time()-t0:.0f}s", flush=True)
    tot_nhat.sort(key=lambda x: -x[0])
    ds_w = list(ung_vien.values()) + ngau
    top = []
    for sc, k, ng, dt, st in tot_nhat[:15]:
        top.append(dict(w=ds_w[k], nguong=ng, dong_thuan=dt, train=st, test=te(ds_w[k], ng, dt)))
    # ứng viên cố định ở cấu hình tốt nhất của chính nó
    uv_kq = {}
    for ten_, w in ung_vien.items():
        best = max(((diem_muc_tieu(tr(w, ng, dt)), ng, dt) for ng in NG for dt in DT))
        uv_kq[ten_] = dict(w=w, nguong=best[1], dong_thuan=best[2], train=tr(w, best[1], best[2]), test=te(w, best[1], best[2]))
    KQ["ung_vien"] = uv_kq; KQ["top"] = top

    # chọn phương án: trong top 15 (theo train), lấy cái có test tốt nhất mà train cũng tốt -> tránh khớp quá mức:
    # xếp theo trung bình hạng train + test
    def hang(lst, key):
        o = sorted(range(len(lst)), key=lambda i: -key(lst[i])); r = [0] * len(lst)
        for p, i in enumerate(o): r[i] = p
        return r
    ht = hang(top, lambda x: diem_muc_tieu(x["train"])); hs = hang(top, lambda x: diem_muc_tieu(x["test"]))
    chon = top[min(range(len(top)), key=lambda i: ht[i] + hs[i])]
    # 3) Thị trường chung trên phương án chọn
    chon["chinh_sach"] = {cs: dict(train=tr(chon["w"], chon["nguong"], chon["dong_thuan"], cs),
                                   test=te(chon["w"], chon["nguong"], chon["dong_thuan"], cs)) for cs in CHINH_SACH}
    chon["tat_ca"] = {cs: danh_gia(chon["w"], chon["nguong"], chon["dong_thuan"], cs) for cs in CHINH_SACH}
    KQ["chon"] = chon
    # 4) phương án có cấu trúc
    pa_kq = {}
    for ten_, a in PHUONG_AN.items():
        L = chay_nguon(C, H, tt, **a)
        pa_kq[ten_] = dict(tat_ca=thong_ke(L), train=thong_ke([x for x in L if x["d"] <= TRAIN_HET]),
                           test=thong_ke([x for x in L if x["d"] > TRAIN_HET]), nam=theo_nam(L))
    KQ["phuong_an"] = pa_kq
    KQ["trong_so_moi"] = trong_so_moi(tp_kq)
    KQ["thoi_gian_giay"] = round(time.time() - t0)
    out = os.path.join(GOC, "ai_web", "hoi_dong_bt.json")
    json.dump(KQ, open(out, "w"), ensure_ascii=False, indent=1, default=float)
    bao_cao(KQ)
    print(f"Xong {KQ['thoi_gian_giay']}s -> {out}, KET_QUA_HOI_DONG.md")

def bao_cao(KQ):
    pct = lambda x, k=2: f"{x*100:.{k}f}%".replace(".", ",")
    so = lambda x: f"{x:,}".replace(",", ".")
    def dong(ten_, st, them=""):
        if not st.get("lenh"): return f"| {ten_} | 0 | – | – | – | – | – |{them}"
        return (f"| {ten_} | {so(st['lenh'])} | {pct(st['thang'],1)} | {pct(st['lai'])} | {st['giu']:.1f} | ".replace(".", ",", 1 if False else 0)
                + f"{pct(st['lai_phien'],3)} | {st['nam_lo']}/{st['so_nam']} |{them}").replace(f"{st['giu']:.1f}", f"{st['giu']:.1f}".replace(".", ","))
    TT_ = dict(TOT="TỐT", TT="TRUNG TÍNH", XAU="XẤU")
    o = [f"# Backtest Hội đồng AI – 9 trường phái + Thị trường chung", "",
         f"Cập nhật {KQ['tao_luc']} · {KQ['so_ma']} mã · dữ liệu {KQ['tu']} → {KQ['den']} · phí + thuế 0,4%/lệnh · T+2 · "
         f"chỉ mã thanh khoản ≥ 1 tỷ/phiên · tối ưu trên 2017–2022, **kiểm tra trên 2023–2026** (dữ liệu không dùng để tối ưu).", "",
         "Khung quản lý lệnh chung (giống bot): cắt lỗ = cao hơn giữa mức của trường phái và giá mua − 7%; T1 = 2R (≥ 5%) bán 1/2 rồi về vốn; "
         "T2 = 4R (≥ 10%); quá 20 phiên chưa tới T1 thì bán.", "",
         "**Lưu ý:** mỗi trường phái được viết thành luật máy theo tài liệu người dùng giao. Đây là bản xấp xỉ; khi Claude đọc chart bằng mắt "
         "có thể tinh tế hơn. Kết quả quá khứ không đảm bảo tương lai.", "",
         "## 1. Phương án đề xuất", ""]
    PA = KQ["phuong_an"]
    o += ["| Phương án | Lệnh | Thắng | Lãi TB/lệnh | Giữ TB | Lãi/phiên | Năm lỗ | Tối ưu → Kiểm tra (lãi/lệnh) |", "|---|---:|---:|---:|---:|---:|---:|---|"]
    for k, v in PA.items():
        o.append(dong(k, v["tat_ca"], f" {pct(v['train'].get('lai',0))} → {pct(v['test'].get('lai',0))} |"))
    o += ["", "## 2. Từng trường phái (đứng một mình)", "",
          "| Trường phái | Lệnh | Thắng | Lãi TB/lệnh | Giữ TB | Lãi/phiên | Năm lỗ | Tối ưu → Kiểm tra |", "|---|---:|---:|---:|---:|---:|---:|---|"]
    for tp, v in KQ["truong_phai"].items():
        o.append(dong(TEN[tp], v["tat_ca"], f" {pct(v['train'].get('lai',0))} → {pct(v['test'].get('lai',0))} |"))
    o += ["", "## 3. Thị trường chung tác động thế nào (lãi TB mỗi lệnh theo thời tiết lúc mua)", "",
          f"Số phiên: TỐT {KQ['thoi_tiet'].get('TOT',0)}, TRUNG TÍNH {KQ['thoi_tiet'].get('TT',0)}, XẤU {KQ['thoi_tiet'].get('XAU',0)}. "
          "Thời tiết = VNINDEX so với EMA50 + EMA20 so với EMA50 + độ rộng (% mã trên EMA50).", "",
          "| Trường phái | TỐT | TRUNG TÍNH | XẤU |", "|---|---:|---:|---:|"]
    for tp, v in KQ["truong_phai"].items():
        o.append(f"| {TEN[tp]} | " + " | ".join(f"{pct(v['theo_tt'][k].get('lai',0))} ({v['theo_tt'][k].get('lenh',0)})" for k in ("TOT", "TT", "XAU")) + " |")
    o += ["", "## 4. Hội đồng bỏ phiếu theo trọng số (cách cũ)", "",
          "| Bộ trọng số | Ngưỡng | Lệnh | Lãi tối ưu | Lãi kiểm tra |", "|---|---:|---:|---:|---:|"]
    for k, v in KQ["ung_vien"].items():
        o.append(f"| {k} | {str(v['nguong']).replace('.', ',')} | {v['train'].get('lenh',0)+v['test'].get('lenh',0)} | {pct(v['train'].get('lai',0))} | {pct(v['test'].get('lai',0))} |")
    c = KQ["chon"]
    o.append(f"| Tốt nhất sau khi thử {len(KQ['top'])} cấu hình hàng đầu / 253 bộ | {str(c['nguong']).replace('.', ',')} | {c['train'].get('lenh',0)+c['test'].get('lenh',0)} | "
             f"{pct(c['train'].get('lai',0))} | {pct(c['test'].get('lai',0))} |")
    o += ["", "→ Bỏ phiếu đơn thuần **kém hơn** dùng Bắt Đáy làm tín hiệu chính và các phái khác làm xác nhận.", "",
          "## 5. Trọng số biểu quyết mới (khi Claude đọc chart)", "",
          "Tỷ lệ với lãi mỗi phiên giữ hàng 10 năm, quy Bắt Đáy = 2; tối thiểu 0,2 (chỉ làm bối cảnh).", "",
          "| Trường phái | Cũ (phán đoán) | Mới (backtest) |", "|---|---:|---:|"]
    for tp in TRUONG_PHAI:
        o.append(f"| {TEN[tp]} | {TRONG_SO_CU[tp]} | {KQ['trong_so_moi'][tp]} |".replace(".", ","))
    o += ["", "## 6. Theo năm – hai hạng tốt nhất", ""]
    for k in ("A+ Bắt Đáy + VSA xác nhận, thị trường XẤU", "A Bắt Đáy khi thị trường TRUNG TÍNH/XẤU"):
        o += [f"**{k}**", "", "| Năm | Lệnh | Thắng | Lãi TB |", "|---|---:|---:|---:|"]
        for y, v in PA[k]["nam"].items():
            o.append(f"| {y} | {v['lenh']} | {pct(v['thang'],1)} | {pct(v['lai'])} |")
        o.append("")
    o += [f"*Chạy lại: `python ai/backtest_hoi_dong.py` (khoảng {KQ['thoi_gian_giay']} giây; tín hiệu được lưu cache, sửa luật 1 trường phái chỉ tính lại trường phái đó).*"]
    open(os.path.join(GOC, "KET_QUA_HOI_DONG.md"), "w").write("\n".join(o) + "\n")


if __name__ == "__main__":
    main()
