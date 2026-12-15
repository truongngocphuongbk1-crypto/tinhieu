"""Chọn phương pháp tối ưu cho từng loại thị trường (TỐT / TRUNG TÍNH / XẤU) rồi ghép lại thành 1 tài khoản.
Chọn trên 2017–2021 (học), kiểm tra 2022–nay (thử). Phương pháp: SuperTrend, EMA, Bắt Đáy (Hội đồng AI), hoặc cầm tiền."""
import os, sys, io, contextlib, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest_hoi_dong as B
import backtest_xu_huong as X

def main():
    LENH, gia, ngay_all, vd, C, tt = X.sinh()
    vni_nav = [(d, vd[d]) for d in sorted(vd) if d >= "2017-01-01"]
    so_ngay = {k: sum(1 for d in ngay_all if tt.get(d, "TT") == k) for k in ("TOT", "TT", "XAU")}
    print("Số phiên mỗi loại:", so_ngay)
    BANG = {}
    for reg in ("TOT", "TT", "XAU"):
        for ten, L in LENH.items():
            nav, so = X.tai_khoan(L, gia, ngay_all, loc=lambda x, r=reg: x["tt"] == r)
            BANG[(reg, ten)] = (X.chi_so(nav, None, X.HOC_HET), X.chi_so(nav, "2022-01-01"), so, X.theo_nam(nav))
    out = ["# Phương pháp tối ưu cho từng loại thị trường\n",
           "Mỗi dòng = tài khoản 1 tỷ chỉ MỞ lệnh khi thị trường đúng loại đó (lệnh giữ tới khi có tín hiệu bán). Học 2017–2021, Thử 2022–nay.\n"]
    chon = {}
    for reg in ("TOT", "TT", "XAU"):
        out += [f"\n## Thị trường {X.TT_VN[reg]}\n", "| Phương pháp | Học: lãi/năm | Học: sụt | Thử: lãi/năm | Thử: sụt | Số lệnh |", "|---|---|---|---|---|---|"]
        print(f"\n== {X.TT_VN[reg]} ==")
        hang = sorted(LENH, key=lambda t: -BANG[(reg, t)][0]["cagr"] / max(5, -BANG[(reg, t)][0]["dd"]))
        for t in hang:
            a, b, so, _ = BANG[(reg, t)]
            out.append(f"| {t} | {a['cagr']:+}% | {a['dd']}% | {b['cagr']:+}% | {b['dd']}% | {so} |")
            print(f"{t:24s} học {a['cagr']:+6.1f} {a['dd']:6.1f} | thử {b['cagr']:+6.1f} {b['dd']:6.1f} | {so}")
        chon[reg] = hang[0] if BANG[(reg, hang[0])][0]["cagr"] > 0 else None
    # ghép theo lựa chọn ở giai đoạn học
    def ghep(ch):
        L = []
        for reg, t in ch.items():
            if t:
                L += [x for x in LENH[t] if x["tt"] == reg]
        return X.tai_khoan(L, gia, ngay_all)[0]
    nav = ghep(chon)
    a, b = X.chi_so(nav, None, X.HOC_HET), X.chi_so(nav, "2022-01-01"); n = X.theo_nam(nav); vn = X.theo_nam(vni_nav)
    va, vb = X.chi_so(vni_nav, None, X.HOC_HET), X.chi_so(vni_nav, "2022-01-01")
    print("\nCHỌN theo giai đoạn học:", chon, a, b)
    out += ["\n## Ghép (chọn bằng dữ liệu 2017–2021, không nhìn 2022–nay)\n",
            " · ".join(f"{X.TT_VN[r]} → **{t or 'cầm tiền'}**" for r, t in chon.items()),
            f"\nHọc {a['cagr']:+}%/năm (sụt {a['dd']}%) · Thử {b['cagr']:+}%/năm (sụt {b['dd']}%). VN-Index: học {va['cagr']:+}% (sụt {va['dd']}%), thử {vb['cagr']:+}% (sụt {vb['dd']}%).\n",
            "| Năm | " + " | ".join(sorted(n)) + " |", "|---|" + "---|" * len(n),
            "| Ghép | " + " | ".join(f"{n[y]:+}" for y in sorted(n)) + " |", "| VN-Index | " + " | ".join(f"{vn[y]:+}" for y in sorted(n)) + " |"]
    print(" ".join(f"{y}:{n[y]:+.1f}/{vn[y]:+.1f}" for y in sorted(n)))
    # các phương án ghép thay thế để so
    print("\n== Các tổ hợp khác (để xem độ bền) ==")
    out += ["\n## Các tổ hợp khác\n", "| TỐT | TRUNG TÍNH | XẤU | Học: lãi/năm | Học: sụt | Thử: lãi/năm | Thử: sụt |", "|---|---|---|---|---|---|---|"]
    ung = ["SuperTrend 10,2", "SuperTrend 20,4", "EMA 9/21", "EMA 5/20", "Bắt Đáy (Hội đồng AI)", None]
    kq = []
    for t1 in ung:
        for t2 in ung:
            for t3 in ung:
                if not (t1 or t2 or t3):
                    continue
                nv = ghep({"TOT": t1, "TT": t2, "XAU": t3}); a, b = X.chi_so(nv, None, X.HOC_HET), X.chi_so(nv, "2022-01-01")
                kq.append((t1, t2, t3, a, b))
    kq.sort(key=lambda r: -(r[3]["cagr"] + r[4]["cagr"]))
    for t1, t2, t3, a, b in kq[:15]:
        out.append(f"| {t1 or 'tiền'} | {t2 or 'tiền'} | {t3 or 'tiền'} | {a['cagr']:+}% | {a['dd']}% | {b['cagr']:+}% | {b['dd']}% |")
        print(f"{str(t1):22s} {str(t2):22s} {str(t3):22s} học {a['cagr']:+6.1f} {a['dd']:6.1f} | thử {b['cagr']:+6.1f} {b['dd']:6.1f}")
    open(os.path.join(B.GOC, "KET_QUA_THEO_THOI_TIET.md"), "w").write("\n".join(out) + "\n")

if __name__ == "__main__":
    main()
