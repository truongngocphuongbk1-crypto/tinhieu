"""HỘI ĐỒNG AI lọc khuyến nghị hằng ngày -> ai_web/hoi_dong.json (tab "Hội đồng AI" trên trang AI).

Dùng đúng luật 9 trường phái trong ai/backtest_hoi_dong.py và luật xếp hạng đã backtest 10 năm (KET_QUA_HOI_DONG.md):
  A+  Bắt Đáy MUA + VSA xác nhận trong 5 phiên + thị trường XẤU     -> MUA đủ vị thế   (backtest +5,2%/lệnh)
  A   Bắt Đáy MUA khi thị trường XẤU hoặc TRUNG TÍNH                 -> MUA             (+2,4%/lệnh, 0/10 năm lỗ)
  B   Chỉ VSA báo MUA                                                 -> MUA 1/2 vị thế
  Bắt Đáy MUA khi thị trường TỐT -> đứng ngoài (backtest −0,1%/lệnh).
Bảng CHỜ MUA: mã đang có chấm cam Bắt Đáy (chờ tam giác xanh) hoặc VSA vừa có Stopping Volume (chờ phiên test cung).
Chỉ xét mã có giá trị giao dịch TB 20 phiên >= 1 tỷ đồng. Tín hiệu MUA còn hiệu lực 3 phiên nếu giá chưa chạy quá 3%.

Chạy: python ai/hoi_dong_loc.py
"""
import os, sys, json, time
from datetime import datetime, timezone, timedelta
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest_hoi_dong as B

GOC = B.GOC
RA = os.path.join(GOC, "ai_web", "hoi_dong.json")
W = dict(batday=2.0, vsa=1.7, ichimoku=1.6, chibao=1.4, elliott=0.8, pa=0.6, fib=0.5, wyckoff=0.2, smc=0.2)
TEN = dict(batday="Bắt Đáy", vsa="VSA", ichimoku="Ichimoku", chibao="Chỉ báo", elliott="Elliott", pa="Price Action",
           fib="Fibonacci", wyckoff="Wyckoff", smc="SMC")
TT_VN = dict(TOT="TỐT", TT="TRUNG TÍNH", XAU="XẤU")
HIEU_LUC = 3          # tín hiệu mua còn dùng được trong 3 phiên
TU_NGAY_SO = "2026-11-01"   # bảng Theo dõi lệnh: ghi mọi tín hiệu MUA (A+/A/B) từ ngày này
TRUOT = 0.10          # 1/3 cuối: bán khi giá đóng cửa giảm 10% so với giá đóng cửa cao nhất kể từ T2
CHAY_QUA = 1.03       # giá hiện tại không cao hơn giá tín hiệu quá 3%


def r2(x):
    return None if x is None or x != x else round(float(x), 2)


def ke_hoach(vao, stop, giua=None, tren=None):
    sl = max(stop if stop == stop else 0, vao * 0.93)
    if vao - sl < vao * 0.03:
        sl = vao * 0.97
    R = vao - sl
    t1 = max(vao + 2 * R, vao * 1.05, giua or 0)
    t2 = max(vao + 4 * R, vao * 1.10, tren or 0, t1 * 1.02)
    return r2(sl), r2(t1), r2(t2)


def theo_doi(o, h, l, c, ngay, i, sl0, t1, t2):
    """Mô phỏng 1 lệnh từ phiên i tới hôm nay theo luật bán 3 phần:
    T1 bán 1/3 (cắt lỗ về giá vốn) · T2 bán 1/3 (cắt lỗ lên T1) · 1/3 cuối bán khi đóng cửa < đỉnh × 0,9 hoặc < cắt lỗ.
    Chưa chạm T1 sau 20 phiên -> bán hết. Bán sớm nhất T+2. Trả về dict trạng thái."""
    n = len(c); vao = c[i]; sl = sl0; da = []; tp1 = tp2 = False; dinh = None
    for j in range(i + 1, n):
        if j - i < 2:
            continue
        if not tp1 and h[j] >= t1:
            tp1 = True; da.append((1 / 3, max(t1, o[j]), ngay[j], "T1")); sl = max(sl, vao)
        if tp1 and not tp2 and h[j] >= t2:
            tp2 = True; da.append((1 / 3, max(t2, o[j]), ngay[j], "T2")); sl = max(sl, t1); dinh = c[j]
        if tp2:
            dinh = max(dinh, c[j])
        con = 1 - sum(x[0] for x in da)
        ly = None
        if c[j] < sl:
            ly = "Thủng cắt lỗ" if not tp1 else ("Về giá vốn" if not tp2 else "Thủng mức T1")
        elif tp2 and c[j] < dinh * (1 - TRUOT):
            ly = "Giảm 10% từ đỉnh"
        elif not tp1 and j - i >= 20:
            ly = "Quá 20 phiên chưa tới T1"
        if ly:
            da.append((con, c[j], ngay[j], ly))
            ket = sum(x[0] * x[1] for x in da)
            return dict(dong=True, ngay_dong=ngay[j], ly_do=ly, lai=round((ket / vao - 1 - B.PHI) * 100, 2), phien=j - i,
                        ban=[[round(x[0], 3), r2(x[1]), x[2], x[3]] for x in da])
    con = 1 - sum(x[0] for x in da)
    thuc = sum(x[0] * x[1] for x in da)
    st = "Nắm giữ" if not tp1 else ("Giữ 2/3 (đã bán 1/3 ở T1)" if not tp2 else "Giữ 1/3 chạy theo đỉnh")
    dung = max(sl, dinh * (1 - TRUOT)) if tp2 else sl
    return dict(dong=False, trang_thai=st, con=round(con, 4), thuc_hien=round(thuc, 4), sl_hien=r2(dung),
                dinh=r2(dinh), lai=round(((thuc + con * c[-1]) / vao - 1 - B.PHI) * 100, 2), phien=n - 1 - i,
                ban=[[round(x[0], 3), r2(x[1]), x[2], x[3]] for x in da])


def so_lenh(C, tt):
    """Bảng Theo dõi lệnh: mọi tín hiệu MUA hạng A+/A/B từ TU_NGAY_SO, mỗi mã 1 lệnh một lúc."""
    L = []
    for m, s in C["S"].items():
        o, h, l, c, ngay, gt = s["o"], s["h"], s["l"], s["c"], s["ngay"], s["gt"]; n = len(c)
        T = s["tin"]; bd, vs = T["batday"], T["vsa"]
        giua = B.ema(c, 50); tren = giua + 2.5 * B.atr(h, l, c, 50)
        bat = int(np.searchsorted(ngay, TU_NGAY_SO)); j = max(bat, 60)
        while j < n:
            if not (gt[j] >= 1):
                j += 1; continue
            thoi = tt.get(ngay[j], "TT"); hang = None
            if bd["buy"][j] and thoi != "TOT":
                vxn = bool(vs["buy"][max(0, j - 5):j + 1].any())
                hang = "A+" if (thoi == "XAU" and vxn) else "A"
                sl, t1, t2 = ke_hoach(c[j], bd["stop"][j], giua[j], tren[j]); nguon = "Bắt Đáy"
            elif vs["buy"][j] and not bd["buy"][j]:
                hang = "B"; sl, t1, t2 = ke_hoach(c[j], vs["stop"][j]); nguon = "VSA"
            if not hang:
                j += 1; continue
            k = theo_doi(o, h, l, c, ngay, j, sl, t1, t2)
            L.append(dict(ma=m, hang=hang, nguon=nguon, vi_the="1/2 vị thế" if hang == "B" else "Đủ vị thế",
                          ngay_mua=ngay[j], vao=r2(c[j]), sl=sl, t1=t1, t2=t2, gia=r2(c[-1]), thoi_tiet=TT_VN[thoi], **k))
            if not k["dong"]:
                break
            j = int(np.searchsorted(ngay, k["ngay_dong"])) + 1
    L.sort(key=lambda x: (x["dong"], x["ngay_dong"] if x["dong"] else "", x["ngay_mua"]), reverse=False)
    mo = [x for x in L if not x["dong"]]; dg = [x for x in L if x["dong"]]
    mo.sort(key=lambda x: x["ngay_mua"], reverse=True); dg.sort(key=lambda x: x["ngay_dong"], reverse=True)
    tk = lambda a: dict(so=len(a), thang=sum(1 for x in a if x["lai"] > 0), tb=round(float(np.mean([x["lai"] for x in a])), 2) if a else 0)
    return dict(tu_ngay=TU_NGAY_SO, dang_giu=mo, da_dong=dg, tk_giu=tk(mo), tk_dong=tk(dg))


TK_TU = "2026-01-01"   # Tài khoản ảo Hội đồng AI: vốn 1 tỷ, chạy theo đúng luật mới từ ngày này
TK_VON = 1e9
TK_TOI_DA = 10         # tối đa 10 mã, A+/A mua 1/10 tài sản, B mua 1/20 (1/2 vị thế)
PHI_MUA, PHI_BAN = 0.0015, 0.0025


def tai_khoan_hd(C, tt, tu=None):
    """Mô phỏng tài khoản ảo: mỗi phiên mua tín hiệu hạng A+/A/B ở giá đóng cửa, bán theo luật 3 phần."""
    tin = {}            # ngày -> danh sách tín hiệu
    gia = {}            # mã -> {ngày: giá đóng cửa}
    for m, s in C["S"].items():
        o, h, l, c, ngay, gt = s["o"], s["h"], s["l"], s["c"], s["ngay"], s["gt"]; n = len(c)
        T = s["tin"]; bd, vs = T["batday"], T["vsa"]
        giua = B.ema(c, 50); tren = giua + 2.5 * B.atr(h, l, c, 50)
        bat = max(int(np.searchsorted(ngay, tu or TK_TU)), 60)
        gia[m] = dict(zip(ngay[bat:], c[bat:]))
        for j in range(bat, n):
            if not (gt[j] >= 1):
                continue
            thoi = tt.get(ngay[j], "TT"); hang = None
            if bd["buy"][j] and thoi != "TOT":
                hang = "A+" if (thoi == "XAU" and bool(vs["buy"][max(0, j - 5):j + 1].any())) else "A"
                sl, t1, t2 = ke_hoach(c[j], bd["stop"][j], giua[j], tren[j])
            elif vs["buy"][j] and not bd["buy"][j]:
                hang = "B"; sl, t1, t2 = ke_hoach(c[j], vs["stop"][j])
            if hang:
                tin.setdefault(ngay[j], []).append((m, hang, j, sl, t1, t2, float(gt[j])))
    ngay_all = sorted(set(d for g in gia.values() for d in g))
    tien = TK_VON; giu = {}; lenh = []; nav = []
    for d in ngay_all:
        # 1) bán theo lịch đã mô phỏng
        for m in list(giu):
            g = giu[m]
            for f, p, nd, ly in g["ban"]:
                if nd != d:
                    continue
                q = g["sl0"] if ly not in ("T1", "T2") else int(round(g["sl0"] * f / 100)) * 100
                q = min(q, g["sl"])
                if q <= 0:
                    continue
                tien += q * p * 1000 * (1 - PHI_BAN); g["sl"] -= q
                lai = round((p * (1 - PHI_BAN) / (g["vao"] * (1 + PHI_MUA)) - 1) * 100, 2)
                lenh.append(dict(ma=m, hang=g["hang"], mua=g["ngay"], ban=d, gia_mua=g["vao"], gia_ban=r2(p), sl=q, lai=lai,
                                 ly={"T1": "Chạm mục tiêu 1 (bán 1/3)", "T2": "Chạm mục tiêu 2 (bán 1/3)"}.get(ly, ly)))
                if ly == "T1": g["phan"] = "2/3"; g["cat"] = g["vao"]
                if ly == "T2": g["phan"] = "1/3"; g["cat"] = g["t1"]
            if giu[m]["sl"] <= 0:
                del giu[m]
        # 2) mua tín hiệu mới
        tai_san = tien + sum(g["sl"] * gia[m].get(d, g["gia"]) * 1000 for m, g in giu.items())
        for m, hang, j, sl, t1, t2, gt in sorted(tin.get(d, []), key=lambda x: ({"A+": 0, "A": 1, "B": 2}[x[1]], -x[6])):
            if m in giu or len(giu) >= TK_TOI_DA:
                continue
            s = C["S"][m]; p = float(s["c"][j])
            q = int(min(tai_san / (TK_TOI_DA * (2 if hang == "B" else 1)), tien) / (p * 1000 * (1 + PHI_MUA)) / 100) * 100
            if q < 100:
                continue
            k = theo_doi(s["o"], s["h"], s["l"], s["c"], s["ngay"], j, sl, t1, t2)
            tien -= q * p * 1000 * (1 + PHI_MUA)
            giu[m] = dict(ngay=d, hang=hang, vao=r2(p), sl=q, sl0=q, cat=sl, t1=t1, t2=t2, ban=k["ban"], phan="đủ",
                          k=k, gia=p)
        for m, g in giu.items():
            g["gia"] = gia[m].get(d, g["gia"])
        nav.append([d, int(tien + sum(g["sl"] * g["gia"] * 1000 for g in giu.values()))])
    dang = []
    for m, g in giu.items():
        k = g["k"]
        dang.append(dict(ma=m, hang=g["hang"], mua=g["ngay"], gia_mua=g["vao"], gia=r2(g["gia"]), sl=g["sl"], phan=g["phan"],
                         lai=round((g["gia"] * (1 - PHI_BAN) / (g["vao"] * (1 + PHI_MUA)) - 1) * 100, 2),
                         cat=k.get("sl_hien", g["cat"]), t1=g["t1"], t2=g["t2"], trang_thai=k.get("trang_thai", "")))
    dang.sort(key=lambda x: x["mua"])
    vni = C["vni"]; vd = dict(zip(vni.ngay.values, vni.dong.values.astype(float)))
    v0 = next((vd[d] for d in ngay_all if d in vd), None); v1 = vd[max(x for x in vd if x <= ngay_all[-1])] if ngay_all else None
    thang = sum(1 for x in lenh if x["lai"] > 0)
    return dict(von=TK_VON, tu=tu or TK_TU, tien=int(tien), nav=nav, dang_giu=dang, lenh=lenh[-60:], so_lenh=len(lenh),
                thang=thang, vni=round((v1 / v0 - 1) * 100, 2) if v0 and v1 else None,
                dinh_sut=round(min(0, min((x[1] / max(y[1] for y in nav[:i + 1]) - 1) for i, x in enumerate(nav))) * 100, 2) if nav else 0)



def tk_day_du(C, tt):
    """Tài khoản năm nay + bảng kiểm tra lại: mỗi năm bắt đầu 1 tỷ vào 1/1 thì cuối năm còn bao nhiêu."""
    t = tai_khoan_hd(C, tt)
    vni = C["vni"]; vd = dict(zip(vni.ngay.values, vni.dong.values.astype(float))); kd = sorted(vd)
    nam = []
    for y in range(2017, int(TK_TU[:4])):
        x = tai_khoan_hd(C, tt, f"{y}-01-01")
        nv = [a for a in x["nav"] if a[0] < f"{y + 1}-01-01"]
        vy = [vd[d] for d in kd if d[:4] == str(y)]
        dinh = 0; sut = 0
        for a in nv:
            dinh = max(dinh, a[1]); sut = min(sut, a[1] / dinh - 1)
        nam.append(dict(nam=y, lai=round((nv[-1][1] / TK_VON - 1) * 100, 1), vni=round((vy[-1] / vy[0] - 1) * 100, 1) if vy else None,
                        sut=round(sut * 100, 1)))
    nam.append(dict(nam=int(TK_TU[:4]), lai=round((t["nav"][-1][1] / TK_VON - 1) * 100, 1), vni=t["vni"], sut=t["dinh_sut"], dang_chay=True))
    t["theo_nam"] = nam
    return t


def main():
    t0 = time.time()
    C = B.nap()
    tt = B.thoi_tiet(C)
    vni = C["vni"]; ngay_tt = vni.ngay.values[-1]
    thoi = tt.get(ngay_tt, "TT")
    c_v = vni.dong.values.astype(float)
    e20, e50 = B.ema(c_v, 20), B.ema(c_v, 50)
    moi_nhat = max(s["ngay"][-1] for s in C["S"].values())
    mua, cho, ngoai, chay = [], [], [], []
    for m, s in C["S"].items():
        o, h, l, c = s["o"], s["h"], s["l"], s["c"]; n = len(c); i = n - 1
        if s["ngay"][-1] < moi_nhat or not (s["gt"][i] >= 1):
            continue
        T = s["tin"]
        diem = {tp: int(B.diem_hang_ngay(T[tp], n)[i]) for tp in W}
        S = sum(W[tp] * diem[tp] for tp in W) / sum(W.values())
        bd, vs = T["batday"], T["vsa"]
        giua, tren = B.ema(c, 50), None
        A = B.atr(h, l, c, 50); tren = giua + 2.5 * A
        goc = dict(ma=m, gia=r2(c[i]), S=round(S, 2), diem=diem, gt=round(float(s["gt"][i]), 1))

        def gan_nhat(R):
            for j in range(i, max(i - HIEU_LUC, 0), -1):
                if R["buy"][j]:
                    return j
            return None

        jb, jv = gan_nhat(bd), gan_nhat(vs)
        # ---- MUA: có tín hiệu ----
        if jb is not None and c[i] <= c[jb] * CHAY_QUA:
            vsa_xn = bool(vs["buy"][max(0, jb - 5):jb + 1].any())
            sl, t1, t2 = ke_hoach(c[jb], bd["stop"][jb], giua[jb], tren[jb])
            if c[i] > sl:
                x = dict(goc, ngay_tin_hieu=s["ngay"][jb], vao=r2(c[jb]), sl=sl, t1=t1, t2=t2, nguon="Bắt Đáy")
                if thoi == "TOT":
                    ngoai.append(dict(x, ly_do="Bắt Đáy báo MUA nhưng thị trường TỐT: backtest 10 năm lỗ nhẹ (−0,1%/lệnh) → đứng ngoài."))
                elif thoi == "XAU" and vsa_xn:
                    mua.append(dict(x, hang="A+", vi_the="Đủ vị thế", ly_do="Tam giác xanh Bắt Đáy + VSA xác nhận + thị trường XẤU: hạng mạnh nhất trong backtest 10 năm."))
                else:
                    mua.append(dict(x, hang="A", vi_the="Đủ vị thế", ly_do=f"Tam giác xanh Bắt Đáy khi thị trường {TT_VN[thoi]} (backtest 10 năm với cách bán 3 phần: +2,5%/lệnh, không năm nào lỗ)."))
                continue
        if jv is not None and c[i] <= c[jv] * CHAY_QUA:
            sl, t1, t2 = ke_hoach(c[jv], vs["stop"][jv])
            if c[i] > sl:
                mua.append(dict(goc, hang="B", vi_the="1/2 vị thế", nguon="VSA", ngay_tin_hieu=s["ngay"][jv], vao=r2(c[jv]), sl=sl, t1=t1, t2=t2,
                                ly_do="Chỉ VSA báo MUA (test cung / phá nền có khối lượng), chưa có Bắt Đáy → mua thăm dò 1/2."))
                continue
        # ---- 🚀 ĐÃ CHẠY: tín hiệu Bắt Đáy (không phải lúc thị trường TỐT) mà giá đã chạy > 3% trong 3 phiên sau tín hiệu.
        # Backtest 10 năm: nhóm này lãi TB +10,7%/lệnh nếu mua đúng giá tín hiệu; mua lại khi giá chạm EMA5 trong 10 phiên sau
        # (khớp 97%) +5,6%/lệnh, mua đuổi giá đóng cửa +4,6%/lệnh — đây là nơi sinh ra siêu cổ phiếu.
        e5 = B.ema(c, 5); da_chay = None
        for jj in range(i, max(i - 14, 60), -1):
            if bd["buy"][jj] and tt.get(s["ngay"][jj], "TT") != "TOT":
                kk = next((q for q in range(jj + 1, min(n, jj + 4)) if c[q] > c[jj] * 1.03), None)
                if kk is not None and i - kk <= 10:
                    da_chay = (jj, kk)
                break
        if da_chay:
            jj, kk = da_chay; g0 = c[jj]
            sl0 = max(bd["stop"][jj] if bd["stop"][jj] == bd["stop"][jj] else 0, g0 * 0.93)
            if c[i] > max(sl0, g0):          # còn trên giá tín hiệu (đà chưa gãy)
                lm = min(e5[i], c[i]); sl, t1, t2 = ke_hoach(lm, bd["stop"][jj], giua[i], tren[i])
                vxn = bool(vs["buy"][max(0, jj - 5):jj + 1].any()); th0 = tt.get(s["ngay"][jj], "TT")
                chay.append(dict(goc, hang="A+" if (th0 == "XAU" and vxn) else "A", nguon="Bắt Đáy", ngay_tin_hieu=s["ngay"][jj],
                                 gia_tin_hieu=r2(g0), da_chay=round((c[i] / g0 - 1) * 100, 1), dinh=r2(h[jj:i + 1].max()),
                                 vao=r2(lm), duoi=r2(c[i]), sl=sl, t1=t1, t2=t2, con_phien=10 - (i - kk),
                                 ly_do=f"Tam giác xanh Bắt Đáy {s['ngay'][jj][8:10]}/{s['ngay'][jj][5:7]} ở {r2(g0)}, giá đã chạy {round((c[i]/g0-1)*100,1)}%. "
                                       "Backtest 10 năm: nhóm 'đã chạy' là nhóm mạnh nhất. Đặt lệnh chờ mua ở EMA5 (khớp 97%, lãi TB +5,6%/lệnh) "
                                       "hoặc mua đuổi (+4,6%/lệnh)."))
                continue
        # ---- CHỜ MUA ----
        if bd["setup"][i]:
            k = i
            while k > 0 and bd["setup"][k - 1] and i - k < 10:
                k -= 1
            vsa_gan = bool(vs["setup"][max(0, i - 5):i + 1].any() or vs["buy"][max(0, i - 5):i + 1].any())
            hang = "Chờ A+" if (thoi == "XAU" and vsa_gan) else "Chờ A" if thoi != "TOT" else "Chờ (thị trường TỐT)"
            cho.append(dict(goc, hang=hang, nguon="Bắt Đáy", tu_ngay=s["ngay"][k], kich_hoat=r2(h[i]),
                            ly_do=f"Có chấm cam Bắt Đáy từ {s['ngay'][k][8:10]}/{s['ngay'][k][5:7]}. Mua khi xuất hiện nến tăng đóng cửa vượt {r2(h[i])} (đỉnh phiên gần nhất)."
                            + (" VSA cũng đang có dấu hiệu cầu vào." if vsa_gan else "")))
        elif vs["setup"][i]:
            cho.append(dict(goc, hang="Chờ B", nguon="VSA", kich_hoat=None,
                            ly_do="VSA vừa có Stopping Volume (khối lượng lớn, rút chân). Chờ phiên test cung khối lượng thấp, biên độ hẹp để mua 1/2."))
    th = {"A+": 0, "A": 1, "B": 2, "Chờ A+": 0, "Chờ A": 1, "Chờ B": 2, "Chờ (thị trường TỐT)": 3}
    mua.sort(key=lambda x: (th[x["hang"]], -x["S"]))
    cho.sort(key=lambda x: (th[x["hang"]], -x["S"]))
    KQ = dict(cap_nhat=datetime.now(timezone(timedelta(hours=7))).strftime("%d/%m/%Y %H:%M"),
              ngay=moi_nhat, thoi_tiet=thoi, thoi_tiet_vn=TT_VN[thoi], vni=r2(c_v[-1]), vni_e20=r2(e20[-1]), vni_e50=r2(e50[-1]),
              trong_so=W, ten=TEN, mua=mua, cho=cho, dung_ngoai=ngoai, chay=sorted(chay, key=lambda x: -x['da_chay']), so=so_lenh(C, tt), tk=tk_day_du(C, tt),
              luat_ban="Bán 1/3 ở T1 (dời cắt lỗ về giá vốn) · 1/3 ở T2 (dời cắt lỗ lên T1) · 1/3 cuối bán khi giá đóng cửa giảm 10% từ đỉnh")
    json.dump(KQ, open(RA, "w"), ensure_ascii=False, separators=(",", ":"))
    print("Đã chạy:", [(x["ma"], x["da_chay"], x["vao"]) for x in KQ["chay"]])
    t = KQ["tk"]; print("TK:", t["nav"][-1], "lệnh", t["so_lenh"], "thắng", t["thang"], "VNI", t["vni"], "sụt", t["dinh_sut"], [(x["ma"], x["lai"]) for x in t["dang_giu"]])
    print(f"Theo dõi lệnh: đang giữ {KQ['so']['tk_giu']} · đã đóng {KQ['so']['tk_dong']}")
    print(f"Hội đồng lọc xong {time.time()-t0:.0f}s · thời tiết {TT_VN[thoi]} · MUA {len(mua)} · CHỜ MUA {len(cho)} · đứng ngoài {len(ngoai)}")
    for x in mua: print("  MUA", x["hang"], x["ma"], x["ngay_tin_hieu"], x["vao"], x["sl"], x["t1"], x["S"])
    for x in cho[:15]: print("  CHỜ", x["hang"], x["ma"], x["gia"], x["S"])


if __name__ == "__main__":
    main()
