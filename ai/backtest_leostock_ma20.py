"""Backtest luật kiểu Leostock "XANH vào – ĐỎ ra" (suy ra từ ảnh chụp ngày 15/12/2026):
  - XANH (mua): giá đóng cửa vượt lên trên SMA20 (đường giữa Bollinger 20,2).
  - ĐỎ (bán):  giá đóng cửa thủng xuống dưới SMA20 VÀ EMA5 < EMA10.
  - Mục tiêu hiển thị: giá chuyển xanh × 1,2 / 1,4 / 1,8.
So với Bắt Đáy và luật phá đỉnh 3 phiên (TopInvest). Cùng điều kiện: 169 mã, mua tại giá đóng cửa phiên tín hiệu,
bán sớm nhất T+2, phí + thuế 0,4%/lệnh, thanh khoản TB 20 phiên ≥ 1 tỷ, mỗi mã 1 lệnh một lúc.

Chạy: python ai/backtest_leostock_ma20.py  -> in bảng + ghi KET_QUA_LEOSTOCK_MA20.md
"""
import os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = sys.argv[:1]
import backtest_hoi_dong as B

PHI = 0.004


def chay(ten, C, tt, loc=lambda x: True, ra_loc_ema=True, chot=None, cat_lo=None):
    """chot: tỷ lệ chốt 1/2 (vd 1.2); cat_lo: cắt lỗ cứng (vd 0.93)."""
    L = []
    for m, s in C["S"].items():
        o, h, l, c, gt = s["o"], s["h"], s["l"], s["c"], s["gt"]
        n = len(c)
        if n < 80:
            continue
        s20 = B.sma(c, 20); e5, e10, e50 = B.ema(c, 5), B.ema(c, 10), B.ema(c, 50)
        sd = np.r_[[np.nan] * 19, [c[i - 19:i + 1].std() for i in range(19, n)]]
        i = 60
        while i < n - 2:
            if c[i] > s20[i] and c[i - 1] <= s20[i - 1] and gt[i] >= 1:
                ctx = dict(tt=tt.get(s["ngay"][i], "TT"), e50=e50[i], c=c[i], bw=4 * sd[i] / s20[i])
                if loc(ctx):
                    vao = c[i]; da = []; tp = False; j = i + 1
                    while j < n:
                        if j - i >= 2:
                            if chot and not tp and h[j] >= vao * chot:
                                tp = True; da.append((0.5, max(vao * chot, o[j])))
                            do = c[j] < s20[j] and (e5[j] < e10[j] if ra_loc_ema else True)
                            if do or (cat_lo and c[j] < vao * cat_lo):
                                da.append((1 - sum(f for f, _ in da), c[j])); break
                        j += 1
                    if j >= n:
                        break                                   # lệnh chưa đóng
                    r = sum(f * p for f, p in da) / vao - 1 - PHI
                    L.append((s["ngay"][i], r, ctx["tt"], j - i)); i = j
            i += 1
    return ten, L


def tom(ten, L):
    r = np.array([x[1] for x in L]); nam = {}
    for d, x, _, _ in L:
        nam.setdefault(d[:4], []).append(x)
    lo = sum(1 for v in nam.values() if np.mean(v) < 0 and len(v) >= 10)
    tr = np.array([x[1] for x in L if x[0] < "2023"]); te = np.array([x[1] for x in L if x[0] >= "2023"])
    t3 = {k: np.array([x[1] for x in L if x[2] == k]) for k in ("TOT", "TT", "XAU")}
    giu = np.array([x[3] for x in L])
    f = lambda a: f"{a.mean()*100:+.2f}%" if len(a) else "–"
    return (f"| {ten} | {len(r)} | {(r>0).mean()*100:.1f}% | **{r.mean()*100:+.2f}%** | {np.median(r)*100:+.2f}% | "
            f"{giu.mean():.1f} | {r.mean()/giu.mean()*100:+.3f}% | {f(tr)} → {f(te)} | {lo}/{len(nam)} | "
            f"{f(t3['TOT'])} · {f(t3['TT'])} · {f(t3['XAU'])} |")


def main():
    C = B.nap(); tt = B.thoi_tiet(C)
    BIEN = [
        ("Leostock thuần (XANH > SMA20, ĐỎ < SMA20 & EMA5<EMA10)", {}),
        ("Bán ngay khi thủng SMA20 (bỏ lọc EMA5/EMA10)", dict(ra_loc_ema=False)),
        ("+ chốt 1/2 ở mục tiêu ×1,2", dict(chot=1.2)),
        ("+ cắt lỗ cứng −7%", dict(cat_lo=0.93)),
        ("+ chỉ khi giá trên EMA50", dict(loc=lambda x: x["c"] > x["e50"])),
        ("+ chỉ khi thị trường TỐT", dict(loc=lambda x: x["tt"] == "TOT")),
        ("+ chỉ khi thị trường không XẤU", dict(loc=lambda x: x["tt"] != "XAU")),
        ("+ Bollinger thắt (độ rộng < 10%)", dict(loc=lambda x: x["bw"] < 0.10)),
    ]
    out = ["| Biến thể | Số lệnh | Thắng | TB/lệnh | Trung vị | Giữ TB (phiên) | Lãi/phiên giữ | Train 2017–22 → Test 2023–26 | Năm lỗ | TỐT · TT · XẤU |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for ten, kw in BIEN:
        dong = tom(*chay(ten, C, tt, **kw)); out.append(dong); print(dong, flush=True)
    open(os.path.join(B.GOC, "KET_QUA_LEOSTOCK_MA20.md"), "w").write(
        "# Backtest luật Leostock (giá cắt SMA20)\n\n" + __doc__ + "\n\n" + "\n".join(out) + "\n")


if __name__ == "__main__":
    main()
