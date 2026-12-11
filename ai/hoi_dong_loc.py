"""HỘI ĐỒNG AI lọc khuyến nghị hằng ngày -> ai_web/hoi_dong.json (tab "Hội đồng AI" trên trang AI).

Dùng đúng luật 9 trường phái trong ai/backtest_hoi_dong.py và luật xếp hạng đã backtest 10 năm (KET_QUA_HOI_DONG.md):
  A+  Bắt Đáy MUA + VSA xác nhận trong 5 phiên + thị trường XẤU     -> MUA đủ vị thế   (backtest +5,2%/lệnh)
  A   Bắt Đáy MUA khi thị trường XẤU hoặc TRUNG TÍNH                 -> MUA             (+2,4%/lệnh, 0/10 năm lỗ)
  B   Chỉ VSA báo MUA                                                 -> MUA 1/2 vị thế
  Bắt Đáy MUA khi thị trường TỐT -> đứng ngoài (backtest −0,1%/lệnh).
Bảng CHỜ MUA: mã đang có chấm cam Bắt Đáy (chờ tam giác xanh) hoặc VSA vừa có Stopping Volume (chờ phiên test cung).
Chỉ xét mã có giá trị giao dịch TB 20 phiên >= 1 tỷ đồng. Tín hiệu MUA còn hiệu lực 3 phiên nếu giá chưa chạy quá 3%.

Chạy: python ai/hoi_dong_loc.py
"""
import os, sys, json, time
from datetime import datetime, timezone, timedelta
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest_hoi_dong as B

GOC = B.GOC
RA = os.path.join(GOC, "ai_web", "hoi_dong.json")
W = dict(batday=2.0, vsa=1.7, ichimoku=1.6, chibao=1.4, elliott=0.8, pa=0.6, fib=0.5, wyckoff=0.2, smc=0.2)
TEN = dict(batday="Bắt Đáy", vsa="VSA", ichimoku="Ichimoku", chibao="Chỉ báo", elliott="Elliott", pa="Price Action",
           fib="Fibonacci", wyckoff="Wyckoff", smc="SMC")
TT_VN = dict(TOT="TỐT", TT="TRUNG TÍNH", XAU="XẤU")
HIEU_LUC = 3          # tín hiệu mua còn dùng được trong 3 phiên
CHAY_QUA = 1.03       # giá hiện tại không cao hơn giá tín hiệu quá 3%


def r2(x):
    return None if x is None or x != x else round(float(x), 2)


def ke_hoach(vao, stop, giua=None, tren=None):
    sl = max(stop if stop == stop else 0, vao * 0.93)
    if vao - sl < vao * 0.03:
        sl = vao * 0.97
    R = vao - sl
    t1 = max(vao + 2 * R, vao * 1.05, giua or 0)
    t2 = max(vao + 4 * R, vao * 1.10, tren or 0, t1 * 1.02)
    return r2(sl), r2(t1), r2(t2)


def main():
    t0 = time.time()
    C = B.nap()
    tt = B.thoi_tiet(C)
    vni = C["vni"]; ngay_tt = vni.ngay.values[-1]
    thoi = tt.get(ngay_tt, "TT")
    c_v = vni.dong.values.astype(float)
    e20, e50 = B.ema(c_v, 20), B.ema(c_v, 50)
    moi_nhat = max(s["ngay"][-1] for s in C["S"].values())
    mua, cho, ngoai = [], [], []
    for m, s in C["S"].items():
        o, h, l, c = s["o"], s["h"], s["l"], s["c"]; n = len(c); i = n - 1
        if s["ngay"][-1] < moi_nhat or not (s["gt"][i] >= 1):
            continue
        T = s["tin"]
        diem = {tp: int(B.diem_hang_ngay(T[tp], n)[i]) for tp in W}
        S = sum(W[tp] * diem[tp] for tp in W) / sum(W.values())
        bd, vs = T["batday"], T["vsa"]
        giua, tren = B.ema(c, 50), None
        A = B.atr(h, l, c, 50); tren = giua + 2.5 * A
        goc = dict(ma=m, gia=r2(c[i]), S=round(S, 2), diem=diem, gt=round(float(s["gt"][i]), 1))

        def gan_nhat(R):
            for j in range(i, max(i - HIEU_LUC, 0), -1):
                if R["buy"][j]:
                    return j
            return None

        jb, jv = gan_nhat(bd), gan_nhat(vs)
        # ---- MUA: có tín hiệu ----
        if jb is not None and c[i] <= c[jb] * CHAY_QUA:
            vsa_xn = bool(vs["buy"][max(0, jb - 5):jb + 1].any())
            sl, t1, t2 = ke_hoach(c[jb], bd["stop"][jb], giua[jb], tren[jb])
            if c[i] > sl:
                x = dict(goc, ngay_tin_hieu=s["ngay"][jb], vao=r2(c[jb]), sl=sl, t1=t1, t2=t2, nguon="Bắt Đáy")
                if thoi == "TOT":
                    ngoai.append(dict(x, ly_do="Bắt Đáy báo MUA nhưng thị trường TỐT: backtest 10 năm lỗ nhẹ (−0,1%/lệnh) → đứng ngoài."))
                elif thoi == "XAU" and vsa_xn:
                    mua.append(dict(x, hang="A+", vi_the="Đủ vị thế", ly_do="Tam giác xanh Bắt Đáy + VSA xác nhận + thị trường XẤU (backtest +5,2%/lệnh, thắng 59%)."))
                else:
                    mua.append(dict(x, hang="A", vi_the="Đủ vị thế", ly_do=f"Tam giác xanh Bắt Đáy khi thị trường {TT_VN[thoi]} (backtest +2,4%/lệnh, không năm nào lỗ)."))
                continue
        if jv is not None and c[i] <= c[jv] * CHAY_QUA:
            sl, t1, t2 = ke_hoach(c[jv], vs["stop"][jv])
            if c[i] > sl:
                mua.append(dict(goc, hang="B", vi_the="1/2 vị thế", nguon="VSA", ngay_tin_hieu=s["ngay"][jv], vao=r2(c[jv]), sl=sl, t1=t1, t2=t2,
                                ly_do="Chỉ VSA báo MUA (test cung / phá nền có khối lượng), chưa có Bắt Đáy → mua thăm dò 1/2."))
                continue
        # ---- CHỜ MUA ----
        if bd["setup"][i]:
            k = i
            while k > 0 and bd["setup"][k - 1] and i - k < 10:
                k -= 1
            vsa_gan = bool(vs["setup"][max(0, i - 5):i + 1].any() or vs["buy"][max(0, i - 5):i + 1].any())
            hang = "Chờ A+" if (thoi == "XAU" and vsa_gan) else "Chờ A" if thoi != "TOT" else "Chờ (thị trường TỐT)"
            cho.append(dict(goc, hang=hang, nguon="Bắt Đáy", tu_ngay=s["ngay"][k], kich_hoat=r2(h[i]),
                            ly_do=f"Có chấm cam Bắt Đáy từ {s['ngay'][k][8:10]}/{s['ngay'][k][5:7]}. Mua khi xuất hiện nến tăng đóng cửa vượt {r2(h[i])} (đỉnh phiên gần nhất)."
                            + (" VSA cũng đang có dấu hiệu cầu vào." if vsa_gan else "")))
        elif vs["setup"][i]:
            cho.append(dict(goc, hang="Chờ B", nguon="VSA", kich_hoat=None,
                            ly_do="VSA vừa có Stopping Volume (khối lượng lớn, rút chân). Chờ phiên test cung khối lượng thấp, biên độ hẹp để mua 1/2."))
    th = {"A+": 0, "A": 1, "B": 2, "Chờ A+": 0, "Chờ A": 1, "Chờ B": 2, "Chờ (thị trường TỐT)": 3}
    mua.sort(key=lambda x: (th[x["hang"]], -x["S"]))
    cho.sort(key=lambda x: (th[x["hang"]], -x["S"]))
    KQ = dict(cap_nhat=datetime.now(timezone(timedelta(hours=7))).strftime("%d/%m/%Y %H:%M"),
              ngay=moi_nhat, thoi_tiet=thoi, thoi_tiet_vn=TT_VN[thoi], vni=r2(c_v[-1]), vni_e20=r2(e20[-1]), vni_e50=r2(e50[-1]),
              trong_so=W, ten=TEN, mua=mua, cho=cho, dung_ngoai=ngoai)
    json.dump(KQ, open(RA, "w"), ensure_ascii=False, separators=(",", ":"))
    print(f"Hội đồng lọc xong {time.time()-t0:.0f}s · thời tiết {TT_VN[thoi]} · MUA {len(mua)} · CHỜ MUA {len(cho)} · đứng ngoài {len(ngoai)}")
    for x in mua: print("  MUA", x["hang"], x["ma"], x["ngay_tin_hieu"], x["vao"], x["sl"], x["t1"], x["S"])
    for x in cho[:15]: print("  CHỜ", x["hang"], x["ma"], x["gia"], x["S"])


if __name__ == "__main__":
    main()
