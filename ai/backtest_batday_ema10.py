"""Bắt Đáy: thử thoát lệnh theo EMA10 (giá đóng cửa thủng EMA10 thì bán) so với cách bán hiện tại.
Điểm mua giữ nguyên: tam giác xanh Bắt Đáy, mua giá đóng cửa. Phí 0,4%, T+2. Học 2017–2021, thử 2022–nay.
Chạy: python ai/backtest_batday_ema10.py -> KET_QUA_BATDAY_EMA10.md"""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest_hoi_dong as B
import backtest_xu_huong as X
import hoi_dong_loc as H

PHI = 0.004

def thoat_ema(o, h, l, c, i, e, kieu, sl_pct=0.07, n_duoi=1, bien=0.0, toi_da=250):
    """Trả về (j_ra, giá_ra). kieu: 'ema' = đóng cửa < EMA ; 'ema_sau' = chỉ dùng EMA sau khi giá đã đóng cửa trên EMA ít nhất 1 lần."""
    n = len(c); sl = c[i] * (1 - sl_pct) if sl_pct else -1; tren = c[i] > e[i]; dem = 0
    for j in range(i + 1, min(n, i + toi_da)):
        if j - i < 2:
            if c[j] > e[j]: tren = True
            continue
        if c[j] < sl:
            return j, c[j]
        if c[j] > e[j]:
            tren = True
        if (kieu == "ema" or tren) and c[j] < e[j] * (1 - bien):
            dem += 1
            if dem >= n_duoi:
                return j, c[j]
        else:
            dem = 0
    return None, c[-1]

def main():
    C = B.nap(); tt = B.thoi_tiet(C)
    gia = {m: dict(zip(s["ngay"], s["c"] * 1.0)) for m, s in C["S"].items()}
    ngay_all = sorted(set(d for m in gia for d in gia[m] if d >= "2017-01-01"))
    vd = dict(zip(C["vni"].ngay.values, C["vni"].dong.values.astype(float)))
    CACH = {
        "Hiện tại (Hội đồng): cắt lỗ 7%, bán 3 phần": None,
        "EMA10: đóng cửa thủng EMA10 là bán": dict(n=10, kieu="ema", sl=0.07),
        "EMA10: chỉ khi đã lên trên EMA10 rồi thủng": dict(n=10, kieu="ema_sau", sl=0.07),
        "EMA10: 2 phiên liền dưới EMA10": dict(n=10, kieu="ema_sau", sl=0.07, nd=2),
        "EMA10: thủng EMA10 quá 1%": dict(n=10, kieu="ema_sau", sl=0.07, bien=0.01),
        "EMA5 (so sánh)": dict(n=5, kieu="ema_sau", sl=0.07),
        "EMA20 (so sánh)": dict(n=20, kieu="ema_sau", sl=0.07),
    }
    LENH = {k: [] for k in CACH}
    for m, s in C["S"].items():
        o, h, l, c, ngay, gt = s["o"] * 1.0, s["h"] * 1.0, s["l"] * 1.0, s["c"] * 1.0, s["ngay"], s["gt"]
        bd = s["tin"]["batday"]; E = {n: B.ema(c, n) for n in (5, 10, 20)}
        bat = max(int(np.searchsorted(ngay, "2017-01-01")), 60)
        for ten, p in CACH.items():
            j = bat
            while j < len(c):
                if not (bd["buy"][j] and gt[j] >= 1):
                    j += 1; continue
                if p is None:
                    sl, t1, t2 = H.ke_hoach(c[j], 0)
                    k = H.theo_doi(o, h, l, c, ngay, j, sl, t1, t2)
                    jr = int(np.searchsorted(ngay, k["ngay_dong"])) if k["dong"] else None
                    gr = c[j] * (1 + k["lai"] / 100 + PHI)
                else:
                    jr, gr = thoat_ema(o, h, l, c, j, E[p["n"]], p["kieu"], p["sl"], p.get("nd", 1), p.get("bien", 0))
                ra = jr if jr is not None else len(c) - 1
                LENH[ten].append(dict(ma=m, d=ngay[j], d_ra=ngay[ra], gv=c[j], gr=gr, r=gr / c[j] - 1 - PHI, tt=tt.get(ngay[j], "TT"),
                                      uu=float(gt[j]), mo=jr is None, phien=ra - j))
                j = ra + 1
    vn_nav = [(d, vd[d]) for d in sorted(vd) if d >= "2017-01-01"]
    vh, vt = X.chi_so(vn_nav, None, X.HOC_HET), X.chi_so(vn_nav, "2022-01-01")
    out = ["# Bắt Đáy: thoát lệnh theo EMA10 có tốt hơn không?\n",
           "Điểm mua giữ nguyên (tam giác xanh Bắt Đáy). Chỉ đổi cách bán. Mọi cách đều có cắt lỗ cứng 7%. Phí 0,4%, T+2, mã ≥ 1 tỷ/phiên.\n",
           "## Từng lệnh\n", "| Cách bán | Số lệnh | Thắng | Lãi TB/lệnh | Lãi TB lệnh thắng | Lỗ TB lệnh thua | Giữ TB | TỐT | TRUNG TÍNH | XẤU |", "|---|---|---|---|---|---|---|---|---|---|"]
    print("== Từng lệnh ==")
    for ten, L in LENH.items():
        D = [x for x in L if not x["mo"]]; r = np.array([x["r"] for x in D]) * 100
        reg = [np.mean([x["r"] for x in D if x["tt"] == k]) * 100 for k in ("TOT", "TT", "XAU")]
        row = [ten, len(D), f"{(r > 0).mean() * 100:.0f}%", f"{r.mean():+.2f}%", f"{r[r > 0].mean():+.1f}%", f"{r[r <= 0].mean():.1f}%",
               f"{np.mean([x['phien'] for x in D]):.0f} phiên"] + [f"{v:+.2f}%" for v in reg]
        out.append("| " + " | ".join(map(str, row)) + " |"); print(row)
    out += ["\n## Tài khoản 1 tỷ, 10 mã (Học 2017–2021 / Thử 2022–nay)\n", "| Cách bán | Lọc | Học: lãi/năm | Học: sụt | Thử: lãi/năm | Thử: sụt | " + " | ".join(str(y) for y in range(2017, 2027)) + " |",
            "|---|---|---|---|---|---|" + "---|" * 10,
            f"| VN-Index | – | {vh['cagr']:+}% | {vh['dd']}% | {vt['cagr']:+}% | {vt['dd']}% | " + " | ".join(f"{v:+}" for v in X.theo_nam(vn_nav).values()) + " |"]
    print("\n== Tài khoản ==")
    for ten, L in LENH.items():
        for lt, f in (("mọi lúc", None), ("bỏ khi TỐT", lambda x: x["tt"] != "TOT")):
            nav, _ = X.tai_khoan(L, gia, ngay_all, loc=f); a, b = X.chi_so(nav, None, X.HOC_HET), X.chi_so(nav, "2022-01-01"); n = X.theo_nam(nav)
            out.append(f"| {ten} | {lt} | {a['cagr']:+}% | {a['dd']}% | {b['cagr']:+}% | {b['dd']}% | " + " | ".join(f"{n[y]:+}" for y in sorted(n)) + " |")
            print(f"{ten:45s} {lt:10s} học {a['cagr']:+6.1f} {a['dd']:6.1f} | thử {b['cagr']:+6.1f} {b['dd']:6.1f} |", " ".join(f"{n[y]:+6.1f}" for y in sorted(n)))
    open(os.path.join(B.GOC, "KET_QUA_BATDAY_EMA10.md"), "w").write("\n".join(out) + "\n")

if __name__ == "__main__":
    main()
