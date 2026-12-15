"""Phương pháp "3 thời tiết" (chọn từ backtest_theo_thoi_tiet.py):
  Thị trường TỐT        -> mua khi EMA9 cắt lên EMA21, bán khi EMA9 cắt xuống EMA21
  Thị trường TRUNG TÍNH -> không mở lệnh mới (lệnh cũ giữ tới tín hiệu bán của nó)
  Thị trường XẤU        -> mua khi SuperTrend(10, 2) chuyển xanh, bán khi chuyển đỏ
Mua/bán ở giá đóng cửa, sớm nhất T+2, phí + thuế 0,4%. Tài khoản ảo 1 tỷ, tối đa 10 mã, mỗi mã 1/10 tài sản.
Ghi ai_web/ba_thoi_tiet.json cho tab "🌦️ 3 thời tiết" trên trang AI.
"""
import os, sys, json
from datetime import datetime, timezone, timedelta
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest_hoi_dong as B
import backtest_xu_huong as X

RA = os.path.join(B.GOC, "ai_web", "ba_thoi_tiet.json")
TK_TU = "2026-01-01"
VON = 1e9
TOI_DA = 10
PHI_MUA, PHI_BAN = 0.0015, 0.0025
GAN = 5                     # tín hiệu mua trong 5 phiên gần nhất còn hiện ở bảng MUA
TT_VN = {"TOT": "TỐT", "TT": "TRUNG TÍNH", "XAU": "XẤU"}
PP = {"TOT": "EMA 9/21", "XAU": "SuperTrend 10,2"}


def st_line(h, l, c, n=10, k=2):
    a = B.atr(h, l, c, n); hl2 = (h + l) / 2
    up, dn = hl2 - k * a, hl2 + k * a
    xu = np.zeros(len(c), dtype=int); fu, fd = up.copy(), dn.copy()
    for i in range(1, len(c)):
        if np.isnan(a[i]):
            continue
        fu[i] = max(up[i], fu[i - 1]) if c[i - 1] > fu[i - 1] else up[i]
        fd[i] = min(dn[i], fd[i - 1]) if c[i - 1] < fd[i - 1] else dn[i]
        xu[i] = 1 if c[i] > fd[i - 1] else -1 if c[i] < fu[i - 1] else xu[i - 1]
    return xu, fu


def r2(x):
    return round(float(x), 2)


def main():
    C = B.nap(); tt = B.thoi_tiet(C)
    moi = max(s["ngay"][-1] for s in C["S"].values())
    vni = C["vni"]; vd = dict(zip(vni.ngay.values, vni.dong.values.astype(float)))
    thoi = tt.get(max(d for d in tt if d <= moi), "TT")
    L = []; gia = {}; ngay_all = set()
    for m, s in C["S"].items():
        h, l, c, ngay, gt = s["h"] * 1.0, s["l"] * 1.0, s["c"] * 1.0, s["ngay"], s["gt"]
        gia[m] = dict(zip(ngay, c)); ngay_all.update(d for d in ngay if d >= "2017-01-01")
        xu, fu = st_line(h, l, c)
        e9, e21 = B.ema(c, 9), B.ema(c, 21)
        em = X.ema_cross(c, 9, 21)
        for loai, trang in (("TOT", em), ("XAU", xu)):
            for x in X.giao_dich(trang, c, ngay, gt):
                if x["d"] < "2017-01-01" or tt.get(x["d"], "TT") != loai:
                    continue
                i = len(c) - 1
                x.update(ma=m, tt=loai, pp=PP[loai], uu=float(gt[x["vao"]]) + (1e6 if loai == "TOT" else 0),
                         thoat=r2(fu[i]) if loai == "XAU" else None, e9=r2(e9[i]), e21=r2(e21[i]))
                L.append(x)
    ngay_all = sorted(ngay_all)

    def tai_khoan(tu):
        vao = {}
        for x in L:
            if x["d"] >= tu:
                vao.setdefault(x["d"], []).append(x)
        tien = VON; giu = {}; lenh = []; nav = []
        for d in ngay_all:
            if d < tu:
                continue
            for m in [m for m, g in giu.items() if not g["x"]["mo"] and g["x"]["d_ra"] == d]:
                g = giu.pop(m); x = g["x"]; tien += g["q"] * x["gr"] * 1000 * (1 - PHI_BAN)
                lenh.append(dict(ma=m, pp=x["pp"], mua=x["d"], ban=d, gia_mua=r2(x["gv"]), gia_ban=r2(x["gr"]), sl=g["q"],
                                 lai=round((x["gr"] * (1 - PHI_BAN) / (x["gv"] * (1 + PHI_MUA)) - 1) * 100, 2),
                                 ly="EMA9 cắt xuống EMA21" if x["tt"] == "TOT" else "SuperTrend chuyển đỏ"))
            ts = tien + sum(g["q"] * g["p"] * 1000 for g in giu.values())
            for x in sorted(vao.get(d, []), key=lambda x: -x["uu"]):
                if x["ma"] in giu or len(giu) >= TOI_DA:
                    continue
                q = int(min(ts / TOI_DA, tien) / (x["gv"] * 1000 * (1 + PHI_MUA)) / 100) * 100
                if q < 100:
                    continue
                tien -= q * x["gv"] * 1000 * (1 + PHI_MUA); giu[x["ma"]] = dict(q=q, x=x, p=x["gv"])
            for m, g in giu.items():
                g["p"] = gia[m].get(d, g["p"])
            nav.append([d, int(tien + sum(g["q"] * g["p"] * 1000 for g in giu.values()))])
        dang = [dict(ma=m, pp=g["x"]["pp"], hang=g["x"]["pp"], cat=g["x"]["thoat"] or g["x"]["e21"], t1=None, t2=None, mua=g["x"]["d"], gia_mua=r2(g["x"]["gv"]), gia=r2(g["p"]), sl=g["q"],
                     lai=round((g["p"] * (1 - PHI_BAN) / (g["x"]["gv"] * (1 + PHI_MUA)) - 1) * 100, 2),
                     thoat=g["x"]["thoat"], e9=g["x"]["e9"], e21=g["x"]["e21"]) for m, g in giu.items()]
        return dict(tien=int(tien), nav=nav, lenh=lenh, dang_giu=sorted(dang, key=lambda x: x["mua"]))

    tk = tai_khoan(TK_TU)
    dai = tai_khoan("2017-01-01")
    vn_nav = [(d, vd[d]) for d in sorted(vd) if d >= "2017-01-01"]
    nam_tk, nam_vn = X.theo_nam([tuple(a) for a in dai["nav"]]), X.theo_nam(vn_nav)
    sut_nam = {}
    for y in nam_tk:
        dinh = 0; sut = 0
        for d, v in dai["nav"]:
            if d[:4] == y:
                dinh = max(dinh, v); sut = min(sut, v / dinh - 1)
        sut_nam[y] = round(sut * 100, 1)
    theo_nam = [dict(nam=int(y), lai=nam_tk[y], vni=nam_vn.get(y), sut=sut_nam[y]) for y in sorted(nam_tk)]
    v0 = next(vd[d] for d in sorted(vd) if d >= TK_TU); v1 = vd[max(d for d in vd if d <= moi)]
    dinh = 0; sut = 0
    for _, v in tk["nav"]:
        dinh = max(dinh, v); sut = min(sut, v / dinh - 1)
    thang = sum(1 for x in tk["lenh"] if x["lai"] > 0)
    tk.update(von=VON, tu=TK_TU, so_lenh=len(tk["lenh"]), thang=thang, vni=round((v1 / v0 - 1) * 100, 2),
              dinh_sut=round(sut * 100, 2), theo_nam=theo_nam, lenh=tk["lenh"][-60:])

    # bảng tín hiệu: mua gần đây còn mở, bán hôm nay
    idx = {d: i for i, d in enumerate(ngay_all)}; i_moi = idx[moi]
    mua = []; ban = []
    for x in L:
        s = C["S"][x["ma"]]
        if s["ngay"][-1] != moi:
            continue
        g = float(s["c"][-1]); lai = round((g / x["gv"] - 1 - 0.004) * 100, 2)
        dong = dict(ma=x["ma"], pp=x["pp"], tt=TT_VN[x["tt"]], ngay_mua=x["d"], vao=r2(x["gv"]), gia=r2(g), lai=lai,
                    phien=i_moi - idx.get(x["d"], i_moi), thoat=x["thoat"], e9=x["e9"], e21=x["e21"])
        if x["mo"] and i_moi - idx.get(x["d"], 0) < GAN:
            mua.append(dong)
        elif not x["mo"] and x["d_ra"] == moi:
            ban.append(dict(dong, gia=r2(x["gr"]), lai=round(x["r"] * 100, 2)))
    mua.sort(key=lambda x: (x["ngay_mua"], x["lai"]), reverse=True); ban.sort(key=lambda x: -x["lai"])
    KQ = dict(cap_nhat=datetime.now(timezone(timedelta(hours=7))).strftime("%d/%m/%Y %H:%M"), ngay=moi,
              thoi_tiet=thoi, thoi_tiet_vn=TT_VN[thoi], dung=PP.get(thoi, "Cầm tiền – không mở lệnh mới"),
              luat=[dict(tt="TỐT", pp="EMA 9/21", mua="EMA9 cắt lên EMA21", ban="EMA9 cắt xuống EMA21"),
                    dict(tt="TRUNG TÍNH", pp="Cầm tiền", mua="Không mở lệnh mới", ban="Lệnh cũ giữ tới tín hiệu bán của nó"),
                    dict(tt="XẤU", pp="SuperTrend 10,2", mua="SuperTrend chuyển xanh", ban="SuperTrend chuyển đỏ")],
              mua=mua, ban=ban, tk=tk)
    json.dump(KQ, open(RA, "w"), ensure_ascii=False, separators=(",", ":"))
    print(f"3 thời tiết · {moi} · thị trường {TT_VN[thoi]} → {KQ['dung']} · MUA {len(mua)} · BÁN hôm nay {len(ban)}")
    print("TK 2026:", tk["nav"][-1], "lệnh", tk["so_lenh"], "thắng", thang, "VNI", tk["vni"], "sụt", tk["dinh_sut"])
    print("Theo năm:", [(r["nam"], r["lai"], r["vni"]) for r in theo_nam])
    for x in mua[:12]: print("  MUA", x["ma"], x["pp"], x["ngay_mua"], x["vao"], x["gia"], x["lai"])
    print("  Đang giữ:", [(x["ma"], x["lai"]) for x in tk["dang_giu"]])


if __name__ == "__main__":
    main()
