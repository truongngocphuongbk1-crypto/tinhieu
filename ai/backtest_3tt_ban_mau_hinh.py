"""3 thời tiết + luật BÁN SỚM khi xuất hiện mẫu hình bán (vai-đầu-vai, tam giác giảm, chữ nhật thủng đáy, ba đỉnh...).
Lệnh 3 thời tiết giữ nguyên điểm mua; nếu trong lúc giữ (từ T+2) mã xuất hiện mẫu bán thì bán ở giá đóng cửa phiên đó.
Chạy: python ai/backtest_3tt_ban_mau_hinh.py -> KET_QUA_3TT_BAN_MAU_HINH.md"""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest_hoi_dong as B
import backtest_xu_huong as X
import backtest_mau_hinh as M

PHI = 0.004
BO = {
    "Không bán sớm (hiện tại)": [],
    "Vai-đầu-vai + Tam giác giảm": ["Vai-đầu-vai", "Tam giác giảm"],
    "4 mẫu: VĐV, tam giác giảm, chữ nhật thủng, ba đỉnh": ["Vai-đầu-vai", "Tam giác giảm", "Chữ nhật (phá xuống)", "Ba đỉnh"],
    "5 mẫu (thêm Hai đỉnh)": ["Vai-đầu-vai", "Tam giác giảm", "Chữ nhật (phá xuống)", "Ba đỉnh", "Hai đỉnh (M)"],
    "4 mẫu, chỉ khi lệnh đang lãi": ["Vai-đầu-vai", "Tam giác giảm", "Chữ nhật (phá xuống)", "Ba đỉnh"],
}

def main():
    LENH, gia, ngay_all, vd, C, tt = X.sinh()
    goc = [x for x in LENH["EMA 9/21"] if x["tt"] == "TOT"] + [x for x in LENH["SuperTrend 10,2"] if x["tt"] == "XAU"]
    for x in goc:
        if x["tt"] == "TOT": x["uu"] = x["uu"] + 1e6
    MAU = {}
    for m, s in C["S"].items():
        MAU[m] = {k: np.array(sorted(i for i, _, _ in v)) for k, v in M.nhan_dien(s["o"] * 1.0, s["h"] * 1.0, s["l"] * 1.0, s["c"] * 1.0).items()}
    vn_nav = [(d, vd[d]) for d in sorted(vd) if d >= "2017-01-01"]; vn = X.theo_nam(vn_nav)
    out = ["# 3 thời tiết + bán sớm theo mẫu hình\n", "Tài khoản 1 tỷ, 10 mã, liên tục 2017 → nay. Học 2017–2021 / Thử 2022–nay.\n",
           "| Luật bán | Số lệnh bán sớm | Lãi TB/lệnh | Học: lãi/năm | Học: sụt | Thử: lãi/năm | Thử: sụt | Cả kỳ: lãi/năm | Cả kỳ: sụt | " + " | ".join(sorted(vn)) + " |",
           "|---|---|---|---|---|---|---|---|---|" + "---|" * len(vn)]
    for ten, ds in BO.items():
        L = []; so = 0
        for x in goc:
            s = C["S"][x["ma"]]; c = s["c"] * 1.0; ra = x["ra"]
            sm = [int(a[np.searchsorted(a, x["vao"] + 2)]) for k in ds if len(a := MAU[x["ma"]].get(k, [])) and np.searchsorted(a, x["vao"] + 2) < len(a)]
            sm = [j for j in sm if j < ra or x["mo"]]
            if "đang lãi" in ten:
                sm = [j for j in sm if c[j] > x["gv"]]
            y = dict(x)
            if sm:
                j = min(sm); y.update(ra=j, d_ra=s["ngay"][j], gr=c[j], r=c[j] / x["gv"] - 1 - PHI, mo=False); so += 1
            L.append(y)
        nav, _ = X.tai_khoan(L, gia, ngay_all)
        a, b, t = X.chi_so(nav, None, X.HOC_HET), X.chi_so(nav, "2022-01-01"), X.chi_so(nav); n = X.theo_nam(nav)
        rm = np.mean([z["r"] for z in L if not z["mo"]]) * 100
        out.append(f"| {ten} | {so} | {rm:+.2f}% | {a['cagr']:+}% | {a['dd']}% | {b['cagr']:+}% | {b['dd']}% | {t['cagr']:+}% | {t['dd']}% | " + " | ".join(f"{n[y]:+}" for y in sorted(n)) + " |")
        print(f"{ten:52s} bán sớm {so:5d} TB {rm:+5.2f} | học {a['cagr']:+6.1f} {a['dd']:6.1f} | thử {b['cagr']:+6.1f} {b['dd']:6.1f} | cả kỳ {t['cagr']:+6.1f} {t['dd']:6.1f} |", " ".join(f"{n[y]:+.0f}" for y in sorted(n)))
    out.append("| VN-Index | | | | | | | | | " + " | ".join(f"{vn[y]:+}" for y in sorted(vn)) + " |")
    open(os.path.join(B.GOC, "KET_QUA_3TT_BAN_MAU_HINH.md"), "w").write("\n".join(out) + "\n")

if __name__ == "__main__":
    main()
