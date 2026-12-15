"""Bắt Đáy: so các cách chia điểm bán. Điểm mua, cắt lỗ ban đầu, T1 (2R), T2 (4R) như bot.
Sau T1 cắt lỗ dời về giá vốn; sau T2 cắt lỗ dời lên T1; phần cuối bán khi "vi phạm" (cắt lỗ động).
Nếu chưa chạm T1 sau 20 phiên thì bán hết (như bot). Phí 0,4%, T+2, thanh khoản ≥ 1 tỷ.
Chạy: python ai/backtest_batday_ban_3_phan.py
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = sys.argv[:1]
import backtest_hoi_dong as B
PHI = 0.004

def mo(o, h, l, c, s20, e5, e10, e20, i, stop, f1, f2, kieu):
    """f1: phần bán ở T1, f2: phần bán ở T2; phần còn lại 1-f1-f2 chạy theo 'kieu'."""
    n = len(c); vao = c[i]
    sl = max(stop if stop == stop else 0, vao * 0.93); sl = min(sl, vao * 0.97); R = vao - sl
    t1 = max(vao + 2 * R, vao * 1.05); t2 = max(vao + 4 * R, vao * 1.10, t1 * 1.02)
    da, tp1, tp2, dinh = [], False, False, 0
    for j in range(i + 1, n):
        if j - i < 2: continue
        con = 1 - sum(f for f, _ in da)
        if not tp1 and h[j] >= t1:
            tp1 = True; da.append((f1, max(t1, o[j]))); sl = max(sl, vao); con -= f1
        if tp1 and not tp2 and h[j] >= t2:
            tp2 = True; ban = min(f2, con)
            if ban > 1e-9: da.append((ban, max(t2, o[j]))); con -= ban
            if con <= 1e-9: return da, vao, j
            sl = max(sl, t1); dinh = c[j]
        if con <= 1e-9: return da, vao, j
        dinh = max(dinh, c[j])
        ra = c[j] < sl or (not tp1 and j - i >= 20)
        if tp2 or (kieu.startswith("som") and tp1):     # cắt lỗ động cho phần chạy
            k = kieu.replace("som_", "")
            if k == "ma20": ra = ra or (c[j] < s20[j] and e5[j] < e10[j])
            elif k == "ema20": ra = ra or c[j] < e20[j]
            elif k == "tru15": ra = ra or c[j] < dinh * 0.85
            elif k == "tru10": ra = ra or c[j] < dinh * 0.90
            elif k == "tru20": ra = ra or c[j] < dinh * 0.80
        if not tp1 and not tp2 and j - i >= 79: ra = True
        if ra: da.append((con, c[j])); return da, vao, j
    return None

def chay(C, tt, f1, f2, kieu, loc):
    L = []
    for m, s in C["S"].items():
        o, h, l, c, gt = s["o"], s["h"], s["l"], s["c"], s["gt"]; n = len(c); T = s["tin"]["batday"]
        s20, e5, e10, e20 = B.sma(c, 20), B.ema(c, 5), B.ema(c, 10), B.ema(c, 20); i = 60
        while i < n - 2:
            if T["buy"][i] and gt[i] >= 1 and loc(tt.get(s["ngay"][i], "TT")):
                k = mo(o, h, l, c, s20, e5, e10, e20, i, T["stop"][i], f1, f2, kieu)
                if k is None: break
                da, vao, j = k; L.append((s["ngay"][i], sum(f * p for f, p in da) / vao - 1 - PHI, j - i)); i = j
            i += 1
    return L

def tom(ten, L):
    r = np.array([x[1] for x in L]); g = np.array([x[2] for x in L]); nam = {}
    for d, x, _ in L: nam.setdefault(d[:4], []).append(x)
    lo = sum(1 for v in nam.values() if np.mean(v) < 0 and len(v) >= 10)
    tr = np.array([x[1] for x in L if x[0] < "2023"]); te = np.array([x[1] for x in L if x[0] >= "2023"])
    return (f"| {ten} | {len(r)} | {(r>0).mean()*100:.1f}% | **{r.mean()*100:+.2f}%** | {g.mean():.1f} | {r.mean()/g.mean()*100:.3f}% | "
            f"{tr.mean()*100:+.2f}% → {te.mean()*100:+.2f}% | {lo}/{len(nam)} | {r.max()*100:+.0f}% |")

if __name__ == "__main__":
    C = B.nap(); tt = B.thoi_tiet(C); t3 = 1 / 3
    V = [(0.5, 0.5, "x", "Bot hiện tại: 1/2 ở T1, 1/2 ở T2"),
         (0.5, 0.25, "tru15", "1/2 ở T1, 1/4 ở T2, 1/4 chạy (giảm 15% từ đỉnh)"),
         (t3, t3, "tru15", "1/3 · 1/3 · 1/3 chạy: giảm 15% từ đỉnh"),
         (t3, t3, "tru20", "1/3 · 1/3 · 1/3 chạy: giảm 20% từ đỉnh"),
         (t3, t3, "tru10", "1/3 · 1/3 · 1/3 chạy: giảm 10% từ đỉnh"),
         (t3, t3, "ma20", "1/3 · 1/3 · 1/3 chạy: thủng SMA20 (Leostock)"),
         (t3, t3, "ema20", "1/3 · 1/3 · 1/3 chạy: đóng cửa < EMA20"),
         (t3, t3, "som_tru15", "1/3 · 1/3 · 1/3, cắt lỗ động bật ngay từ T1 (15%)")]
    out = []
    for lt, lf in (("Hạng A (thị trường TT/XẤU)", lambda t: t != "TOT"), ("Tất cả tín hiệu Bắt Đáy", lambda t: True)):
        out += [f"\n### {lt}\n", "| Cách bán | Số lệnh | Thắng | TB/lệnh | Giữ TB | Lãi/phiên | Train → Test | Năm lỗ | Lệnh tốt nhất |", "|---|---|---|---|---|---|---|---|---|"]
        print("##", lt)
        for f1, f2, k, ten in V:
            d = tom(ten, chay(C, tt, f1, f2, k, lf)); out.append(d); print(d, flush=True)
    open(os.path.join(B.GOC, "KET_QUA_BATDAY_BAN_3_PHAN.md"), "w").write("# Bắt Đáy: chia điểm bán\n\n" + __doc__ + "\n" + "\n".join(out) + "\n")
