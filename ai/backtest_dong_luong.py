"""Thêm 2 phương pháp kinh điển để so với SuperTrend / EMA:
1) Canh thị trường: giữ VN-Index (như mua ETF) khi VN-Index trên EMA N, còn lại cầm tiền.
2) Động lượng (momentum): cứ 20 phiên chọn lại 10 mã tăng mạnh nhất K phiên qua (bỏ 5 phiên gần nhất), có thể kèm điều kiện thị trường.
Học 2017–2021, thử 2022–nay. Phí 0,4% mỗi lần đổi mã."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest_hoi_dong as B
from backtest_xu_huong import chi_so, theo_nam, HOC_HET, PHI

def main():
    C = B.nap(); tt = B.thoi_tiet(C)
    vni = C["vni"]; vd = dict(zip(vni.ngay.values, vni.dong.values.astype(float))); kd = sorted(vd)
    gia = {m: dict(zip(s["ngay"], s["c"] * 1.0)) for m, s in C["S"].items()}
    gt = {m: dict(zip(s["ngay"], s["gt"] * 1.0)) for m, s in C["S"].items()}
    ngay = [d for d in kd if d >= "2016-01-01"]
    vc = np.array([vd[d] for d in ngay])
    KQ = {}
    # 1) canh thị trường
    for N in (20, 50, 100, 200):
        e = B.ema(vc, N); nav = []; v = 1.0; trong = False
        for i, d in enumerate(ngay):
            if i and trong:
                v *= vc[i] / vc[i - 1]
            moi = vc[i] > e[i]
            if moi != trong:
                v *= 1 - PHI / 2; trong = moi
            if d >= "2017-01-01":
                nav.append((d, v))
        KQ[f"Canh thị trường: giữ VN-Index khi trên EMA{N}"] = nav
    # 2) động lượng
    idx = {d: i for i, d in enumerate(ngay)}
    for K in (60, 120, 250):
        for dk in ("không lọc", "VNI trên EMA50", "không XẤU"):
            e50 = B.ema(vc, 50); tien = 1.0; giu = {}; nav = []
            for i, d in enumerate(ngay):
                if d < "2017-01-01":
                    continue
                for m in giu:
                    giu[m]["p"] = gia[m].get(d, giu[m]["p"])
                ts = tien + sum(g["q"] * g["p"] for g in giu.values())
                if (i % 20 == 0):
                    ok = dk == "không lọc" or (dk == "VNI trên EMA50" and vc[i] > e50[i]) or (dk == "không XẤU" and tt.get(d, "TT") != "XAU")
                    chon = []
                    if ok:
                        d0, d1 = ngay[i - K], ngay[i - 5]
                        sc = []
                        for m in gia:
                            a, b, c = gia[m].get(d0), gia[m].get(d1), gia[m].get(d)
                            if a and b and c and gt[m].get(d, 0) >= 3:
                                sc.append((b / a, m))
                        chon = [m for _, m in sorted(sc, reverse=True)[:10]]
                    for m in [m for m in giu if m not in chon]:
                        g = giu.pop(m); tien += g["q"] * g["p"] * (1 - PHI / 2)
                    for m in chon:
                        if m not in giu:
                            p = gia[m][d]; q = min(ts / 10, tien) / (p * (1 + PHI / 2)); tien -= q * p * (1 + PHI / 2)
                            giu[m] = dict(q=q, p=p)
                nav.append((d, tien + sum(g["q"] * g["p"] for g in giu.values())))
            KQ[f"Động lượng {K} phiên, {dk}"] = nav
    vn_nav = [(d, vd[d]) for d in kd if d >= "2017-01-01"]
    KQ = {"VN-Index (mua và giữ)": vn_nav, **KQ}
    vn = theo_nam(vn_nav)
    out = ["# Canh thị trường và Động lượng\n", "| Phương pháp | Học 2017–21: lãi/năm | sụt | Thử 2022–nay: lãi/năm | sụt | " + " | ".join(sorted(vn)) + " |",
           "|---|---|---|---|---|" + "---|" * len(vn)]
    for k, nav in KQ.items():
        a, b = chi_so(nav, None, HOC_HET), chi_so(nav, "2022-01-01"); n = theo_nam(nav)
        print(f"{k:45s} học {a['cagr']:+6.1f} {a['dd']:6.1f} | thử {b['cagr']:+6.1f} {b['dd']:6.1f} |", " ".join(f"{n[y]:+6.1f}" for y in sorted(n)))
        out.append(f"| {k} | {a['cagr']:+}% | {a['dd']}% | {b['cagr']:+}% | {b['dd']}% | " + " | ".join(f"{n[y]:+}" for y in sorted(n)) + " |")
    open(os.path.join(B.GOC, "KET_QUA_DONG_LUONG.md"), "w").write("\n".join(out) + "\n")

if __name__ == "__main__":
    main()
