# -*- coding: utf-8 -*-
"""
AI DỰ ĐOÁN NẾN (khung ngày) – có kết hợp VSA.

Đọc dữ liệu ở data/ngay/*.csv (do ai/tai_du_lieu.py tải), rồi:
  1. Tính "dấu vân tay" cho mỗi cây nến: biến động các phiên trước, đường trung bình, RSI, ATR,
     khối lượng, hình dạng nến, bối cảnh VNINDEX và các tín hiệu VSA.
  2. Dự đoán 4 tầng: nến kế tiếp (1 phiên), xu hướng ngắn (5 phiên), xu hướng dài (20 phiên)
     và mức % thay đổi sau 5 / 20 phiên.
  3. Kiểm tra CUỐN CHIẾU (walk-forward): học đến hết năm N-1, đoán năm N, cho các năm trong NAM_KIEM_TRA.
     AI không bao giờ được nhìn trước tương lai.
  4. Học lại trên toàn bộ dữ liệu rồi dự đoán cho phiên kế tiếp của từng mã.

Kết quả:
  ai_web/ket_qua.json      -> trang web AI đọc
  ai_web/nen/<MÃ>.json     -> nến + tín hiệu VSA để vẽ biểu đồ
  KET_QUA_AI.md            -> bảng kết quả kiểm tra, mở trên GitHub là đọc được

Chạy trên máy:  python ai/huan_luyen.py
"""
import glob, json, os, sys, time
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cung_cau as cc

# ===================== THÔNG SỐ =====================
TANG = {"n1": 1, "n5": 5, "n20": 20}     # các tầng dự đoán hướng: số phiên phía trước
SO_NAM_KIEM_TRA = 4                     # kiểm tra cuốn chiếu trên 4 năm gần nhất
NGUONG_TIN = 0.60                       # "tự tin" khi xác suất >= 60% hoặc <= 40%
PHI = 0.25                              # % phí + thuế mỗi lượt mua-bán (giả lập lãi/lỗ)
SO_NEN_BIEU_DO = 260                    # số nến gửi lên web để vẽ biểu đồ
K_DS = (1.5, 2.0, 3.0)                  # độ 'mạnh' của cú chạy khỏi vùng cung-cầu (lần ATR), backtest tự chọn
CHI_SO = {"VNINDEX", "VN30", "HNXINDEX", "UPCOMINDEX", "VN100"}
# ====================================================

VN = timezone(timedelta(hours=7))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "ngay")
WEB = os.path.join(ROOT, "ai_web")

VSA_TEN = {
    "no_demand": ("No Demand", "giam", "Trong xu hướng giảm: nến tăng biên độ hẹp, khối lượng thấp hơn 2 phiên trước"),
    "no_supply": ("No Supply", "tang", "Trong xu hướng tăng: nến giảm biên độ hẹp, khối lượng thấp hơn 2 phiên trước"),
    "stopping_vol": ("Stopping Volume", "tang", "Sau nhịp giảm >8%, khối lượng lớn, đóng cửa nửa trên; phiên sau giữ được đáy"),
    "selling_climax": ("Selling Climax", "tang", "Sau nhịp giảm >8%, khối lượng đột biến, biên độ rộng; phiên sau tăng lại"),
    "buying_climax": ("Buying Climax", "giam", "Sau nhịp tăng >10%, khối lượng đột biến, biên độ rộng, đóng cửa xa đỉnh"),
    "upthrust": ("Upthrust", "giam", "Vượt đỉnh 20 phiên rồi bị đạp xuống đóng cửa gần đáy; phiên sau thủng đáy nến đó"),
    "spring": ("Spring / Shakeout", "tang", "Thủng đáy 20 phiên rồi kéo lên đóng cửa cao; phiên sau vượt đỉnh nến đó"),
    "test": ("Test", "tang", "Trong xu hướng tăng: thử đáy với khối lượng thấp, đóng cửa nửa trên"),
    "effort_up": ("Nỗ lực tăng", "tang", "Bứt phá đỉnh 20 phiên: nến tăng biên độ rộng, khối lượng lớn, đóng gần đỉnh"),
    "effort_down": ("Nỗ lực giảm", "giam", "Thủng đáy 20 phiên: nến giảm biên độ rộng, khối lượng lớn, đóng gần đáy"),
}


# ---------------- Đọc dữ liệu ----------------
def doc(ma):
    df = pd.read_csv(os.path.join(DATA, ma + ".csv"))
    df.columns = ["ngay", "o", "h", "l", "c", "v"]
    df["ngay"] = pd.to_datetime(df["ngay"])
    df = df.sort_values("ngay").drop_duplicates("ngay").reset_index(drop=True)
    df = df[(df.c > 0) & (df.h >= df.l)].reset_index(drop=True)
    df["h"] = df[["h", "o", "c"]].max(axis=1)
    df["l"] = df[["l", "o", "c"]].min(axis=1)
    return df


def ema(s, n):
    return s.ewm(span=n, adjust=False).mean()


def rsi(c, n=14):
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


# ---------------- VSA ----------------
def vsa(df):
    """Tín hiệu VSA, bản 2 (chỉnh cho thị trường VN):
    - Mỗi tín hiệu chỉ tính khi đúng BỐI CẢNH xu hướng (như sách VSA dạy), không tính mọi nơi.
    - Spring, Upthrust, Stopping Volume, Selling Climax cần nến XÁC NHẬN ở phiên sau, nên được báo trễ
      1 phiên (đánh dấu ở phiên xác nhận) -> AI không nhìn trước tương lai.
    - Khối lượng / biên độ so với trung bình 20 phiên."""
    o, h, l, c, v = df.o, df.h, df.l, df.c, df.v.astype(float)
    sp = (h - l)
    sp_tb = sp.rolling(20).mean()
    v_tb = v.rolling(20).mean()
    cp = ((c - l) / sp.replace(0, np.nan)).fillna(0.5)          # vị trí đóng cửa trong nến: 0 = đáy, 1 = đỉnh
    e20, e50 = ema(c, 20), ema(c, 50)
    xu_tang = (c > e50) & (e20 > e20.shift(5))                    # xu hướng tăng
    xu_giam = (c < e50) & (e20 < e20.shift(5))                    # xu hướng giảm
    len_ = c > c.shift(1)
    xuong = c < c.shift(1)
    hep = sp < 0.8 * sp_tb
    rong = sp > 1.4 * sp_tb
    vthap = (v < v.shift(1)) & (v < v.shift(2)) & (v < v_tb)
    vcao = v > 1.6 * v_tb
    vdot = v > 2.5 * v_tb
    giam10 = c / c.shift(10) - 1 < -0.08                          # đã giảm > 8% trong 10 phiên
    tang10 = c / c.shift(10) - 1 > 0.10                           # đã tăng > 10% trong 10 phiên
    dinh20 = h.shift(1).rolling(20).max()
    day20 = l.shift(1).rolling(20).min()
    s = pd.DataFrame(index=df.index)
    # Nến đơn, có bối cảnh
    s["no_demand"] = len_ & hep & vthap & (cp < 0.6) & xu_giam              # hồi yếu trong xu hướng giảm
    s["no_supply"] = xuong & hep & vthap & (cp > 0.4) & xu_tang             # chỉnh nhẹ trong xu hướng tăng
    s["test"] = (l < l.shift(1)) & hep & vthap & (cp > 0.6) & xu_tang & (c > e20)
    s["effort_up"] = len_ & rong & vcao & (cp > 0.7) & (c > dinh20)          # bứt phá có khối lượng
    s["effort_down"] = xuong & rong & vcao & (cp < 0.3) & (c < day20)        # thủng nền có khối lượng
    s["buying_climax"] = tang10 & vdot & rong & (cp < 0.6)                   # tăng nóng, khối lượng cực lớn, bị chốt lời
    # Cần xác nhận ở phiên sau (tín hiệu gốc ở phiên trước, xác nhận ở phiên này)
    spring0 = (l < day20) & (cp > 0.6)
    s["spring"] = spring0.shift(1, fill_value=False) & (c > h.shift(1)) & (v < v.shift(1) * 1.5)
    up0 = (h > dinh20) & (cp < 0.3) & (v > v_tb)
    s["upthrust"] = up0.shift(1, fill_value=False) & (c < l.shift(1))
    stop0 = giam10 & vcao & (cp >= 0.5)
    s["stopping_vol"] = stop0.shift(1, fill_value=False) & (l >= l.shift(1)) & (c >= c.shift(1))
    sc0 = giam10 & vdot & rong & (cp > 0.35)
    s["selling_climax"] = sc0.shift(1, fill_value=False) & (c > c.shift(1))
    return s.fillna(False).astype(int)


# ---------------- Đặc trưng ----------------
def dac_trung(df, thi_truong=None):
    o, h, l, c, v = df.o, df.h, df.l, df.c, df.v.astype(float)
    f = pd.DataFrame(index=df.index)
    r = c.pct_change()
    for k in range(1, 11):
        f[f"r{k}"] = r.shift(k - 1)
    for n in (5, 20, 60, 120):
        f[f"ret{n}"] = c / c.shift(n) - 1
    for n in (10, 20, 50, 200):
        f[f"ema{n}"] = c / ema(c, n) - 1
    f["ema20_doc"] = ema(c, 20) / ema(c, 20).shift(5) - 1
    f["rsi14"] = rsi(c) / 100
    f["rsi5"] = rsi(c, 5) / 100
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    atr = tr.rolling(14).mean()
    f["atr"] = atr / c
    f["bien_dong20"] = r.rolling(20).std()
    tb = c.rolling(20).mean(); sd = c.rolling(20).std()
    f["bb_vi_tri"] = (c - tb) / (2 * sd)
    f["bb_rong"] = 4 * sd / tb
    sp = (h - l).replace(0, np.nan)
    f["than"] = ((c - o) / sp).fillna(0)
    f["rau_tren"] = ((h - np.maximum(o, c)) / sp).fillna(0)
    f["rau_duoi"] = ((np.minimum(o, c) - l) / sp).fillna(0)
    f["vi_tri_dong"] = ((c - l) / sp).fillna(0.5)
    f["spread_atr"] = (h - l) / atr
    f["gap"] = o / c.shift() - 1
    vtb = v.rolling(20).mean().replace(0, np.nan)
    f["kl20"] = np.log1p(v / vtb)
    f["kl5_20"] = np.log1p(v.rolling(5).mean() / vtb)
    f["kl_xu_huong"] = (v.rolling(5).mean() / v.rolling(60).mean()).replace([np.inf], np.nan)
    f["gtgd"] = np.log1p((c * v).rolling(20).mean())
    f["cach_dinh60"] = c / h.rolling(60).max() - 1
    f["cach_day60"] = c / l.rolling(60).min() - 1
    f["cach_dinh250"] = c / h.rolling(250, min_periods=60).max() - 1
    s = vsa(df)
    for k in s:
        f["vsa_" + k] = s[k]
        f["vsa5_" + k] = s[k].rolling(5).sum()
    f["thu"] = df.ngay.dt.dayofweek
    if thi_truong is not None:
        t = thi_truong.reindex(df.ngay.values)
        for col in t.columns:
            f[col] = t[col].values
    return f.replace([np.inf, -np.inf], np.nan), s


def boi_canh_thi_truong(vni):
    c = vni.set_index("ngay").c
    t = pd.DataFrame(index=c.index)
    t["tt_r1"] = c.pct_change()
    t["tt_ret5"] = c / c.shift(5) - 1
    t["tt_ret20"] = c / c.shift(20) - 1
    t["tt_ema50"] = c / ema(c, 50) - 1
    t["tt_ema200"] = c / ema(c, 200) - 1
    t["tt_rsi"] = rsi(c) / 100
    return t


def nhan(df):
    c = df.c
    y = pd.DataFrame(index=df.index)
    for k, n in TANG.items():
        tl = c.shift(-n) / c - 1
        y[k] = np.where(tl.isna(), np.nan, (tl > 0).astype(float))
        y["ret_" + k] = tl
    return y


# ---------------- Mô hình ----------------
def mo_hinh_pl():
    return HistGradientBoostingClassifier(max_iter=250, learning_rate=0.04, max_leaf_nodes=24,
                                          min_samples_leaf=200, l2_regularization=1.0, random_state=7)


def mo_hinh_hq():
    return HistGradientBoostingRegressor(loss="absolute_error", max_iter=250, learning_rate=0.04,
                                         max_leaf_nodes=24, min_samples_leaf=200, random_state=7)


def doc_nhom():
    """Đọc tên nhóm (dòng '## ...') trong ai/danh-sach-ma.txt -> {mã: nhóm}."""
    kq, ten = {}, "Khác"
    for dong in open(os.path.join(ROOT, "ai", "danh-sach-ma.txt"), encoding="utf-8"):
        if dong.startswith("##"):
            ten = dong.lstrip("#").strip()
            continue
        for m in dong.split("#")[0].upper().split():
            kq.setdefault(m, ten)
    return kq


def doc_nganh():
    """Lấy bảng ngành có sẵn trong bot.py (mục NGANH)."""
    try:
        sys.path.insert(0, ROOT)
        sys.dont_write_bytecode = True
        import bot
        return dict(bot.MA_NGANH)
    except Exception as e:
        print("Không đọc được ngành từ bot.py:", e)
        return {}


def bat_day_bieu_do(df, so_nen, tuan=False):
    """Kênh + tín hiệu chiến lược Bắt Đáy của bot (đúng hàm bat_day() trong bot.py) để vẽ lên biểu đồ.
    tuan=True: df là nến tuần (không dùng bộ lọc thanh khoản của khung ngày)."""
    try:
        sys.path.insert(0, ROOT)
        sys.dont_write_bytecode = True
        import bot
    except Exception as e:
        print("Không nạp được bot.py:", e)
        return None
    d = dict(t=df.ngay.dt.strftime("%Y-%m-%d").tolist(), o=df.o.astype(float).tolist(), h=df.h.astype(float).tolist(),
             l=df.l.astype(float).tolist(), c=df.c.astype(float).tolist(), v=df.v.astype(float).tolist())
    r = bot.bat_day(d) if tuan else bot.bat_day(d, bot.loc_mua_ngay(d, {}), bot.atr_ngay(d))
    n = len(d["c"]); k0 = max(0, n - so_nen)
    cat = lambda a: [None if x is None else round(x, 2) for x in a[k0:]]
    rel = lambda a: [i - k0 for i in a if i >= k0]
    tt = ("MUA" if n - 1 in r["b"] else "BÁN" if n - 1 in r["s"] else "ĐANG GIỮ" if r["giu"]
          else "CHỜ MUA" if r["cho_mua"] else "CHỜ BÁN" if r["cho_ban"] else "")
    out = dict(g=cat(r["giua"]), u=cat(r["tren"]), dl=cat(r["duoi"]), ct=rel(r["cam_tren"]), cd=rel(r["cam_duoi"]),
               b=rel(r["b"]), s=rel(r["s"]), ly={str(i - k0): v for i, v in r["ly"].items() if i >= k0}, tt=tt)
    if r["giu"]:
        out.update(vao=round(r["vao"], 2), sl=round(r["sl"], 2), t1=round(r["t1"], 2), t2=round(r["t2"], 2),
                   i_vao=r["i_vao"] - k0, tp1=bool(r["tp1"]))
    if r["cho_mua"] and not r["giu"]:
        out["kich_hoat"] = round(d["h"][-1], 2)      # cần nến tăng đóng cửa vượt đỉnh phiên gần nhất
    return out


def pct(x, so=1):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x) * 100, so)


def main():
    t0 = time.time()
    files = sorted(glob.glob(os.path.join(DATA, "*.csv")))
    if not files:
        sys.exit("Chưa có dữ liệu. Hãy chạy ai/tai_du_lieu.py trước.")
    ds = {os.path.basename(f)[:-4]: doc(f[:-4].split(os.sep)[-1]) for f in files}
    tt = boi_canh_thi_truong(ds["VNINDEX"]) if "VNINDEX" in ds else None
    ma_cp = [m for m in ds if m not in CHI_SO and len(ds[m]) >= 250]
    print(f"{len(ma_cp)} mã cổ phiếu đủ dữ liệu, VNINDEX: {'có' if tt is not None else 'không'}")

    khung, vsa_all = [], {}
    for m in ma_cp:
        df = ds[m]
        f, s = dac_trung(df, tt)
        y = nhan(df)
        x = pd.concat([f, y], axis=1)
        x["ma"] = m; x["ngay"] = df.ngay; x["c"] = df.c; x["_i"] = np.arange(len(df))
        x = x.iloc[60:]                       # bỏ 60 phiên đầu (chưa đủ chỉ báo)
        khung.append(x)
        vsa_all[m] = s
    D = pd.concat(khung, ignore_index=True)
    # Bối cảnh NGÀNH và ĐỘ RỘNG thị trường (cùng ngày, không nhìn trước tương lai)
    nhom, nganh = doc_nhom(), doc_nganh()
    D["_ng"] = D.ma.map(lambda m: nganh.get(m, "Khác"))
    g = D.groupby(["ngay", "_ng"])
    D["ng_ret5"] = g["ret5"].transform("mean")
    D["ng_ret20"] = g["ret20"].transform("mean")
    D["ng_tren_ema50"] = g["ema50"].transform(lambda x: (x > 0).mean())
    D["ng_lech5"] = D["ret5"] - D["ng_ret5"]                      # mạnh / yếu hơn ngành
    D["do_rong_ema50"] = D.groupby("ngay")["ema50"].transform(lambda x: (x > 0).mean())
    D["do_rong_ret5"] = D.groupby("ngay")["ret5"].transform("mean")
    cuoi = {m: r for m, r in D.groupby("ma").tail(1).set_index("ma", drop=False).iterrows()}
    COT = [c for c in D.columns if c not in ("ma", "ngay", "c", "_ng", "_i") and not c.startswith(("n1", "n5", "n20", "ret_n"))]
    print(f"{len(D)} mẫu, {len(COT)} đặc trưng")

    nam_cuoi = D.ngay.max().year
    nam_kt = list(range(nam_cuoi - SO_NAM_KIEM_TRA + 1, nam_cuoi + 1))
    bt = {k: [] for k in TANG}
    bt_hq = {k: [] for k in ("n5", "n20")}
    P5 = {m: np.full(len(ds[m]), np.nan) for m in ma_cp}      # xác suất 5 phiên CUỐN CHIẾU (cho backtest chiến lược)
    for nam in nam_kt:
        bd = pd.Timestamp(nam, 1, 1)
        for k, n in TANG.items():
            # khoảng cách an toàn: nhãn của mẫu học không được chạm sang năm kiểm tra
            hoc = D[(D.ngay < bd - pd.Timedelta(days=int(n * 1.6) + 3)) & D[k].notna()]
            kt = D[(D.ngay >= bd) & (D.ngay < pd.Timestamp(nam + 1, 1, 1)) & D[k].notna()]
            if k == "n5":   # dự đoán cả những phiên chưa có nhãn (cuối dữ liệu) để tài khoản ảo dùng
                kt_all = D[(D.ngay >= bd) & (D.ngay < pd.Timestamp(nam + 1, 1, 1))]
            if len(hoc) < 2000 or len(kt) < 50:
                continue
            mh = mo_hinh_pl().fit(hoc[COT], hoc[k])
            p = mh.predict_proba(kt[COT])[:, 1]
            if k == "n5" and len(kt_all):
                pa = mh.predict_proba(kt_all[COT])[:, 1]
                for (m, i), v in zip(zip(kt_all.ma.values, kt_all._i.values), pa):
                    P5[m][i] = v
            yk = kt[k].values
            dung = ((p >= 0.5) == (yk == 1))
            tin = (p >= NGUONG_TIN) | (p <= 1 - NGUONG_TIN)
            ti_le_tang = yk.mean()
            mua = p >= NGUONG_TIN
            lai = kt["ret_" + k].values[mua] * 100 - PHI
            bt[k].append(dict(nam=nam, n=int(len(kt)), dung=pct(dung.mean()), doan_bua=pct(max(ti_le_tang, 1 - ti_le_tang)),
                              luon_tang=pct(ti_le_tang), n_tin=int(tin.sum()), dung_tin=pct(dung[tin].mean()) if tin.any() else None,
                              n_mua=int(mua.sum()), lai_mua=round(float(lai.mean()), 2) if mua.any() else None,
                              lai_tb=round(float(kt["ret_" + k].mean() * 100 - PHI), 2),
                              thang_mua=pct((lai > 0).mean()) if mua.any() else None))
            if k in bt_hq:
                hq = mo_hinh_hq().fit(hoc[COT], hoc["ret_" + k].clip(-0.5, 0.5))
                rh = hq.predict(kt[COT])
                thuc = kt["ret_" + k].values
                bt_hq[k].append(dict(nam=nam, n=int(len(kt)), sai_so=pct(np.abs(rh - thuc).mean(), 2),
                                     sai_so_doan_0=pct(np.abs(thuc).mean(), 2),
                                     dung_huong=pct(((rh > 0) == (thuc > 0)).mean())))
            print(f"  {nam} {k}: đúng {bt[k][-1]['dung']}% / đoán bừa {bt[k][-1]['doan_bua']}%  ({time.time() - t0:.0f}s)")

    # ---- Thống kê VSA: sau tín hiệu, giá đi đâu ----
    vsa_tk = []
    for key, (ten, ky_vong, mo_ta) in VSA_TEN.items():
        dong = {"key": key, "ten": ten, "ky_vong": ky_vong, "mo_ta": mo_ta}
        for k in ("n5", "n20"):
            sel = D[(D["vsa_" + key] == 1) & D[k].notna()]
            gan = sel[sel.ngay >= pd.Timestamp(nam_kt[0], 1, 1)]
            dong[k] = dict(so_lan=int(len(sel)), ti_le_tang=pct(sel[k].mean()), lai_tb=pct(sel["ret_" + k].mean(), 2),
                           so_lan_gan=int(len(gan)), ti_le_tang_gan=pct(gan[k].mean()) if len(gan) else None)
        vsa_tk.append(dong)
    nen_tang = {k: pct(D[k].mean()) for k in TANG}
    for dong in vsa_tk:   # thực tế trên dữ liệu: tín hiệu nghiêng về tăng hay giảm (lệch mốc > 2 điểm %)
        a = dong["n5"]["ti_le_tang"]
        dong["thuc_te"] = None if a is None or dong["n5"]["so_lan"] < 30 else \
            ("tang" if a > nen_tang["n5"] + 2 else "giam" if a < nen_tang["n5"] - 2 else "trung_tinh")

    # ---- Học lại trên toàn bộ dữ liệu, dự đoán phiên kế tiếp ----
    mh_cuoi = {}
    for k in TANG:
        hoc = D[D[k].notna()]
        mh_cuoi[k] = mo_hinh_pl().fit(hoc[COT], hoc[k])
    hq_cuoi = {}
    for k in ("n5", "n20"):
        hoc = D[D[k].notna()]
        hq_cuoi[k] = mo_hinh_hq().fit(hoc[COT], hoc["ret_" + k].clip(-0.5, 0.5))
    sai_so = {k: (np.mean([x["sai_so"] for x in v]) if v else None) for k, v in bt_hq.items()}

    X = pd.DataFrame([cuoi[m][COT] for m in ma_cp]).astype(float)
    kq_ma = []
    for i, m in enumerate(ma_cp):
        xi = X.iloc[[i]]
        row = dict(ma=m, ngay=cuoi[m]["ngay"].strftime("%Y-%m-%d"), gia=round(float(cuoi[m]["c"]), 2))
        for k in TANG:
            row["p" + k[1:]] = pct(mh_cuoi[k].predict_proba(xi)[0, 1])
        for k in ("n5", "n20"):
            row["r" + k[1:]] = pct(hq_cuoi[k].predict(xi)[0], 2)
        s = vsa_all[m].iloc[-1]
        row["vsa"] = [k for k in VSA_TEN if s[k] == 1]
        row["vsa5"] = [k for k in VSA_TEN if vsa_all[m][k].iloc[-5:].sum() > 0]
        row["rsi"] = round(float(cuoi[m]["rsi14"]) * 100, 1)
        row["tren_ema50"] = bool(cuoi[m]["ema50"] > 0)
        row["nhom"] = nhom.get(m, "Khác")
        row["nganh"] = nganh.get(m, "Khác")
        row["it_du_lieu"] = len(ds[m]) < 750          # dưới 3 năm dữ liệu: chỉ để tham khảo
        kq_ma.append(row)

    # ---- Cung – Cầu, thị trường chung, chiến lược, tài khoản ảo ----
    for m in ma_cp:
        P5[m][-1] = mh_cuoi["n5"].predict_proba(X.iloc[[ma_cp.index(m)]])[0, 1]
    do_rong = D.groupby("ngay")["do_rong_ema50"].first()
    den = cc.den_thi_truong(ds["VNINDEX"], do_rong, 2.0) if "VNINDEX" in ds else None
    xau_ngay = set(pd.to_datetime(den.ngay[den.diem <= -2])) if den is not None else set()
    PS = {K: {m: cc.phan_tich_ma(ds[m], K) for m in ma_cp} for K in K_DS}
    print(f"Phân tích cung-cầu xong ({time.time() - t0:.0f}s)")
    bang_cl = cc.backtest(PS, P5, xau_ngay, pd.Timestamp(nam_kt[0], 1, 1), K_DS, [None, 0.55, 0.60])
    hop_le = [r for r in bang_cl if r["n"] >= 30 and (r["lai_tb"] or 0) > 0]
    chon = max(hop_le, key=lambda r: r["tong_w"]) if hop_le else max(bang_cl, key=lambda r: r["lai_tb"] or -99)
    K, NG = chon["K"], chon["nguong"]
    print(f"Chiến lược chọn: K={K}, ngưỡng AI={NG}, {chon['n']} lệnh, lãi TB {chon['lai_tb']}%/lệnh ({time.time() - t0:.0f}s)")
    # Tài khoản ảo: SỔ CỐ ĐỊNH lưu ở ai_web/tk_ai_so.json, mỗi lần chạy chỉ ghi thêm phiên mới
    f_so = os.path.join(WEB, "tk_ai_so.json")
    try:
        so_tk = json.load(open(f_so, encoding="utf-8"))
    except Exception:
        so_tk = None
    if not so_tk:
        so_tk = cc.tk_tu_snapshot(cc.tai_khoan(PS[K], P5, xau_ngay, pd.Timestamp(nam_cuoi, 1, 1), NG))
    so_tk = cc.tk_ghi_tiep(so_tk, PS[K], P5, xau_ngay, NG)
    json.dump(so_tk, open(f_so, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    tk = cc.tk_hien_thi(so_tk)
    giu = {g["ma"] for g in tk["dang_giu"]}
    xau_nay = bool(den is not None and den.diem.iloc[-1] <= -2)
    for row in kq_ma:
        m = row["ma"]; P = PS[K][m]
        kn = cc.khuyen_nghi(P, len(P["c"]) - 1, P5[m][-1], NG, xau_nay)
        for x in ("vao", "sl", "t1", "t2"):
            if x in kn:
                kn[x] = round(float(kn[x]), 2)
        for x in ("vung", "cung_gan", "cau_gan"):
            if x in kn:
                kn[x] = [round(float(v), 2) for v in kn[x]]
        if m in giu:
            kn["dang_giu"] = True
        row.update(kn)
    thi_truong = None
    if den is not None:
        r = den.iloc[-1]
        thi_truong = dict(diem=int(r.diem), xu_ngay=int(r.xu_ngay), xu_tuan=int(r.xu_tuan), do_rong=pct(r.do_rong),
                          nhan="TỐT" if r.diem >= 2 else "XẤU" if r.diem <= -2 else "TRUNG TÍNH",
                          lich_su=dict(t=den.ngay.dt.strftime("%Y-%m-%d").tail(120).tolist(), d=den.diem.tail(120).astype(int).tolist()))
    chien_luoc = dict(bang=bang_cl, K=K, nguong=None if NG is None else NG * 100, tu=nam_kt[0], phi=cc.PHI_LENH)

    # ---- Ghi file cho web ----
    os.makedirs(os.path.join(WEB, "nen"), exist_ok=True)
    for m in list(ma_cp) + [x for x in ("VNINDEX", "VN30") if x in ds]:
        df = ds[m].iloc[-SO_NEN_BIEU_DO:]
        s = vsa(ds[m]).iloc[-SO_NEN_BIEU_DO:]
        out = dict(t=df.ngay.dt.strftime("%Y-%m-%d").tolist(), o=df.o.round(2).tolist(), h=df.h.round(2).tolist(),
                   l=df.l.round(2).tolist(), c=df.c.round(2).tolist(), v=df.v.astype(int).tolist(),
                   vsa=[[k for k in VSA_TEN if s.loc[j, k] == 1] for j in s.index])
        if m in ma_cp:
            P = PS[K][m]
            out["vung"] = cc.vung_bieu_do(P, len(P["c"]) - 1, SO_NEN_BIEU_DO)
            # Nến TUẦN (2 năm gần nhất) + vùng cung cầu tuần + Bắt Đáy khung tuần
            w = P["w"]; kw = max(0, len(w) - 104)
            ww = w.iloc[kw:]
            out["tuan"] = dict(t=ww.ngay.dt.strftime("%Y-%m-%d").tolist(), o=ww.o.round(2).tolist(), h=ww.h.round(2).tolist(),
                               l=ww.l.round(2).tolist(), c=ww.c.round(2).tolist(), v=ww.v.astype(int).tolist(),
                               vung=[dict(k="tuan", loai=z["loai"], duoi=round(z["duoi"], 2), tren=round(z["tren"], 2),
                                          tu=max(0, z["goc"] - kw), moi=cc.moi(z, len(w)))
                                     for z in cc.con_hieu_luc(P["vw"], len(w) - 1)[-10:]],
                               bd=bat_day_bieu_do(w, 104, tuan=True))
            bd = bat_day_bieu_do(ds[m], SO_NEN_BIEU_DO)
            if bd:
                out["bd"] = bd
                hang = next((r for r in kq_ma if r["ma"] == m), None)
                if hang is not None:
                    hang["bd"] = bd["tt"]
        json.dump(out, open(os.path.join(WEB, "nen", m + ".json"), "w"), separators=(",", ":"))

    now = datetime.now(VN)
    ket_qua = dict(cap_nhat=now.strftime("%H:%M %d/%m/%Y"), du_lieu_tu=D.ngay.min().strftime("%Y-%m-%d"),
                   du_lieu_den=D.ngay.max().strftime("%Y-%m-%d"), so_mau=int(len(D)), so_dac_trung=len(COT),
                   nam_kiem_tra=nam_kt, nguong_tin=NGUONG_TIN * 100, phi=PHI, nen_tang=nen_tang,
                   backtest=bt, backtest_hq=bt_hq, sai_so=sai_so, vsa_ten={k: v[0] for k, v in VSA_TEN.items()},
                   vsa=vsa_tk, ma=kq_ma, thi_truong=thi_truong, chien_luoc=chien_luoc, tai_khoan=tk, nhom=sorted(set(r['nhom'] for r in kq_ma)),
                   nganh=sorted(set(r['nganh'] for r in kq_ma)))
    json.dump(ket_qua, open(os.path.join(WEB, "ket_qua.json"), "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
    ghi_md(ket_qua)
    print(f"Xong sau {time.time() - t0:.0f} giây.")


def so(x, dv="%"):
    return "–" if x is None else (f"{x:,.2f}".rstrip("0").rstrip(".").replace(".", ",") + dv)


def nghin(x):
    return f"{x:,}".replace(",", ".")


def ghi_md(k):
    ten_tang = {"n1": "Nến kế tiếp (1 phiên)", "n5": "Xu hướng ngắn (5 phiên)", "n20": "Xu hướng dài (20 phiên)"}
    d = [f"# Kết quả kiểm tra AI dự đoán nến\n",
         f"Cập nhật {k['cap_nhat']} · dữ liệu ngày {k['du_lieu_tu']} → {k['du_lieu_den']} · {nghin(k['so_mau'])} mẫu · {k['so_dac_trung']} đặc trưng.\n",
         "**Cách kiểm tra:** cuốn chiếu (walk-forward) — học đến hết năm trước, đoán năm sau, AI không được nhìn trước tương lai.\n",
         f"**Cách đọc:** *Đúng* = % đoán đúng hướng. *Đoán bừa* = nếu luôn đoán theo phía xảy ra nhiều hơn trong năm đó. "
         f"AI chỉ có giá trị khi *Đúng* cao hơn *Đoán bừa*. *Khi tự tin* = chỉ tính lúc xác suất ≥ {k['nguong_tin']:.0f}% hoặc ≤ {100 - k['nguong_tin']:.0f}%. "
         f"*Lãi khi mua* = lãi trung bình mỗi lần mua khi AI báo tăng ≥ {k['nguong_tin']:.0f}% (đã trừ phí {so(k['phi'])}), so với *Mua mọi lúc*.\n"]
    for key, rows in k["backtest"].items():
        d.append(f"\n## {ten_tang[key]}\n")
        d.append("| Năm | Số mẫu | Đúng | Đoán bừa | Khi tự tin (số lần) | Đúng khi tự tin | Lãi khi mua | Mua mọi lúc |")
        d.append("|---|---:|---:|---:|---:|---:|---:|---:|")
        for r in rows:
            d.append(f"| {r['nam']} | {nghin(r['n'])} | **{so(r['dung'])}** | {so(r['doan_bua'])} | {nghin(r['n_tin'])} | {so(r['dung_tin'])} | {so(r['lai_mua'])} | {so(r['lai_tb'])} |")
    d.append("\n## Dự đoán mức % thay đổi\n")
    d.append("| Tầng | Năm | Sai số TB của AI | Sai số nếu đoán 0% | Đúng hướng |")
    d.append("|---|---|---:|---:|---:|")
    for key, rows in k["backtest_hq"].items():
        for r in rows:
            d.append(f"| {ten_tang[key]} | {r['nam']} | {so(r['sai_so'])} | {so(r['sai_so_doan_0'])} | {so(r['dung_huong'])} |")
    d.append("\n## Tín hiệu VSA: sau khi xuất hiện, giá đi đâu?\n")
    d.append(f"Mốc so sánh: mọi phiên bất kỳ, 5 phiên sau giá tăng {so(k['nen_tang']['n5'])} số lần; 20 phiên sau tăng {so(k['nen_tang']['n20'])}.\n")
    d.append("| Tín hiệu | Lý thuyết | Thực tế | Số lần | Tăng sau 5 phiên | Lãi TB 5 phiên | Tăng sau 20 phiên | Lãi TB 20 phiên |")
    d.append("|---|---|---|---:|---:|---:|---:|---:|")
    for r in k["vsa"]:
        tt = {"tang": "Tăng", "giam": "Giảm", "trung_tinh": "Không rõ"}.get(r.get("thuc_te"), "Ít mẫu")
        d.append(f"| {r['ten']} | {'Tăng' if r['ky_vong'] == 'tang' else 'Giảm'} | {tt} | {nghin(r['n5']['so_lan'])} | {so(r['n5']['ti_le_tang'])} | "
                 f"{so(r['n5']['lai_tb'])} | {so(r['n20']['ti_le_tang'])} | {so(r['n20']['lai_tb'])} |")
    cl = k.get("chien_luoc")
    if cl:
        d.append(f"\n## Chiến lược Cung – Cầu + cấu trúc tuần/ngày (backtest từ {cl['tu']}, đã trừ phí {so(cl['phi'])})\n")
        d.append(f"Đang dùng: **K = {cl['K']} ATR**, lọc AI: **{'không' if cl['nguong'] is None else 'xác suất 5 phiên ≥ ' + so(cl['nguong'])}**. "
                 "*Lãi TB có giảm tỷ trọng* = khi thị trường XẤU chỉ tính 1/3 vị thế.\n")
        d.append("| K (ATR) | Lọc AI | Số lệnh | Tỷ lệ thắng | Lãi TB/lệnh | Lãi TB có giảm tỷ trọng | Tổng (có giảm tỷ trọng) | Hệ số LN |")
        d.append("|---:|---|---:|---:|---:|---:|---:|---:|")
        for r in cl["bang"]:
            d.append(f"| {r['K']} | {'Không' if r['nguong'] is None else '≥ ' + so(r['nguong'] * 100)} | {nghin(r['n'])} | {so(r['thang'])} | "
                     f"**{so(r['lai_tb'])}** | {so(r['lai_tb_w'])} | {so(r['tong_w'])} | {so(r['he_so'], '')} |")
    tk = k.get("tai_khoan")
    if tk and tk["nav"]:
        nav = tk["nav"][-1][1]
        d.append(f"\n## Tài khoản ảo AI (từ {tk['tu']}, vốn {nghin(int(tk['von']))} đ)\n")
        d.append(f"Tài sản hiện tại: **{nghin(nav)} đ** ({so((nav / tk['von'] - 1) * 100)}), {tk['so_lenh']} lượt bán, đang giữ {len(tk['dang_giu'])} mã.\n")
    d.append("\n*Đây là công cụ học tập, không phải khuyến nghị đầu tư.*\n")
    open(os.path.join(ROOT, "KET_QUA_AI.md"), "w", encoding="utf-8").write("\n".join(d))


if __name__ == "__main__":
    main()
