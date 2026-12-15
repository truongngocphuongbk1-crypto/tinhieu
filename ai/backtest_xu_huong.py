"""Backtest SuperTrend và giao cắt EMA trên toàn bộ mã, chia theo "thời tiết" thị trường (TỐT / TRUNG TÍNH / XẤU).

- Mua ở giá đóng cửa phiên có tín hiệu, bán ở giá đóng cửa phiên có tín hiệu bán (sớm nhất T+2). Phí + thuế 0,4% mỗi lệnh.
- Chỉ mã có giá trị giao dịch >= 1 tỷ/phiên.
- Tài khoản ảo: 1 tỷ, tối đa 10 mã, mỗi mã 1/10 tài sản, chạy liên tục 2017 → nay.
- Chống "học vẹt": chọn tham số tốt nhất trên 2017–2021, rồi xem kết quả 2022–2026 (giai đoạn chưa nhìn thấy).
Chạy: python ai/backtest_xu_huong.py  -> in kết quả + ghi KET_QUA_XU_HUONG.md
"""
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest_hoi_dong as B
import hoi_dong_loc as H

PHI = 0.004
HOC_HET = "2021-12-31"
TT_VN = {"TOT": "TỐT", "TT": "TRUNG TÍNH", "XAU": "XẤU"}


# ---------------- chỉ báo ----------------
def supertrend(h, l, c, n, k):
    a = B.atr(h, l, c, n); hl2 = (h + l) / 2
    up, dn = hl2 - k * a, hl2 + k * a
    xu = np.zeros(len(c), dtype=int); fu, fd = up.copy(), dn.copy()
    for i in range(1, len(c)):
        if np.isnan(a[i]):
            continue
        fu[i] = max(up[i], fu[i - 1]) if c[i - 1] > fu[i - 1] else up[i]
        fd[i] = min(dn[i], fd[i - 1]) if c[i - 1] < fd[i - 1] else dn[i]
        xu[i] = 1 if c[i] > fd[i - 1] else -1 if c[i] < fu[i - 1] else xu[i - 1]
    return xu          # 1 = xu hướng tăng (giữ), -1 = giảm


def ema_cross(c, f, s):
    a, b = B.ema(c, f), B.ema(c, s)
    x = np.where(a > b, 1, -1); x[:s] = 0
    return x


def giao_dich(trang_thai, c, ngay, gt, bat=60):
    """Từ chuỗi trạng thái 1/-1 sinh danh sách lệnh (mua khi chuyển sang 1, bán khi chuyển sang -1)."""
    L = []; i = bat; n = len(c)
    while i < n:
        if trang_thai[i] == 1 and trang_thai[i - 1] != 1 and gt[i] >= 1:
            j = i + 1
            while j < n and (trang_thai[j] == 1 or j - i < 2):
                j += 1
            ra = min(j, n - 1); mo = j >= n
            L.append(dict(vao=i, ra=ra, d=ngay[i], d_ra=ngay[ra], gv=c[i], gr=c[ra], mo=mo,
                          r=c[ra] / c[i] - 1 - PHI))
            i = j
        else:
            i += 1
    return L


# ---------------- tài khoản ----------------
def tai_khoan(lenh, gia, ngay_all, toi_da=10, loc=None):
    """lenh: list dict(ma,d,d_ra,gv,gr,uu). Mỗi phiên: bán trước, mua sau. Trả về NAV theo ngày."""
    vao = {}
    for x in lenh:
        if loc is None or loc(x):
            vao.setdefault(x["d"], []).append(x)
    tien = 1e9; giu = {}; nav = []; so = 0
    for d in ngay_all:
        for m in [m for m, g in giu.items() if g["d_ra"] == d]:
            g = giu.pop(m); tien += g["q"] * g["gr"] * (1 - PHI / 2)
        ts = tien + sum(g["q"] * gia[m].get(d, g["p"]) for m, g in giu.items())
        for x in sorted(vao.get(d, []), key=lambda x: -x.get("uu", 0)):
            if x["ma"] in giu or len(giu) >= toi_da:
                continue
            q = min(ts / toi_da, tien) / (x["gv"] * (1 + PHI / 2))
            if q * x["gv"] < 5e6:
                continue
            tien -= q * x["gv"] * (1 + PHI / 2); so += 1
            giu[x["ma"]] = dict(q=q, gr=x["gr"], d_ra=x["d_ra"], p=x["gv"])
        for m, g in giu.items():
            g["p"] = gia[m].get(d, g["p"])
        nav.append((d, tien + sum(g["q"] * g["p"] for g in giu.values())))
    return nav, so


def chi_so(nav, tu=None, den=None):
    v = [(d, x) for d, x in nav if (tu is None or d >= tu) and (den is None or d <= den)]
    if len(v) < 2:
        return None
    a = np.array([x for _, x in v]); nam = len(a) / 250
    cagr = (a[-1] / a[0]) ** (1 / nam) - 1
    dd = (a / np.maximum.accumulate(a) - 1).min()
    return dict(cagr=round(cagr * 100, 1), dd=round(dd * 100, 1), tong=round((a[-1] / a[0] - 1) * 100, 1))


def theo_nam(nav):
    r = {}; dau = None; cu = None
    for d, x in nav:
        y = d[:4]
        if y not in r:
            if cu is not None:
                r[cu[0]] = round((cu[1] / dau - 1) * 100, 1)
            dau = x if cu is None else cu[2]
            r[y] = None
        cu = (y, x, x)
    r[cu[0]] = round((cu[1] / dau - 1) * 100, 1)
    return r


def sinh():
    """Sinh lệnh của mọi chiến lược. Trả về LENH, gia, ngay_all, vd, C, tt."""
    C = B.nap(); tt = B.thoi_tiet(C)
    vni = C["vni"]; vn_c = vni.dong.values.astype(float); vn_d = list(vni.ngay.values)
    gia = {m: dict(zip(s["ngay"], s["c"] * 1.0)) for m, s in C["S"].items()}
    ngay_all = sorted(set(d for m in gia for d in gia[m] if d >= "2017-01-01"))
    vd = dict(zip(vn_d, vn_c))

    CL = {}
    for n, k in [(10, 3), (10, 2), (14, 3), (20, 4)]:
        CL[f"SuperTrend {n},{k}"] = lambda h, l, c, n=n, k=k: supertrend(h, l, c, n, k)
    for f, s in [(5, 20), (9, 21), (10, 20), (20, 50), (50, 200)]:
        CL[f"EMA {f}/{s}"] = lambda h, l, c, f=f, s=s: ema_cross(c, f, s)

    LENH = {}
    for ten, fn in CL.items():
        L = []
        for m, s in C["S"].items():
            h, l, c = s["h"] * 1.0, s["l"] * 1.0, s["c"] * 1.0
            for x in giao_dich(fn(h, l, c), c, s["ngay"], s["gt"]):
                if x["d"] < "2017-01-01":
                    continue
                x["ma"] = m; x["tt"] = tt.get(x["d"], "TT"); x["uu"] = float(s["gt"][x["vao"]])
                L.append(x)
        LENH[ten] = L

    # Bắt Đáy hiện tại (luật Hội đồng AI, cắt lỗ 7%, bán 3 phần) để so sánh
    L = []
    for m, s in C["S"].items():
        o, h, l, c, ngay, gt = s["o"], s["h"], s["l"], s["c"], s["ngay"], s["gt"]
        bd, vs = s["tin"]["batday"], s["tin"]["vsa"]; j = max(int(np.searchsorted(ngay, "2017-01-01")), 60)
        while j < len(c):
            if gt[j] >= 1 and (bd["buy"][j] or vs["buy"][j]):
                sl, t1, t2 = H.ke_hoach(c[j], 0)
                k = H.theo_doi(o, h, l, c, ngay, j, sl, t1, t2)
                gr = c[j] * (1 + k["lai"] / 100 + PHI)
                ra = ngay[-1] if not k["dong"] else k["ngay_dong"]
                L.append(dict(ma=m, d=ngay[j], d_ra=ra, gv=c[j], gr=gr, r=k["lai"] / 100, tt=tt.get(ngay[j], "TT"),
                              uu=float(gt[j]), mo=not k["dong"]))
                j = int(np.searchsorted(ngay, ra)) + 1
            else:
                j += 1
    LENH["Bắt Đáy (Hội đồng AI)"] = L
    return LENH, gia, ngay_all, vd, C, tt


def main():
    LENH, gia, ngay_all, vd, C, tt = sinh()
    vni = C["vni"]

    out = ["# Backtest SuperTrend và giao cắt EMA theo thời tiết thị trường\n",
           f"{len(C['S'])} mã, 2017 → {ngay_all[-1]}. Mua/bán ở giá đóng cửa, phí + thuế 0,4%/lệnh, T+2, chỉ mã giao dịch ≥ 1 tỷ/phiên.",
           "Thời tiết: TỐT = VN-Index trên EMA50 + EMA20 trên EMA50 + nhiều mã khỏe; XẤU = ngược lại.\n",
           "## 1. Lãi trung bình mỗi lệnh theo thời tiết lúc mua\n",
           "| Chiến lược | Tất cả | TỐT | TRUNG TÍNH | XẤU | Thắng | Giữ TB (phiên) |", "|---|---|---|---|---|---|---|"]
    print("\n== Lãi TB/lệnh theo thời tiết ==")
    for ten, L in LENH.items():
        D = [x for x in L if not x["mo"]]
        def tb(a): return f"{np.mean([x['r'] for x in a]) * 100:+.2f}% ({len(a)})" if a else "–"
        phien = np.mean([int(np.searchsorted(ngay_all, x["d_ra"])) - int(np.searchsorted(ngay_all, x["d"])) for x in D])
        dong = [ten, tb(D)] + [tb([x for x in D if x["tt"] == k]) for k in ("TOT", "TT", "XAU")] + \
               [f"{np.mean([x['r'] > 0 for x in D]) * 100:.0f}%", f"{phien:.0f}"]
        out.append("| " + " | ".join(dong) + " |"); print(dong)

    # ---- tài khoản: mỗi chiến lược × bộ lọc thời tiết ----
    LOC = {"Mọi lúc": None, "Chỉ khi TỐT": lambda x: x["tt"] == "TOT", "TỐT + TRUNG TÍNH": lambda x: x["tt"] != "XAU",
           "Chỉ khi XẤU": lambda x: x["tt"] == "XAU"}
    v0 = [vd[d] for d in sorted(vd) if d >= "2017-01-01"]
    vni_nav = [(d, vd[d]) for d in sorted(vd) if d >= "2017-01-01"]
    KQ = {}
    out += ["\n## 2. Tài khoản 1 tỷ, tối đa 10 mã (chạy liên tục)\n",
            "Lãi kép/năm (CAGR) và sụt sâu nhất. **Học** = 2017–2021 (dùng để chọn), **Thử** = 2022–nay (chưa nhìn thấy).\n",
            "| Chiến lược | Lọc thời tiết | Học: lãi/năm | Học: sụt | Thử: lãi/năm | Thử: sụt |", "|---|---|---|---|---|---|"]
    vh, vt = chi_so(vni_nav, None, HOC_HET), chi_so(vni_nav, "2022-01-01")
    out.append(f"| **VN-Index (mua và giữ)** | – | {vh['cagr']:+}% | {vh['dd']}% | {vt['cagr']:+}% | {vt['dd']}% |")
    print("\n== Tài khoản ==\nVNI", vh, vt)
    for ten, L in LENH.items():
        for lt, f in LOC.items():
            nav, so = tai_khoan(L, gia, ngay_all, loc=f)
            a, b = chi_so(nav, None, HOC_HET), chi_so(nav, "2022-01-01")
            KQ[(ten, lt)] = dict(hoc=a, thu=b, nam=theo_nam(nav), so=so)
            out.append(f"| {ten} | {lt} | {a['cagr']:+}% | {a['dd']}% | {b['cagr']:+}% | {b['dd']}% |")
            print(f"{ten:24s} {lt:18s} học {a}  thử {b}")

    # ---- kết hợp theo thời tiết: xu hướng khi TỐT, Bắt Đáy khi XẤU ----
    tot_hoc = max(((t, l) for (t, l) in KQ if not t.startswith("Bắt")), key=lambda k: KQ[k]["hoc"]["cagr"] / max(1, -KQ[k]["hoc"]["dd"]))
    out.append(f"\nChiến lược xu hướng tốt nhất giai đoạn HỌC (lãi/năm chia mức sụt): **{tot_hoc[0]} – {tot_hoc[1]}**.")
    ghep = [dict(x, uu=x["uu"] + 1e6) for x in LENH[tot_hoc[0]] if (LOC[tot_hoc[1]] or (lambda x: True))(x)] + \
           [x for x in LENH["Bắt Đáy (Hội đồng AI)"] if x["tt"] == "XAU"]
    nav, so = tai_khoan(ghep, gia, ngay_all)
    a, b = chi_so(nav, None, HOC_HET), chi_so(nav, "2022-01-01")
    KQ[("Ghép", "")] = dict(hoc=a, thu=b, nam=theo_nam(nav), so=so)
    out.append(f"\n**Ghép:** {tot_hoc[0]} ({tot_hoc[1]}) + Bắt Đáy khi XẤU → học {a['cagr']:+}%/năm (sụt {a['dd']}%), thử {b['cagr']:+}%/năm (sụt {b['dd']}%).")
    print("GHÉP", tot_hoc, a, b)

    # ---- theo năm ----
    nam = sorted(KQ[(tot_hoc[0], tot_hoc[1])]["nam"])
    vn_nam = theo_nam(vni_nav)
    chon = [("VN-Index", None)] + [(k, KQ[k]) for k in KQ if k[1] in ("Mọi lúc", "TỐT + TRUNG TÍNH", "Chỉ khi TỐT", "")]
    out += ["\n## 3. Từng năm (tài khoản chạy liên tục, % lãi trong năm)\n", "| Chiến lược | " + " | ".join(nam) + " | Năm thắng VN-Index |",
            "|---|" + "---|" * (len(nam) + 1)]
    for ten, v in chon:
        r = vn_nam if v is None else v["nam"]
        th = "" if v is None else f"{sum(1 for y in nam if r.get(y) is not None and r[y] > vn_nam.get(y, -999))}/{len(nam)}"
        out.append(f"| {ten if v is None else ' – '.join(x for x in ten if x)} | " + " | ".join(f"{r.get(y):+}" if r.get(y) is not None else "–" for y in nam) + f" | {th} |")
    open(os.path.join(B.GOC, "KET_QUA_XU_HUONG.md"), "w").write("\n".join(out) + "\n")
    json.dump({f"{k[0]}|{k[1]}": v for k, v in KQ.items()} | {"VNI": dict(hoc=vh, thu=vt, nam=vn_nam)},
              open("/tmp/xu_huong.json", "w"), ensure_ascii=False)
    print("Đã ghi KET_QUA_XU_HUONG.md")


if __name__ == "__main__":
    main()
