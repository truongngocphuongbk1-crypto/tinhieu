# -*- coding: utf-8 -*-
"""
BACKTEST CHIẾN LƯỢC BẮT ĐÁY (khung ngày) trên 10 năm dữ liệu của data/ngay (do robot AI tải).

Dùng ĐÚNG hàm bat_day() của bot.py (kênh EMA50 ± 2,5 x ATR50, RSI, chấm cam, tam giác),
chỉ thay đổi cách đặt Target (TP) và Cắt lỗ (SL) để so sánh.

Giả định giống backtest.py: mua/bán ở giá đóng cửa phiên có tín hiệu, chạm Target bán tại Target
(mở cửa đã vượt thì bán giá mở cửa), phí + thuế 0,4%/lệnh, T+2, chỉ tính lệnh đã đóng.

Chạy:  python ai/backtest_bat_day.py      -> ghi KET_QUA_BAT_DAY.md và ai_web/bat_day_bt.json
"""
import copy, glob, json, os, sys, time
from collections import defaultdict

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.dont_write_bytecode = True
import bot  # noqa: E402

PHI = 0.4
CHI_SO = {"VNINDEX", "VN30"}

# ----- Các phương án đem ra so sánh -----
TP_DS = [
    ("Kênh: giữa / dải trên", dict(kieu="kenh")),
    ("R 1 / 2", dict(kieu="r", t1_r=1, t2_r=2, t1_min=0, t2_min=0, theo_kenh=False)),
    ("R 1,5 / 3", dict(kieu="r", t1_r=1.5, t2_r=3, t1_min=0, t2_min=0, theo_kenh=False)),
    ("R 2 / 4 (sàn 5/10%) – đang dùng", dict(kieu="r", t1_r=2, t2_r=4, t1_min=5, t2_min=10)),
    ("R 3 / 6", dict(kieu="r", t1_r=3, t2_r=6, t1_min=0, t2_min=0, theo_kenh=False)),
    ("ATR 1 / 2", dict(kieu="atr", t1_atr=1, t2_atr=2, t1_min=0, t2_min=0, theo_kenh=False)),
    ("ATR 2 / 4", dict(kieu="atr", t1_atr=2, t2_atr=4, t1_min=0, t2_min=0, theo_kenh=False)),
    ("ATR 3 / 6", dict(kieu="atr", t1_atr=3, t2_atr=6, t1_min=0, t2_min=0, theo_kenh=False)),
    ("Cố định 5% / 10%", dict(kieu="r", t1_r=0, t2_r=0, t1_min=5, t2_min=10, theo_kenh=False)),
    ("Cố định 8% / 15%", dict(kieu="r", t1_r=0, t2_r=0, t1_min=8, t2_min=15, theo_kenh=False)),
    ("Cố định 10% / 20%", dict(kieu="r", t1_r=0, t2_r=0, t1_min=10, t2_min=20, theo_kenh=False)),
]
SL_DS = [5, 7, 10, 15, 100]          # cắt lỗ cứng tối đa (%); 100 = chỉ theo đáy vùng cảnh báo


def doc(ma):
    t, o, h, l, c, v = [], [], [], [], [], []
    for i, dong in enumerate(open(os.path.join(ROOT, "data", "ngay", ma + ".csv"), encoding="utf-8")):
        if i == 0:
            continue
        x = dong.strip().split(",")
        t.append(x[0]); o.append(float(x[1])); h.append(float(x[2])); l.append(float(x[3])); c.append(float(x[4])); v.append(float(x[5]))
    return dict(t=t, o=o, h=h, l=l, c=c, v=v)


def thong_ke(lenh):
    if not lenh:
        return None
    a = np.array([x["lai"] - PHI for x in lenh])
    thang, thua = a[a > 0], a[a <= 0]
    nam = defaultdict(list)
    for x in lenh:
        nam[x["ngay_mua"][:4]].append(x["lai"] - PHI)
    return dict(n=len(a), thang=round(float((a > 0).mean() * 100), 1), tb=round(float(a.mean()), 2),
                tb_thang=round(float(thang.mean()), 2) if len(thang) else None,
                tb_thua=round(float(thua.mean()), 2) if len(thua) else None,
                he_so=round(float(thang.sum() / -thua.sum()), 2) if thua.sum() < 0 else None,
                phien=round(float(np.mean([x["phien"] for x in lenh])), 1),
                nam_lo=sum(1 for v in nam.values() if np.mean(v) < 0), so_nam=len(nam),
                theo_nam={y: dict(n=len(v), tb=round(float(np.mean(v)), 2), thang=round(float(np.mean(np.array(v) > 0) * 100), 1))
                          for y, v in sorted(nam.items())})


def chay(data, tp, sl, qua_han):
    T = copy.deepcopy(bot.TARGET); T.update(tp)
    bot.LOC["lo_toi_da"] = sl
    bot.BAT_DAY["qua_han"] = qua_han
    lenh = []
    for m, (d, ok, atr) in data.items():
        r = bot.bat_day(d, ok, atr, T)
        for x in r["lenh"]:
            x["ma"] = m
        lenh += r["lenh"]
    return lenh


def mfe_mae(data, lenh_goc):
    """Sau khi MUA: trong 20 phiên giá lên cao nhất bao nhiêu % (MFE) và xuống thấp nhất bao nhiêu % (MAE)."""
    out = []
    for x in lenh_goc:
        d = data[x["ma"]][0]
        i = d["t"].index(x["ngay_mua"])
        h = d["h"][i + 1:i + 21]; l = d["l"][i + 1:i + 21]
        if len(h) < 20:
            continue
        out.append(((max(h) / x["vao"] - 1) * 100, (min(l) / x["vao"] - 1) * 100))
    return np.array(out)


def main():
    t0 = time.time()
    goc_loc, goc_bd = dict(bot.LOC), dict(bot.BAT_DAY)
    ds = [os.path.basename(f)[:-4] for f in sorted(glob.glob(os.path.join(ROOT, "data", "ngay", "*.csv")))]
    ds = [m for m in ds if m not in CHI_SO and not m.startswith("_")]
    data = {}
    for m in ds:
        d = doc(m)
        if len(d["c"]) < 120:
            continue
        data[m] = (d, bot.loc_mua_ngay(d, {}), bot.atr_ngay(d))
    print(f"{len(data)} mã, {sum(len(v[0]['c']) for v in data.values()):,} nến ngày")

    bang = []
    for qh in (0, 20):
        for ten, tp in TP_DS:
            for sl in SL_DS:
                tk = thong_ke(chay(data, tp, sl, qh))
                if tk:
                    bang.append(dict(tp=ten, sl=sl, qua_han=qh, **tk))
        print(f"  xong quá hạn={qh} ({time.time() - t0:.0f}s)")
    bot.LOC.update(goc_loc); bot.BAT_DAY.update(goc_bd)

    hien_tai = next(r for r in bang if r["tp"].endswith("đang dùng") and r["sl"] == goc_loc["lo_toi_da"] and r["qua_han"] == goc_bd["qua_han"])
    # Chọn: đủ lệnh, không quá nhiều năm lỗ, lãi TB/lệnh cao nhất
    hop_le = [r for r in bang if r["n"] >= 300 and r["nam_lo"] <= max(2, r["so_nam"] // 4)]
    for r in bang:
        r["hq"] = round(r["tb"] / r["phien"], 3) if r["phien"] else None   # lãi TB mỗi phiên giữ hàng
    # Xếp theo hiệu quả đồng vốn: lãi mỗi PHIÊN giữ hàng (giữ càng lâu càng chiếm vốn)
    tot = sorted(hop_le, key=lambda r: -(r["hq"] or -9))[:10]
    # Các phương án gần bằng nhau (lãi/phiên chênh < 0,005%) thì chọn phương án lãi/lệnh cao nhất
    chon = max([r for r in tot if r["hq"] >= tot[0]["hq"] - 0.005], key=lambda r: r["tb"])

    # MFE / MAE của tín hiệu MUA (không phụ thuộc TP/SL)
    lenh0 = chay(data, dict(kieu="kenh"), 100, 0)
    bot.LOC.update(goc_loc); bot.BAT_DAY.update(goc_bd)
    mm = mfe_mae(data, lenh0)
    pmf = {p: round(float(np.percentile(mm[:, 0], p)), 1) for p in (25, 50, 75)}
    pma = {p: round(float(np.percentile(mm[:, 1], p)), 1) for p in (25, 50, 75)}
    cham = {k: round(float((mm[:, 0] >= k).mean() * 100), 1) for k in (3, 5, 8, 10, 15, 20)}
    thung = {k: round(float((mm[:, 1] <= -k).mean() * 100), 1) for k in (3, 5, 7, 10, 15)}

    kq = dict(cap_nhat=time.strftime("%d/%m/%Y"), so_ma=len(data), tu=min(v[0]["t"][0] for v in data.values()),
              hien_tai=hien_tai, chon=chon, top=tot, bang=bang,
              mfe=dict(n=len(mm), mfe=pmf, mae=pma, cham=cham, thung=thung))
    os.makedirs(os.path.join(ROOT, "ai_web"), exist_ok=True)
    json.dump(kq, open(os.path.join(ROOT, "ai_web", "bat_day_bt.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    ghi_md(kq)
    print(f"Xong sau {time.time() - t0:.0f}s. Đang dùng: {hien_tai['tb']}%/lệnh, thắng {hien_tai['thang']}%. "
          f"Tốt nhất: {chon['tp']} · SL {chon['sl']}% · quá hạn {chon['qua_han']} -> {chon['tb']}%/lệnh, thắng {chon['thang']}%")


def so(x, dv="%"):
    return "–" if x is None else f"{x:,.2f}".rstrip("0").rstrip(".").replace(".", ",") + dv


def so3(x):
    return "–" if x is None else f"{x:.3f}".replace(".", ",") + "%"


def ghi_md(k):
    h = k["hien_tai"]; c = k["chon"]; m = k["mfe"]
    sl_txt = lambda s: "chỉ đáy vùng" if s >= 100 else f"{s}%"
    d = [f"# Backtest chiến lược Bắt Đáy (khung ngày)\n",
         f"Cập nhật {k['cap_nhat']} · {k['so_ma']} mã · dữ liệu từ {k['tu']} · phí + thuế {so(PHI)}/lệnh · T+2 · dùng đúng hàm `bat_day()` của bot.\n",
         "## Kết quả chính\n",
         "| | Đang dùng | Đề xuất |", "|---|---|---|",
         f"| Target (TP) | {h['tp']} | **{c['tp']}** |",
         f"| Cắt lỗ tối đa (SL) | {sl_txt(h['sl'])} | **{sl_txt(c['sl'])}** |",
         f"| Quá hạn chưa tới T1 | {h['qua_han'] or 'tắt'} | **{c['qua_han'] or 'tắt'}** |",
         f"| Số lệnh | {h['n']:,} | {c['n']:,} |".replace(",", "."),
         f"| Tỷ lệ thắng | {so(h['thang'])} | **{so(c['thang'])}** |",
         f"| Lãi TB / lệnh | {so(h['tb'])} | **{so(c['tb'])}** |",
         f"| Lãi TB lệnh thắng / lỗ TB lệnh thua | {so(h['tb_thang'])} / {so(h['tb_thua'])} | {so(c['tb_thang'])} / {so(c['tb_thua'])} |",
         f"| Hệ số lợi nhuận | {so(h['he_so'], '')} | {so(c['he_so'], '')} |",
         f"| Giữ TB (phiên) | {so(h['phien'], '')} | {so(c['phien'], '')} |",
         f"| Lãi TB mỗi phiên giữ hàng | {so3(h['hq'])} | **{so3(c['hq'])}** |",
         f"| Số năm lỗ | {h['nam_lo']}/{h['so_nam']} | {c['nam_lo']}/{c['so_nam']} |",
         "\n## Sau tín hiệu MUA, giá thường đi bao xa? (20 phiên, " + f"{m['n']:,} lần)\n".replace(",", "."),
         "| Giá từng lên ít nhất | " + " | ".join(f"+{x}%" for x in m["cham"]) + " |",
         "|---|" + "---:|" * len(m["cham"]),
         "| Tỷ lệ lệnh | " + " | ".join(so(v) for v in m["cham"].values()) + " |",
         "",
         "| Giá từng xuống ít nhất | " + " | ".join(f"−{x}%" for x in m["thung"]) + " |",
         "|---|" + "---:|" * len(m["thung"]),
         "| Tỷ lệ lệnh | " + " | ".join(so(v) for v in m["thung"].values()) + " |",
         f"\nTrung vị: giá lên cao nhất **+{so(m['mfe'][50])}**, xuống thấp nhất **{so(m['mae'][50])}** trong 20 phiên.\n",
         "## 10 phương án hiệu quả nhất (xếp theo lãi mỗi phiên giữ hàng; ≥ 300 lệnh, ít năm lỗ)\n",
         "| TP | SL | Quá hạn | Lệnh | Thắng | Lãi TB/lệnh | Giữ TB | Lãi/phiên | Hệ số LN | Năm lỗ |", "|---|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in k["top"]:
        d.append(f"| {r['tp']} | {sl_txt(r['sl'])} | {r['qua_han'] or 'tắt'} | {r['n']} | {so(r['thang'])} | {so(r['tb'])} | {so(r['phien'], '')} | **{so3(r['hq'])}** | {so(r['he_so'], '')} | {r['nam_lo']}/{r['so_nam']} |")
    d.append("\n## Theo năm – phương án đề xuất\n")
    d.append("| Năm | Lệnh | Thắng | Lãi TB |"); d.append("|---|---:|---:|---:|")
    for y, v in c["theo_nam"].items():
        d.append(f"| {y} | {v['n']} | {so(v['thang'])} | {so(v['tb'])} |")
    d.append("\n*Kết quả quá khứ không đảm bảo tương lai. Đây là công cụ học tập.*\n")
    open(os.path.join(ROOT, "KET_QUA_BAT_DAY.md"), "w", encoding="utf-8").write("\n".join(d))


if __name__ == "__main__":
    main()
