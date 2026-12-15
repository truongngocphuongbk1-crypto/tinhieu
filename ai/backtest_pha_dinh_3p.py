"""Backtest luật kiểu TopInvest: PHÁ ĐỈNH 3 PHIÊN + target cố định +7% / +12%,
so với chiến lược Bắt Đáy (cùng dữ liệu 169 mã, cùng phí, cùng T+2, cùng lọc thanh khoản).

Luật suy ra từ bảng TopInvest (15/12/2026):
  - MUA khi giá đóng cửa > đỉnh cao nhất của 3 phiên trước (khớp 100% ngày mua; "Mua nếu" = đỉnh 3 phiên ở 31/31 mã).
  - T1 = giá mua × 1,07 (bán 1/2, dời cắt lỗ về giá vốn); T2 = T1 × 1,0463 (≈ +12%).
  - Điểm cân bằng / cắt lỗ = đáy thấp nhất 3 phiên gần nhất (gồm phiên mua), tối đa −7%.
Quản trị chung: bán sớm nhất T+2, phí + thuế 0,4%, đóng lệnh sau 20 phiên nếu chưa tới T1,
mỗi mã giữ 1 lệnh một lúc, thanh khoản TB 20 phiên ≥ 1 tỷ. Mua tại giá đóng cửa phiên tín hiệu.

Chạy: python ai/backtest_pha_dinh_3p.py   -> in bảng + ghi KET_QUA_PHA_DINH_3P.md
"""
import os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = sys.argv[:1]
import backtest_hoi_dong as B

PHI = 0.004


def ema(a, n):
    return B.ema(a, n)


def mo_phong_pd(o, h, l, c, i, sl0, t1p=0.07, t2k=1.0463, giu_toi_da=20):
    n = len(c); vao = c[i]
    sl = max(sl0, vao * 0.93)
    t1 = vao * (1 + t1p); t2 = t1 * t2k
    da, tp1 = [], False
    for j in range(i + 1, min(n, i + 80)):
        if j - i < 2:
            continue
        if not tp1 and h[j] >= t1:
            tp1 = True; da.append((0.5, max(t1, o[j]))); sl = max(sl, vao)
        if h[j] >= t2:
            da.append((1 - sum(f for f, _ in da), max(t2, o[j]))); return sum(f * p for f, p in da) / vao - 1 - PHI, j
        if c[j] < sl or (not tp1 and j - i >= giu_toi_da) or j - i >= 79:
            da.append((1 - sum(f for f, _ in da), c[j])); return sum(f * p for f, p in da) / vao - 1 - PHI, j
    return None


def chay(loc, ten, C, tt, **kw):
    L = []
    for m, s in C["S"].items():
        o, h, l, c, v, gt = s["o"], s["h"], s["l"], s["c"], s["v"], s["gt"]
        n = len(c)
        if n < 80:
            continue
        e20, e50 = ema(c, 20), ema(c, 50)
        v20 = np.r_[np.nan, B.sma(v, 20)[:-1]]
        r = B.rsi(c, 14)
        i = 60; ban_den = 0
        while i < n - 2:
            if i <= ban_den or not (gt[i] >= 1):
                i += 1; continue
            if c[i] > h[i - 3:i].max():
                ctx = dict(c=c[i], o=o[i], e20=e20[i], e50=e50[i], vr=v[i] / v20[i] if v20[i] > 0 else 0, rsi=r[i],
                           tt=tt.get(s["ngay"][i], "TT"), up=c[i] > o[i], c3=c[i - 3:i])
                if loc(ctx):
                    sl0 = l[i - 2:i + 1].min()
                    kq = mo_phong_pd(o, h, l, c, i, sl0, **kw)
                    if kq:
                        L.append((s["ngay"][i], kq[0], ctx["tt"])); ban_den = kq[1]
            i += 1
    return ten, L


def tom(ten, L):
    if not L:
        return f"| {ten} | 0 | | | | | |"
    r = np.array([x[1] for x in L]); nam = {}
    for d, x, _ in L:
        nam.setdefault(d[:4], []).append(x)
    lo = sum(1 for k, v in nam.items() if np.mean(v) < 0 and len(v) >= 10)
    tr = np.array([x for d, x, _ in L if d < "2023"]); te = np.array([x for d, x, _ in L if d >= "2023"])
    tt = {k: np.array([x for _, x, t in L if t == k]) for k in ("TOT", "TT", "XAU")}
    f = lambda a: f"{a.mean()*100:+.2f}%" if len(a) else "–"
    return (f"| {ten} | {len(r)} | {(r>0).mean()*100:.1f}% | **{r.mean()*100:+.2f}%** | {f(tr)} → {f(te)} | {lo}/{len(nam)} | "
            f"{f(tt['TOT'])} · {f(tt['TT'])} · {f(tt['XAU'])} |")


def main():
    C = B.nap(); tt = B.thoi_tiet(C)
    BIEN = [
        (lambda x: True, "Phá đỉnh 3 phiên (thuần, giống TopInvest)", {}),
        (lambda x: x["c"] > x["e50"], "+ giá trên EMA50", {}),
        (lambda x: x["vr"] >= 1.2, "+ khối lượng ≥ 1,2× TB20", {}),
        (lambda x: x["c"] > x["e50"] and x["vr"] >= 1.2, "+ trên EMA50 + KL ≥ 1,2×", {}),
        (lambda x: x["c"] > x["e20"] > x["e50"], "+ EMA20 > EMA50 (xu hướng tăng)", {}),
        (lambda x: x["c"] < x["e50"] and x["rsi"] < 45, "+ dưới EMA50, RSI < 45 (hồi từ đáy)", {}),
        (lambda x: x["tt"] != "TOT", "+ chỉ khi thị trường không TỐT", {}),
        (lambda x: True, "Thuần, target +10% / +15%", dict(t1p=0.10, t2k=1.15 / 1.10)),
        (lambda x: True, "Thuần, target +5% / +8%", dict(t1p=0.05, t2k=1.08 / 1.05)),
    ]
    out = ["| Biến thể | Số lệnh | Thắng | TB/lệnh | Train 2017–22 → Test 2023–26 | Năm lỗ | Thị trường TỐT · TT · XẤU |",
           "|---|---|---|---|---|---|---|"]
    for loc, ten, kw in BIEN:
        t, L = chay(loc, ten, C, tt, **kw)
        dong = tom(t, L); out.append(dong); print(dong, flush=True)
    open(os.path.join(B.GOC, "KET_QUA_PHA_DINH_3P.md"), "w").write(
        "# Backtest luật phá đỉnh 3 phiên (kiểu TopInvest)\n\n" + __doc__ + "\n\n" + "\n".join(out) + "\n")


if __name__ == "__main__":
    main()
