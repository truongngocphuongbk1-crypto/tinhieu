# -*- coding: utf-8 -*-
"""
BACKTEST "SUPERTREND NÂNG CAO" (khung ngày) trên 10 năm dữ liệu data/ngay.

Ý tưởng (theo mô tả của người dùng):
  1. Giá vượt SuperTrend (10, 3) -> vào PHA TĂNG -> đưa mã vào danh sách CHỜ MUA.
  2. Giá điều chỉnh về VÙNG MUA: từ khoảng giữa (giữa đỉnh của pha tăng và đường SuperTrend) xuống tới
     đường SuperTrend, đóng cửa vẫn trên SuperTrend.
  3. ĐIỂM MUA 1: trong vùng mua xuất hiện 1 trong 3 nến:
       - Siết biên độ: biên độ nến < 60% biên độ trung bình 20 phiên
       - Test cung   : thủng đáy phiên trước nhưng đóng cửa nửa trên, khối lượng thấp hơn 2 phiên trước và < TB 20
       - Rút chân    : râu dưới >= 2 lần thân và >= 50% biên độ, đóng cửa ở 40% trên của nến
  4. ĐIỂM MUA 2: sau khi giá vào vùng mua, nến tăng đóng cửa VƯỢT ĐỈNH VÙNG TÍCH LŨY (đỉnh cao nhất
     của các nến từ lúc vào vùng mua, tối đa 8 nến) — vùng tích lũy phải hẹp (<= 2,5 ATR).
Giả định: mua/bán ở giá đóng cửa, chạm mục tiêu bán tại mục tiêu, phí + thuế 0,4%/lệnh, T+2,
mỗi mã chỉ giữ 1 lệnh mỗi loại điểm mua. So sánh với chiến lược SuperTrend gốc của bot (mua khi đảo lên).

Chạy: python ai/backtest_st_nc.py   -> KET_QUA_ST_NANG_CAO.md và ai_web/st_nc_bt.json
"""
import glob, json, os, sys, time
from collections import defaultdict

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.dont_write_bytecode = True
import bot  # noqa: E402

PHI = 0.4
T_MIN = 2
GIU_TOI_DA = 120
CHI_SO = {"VNINDEX", "VN30"}


def doc(ma):
    t, o, h, l, c, v = [], [], [], [], [], []
    for i, dong in enumerate(open(os.path.join(ROOT, "data", "ngay", ma + ".csv"), encoding="utf-8")):
        if i == 0:
            continue
        x = dong.strip().split(",")
        t.append(x[0]); o.append(float(x[1])); h.append(float(x[2])); l.append(float(x[3])); c.append(float(x[4])); v.append(float(x[5]))
    return dict(t=t, o=o, h=h, l=l, c=c, v=v)


def chuan_bi(d):
    o, h, l, c, v = (np.array(d[k], float) for k in "ohlcv")
    st, up = bot.supertrend(list(h), list(l), list(c), 10, 3.0)
    st = np.array([np.nan if x is None else x for x in st]); up = np.array([-1 if x is None else x for x in up])
    atr = np.array([np.nan if x is None else x for x in bot.rma(bot.true_range(list(h), list(l), list(c)), 14)])
    rg = h - l
    rg20 = np.convolve(rg, np.ones(20) / 20, "full")[:len(rg)]; rg20[:19] = np.nan
    v20 = np.convolve(v, np.ones(20) / 20, "full")[:len(v)]; v20[:19] = np.nan
    mo = bot.loc_mua_ngay(d, {})
    return dict(o=o, h=h, l=l, c=c, v=v, st=st, up=up, atr=atr, rg20=rg20, v20=v20, mo=mo, t=d["t"])


def mau_nen(P, i):
    """Các mẫu nến điểm mua 1 tại phiên i (trả về danh sách tên)."""
    o, h, l, c, v = P["o"][i], P["h"][i], P["l"][i], P["c"][i], P["v"][i]
    rg = h - l
    if rg <= 0 or np.isnan(P["rg20"][i]) or np.isnan(P["v20"][i]):
        return []
    cp = (c - l) / rg
    than = abs(c - o)
    rau_duoi = min(o, c) - l
    kq = []
    if rg < 0.6 * P["rg20"][i]:
        kq.append("siet")
    if l < P["l"][i - 1] and cp >= 0.5 and v < P["v"][i - 1] and v < P["v"][i - 2] and v < P["v20"][i]:
        kq.append("test")
    if rau_duoi >= 2 * max(than, 1e-9) and rau_duoi >= 0.5 * rg and cp >= 0.6:
        kq.append("rut_chan")
    return kq


def tin_hieu(P, z=0.5, loai_ok=("siet", "test", "rut_chan"), cua_so=10, hop=8):
    """Trả về danh sách điểm mua (i, 'P1'|'P2', loại nến, mức cắt lỗ) và danh sách phiên vào trạng thái CHỜ MUA."""
    h, l, c, o, st, up, atr = P["h"], P["l"], P["c"], P["o"], P["st"], P["up"], P["atr"]
    n = len(c)
    ev, cho = [], []
    pha = False
    for i in range(2, n):
        if up[i] == 1 and up[i - 1] == 0:
            pha = True; k = i; dinh = h[i]; vao_vung = None; da_p1 = da_p2 = False
            cho.append(i)
            continue
        if up[i] != 1:
            pha = False
            continue
        if not pha or np.isnan(atr[i]):
            continue
        dinh_truoc = dinh
        if h[i] > dinh:                               # đỉnh mới -> chân sóng mới, cho phép điểm mua lại
            dinh = h[i]
            if vao_vung is not None and c[i] > dinh_truoc:
                vao_vung = None; da_p1 = da_p2 = False
        if dinh_truoc - st[i] < atr[i]:               # pha tăng chưa đủ xa để có nhịp điều chỉnh
            continue
        giua = st[i] + z * (dinh_truoc - st[i])
        trong_vung = l[i] <= giua and c[i] > st[i]
        if trong_vung and vao_vung is None:
            vao_vung = i
        if vao_vung is None or i - vao_vung > cua_so:
            continue
        if not da_p1 and trong_vung:
            m = [x for x in mau_nen(P, i) if x in loai_ok]
            if m:
                sl = min(l[i], st[i]) * 0.995
                ev.append((i, "P1", m[0], sl)); da_p1 = True
        if not da_p2 and i - vao_vung >= 2:
            j0 = max(vao_vung, i - hop)
            dinh_hop, day_hop = h[j0:i].max(), l[j0:i].min()
            if c[i] > dinh_hop and c[i] > o[i] and dinh_hop - day_hop <= 2.5 * atr[i] and c[i] > st[i]:
                sl = max(min(day_hop, st[i]) * 0.995, 0)
                ev.append((i, "P2", "vuot_hop", sl)); da_p2 = True
    return ev, cho


def mo_phong(P, i, sl, kieu):
    """Diễn biến 1 lệnh mua ở giá đóng cửa phiên i. Trả về (% lãi trước phí, số phiên, lý do) hoặc None nếu chưa đóng."""
    o, h, c, up, st = P["o"], P["h"], P["c"], P["up"], P["st"]
    vao = c[i]; R = vao - sl
    if R <= 0 or R / vao > 0.15:
        return None
    con, ban, cat = 1.0, 0.0, sl
    if kieu == "st":
        t1 = t2 = None
    elif kieu == "2R+st":
        t1, t2 = vao + 2 * R, None
    elif kieu == "1.5R/3R":
        t1, t2 = vao + 1.5 * R, vao + 3 * R
    elif kieu == "2R/4R":
        t1, t2 = vao + 2 * R, vao + 4 * R
    for k in range(i + 1, min(len(c), i + GIU_TOI_DA + 1)):
        if k - i < T_MIN:
            continue
        if t1 and con == 1.0 and h[k] >= t1:
            ban += 0.5 * (max(t1, o[k]) / vao - 1); con = 0.5; cat = max(cat, vao)
        if t2 and con > 0 and h[k] >= t2:
            ban += con * (max(t2, o[k]) / vao - 1); return ban * 100, k - i, "Mục tiêu 2"
        if kieu == "st" or (kieu == "2R+st" and con < 1):
            if up[k] == 0:
                return (ban + con * (c[k] / vao - 1)) * 100, k - i, "SuperTrend đảo xuống"
        if c[k] < cat or up[k] == 0:
            return (ban + con * (c[k] / vao - 1)) * 100, k - i, "Cắt lỗ" if c[k] < cat else "SuperTrend đảo xuống"
        if k - i >= GIU_TOI_DA:
            return (ban + con * (c[k] / vao - 1)) * 100, k - i, "Quá hạn"
    return None


def thong_ke(ds):
    if not ds:
        return None
    a = np.array([x[0] - PHI for x in ds])
    thang, thua = a[a > 0], a[a <= 0]
    nam = defaultdict(list)
    for x in ds:
        nam[x[2][:4]].append(x[0] - PHI)
    ph = np.mean([x[1] for x in ds])
    return dict(n=len(a), thang=round(float((a > 0).mean() * 100), 1), tb=round(float(a.mean()), 2),
                tb_thang=round(float(thang.mean()), 2) if len(thang) else None, tb_thua=round(float(thua.mean()), 2) if len(thua) else None,
                he_so=round(float(thang.sum() / -thua.sum()), 2) if thua.sum() < 0 else None, phien=round(float(ph), 1),
                hq=round(float(a.mean() / ph), 3) if ph else None,
                nam_lo=sum(1 for v in nam.values() if np.mean(v) < 0), so_nam=len(nam),
                theo_nam={y: dict(n=len(v), tb=round(float(np.mean(v)), 2), thang=round(float(np.mean(np.array(v) > 0) * 100), 1))
                          for y, v in sorted(nam.items())})


def chay(PS, z, loai_ok, kieu, diem):
    out = []
    for m, P in PS.items():
        ev, _ = tin_hieu(P, z, loai_ok)
        het = -1
        for i, d_, lo_, sl in ev:
            if d_ not in diem or i <= het or (P["mo"] is not None and not P["mo"][i]):
                continue
            r = mo_phong(P, i, sl, kieu)
            if r is None:
                continue
            out.append((r[0], r[1], P["t"][i], lo_, d_)); het = i + r[1]
    return out


def main():
    t0 = time.time()
    ds = [os.path.basename(f)[:-4] for f in sorted(glob.glob(os.path.join(ROOT, "data", "ngay", "*.csv")))]
    ds = [m for m in ds if m not in CHI_SO and not m.startswith("_")]
    PS, goc = {}, []
    for m in ds:
        d = doc(m)
        if len(d["c"]) < 120:
            continue
        PS[m] = chuan_bi(d)
        for x in bot.chay_supertrend(d, PS[m]["mo"])["lenh"]:
            goc.append((x["lai"], x["phien"], x["ngay_mua"], "dao_len", "ST"))
    print(f"{len(PS)} mã ({time.time() - t0:.0f}s)")
    bang = [dict(ten="SuperTrend gốc (mua khi đảo lên, bán khi đảo xuống)", z=None, kieu="st", diem="ST", **thong_ke(goc))]
    for z in (0.5, 0.35):
        for kieu in ("st", "2R+st", "1.5R/3R", "2R/4R"):
            for diem in (("P1",), ("P2",), ("P1", "P2")):
                tk = thong_ke(chay(PS, z, ("siet", "test", "rut_chan"), kieu, diem))
                if tk:
                    bang.append(dict(ten=f"Điểm {' + '.join(x[1] for x in diem)} · vùng {int(z * 100)}% · {kieu}", z=z, kieu=kieu, diem="+".join(diem), **tk))
        print(f"  xong vùng {z} ({time.time() - t0:.0f}s)")
    # Hiệu quả từng loại nến ở điểm mua 1 (vùng 50%, thoát 2R+st)
    loai = {}
    for lo_ in ("siet", "test", "rut_chan"):
        loai[lo_] = thong_ke(chay(PS, 0.5, (lo_,), "2R+st", ("P1",)))
    # Bản ĐANG CHẠY TRONG BOT (hàm chay_st_nc của bot.py): điểm 1 = rút chân/test chạm SuperTrend, điểm 2 = vượt hộp
    bot_ds = []
    for m in PS:
        d = doc(m)
        for x in bot.chay_st_nc(d, PS[m]["mo"])["lenh"]:
            bot_ds.append((x["lai"], x["phien"], x["ngay_mua"], "bot", "BOT"))
    chon = dict(ten="Bản trong bot: điểm 1 (rút chân / test chạm SuperTrend) + điểm 2 (vượt hộp tích lũy)", z=0.5, kieu="st", diem="BOT", **thong_ke(bot_ds))
    bang.append(chon)
    # số mã đang ở trạng thái CHỜ MUA / có điểm mua hôm nay
    kq = dict(cap_nhat=time.strftime("%d/%m/%Y"), so_ma=len(PS), goc=bang[0], chon=chon, bang=bang, loai=loai)
    json.dump(kq, open(os.path.join(ROOT, "ai_web", "st_nc_bt.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    ghi_md(kq)
    print(f"Xong sau {time.time() - t0:.0f}s")


def so(x, dv="%"):
    return "–" if x is None else f"{x:,.2f}".rstrip("0").rstrip(".").replace(".", ",") + dv


def so3(x):
    return "–" if x is None else f"{x:.3f}".replace(".", ",") + "%"


def ghi_md(k):
    g, c = k["goc"], k["chon"]
    d = ["# Backtest SuperTrend nâng cao (khung ngày)\n",
         f"Cập nhật {k['cap_nhat']} · {k['so_ma']} mã · 10 năm · phí + thuế {so(PHI)}/lệnh · T+2 · mua/bán ở giá đóng cửa.\n",
         "## So với SuperTrend gốc\n", "| | SuperTrend gốc | SuperTrend nâng cao (bản trong bot) |", "|---|---|---|",
         f"| Phương án | mua khi đảo lên, bán khi đảo xuống | {c['ten']} |",
         f"| Số lệnh | {g['n']} | {c['n']} |", f"| Tỷ lệ thắng | {so(g['thang'])} | **{so(c['thang'])}** |",
         f"| Lãi TB / lệnh | {so(g['tb'])} | **{so(c['tb'])}** |",
         f"| Lãi TB lệnh thắng / lỗ TB lệnh thua | {so(g['tb_thang'])} / {so(g['tb_thua'])} | {so(c['tb_thang'])} / {so(c['tb_thua'])} |",
         f"| Hệ số lợi nhuận | {so(g['he_so'], '')} | {so(c['he_so'], '')} |", f"| Giữ TB (phiên) | {so(g['phien'], '')} | {so(c['phien'], '')} |",
         f"| Lãi mỗi phiên giữ hàng | {so3(g['hq'])} | **{so3(c['hq'])}** |", f"| Số năm lỗ | {g['nam_lo']}/{g['so_nam']} | {c['nam_lo']}/{c['so_nam']} |",
         "\n## Tất cả phương án\n", "| Phương án | Lệnh | Thắng | Lãi TB | Giữ TB | Lãi/phiên | Hệ số LN | Năm lỗ |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in sorted(k["bang"], key=lambda r: -(r["hq"] or -9)):
        d.append(f"| {r['ten']} | {r['n']} | {so(r['thang'])} | {so(r['tb'])} | {so(r['phien'], '')} | {so3(r['hq'])} | {so(r['he_so'], '')} | {r['nam_lo']}/{r['so_nam']} |")
    d.append("\n## Từng loại nến ở điểm mua 1 (vùng 50%, chốt 1/2 ở 2R, phần còn lại theo SuperTrend)\n")
    d.append("| Loại nến | Lệnh | Thắng | Lãi TB | Hệ số LN |"); d.append("|---|---:|---:|---:|---:|")
    ten = {"siet": "Siết biên độ", "test": "Test cung", "rut_chan": "Rút chân"}
    for lo_, r in k["loai"].items():
        if r:
            d.append(f"| {ten[lo_]} | {r['n']} | {so(r['thang'])} | {so(r['tb'])} | {so(r['he_so'], '')} |")
    d.append("\n## Theo năm – bản trong bot\n"); d.append("| Năm | Lệnh | Thắng | Lãi TB |"); d.append("|---|---:|---:|---:|")
    for y, v in c["theo_nam"].items():
        d.append(f"| {y} | {v['n']} | {so(v['thang'])} | {so(v['tb'])} |")
    d.append("\n*Kết quả quá khứ không đảm bảo tương lai.*\n")
    open(os.path.join(ROOT, "KET_QUA_ST_NANG_CAO.md"), "w", encoding="utf-8").write("\n".join(d))


if __name__ == "__main__":
    main()
