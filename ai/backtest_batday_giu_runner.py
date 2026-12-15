"""Bắt Đáy: thay vì bán hết ở T2, giữ lại một phần ("runner") và bán theo cắt lỗ động để không bỏ lỡ siêu cổ.
Điểm mua, cắt lỗ, T1 giữ nguyên như bot. Phí 0,4%, T+2, thanh khoản ≥ 1 tỷ.
Chạy: python ai/backtest_batday_giu_runner.py
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = sys.argv[:1]
import backtest_hoi_dong as B
PHI = 0.004

def mo(o, h, l, c, s20, e5, e10, e20, i, stop, giu, kieu):
    n = len(c); vao = c[i]
    sl = max(stop if stop == stop else 0, vao * 0.93); sl = min(sl, vao * 0.97); R = vao - sl
    t1 = max(vao + 2 * R, vao * 1.05); t2 = max(vao + 4 * R, vao * 1.10, t1 * 1.02)
    da, tp1, tp2, dinh = [], False, False, 0
    for j in range(i + 1, n):
        if j - i < 2: continue
        con = 1 - sum(f for f, _ in da)
        if not tp2:
            if not tp1 and h[j] >= t1: tp1 = True; da.append((0.5, max(t1, o[j]))); sl = max(sl, vao)
            if h[j] >= t2:
                tp2 = True; ban = con - giu
                if ban > 1e-9: da.append((ban, max(t2, o[j])))
                if giu <= 1e-9: return da, vao, j
                sl = max(sl, t1); dinh = c[j]; continue
            if c[j] < sl or (not tp1 and j - i >= 20) or j - i >= 79:
                da.append((con, c[j])); return da, vao, j
        else:                                   # phần giữ lại chạy theo cắt lỗ động
            dinh = max(dinh, c[j])
            ra = c[j] < sl
            if kieu == "ma20": ra = ra or (c[j] < s20[j] and e5[j] < e10[j])
            elif kieu == "ema20": ra = ra or c[j] < e20[j]
            elif kieu == "tru15": ra = ra or c[j] < dinh * 0.85
            elif kieu == "tru10": ra = ra or c[j] < dinh * 0.90
            if ra: da.append((con, c[j])); return da, vao, j
    return None

def chay(C, tt, giu, kieu, loc=lambda t: True):
    L = []
    for m, s in C["S"].items():
        o, h, l, c, gt = s["o"], s["h"], s["l"], s["c"], s["gt"]; n = len(c); T = s["tin"]["batday"]
        s20, e5, e10, e20 = B.sma(c, 20), B.ema(c, 5), B.ema(c, 10), B.ema(c, 20); i = 60
        while i < n - 2:
            if T["buy"][i] and gt[i] >= 1 and loc(tt.get(s["ngay"][i], "TT")):
                k = mo(o, h, l, c, s20, e5, e10, e20, i, T["stop"][i], giu, kieu)
                if k is None: break
                da, vao, j = k; L.append((s["ngay"][i], sum(f * p for f, p in da) / vao - 1 - PHI, j - i)); i = j
            i += 1
    return L

def tom(ten, L):
    r = np.array([x[1] for x in L]); g = np.array([x[2] for x in L]); nam = {}
    for d, x, _ in L: nam.setdefault(d[:4], []).append(x)
    lo = sum(1 for v in nam.values() if np.mean(v) < 0 and len(v) >= 10)
    tr = np.array([x[1] for x in L if x[0] < "2023"]); te = np.array([x[1] for x in L if x[0] >= "2023"])
    return (f"| {ten} | {len(r)} | {(r>0).mean()*100:.1f}% | **{r.mean()*100:+.2f}%** | {g.mean():.1f} | {tr.mean()*100:+.2f}% → {te.mean()*100:+.2f}% | {lo}/{len(nam)} | {r.max()*100:+.0f}% |")

if __name__ == "__main__":
    C = B.nap(); tt = B.thoi_tiet(C)
    V = [(0, "x", "Bot hiện tại: bán hết ở T2"),
         (0.25, "ma20", "Giữ 1/4, bán khi thủng SMA20 (kiểu Leostock)"), (0.25, "ema20", "Giữ 1/4, bán khi đóng cửa < EMA20"),
         (0.25, "tru15", "Giữ 1/4, bán khi giảm 15% từ đỉnh"), (0.25, "tru10", "Giữ 1/4, bán khi giảm 10% từ đỉnh"),
         (0.5, "ma20", "Giữ cả 1/2 còn lại, bán khi thủng SMA20"), (0.5, "tru15", "Giữ cả 1/2 còn lại, bán khi giảm 15% từ đỉnh")]
    out = ["| Cách xử lý ở T2 | Số lệnh | Thắng | TB/lệnh | Giữ TB | Train → Test | Năm lỗ | Lệnh tốt nhất |", "|---|---|---|---|---|---|---|---|"]
    for lt, lf in (("Tất cả tín hiệu Bắt Đáy", lambda t: True), ("Hạng A (TT/XẤU)", lambda t: t != "TOT")):
        out += [f"\n### {lt}\n"] + out[:2] if lt != "Tất cả tín hiệu Bắt Đáy" else []
        print("##", lt)
        for g, k, ten in V:
            d = tom(ten, chay(C, tt, g, k, lf)); out.append(d); print(d, flush=True)
    open(os.path.join(B.GOC, "KET_QUA_BATDAY_GIU_RUNNER.md"), "w").write("# Bắt Đáy: giữ một phần sau T2\n\n" + __doc__ + "\n" + "\n".join(out) + "\n")
