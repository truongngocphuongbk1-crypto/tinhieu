"""Bắt Đáy: giữ ĐIỂM MUA (tam giác xanh), thử các cách BÁN khác nhau, gồm cách bán kiểu Leostock
(giữ tới khi giá đóng cửa < SMA20 và EMA5 < EMA10).
Điều kiện chung: 169 mã, mua tại giá đóng cửa phiên tín hiệu, bán sớm nhất T+2, phí + thuế 0,4%, thanh khoản ≥ 1 tỷ,
cắt lỗ ban đầu = max(đáy vùng, giá vào × 0,93) như bot.

Chạy: python ai/backtest_batday_thoat_ma20.py -> in bảng + ghi KET_QUA_BATDAY_THOAT_MA20.md
"""
import os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = sys.argv[:1]
import backtest_hoi_dong as B

PHI = 0.004


def mo(o, h, l, c, s20, e5, e10, i, stop, kieu):
    n = len(c); vao = c[i]
    sl = max(stop if stop == stop else 0, vao * 0.93); sl = min(sl, vao * 0.97); R = vao - sl
    t1 = max(vao + 2 * R, vao * 1.05); t2 = max(vao + 4 * R, vao * 1.10, t1 * 1.02)
    da, tp1, xanh = [], False, False
    for j in range(i + 1, n):
        if j - i < 2:
            continue
        do = c[j] < s20[j] and e5[j] < e10[j]
        if c[j] > s20[j]:
            xanh = True
        con = 1 - sum(f for f, _ in da)
        if kieu == "goc":                                   # luật bot hiện tại
            if not tp1 and h[j] >= t1: tp1 = True; da.append((0.5, max(t1, o[j]))); sl = max(sl, vao)
            if h[j] >= t2: da.append((1 - sum(f for f, _ in da), max(t2, o[j]))); return da, vao, j
            if c[j] < sl or (not tp1 and j - i >= 20) or j - i >= 79: da.append((1 - sum(f for f, _ in da), c[j])); return da, vao, j
        elif kieu == "ma20":                                # giữ tới ĐỎ, chỉ có cắt lỗ ban đầu
            if c[j] < sl or (xanh and do): da.append((con, c[j])); return da, vao, j
        elif kieu == "t1+ma20":                             # bán 1/2 ở T1, phần còn lại giữ tới ĐỎ (cắt lỗ dời về giá vốn)
            if not tp1 and h[j] >= t1: tp1 = True; da.append((0.5, max(t1, o[j]))); sl = max(sl, vao)
            if c[j] < sl or (xanh and do) or (not tp1 and not xanh and j - i >= 20):
                da.append((1 - sum(f for f, _ in da), c[j])); return da, vao, j
        elif kieu == "goc→ma20":                            # như bot; khi đã XANH thì bỏ T2, giữ phần còn lại tới ĐỎ
            if not tp1 and h[j] >= t1: tp1 = True; da.append((0.5, max(t1, o[j]))); sl = max(sl, vao)
            if not xanh and h[j] >= t2: da.append((1 - sum(f for f, _ in da), max(t2, o[j]))); return da, vao, j
            if c[j] < sl or (xanh and do) or (not tp1 and not xanh and j - i >= 20):
                da.append((1 - sum(f for f, _ in da), c[j])); return da, vao, j
    return None


def chay(C, tt, kieu, loc=lambda t, v: True):
    L = []
    for m, s in C["S"].items():
        o, h, l, c, gt = s["o"], s["h"], s["l"], s["c"], s["gt"]; n = len(c)
        T, V = s["tin"]["batday"], s["tin"]["vsa"]
        s20, e5, e10 = B.sma(c, 20), B.ema(c, 5), B.ema(c, 10)
        i = 60
        while i < n - 2:
            if T["buy"][i] and gt[i] >= 1:
                t = tt.get(s["ngay"][i], "TT"); vsa = bool(V["buy"][max(0, i - 5):i + 1].any())
                if loc(t, vsa):
                    k = mo(o, h, l, c, s20, e5, e10, i, T["stop"][i], kieu)
                    if k is None:
                        break
                    da, vao, j = k
                    L.append((s["ngay"][i], sum(f * p for f, p in da) / vao - 1 - PHI, j - i)); i = j
            i += 1
    return L


def tom(ten, L):
    r = np.array([x[1] for x in L]); g = np.array([x[2] for x in L]); nam = {}
    for d, x, _ in L:
        nam.setdefault(d[:4], []).append(x)
    lo = sum(1 for v in nam.values() if np.mean(v) < 0 and len(v) >= 10)
    tr = np.array([x[1] for x in L if x[0] < "2023"]); te = np.array([x[1] for x in L if x[0] >= "2023"])
    return (f"| {ten} | {len(r)} | {(r>0).mean()*100:.1f}% | **{r.mean()*100:+.2f}%** | {np.median(r)*100:+.2f}% | {g.mean():.1f} | "
            f"{r.mean()/g.mean()*100:+.3f}% | {tr.mean()*100:+.2f}% → {te.mean()*100:+.2f}% | {lo}/{len(nam)} | {np.percentile(r,95)*100:+.1f}% |")


def main():
    C = B.nap(); tt = B.thoi_tiet(C)
    KIEU = [("goc", "Bot hiện tại (T1 2R bán 1/2, T2 4R, 20 phiên)"),
            ("ma20", "Kiểu Leostock: giữ tới ĐỎ (chỉ cắt lỗ ban đầu)"),
            ("t1+ma20", "Bán 1/2 ở T1, phần còn lại giữ tới ĐỎ"),
            ("goc→ma20", "Như bot, nhưng khi đã XANH thì bỏ T2, giữ tới ĐỎ")]
    LOC = [("Tất cả tín hiệu", lambda t, v: True), ("Hạng A (thị trường TT/XẤU)", lambda t, v: t != "TOT"),
           ("Hạng A+ (XẤU + VSA)", lambda t, v: t == "XAU" and v)]
    hd = ["| Cách bán | Số lệnh | Thắng | TB/lệnh | Trung vị | Giữ TB | Lãi/phiên | Train → Test | Năm lỗ | Lệnh tốt nhất 5% |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    out = []
    for lt, lf in LOC:
        out += [f"\n### {lt}\n"] + hd
        print("##", lt)
        for k, ten in KIEU:
            d = tom(ten, chay(C, tt, k, lf)); out.append(d); print(d, flush=True)
    open(os.path.join(B.GOC, "KET_QUA_BATDAY_THOAT_MA20.md"), "w").write(
        "# Bắt Đáy + cách bán kiểu Leostock\n\n" + __doc__ + "\n" + "\n".join(out) + "\n")


if __name__ == "__main__":
    main()
