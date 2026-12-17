"""Backtest phương pháp "dải EMA + Pullback" (kiểu chỉ báo VT Super Ema) trên cổ phiếu VN, nến ngày.
- Dải 6 EMA. Xanh = EMA xếp tăng dần (ngắn trên dài), Đỏ = ngược lại, Xám = đan xen.
- Tín hiệu BUY: dải vừa chuyển xanh. BUY Pullback: dải đang xanh, giá phiên này chạm dải (đáy <= EMA ngắn nhất) rồi đóng cửa
  trên EMA ngắn nhất và là nến tăng.
- Cắt lỗ: dưới đáy thấp nhất 5 phiên và dưới EMA dài nhất (rủi ro 3%–10%).
- Cách bán: (a) 4 phần ở 1R/2R/3R/4R, chạm 1R dời cắt lỗ về giá vốn; (b) giữ tới khi dải hết xanh; (c) 1/2 ở 2R + phần còn lại giữ tới khi dải hết xanh.
- Bộ lọc: khung tuần cùng chiều (tuần trước: giá > EMA10 tuần > EMA20 tuần), thời tiết thị trường.
Học 2017–2021, thử 2022–nay. Phí 0,4%, T+2. Chạy: python ai/backtest_dai_ema.py -> KET_QUA_DAI_EMA.md"""
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest_hoi_dong as B
import backtest_xu_huong as X

PHI = 0.004

def dai(c, ps):
    E = np.vstack([B.ema(c, p) for p in ps])
    up = np.all(E[:-1] > E[1:], axis=0); dn = np.all(E[:-1] < E[1:], axis=0)
    mau = np.where(up, 1, np.where(dn, -1, 0)); mau[:ps[-1]] = 0
    return E, mau

def tuan_tang(ngay, c):
    s = pd.Series(c, index=pd.to_datetime(ngay)); w = s.resample("W-FRI").last().dropna()
    e10, e20 = w.ewm(span=10, adjust=False).mean(), w.ewm(span=20, adjust=False).mean()
    ok = ((w > e10) & (e10 > e20)).shift(1).fillna(False)          # dùng tuần ĐÃ đóng trước đó
    return ok.reindex(pd.to_datetime(ngay), method="ffill").fillna(False).values

def ban(o, h, l, c, mau, i, sl, kieu, toi_da=250):
    """Trả (j_ra, giá_ra_trung_bình, đóng?)"""
    n = len(c); vao = c[i]; R = vao - sl; con = 1.0; thu = 0.0; cat = sl; buoc = 0
    for j in range(i + 1, min(n, i + toi_da)):
        if j - i < 2:
            continue
        if l[j] <= cat:                                   # thủng cắt lỗ
            p = min(o[j], cat); return j, thu + con * p, True
        if kieu == "4R":
            while buoc < 4 and h[j] >= vao + (buoc + 1) * R:
                buoc += 1; thu += 0.25 * max(o[j], vao + buoc * R); con -= 0.25
                cat = vao if buoc == 1 else vao + (buoc - 1) * R
            if con <= 1e-9:
                return j, thu, True
        else:
            if kieu == "2R+dai" and buoc == 0 and h[j] >= vao + 2 * R:
                buoc = 1; thu += 0.5 * max(o[j], vao + 2 * R); con -= 0.5; cat = max(cat, vao)
            if mau[j] != 1:
                return j, thu + con * c[j], True
    return n - 1, thu + con * c[-1], False

def main():
    C = B.nap(); tt = B.thoi_tiet(C)
    gia = {m: dict(zip(s["ngay"], s["c"] * 1.0)) for m, s in C["S"].items()}
    ngay_all = sorted(set(d for m in gia for d in gia[m] if d >= "2017-01-01"))
    vd = dict(zip(C["vni"].ngay.values, C["vni"].dong.values.astype(float)))
    DAI = {"EMA 20-45": [20, 25, 30, 35, 40, 45], "EMA 8-21": [8, 10, 12, 15, 18, 21]}
    LENH = {}
    for td, ps in DAI.items():
        for kieu in ("4R", "dai", "2R+dai"):
            for loai in ("BUY", "Pullback", "Cả hai"):
                LENH[(td, kieu, loai)] = []
    for m, s in C["S"].items():
        o, h, l, c, ngay, gt = s["o"] * 1.0, s["h"] * 1.0, s["l"] * 1.0, s["c"] * 1.0, s["ngay"], s["gt"]
        wk = tuan_tang(ngay, c); bat = max(int(np.searchsorted(ngay, "2017-01-01")), 60)
        for td, ps in DAI.items():
            E, mau = dai(c, ps)
            buy = np.zeros(len(c), bool); pb = np.zeros(len(c), bool)
            buy[1:] = (mau[1:] == 1) & (mau[:-1] != 1)
            pb[1:] = (mau[1:] == 1) & (mau[:-1] == 1) & (l[1:] <= E[0, 1:]) & (c[1:] > E[0, 1:]) & (c[1:] > o[1:])
            for kieu in ("4R", "dai", "2R+dai"):
                for loai, tin in (("BUY", buy), ("Pullback", pb), ("Cả hai", buy | pb)):
                    L = LENH[(td, kieu, loai)]; j = bat
                    while j < len(c):
                        if not (tin[j] and gt[j] >= 1):
                            j += 1; continue
                        sl = min(l[max(0, j - 4):j + 1].min(), E[-1, j]) * 0.995
                        sl = min(max(sl, c[j] * 0.90), c[j] * 0.97)
                        jr, gr, dong = ban(o, h, l, c, mau, j, sl, kieu)
                        L.append(dict(ma=m, d=ngay[j], d_ra=ngay[jr], gv=c[j], gr=gr, r=gr / c[j] - 1 - PHI, mo=not dong,
                                      tt=tt.get(ngay[j], "TT"), tuan=bool(wk[j]), uu=float(gt[j]), phien=jr - j))
                        j = jr + 1
    vn_nav = [(d, vd[d]) for d in sorted(vd) if d >= "2017-01-01"]
    vh, vt = X.chi_so(vn_nav, None, X.HOC_HET), X.chi_so(vn_nav, "2022-01-01")
    out = ["# Dải EMA + Pullback (kiểu VT Super Ema) trên cổ phiếu VN\n",
           "Nến ngày, 2017 → nay, phí 0,4%, T+2, mã ≥ 1 tỷ/phiên. Tài khoản 1 tỷ, tối đa 10 mã. Học 2017–2021 / Thử 2022–nay.\n",
           f"VN-Index: học {vh['cagr']:+}%/năm (sụt {vh['dd']}%), thử {vt['cagr']:+}%/năm (sụt {vt['dd']}%).\n",
           "| Dải | Bán | Tín hiệu | Lọc | Số lệnh | Thắng | Lãi TB/lệnh | Học: lãi/năm | Học: sụt | Thử: lãi/năm | Thử: sụt |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    LOC = {"không lọc": None, "tuần cùng chiều": lambda x: x["tuan"], "tuần + không XẤU": lambda x: x["tuan"] and x["tt"] != "XAU",
           "chỉ khi XẤU": lambda x: x["tt"] == "XAU"}
    KQ = []
    for k, L in LENH.items():
        for lt, f in LOC.items():
            D = [x for x in L if not x["mo"] and (f is None or f(x))]
            if len(D) < 30:
                continue
            nav, _ = X.tai_khoan(L, gia, ngay_all, loc=f); a, b = X.chi_so(nav, None, X.HOC_HET), X.chi_so(nav, "2022-01-01")
            r = np.array([x["r"] for x in D]) * 100
            KQ.append((k, lt, len(D), (r > 0).mean() * 100, r.mean(), a, b, X.theo_nam(nav)))
    KQ.sort(key=lambda z: -(min(z[5]["cagr"], z[6]["cagr"])))
    for k, lt, n, w, rm, a, b, _ in KQ:
        out.append(f"| {k[0]} | {k[1]} | {k[2]} | {lt} | {n} | {w:.0f}% | {rm:+.2f}% | {a['cagr']:+}% | {a['dd']}% | {b['cagr']:+}% | {b['dd']}% |")
    print(f"VNI học {vh} thử {vt}")
    for k, lt, n, w, rm, a, b, ny in KQ[:15]:
        print(f"{k[0]:9s} {k[1]:6s} {k[2]:8s} {lt:16s} n={n:5d} thắng {w:3.0f}% TB {rm:+5.2f}% | học {a['cagr']:+6.1f} {a['dd']:6.1f} | thử {b['cagr']:+6.1f} {b['dd']:6.1f} |", " ".join(f"{ny[y]:+.0f}" for y in sorted(ny)))
    print("... tệ nhất:")
    for k, lt, n, w, rm, a, b, ny in KQ[-3:]:
        print(f"{k[0]:9s} {k[1]:6s} {k[2]:8s} {lt:16s} n={n:5d} TB {rm:+5.2f}% | học {a['cagr']:+6.1f} | thử {b['cagr']:+6.1f}")
    out += ["\n## Từng năm – 5 cách tốt nhất\n", "| Cách | " + " | ".join(sorted(KQ[0][7])) + " |", "|---|" + "---|" * len(KQ[0][7])]
    vn = X.theo_nam(vn_nav); out.append("| VN-Index | " + " | ".join(f"{vn[y]:+}" for y in sorted(vn)) + " |")
    for k, lt, *_r, ny in KQ[:5]:
        out.append(f"| {k[0]} · {k[1]} · {k[2]} · {lt} | " + " | ".join(f"{ny[y]:+}" for y in sorted(ny)) + " |")
    open(os.path.join(B.GOC, "KET_QUA_DAI_EMA.md"), "w").write("\n".join(out) + "\n")

if __name__ == "__main__":
    main()
