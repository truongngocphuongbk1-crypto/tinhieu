# -*- coding: utf-8 -*-
"""
VÙNG CUNG – CẦU (Order Block) + CẤU TRÚC THỊ TRƯỜNG + KHUYẾN NGHỊ + TÀI KHOẢN ẢO AI.

Định nghĩa (không nhìn trước tương lai — một vùng chỉ được "biết" từ phiên cú chạy mạnh hoàn tất):
- Vùng CẦU: nến giảm cuối cùng (trong 3 nến) trước một cú TĂNG MẠNH: giá đóng cửa vượt đỉnh 10 nến trước đó
  và cách đỉnh nến gốc ít nhất K lần ATR. Vùng = đáy -> đỉnh của nến gốc.
- Vùng CUNG: ngược lại (nến tăng cuối cùng trước cú GIẢM MẠNH thủng đáy 10 nến).
- Vùng bị PHÁ khi giá đóng cửa xuyên qua; vùng "MỚI" khi giá chưa quay lại lần nào.
- Xu hướng: phá lên (tạo vùng cầu) -> TĂNG nếu vùng cầu mới cao hơn vùng cầu trước, ngược lại ĐI NGANG;
  phá xuống (tạo vùng cung) -> GIẢM nếu vùng cung mới thấp hơn vùng cung trước, ngược lại ĐI NGANG.
"""
import numpy as np
import pandas as pd

SWING = 10            # "đỉnh/đáy gần nhất" = cao/thấp nhất 10 nến trước đó
GOC_TOI_DA = 3        # nến gốc nằm trong 3 nến trước cú chạy mạnh
GIU_TOI_DA = 60       # giữ tối đa 60 phiên
CHO_XAC_NHAN = 3      # sau khi chạm vùng cầu lần đầu, chờ nến tăng xác nhận tối đa 3 phiên
T_MIN = 2             # T+2,5: được bán từ phiên thứ 2 sau ngày mua (buổi chiều)
PHI_LENH = 0.4        # % phí + thuế cả mua và bán (giống backtest của bot)


def atr(h, l, c, n=14):
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    return pd.Series(tr).rolling(n, min_periods=1).mean().values


def phan_tich(o, h, l, c, K):
    """Chạy qua từng nến. Trả về:
    xu[t]       : 1 tăng, -1 giảm, 0 đi ngang (trạng thái SAU khi đóng cửa phiên t)
    vung        : danh sách mọi vùng {loai, goc, tao, duoi, tren, pha (phiên bị phá hoặc None), cham: [phiên chạm]}
    su_kien[t]  : danh sách sự kiện trong phiên t (('cau_moi', id), ('pha_cau', id), ...)"""
    n = len(c)
    a = atr(h, l, c)
    vung, xu, su_kien = [], np.zeros(n, int), [[] for _ in range(n)]
    ung_vien = [[] for _ in range(n)]              # vùng cầu MỚI bị chạm lần đầu ở phiên t (điểm mua tiềm năng)
    hien = 0
    da_dung = {"cau": set(), "cung": set()}
    con = []                                        # id các vùng còn hiệu lực
    cau_truoc = cung_truoc = None
    for t in range(n):
        # 1) vùng cũ: bị phá / bị chạm
        for i in list(con):
            z = vung[i]
            if z["loai"] == "cau":
                if c[t] < z["duoi"]:
                    z["pha"] = t; con.remove(i); su_kien[t].append(("pha_cau", i))
                elif l[t] <= z["tren"]:
                    if t > z["tao"] and not any(k > z["tao"] for k in z["cham"]):
                        for k in range(t, min(n, t + 1 + CHO_XAC_NHAN)):
                            ung_vien[k].append(i)    # chạm lần đầu ở t: chờ nến xác nhận trong 3 phiên
                    z["cham"].append(t)
            else:
                if c[t] > z["tren"]:
                    z["pha"] = t; con.remove(i); su_kien[t].append(("pha_cung", i))
                elif h[t] >= z["duoi"]:
                    z["cham"].append(t)
        # 2) vùng mới sinh ra ở phiên t
        if t > SWING + GOC_TOI_DA:
            if c[t] > h[t - SWING:t].max():
                goc = [b for b in range(t - GOC_TOI_DA, t) if c[b] < o[b]]
                b = goc[-1] if goc else int(t - GOC_TOI_DA + np.argmin(l[t - GOC_TOI_DA:t]))
                if b not in da_dung["cau"] and c[t] - h[b] >= K * a[b]:
                    da_dung["cau"].add(b)
                    vung.append(dict(loai="cau", goc=b, tao=t, duoi=float(l[b]), tren=float(h[b]), pha=None, cham=[]))
                    i = len(vung) - 1; con.append(i); su_kien[t].append(("cau_moi", i))
                    hien = 1 if (cau_truoc is None or vung[i]["duoi"] > vung[cau_truoc]["duoi"]) else 0
                    cau_truoc = i
            if c[t] < l[t - SWING:t].min():
                goc = [b for b in range(t - GOC_TOI_DA, t) if c[b] > o[b]]
                b = goc[-1] if goc else int(t - GOC_TOI_DA + np.argmax(h[t - GOC_TOI_DA:t]))
                if b not in da_dung["cung"] and l[b] - c[t] >= K * a[b]:
                    da_dung["cung"].add(b)
                    vung.append(dict(loai="cung", goc=b, tao=t, duoi=float(l[b]), tren=float(h[b]), pha=None, cham=[]))
                    i = len(vung) - 1; con.append(i); su_kien[t].append(("cung_moi", i))
                    hien = -1 if (cung_truoc is None or vung[i]["tren"] < vung[cung_truoc]["tren"]) else 0
                    cung_truoc = i
        # 3) thủng vùng cầu gần nhất khi đang tăng -> chuyển giảm
        if hien == 1 and any(e[0] == "pha_cau" and e[1] == cau_truoc for e in su_kien[t]):
            hien = -1
        if hien == -1 and any(e[0] == "pha_cung" and e[1] == cung_truoc for e in su_kien[t]):
            hien = 1
        xu[t] = hien
    return xu, vung, su_kien, ung_vien


def con_hieu_luc(vung, t):
    """Các vùng đã sinh ra (tao <= t) và chưa bị phá tính đến hết phiên t."""
    return [z for z in vung if z["tao"] <= t and (z["pha"] is None or z["pha"] > t)]


def moi(z, t):
    """Vùng còn 'mới': chưa bị chạm lần nào TRƯỚC phiên t."""
    return not any(k < t for k in z["cham"] if k > z["tao"])


def nen_tuan(df):
    """Gộp nến ngày -> nến tuần (tuần kết thúc thứ 6)."""
    w = df.set_index("ngay").resample("W-FRI").agg({"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"}).dropna()
    return w.reset_index()


def tuan_cho_ngay(ngay_ngay, ngay_tuan):
    """Với mỗi phiên ngày, chỉ số tuần ĐÃ KẾT THÚC gần nhất (không dùng tuần đang chạy -> không nhìn trước)."""
    thu6 = (ngay_ngay + pd.to_timedelta((4 - ngay_ngay.dt.dayofweek) % 7, unit="D")).values
    return np.searchsorted(ngay_tuan.values, thu6, side="left") - 1


def phan_tich_ma(df, K, K_tuan=None):
    """Phân tích đầy đủ 1 mã: khung ngày + khung tuần."""
    o, h, l, c = (df[x].values.astype(float) for x in "ohlc")
    xu, vung, sk, uv = phan_tich(o, h, l, c, K)
    w = nen_tuan(df)
    xw, vw, _, _ = phan_tich(*(w[x].values.astype(float) for x in "ohlc"), K_tuan or K)
    iw = tuan_cho_ngay(df.ngay, w.ngay)
    return dict(ngay=df.ngay.values, o=o, h=h, l=l, c=c, xu=xu, vung=vung, sk=sk, uv=uv, w=w, xw=xw, vw=vw, iw=iw)


def tuan_ho_tro(P, t):
    """Khung tuần ủng hộ mua tại phiên t: tuần tăng, hoặc giá đang nằm trong 1 vùng cầu tuần còn hiệu lực."""
    k = P["iw"][t]
    if k < 0:
        return False, 0
    xt = int(P["xw"][k])
    if xt == 1:
        return True, xt
    for z in con_hieu_luc(P["vw"], k):
        if z["loai"] == "cau" and P["l"][t] <= z["tren"] * 1.02 and P["c"][t] >= z["duoi"]:
            return True, xt
    return False, xt


def muc_tieu(P, t, vao, sl):
    """T1 = vùng cung gần nhất phía trên, T2 = lời gấp 2 lần rủi ro (đổi chỗ nếu vùng cung xa hơn)."""
    R = vao - sl
    cung = [z["duoi"] for z in con_hieu_luc(P["vung"], t) if z["loai"] == "cung" and z["duoi"] > vao + 0.5 * R]
    a, b = (min(cung) if cung else None), vao + 2 * R
    if a is None:
        return b, vao + 4 * R
    return min(a, b), max(a, b)


def tin_hieu_mua(P, t, p5=None, nguong=None):
    """Điều kiện MUA tại phiên t (giá đóng cửa). Trả về (vùng, sl, t1, t2) hoặc None."""
    o, h, l, c = P["o"], P["h"], P["l"], P["c"]
    if not P["uv"][t] or P["xu"][t] == -1 or c[t] <= o[t]:
        return None
    ok, _ = tuan_ho_tro(P, t)
    if not ok:
        return None
    if nguong is not None and (p5 is None or np.isnan(p5) or p5 < nguong):
        return None
    for z in sorted((P["vung"][i] for i in P["uv"][t]), key=lambda z: -z["tren"]):
        if (z["pha"] is None or z["pha"] > t) and z["duoi"] < c[t] <= z["tren"] * 1.04:
            sl = z["duoi"] * 0.997
            if sl >= c[t] or (c[t] - sl) / c[t] > 0.15:
                return None
            t1, t2 = muc_tieu(P, t, c[t], sl)
            return z, sl, t1, t2
    return None


def mo_phong(P, t, sl, t1, t2):
    """Diễn biến 1 lệnh mua ở giá đóng cửa phiên t. Trả về danh sách (phiên, tỷ lệ bán, giá, lý do), còn mở thì rỗng phần cuối."""
    o, h, l, c = P["o"], P["h"], P["l"], P["c"]
    vao, con, ra, cat = c[t], 1.0, [], sl
    for k in range(t + 1, min(len(c), t + GIU_TOI_DA + 1)):
        if k - t < T_MIN:
            continue
        if con == 1.0 and h[k] >= t1:
            ra.append((k, 0.5, max(t1, o[k]), "Chạm mục tiêu 1"))
            con, cat = 0.5, vao                                      # dời cắt lỗ về giá mua
        if con > 0 and h[k] >= t2:
            ra.append((k, con, max(t2, o[k]), "Chạm mục tiêu 2")); return ra
        if con > 0 and c[k] < cat:
            ra.append((k, con, c[k], "Đóng cửa thủng vùng cầu" if cat == sl else "Về giá mua sau mục tiêu 1")); return ra
        if k - t >= GIU_TOI_DA:
            ra.append((k, con, c[k], "Quá 60 phiên")); return ra
    return ra   # còn đang mở (hết dữ liệu)


def lai_lenh(vao, ra):
    """% lãi của lệnh đã đóng hết (đã trừ phí)."""
    return sum(f * (p / vao - 1) for _, f, p, _ in ra) * 100 - PHI_LENH


def khuyen_nghi(P, t, p5, nguong, xau):
    """Khuyến nghị cho phiên t (dùng cho bảng)."""
    c = P["c"]
    sig = tin_hieu_mua(P, t, p5, nguong)
    ok_tuan, xt = tuan_ho_tro(P, t)
    hl = con_hieu_luc(P["vung"], t)
    cau_duoi = sorted([z for z in hl if z["loai"] == "cau" and z["tren"] < c[t]], key=lambda z: -z["tren"])
    cung_tren = sorted([z for z in hl if z["loai"] == "cung" and z["duoi"] > c[t]], key=lambda z: z["duoi"])
    sk = [e[0] for e in P["sk"][t]]
    kq = dict(xu_ngay=int(P["xu"][t]), xu_tuan=xt)
    if sig:
        z, sl, t1, t2 = sig
        kq.update(kn="MUA", vao=c[t], sl=sl, t1=t1, t2=t2, vung=[z["duoi"], z["tren"]],
                  ghi="Thị trường xấu: chỉ mua 1/3 vị thế" if xau else "")
    elif "pha_cau" in sk or (P["xu"][t] == -1 and t > 0 and P["xu"][t - 1] != -1):
        kq.update(kn="BÁN", ghi="Đóng cửa thủng vùng cầu / cấu trúc ngày chuyển giảm")
    # (Đã bỏ quy tắc "chạm vùng cung -> BÁN": backtest 10 năm cho thấy sau khi chạm vùng cung, 5 phiên sau giá
    #  tăng 50,5% số lần, TB +0,74% — còn tốt hơn mốc 48,4% / +0,33%, nên đó KHÔNG phải tín hiệu bán.)
    elif not ok_tuan and xt == -1:
        kq.update(kn="ĐỨNG NGOÀI", ghi="Cấu trúc tuần đang giảm")
    elif ok_tuan and P["xu"][t] != -1 and cau_duoi and moi(cau_duoi[0], t + 1) and (c[t] / cau_duoi[0]["tren"] - 1) < 0.10:
        z = cau_duoi[0]
        kq.update(kn="CHỜ MUA", vung=[z["duoi"], z["tren"]], ghi="Chờ giá về vùng cầu rồi có nến tăng xác nhận")
    elif P["xu"][t] == 1 and ok_tuan:
        kq.update(kn="NẮM GIỮ", ghi="Cấu trúc tăng còn nguyên" + (f", cắt lỗ nếu đóng cửa dưới {cau_duoi[0]['duoi']:.2f}" if cau_duoi else ""))
    else:
        kq.update(kn="THEO DÕI", ghi="Chưa có điểm vào rõ ràng")
    # Bảng điều kiện "cần gì để thành MUA"
    cau_moi = sorted([z for z in hl if z["loai"] == "cau" and z["duoi"] < c[t] and moi(z, t + 1)], key=lambda z: -z["tren"])
    z = cau_moi[0] if cau_moi else None
    kq["dk"] = dict(tuan=bool(ok_tuan), ngay=bool(P["xu"][t] != -1),
                    vung=[round(z["duoi"], 2), round(z["tren"], 2)] if z else None,
                    trong_vung=bool(z and P["l"][t] <= z["tren"]),
                    cach=round((z["tren"] / c[t] - 1) * 100, 1) if z else None,
                    ai=bool(nguong is None or (p5 is not None and not np.isnan(p5) and p5 >= nguong)),
                    nguong=None if nguong is None else round(nguong * 100), xau=bool(xau))
    # Vùng cầu có thể kích hoạt MUA ở phiên kế tiếp (chưa chạm, hoặc mới chạm lần đầu trong 3 phiên gần nhất)
    # -> trang web dùng để kiểm tra tín hiệu MUA NGAY TRONG PHIÊN với giá thời gian thực
    uv = []
    for z in hl:
        if z["loai"] != "cau":
            continue
        cham = [k for k in z["cham"] if k > z["tao"]]
        if not cham or cham[0] >= t - CHO_XAC_NHAN + 1:
            uv.append([round(z["duoi"], 2), round(z["tren"], 2)])
    kq["dk"]["ung_vien"] = sorted(uv, key=lambda v: -v[1])[:4]
    kq["dk"]["sl_he_so"] = 0.997
    if kq["kn"] == "THEO DÕI":
        dang = [z for z in hl if z["loai"] == "cung" and z["tao"] < t and z["duoi"] <= P["h"][t] <= z["tren"] * 1.02]
        if dang:
            z = dang[-1]
            kq["ghi"] = f"Giá đang thử vùng cung {z['duoi']:.2f}–{z['tren']:.2f}: chờ đóng cửa vượt hẳn vùng cung (phá vỡ) hoặc bị đẩy lùi"
    if cung_tren:
        kq["cung_gan"] = [cung_tren[0]["duoi"], cung_tren[0]["tren"]]
    if cau_duoi:
        kq["cau_gan"] = [cau_duoi[0]["duoi"], cau_duoi[0]["tren"]]
    return kq


def vung_bieu_do(P, t, so_nen):
    """Vùng còn hiệu lực + vùng tuần để vẽ (trong khung so_nen phiên cuối)."""
    bd = max(0, len(P["c"]) - so_nen)
    ds = []
    for z in con_hieu_luc(P["vung"], t)[-14:]:
        ds.append(dict(k="ngay", loai=z["loai"], duoi=round(z["duoi"], 2), tren=round(z["tren"], 2),
                       tu=max(0, z["goc"] - bd), moi=moi(z, t + 1)))
    k = P["iw"][t]
    if k >= 0:
        for z in con_hieu_luc(P["vw"], k)[-4:]:
            ds.append(dict(k="tuan", loai=z["loai"], duoi=round(z["duoi"], 2), tren=round(z["tren"], 2), tu=0, moi=moi(z, k + 1)))
    return ds


# ---------------- Thị trường chung ----------------
def den_thi_truong(vni_df, do_rong, K):
    """Điểm thị trường mỗi phiên: cấu trúc ngày + tuần của VNINDEX + độ rộng (% mã trên EMA50).
    >= 2: TỐT, <= -2: XẤU, còn lại: TRUNG TÍNH."""
    P = phan_tich_ma(vni_df, K)
    xt = np.array([P["xw"][k] if k >= 0 else 0 for k in P["iw"]])
    dr = do_rong.reindex(vni_df.ngay.values).ffill().fillna(0.5).values
    diem = P["xu"] + xt + np.where(dr > 0.55, 1, np.where(dr < 0.40, -1, 0))
    return pd.DataFrame({"ngay": vni_df.ngay.values, "diem": diem, "xu_ngay": P["xu"], "xu_tuan": xt, "do_rong": dr})


# ---------------- Backtest + tài khoản ----------------
def backtest(PS, p5, xau_ngay, tu_ngay, K_ds, nguong_ds):
    """PS[K][mã] = phân tích; p5[mã] = mảng xác suất 5 phiên (cuốn chiếu); xau_ngay = set ngày thị trường xấu.
    Không mở lệnh mới khi mã đang có lệnh. Trả về bảng kết quả từng phương án."""
    kq = []
    for K in K_ds:
        for ng in nguong_ds:
            lai, lai_w, nam = [], [], {}
            for m, P in PS[K].items():
                ngay = P["ngay"]
                bat_dau = np.searchsorted(ngay, np.datetime64(tu_ngay))
                t, het = bat_dau, len(P["c"])
                while t < het - 1:
                    s = tin_hieu_mua(P, t, p5[m][t] if m in p5 else None, ng)
                    if not s:
                        t += 1; continue
                    _, sl, t1, t2 = s
                    ra = mo_phong(P, t, sl, t1, t2)
                    if not ra or sum(f for _, f, _, _ in ra) < 0.999:
                        break                       # lệnh chưa đóng (hết dữ liệu)
                    r = lai_lenh(P["c"][t], ra)
                    w = 1 / 3 if pd.Timestamp(ngay[t]) in xau_ngay else 1.0
                    lai.append(r); lai_w.append(r * w)
                    y = pd.Timestamp(ngay[t]).year
                    nam.setdefault(y, []).append(r)
                    t = ra[-1][0] + 1
            a = np.array(lai)
            kq.append(dict(K=K, nguong=ng, n=len(a), thang=round(float((a > 0).mean() * 100), 1) if len(a) else None,
                           lai_tb=round(float(a.mean()), 2) if len(a) else None,
                           lai_tb_w=round(float(np.mean(lai_w)), 2) if len(a) else None,
                           tong_w=round(float(np.sum(lai_w)), 1),
                           he_so=round(float(a[a > 0].sum() / -a[a < 0].sum()), 2) if (a < 0).any() else None,
                           theo_nam={str(y): dict(n=len(v), lai_tb=round(float(np.mean(v)), 2)) for y, v in sorted(nam.items())}))
    return kq


def tai_khoan(PS, p5, xau_ngay, tu_ngay, nguong, von=1e9, toi_da=10):
    """Tài khoản ảo: mỗi phiên bán theo kịch bản rồi mua tín hiệu mới (xác suất cao trước), tối đa 10 mã.
    Giá tính theo nghìn đồng, lô 100. Phí mua 0,15%, bán 0,15% + thuế 0,1%."""
    lich = {}                                  # ngày -> list (mã, t)
    for m, P in PS.items():
        bat_dau = np.searchsorted(P["ngay"], np.datetime64(tu_ngay))
        for t in range(bat_dau, len(P["c"])):
            lich.setdefault(pd.Timestamp(P["ngay"][t]), []).append((m, t))
    tien, giu, lenh, nav_ds = von, {}, [], []
    for d in sorted(lich):
        gia_ht = {}
        # 1) bán
        for m, t in lich[d]:
            P = PS[m]; gia_ht[m] = P["c"][t]
            if m in giu:
                g = giu[m]
                for j, (k, f, p, ly) in enumerate(g["ra"]):
                    if k == t:
                        cuoi = j == len(g["ra"]) - 1 and sum(x[1] for x in g["ra"]) > 0.999
                        sl = g["sl"] if cuoi else min(int(round(g["sl0"] * f / 100)) * 100, g["sl"])
                        if sl <= 0:
                            continue
                        tien += sl * p * 1000 * (1 - 0.0025)
                        g["sl"] -= sl
                        lenh.append(dict(ma=m, mua=g["ngay"], ban=d.strftime("%Y-%m-%d"), gia_mua=round(g["vao"], 2),
                                         gia_ban=round(float(p), 2), sl=sl, lai=round((p / g["vao"] - 1) * 100 - 0.4, 2), ly=ly))
                if g["sl"] <= 0:
                    del giu[m]
        nav = tien + sum(g["sl"] * gia_ht.get(m, g["gia"]) * 1000 for m, g in giu.items())
        for m, g in giu.items():
            g["gia"] = gia_ht.get(m, g["gia"])
        # 2) mua
        xau = d in xau_ngay
        cands = []
        for m, t in lich[d]:
            if m in giu:
                continue
            s = tin_hieu_mua(PS[m], t, p5[m][t] if m in p5 else None, nguong)
            if s:
                cands.append((-(p5[m][t] if m in p5 and not np.isnan(p5[m][t]) else 0), m, t, s))
        for _, m, t, (z, sl_, t1, t2) in sorted(cands):
            if len(giu) >= toi_da:
                break
            P = PS[m]; gia = P["c"][t]
            muc = nav / toi_da * (1 / 3 if xau else 1)
            sl = int(min(muc, tien) / (gia * 1000 * 1.0015) / 100) * 100
            if sl < 100:
                continue
            tien -= sl * gia * 1000 * 1.0015
            giu[m] = dict(ngay=d.strftime("%Y-%m-%d"), vao=gia, gia=gia, sl=sl, sl0=sl, ra=mo_phong(P, t, sl_, t1, t2),
                          cat=round(sl_, 2), t1=round(t1, 2), t2=round(t2, 2), it=xau)
        nav = tien + sum(g["sl"] * g["gia"] * 1000 for g in giu.values())
        nav_ds.append((d.strftime("%Y-%m-%d"), round(nav)))
    dang_giu = [dict(ma=m, mua=g["ngay"], gia_mua=round(g["vao"], 2), gia=round(g["gia"], 2), sl=g["sl"],
                     lai=round((g["gia"] / g["vao"] - 1) * 100, 2), cat=g["cat"], t1=g["t1"], t2=g["t2"], it=g["it"])
                for m, g in giu.items()]
    return dict(von=von, tu=str(tu_ngay)[:10], tien=round(tien), nav=nav_ds, dang_giu=dang_giu, lenh=lenh[-200:],
                so_lenh=len(lenh))


# ---------------- Tài khoản ảo CỐ ĐỊNH (sổ giao dịch không bị viết lại) ----------------
def tk_tu_snapshot(tk):
    """Chuyển kết quả tài khoản cũ (dạng hiển thị) thành sổ để ghi tiếp."""
    giu = {}
    for g in tk["dang_giu"]:
        nua = any(l["ma"] == g["ma"] and l["mua"] == g["mua"] and "mục tiêu 1" in l["ly"] for l in tk["lenh"])
        giu[g["ma"]] = dict(ngay=g["mua"], vao=g["gia_mua"], gia=g["gia"], sl=g["sl"], sl0=g["sl"] * (2 if nua else 1),
                            cat=g["gia_mua"] if nua else g["cat"], cat0=g["cat"], t1=g["t1"], t2=g["t2"], it=g.get("it", False), nua=nua)
    return dict(von=tk["von"], tu=tk["tu"], tien=tk["tien"], nav=tk["nav"], lenh=tk["lenh"], so_lenh=tk.get("so_lenh", len(tk["lenh"])),
                giu=giu, ngay_cuoi=tk["nav"][-1][0] if tk["nav"] else tk["tu"])


def tk_ghi_tiep(so, PS, p5, xau_ngay, nguong, toi_da=10):
    """Xử lý CHỈ các phiên mới sau so['ngay_cuoi']: bán theo mức đã ghi lúc mua (cắt lỗ / mục tiêu / quá 60 phiên),
    rồi mua tín hiệu mới. Lệnh cũ không bao giờ bị tính lại."""
    lich = {}
    for m, P in PS.items():
        ngay = pd.to_datetime(P["ngay"]).strftime("%Y-%m-%d")
        for t in range(len(ngay)):
            if ngay[t] > so["ngay_cuoi"]:
                lich.setdefault(ngay[t], []).append((m, t))
    for d in sorted(lich):
        hom = dict(lich[d])
        # 1) bán
        for m in list(so["giu"]):
            if m not in hom:
                continue
            g, P, t = so["giu"][m], PS[m], hom[m]
            o, h, l, c = P["o"][t], P["h"][t], P["l"][t], P["c"][t]
            g["gia"] = float(c)
            ngay_m = pd.to_datetime(P["ngay"]).strftime("%Y-%m-%d").tolist()
            i_mua = ngay_m.index(g["ngay"]) if g["ngay"] in ngay_m else t - 99
            if t - i_mua < T_MIN:
                continue
            def ban(sl_, gia, ly):
                so["tien"] += sl_ * gia * 1000 * (1 - 0.0025); g["sl"] -= sl_; so["so_lenh"] += 1
                so["lenh"].append(dict(ma=m, mua=g["ngay"], ban=d, gia_mua=round(g["vao"], 2), gia_ban=round(float(gia), 2),
                                       sl=int(sl_), lai=round((gia / g["vao"] - 1) * 100 - 0.4, 2), ly=ly))
            if not g["nua"] and h >= g["t1"]:
                nua_sl = min(int(round(g["sl0"] / 2 / 100)) * 100, g["sl"])
                if 0 < nua_sl < g["sl"]:
                    ban(nua_sl, max(g["t1"], o), "Chạm mục tiêu 1")
                g["nua"], g["cat"] = True, g["vao"]
            if g["sl"] > 0 and h >= g["t2"]:
                ban(g["sl"], max(g["t2"], o), "Chạm mục tiêu 2")
            elif g["sl"] > 0 and c < g["cat"]:
                ban(g["sl"], c, "Đóng cửa thủng vùng cầu" if not g["nua"] else "Về giá mua sau mục tiêu 1")
            elif g["sl"] > 0 and t - i_mua >= GIU_TOI_DA:
                ban(g["sl"], c, "Quá 60 phiên")
            if g["sl"] <= 0:
                del so["giu"][m]
        nav = so["tien"] + sum(g["sl"] * g["gia"] * 1000 for g in so["giu"].values())
        # 2) mua
        xau = pd.Timestamp(d) in xau_ngay
        cands = []
        for m, t in lich[d]:
            if m in so["giu"]:
                continue
            q = p5[m][t] if m in p5 else np.nan
            sig = tin_hieu_mua(PS[m], t, q, nguong)
            if sig:
                cands.append((-(0 if np.isnan(q) else q), m, t, sig))
        for _, m, t, (z, sl_, t1, t2) in sorted(cands):
            if len(so["giu"]) >= toi_da:
                break
            gia = float(PS[m]["c"][t])
            muc = nav / toi_da * (1 / 3 if xau else 1)
            sl = int(min(muc, so["tien"]) / (gia * 1000 * 1.0015) / 100) * 100
            if sl < 100:
                continue
            so["tien"] -= sl * gia * 1000 * 1.0015
            so["giu"][m] = dict(ngay=d, vao=gia, gia=gia, sl=sl, sl0=sl, cat=round(float(sl_), 2), cat0=round(float(sl_), 2),
                                t1=round(float(t1), 2), t2=round(float(t2), 2), it=bool(xau), nua=False)
        nav = so["tien"] + sum(g["sl"] * g["gia"] * 1000 for g in so["giu"].values())
        so["nav"].append([d, round(nav)])
        so["ngay_cuoi"] = d
    so["lenh"] = so["lenh"][-300:]
    return so


def tk_hien_thi(so):
    """Dạng tài khoản cho trang web (giống trước)."""
    dang_giu = [dict(ma=m, mua=g["ngay"], gia_mua=round(g["vao"], 2), gia=round(g["gia"], 2), sl=int(g["sl"]),
                     lai=round((g["gia"] / g["vao"] - 1) * 100, 2), cat=round(g["cat"], 2), t1=g["t1"], t2=g["t2"], it=g["it"])
                for m, g in so["giu"].items()]
    return dict(von=so["von"], tu=so["tu"], tien=round(so["tien"]), nav=so["nav"], dang_giu=dang_giu,
                lenh=so["lenh"][-200:], so_lenh=so["so_lenh"], co_dinh=True)
