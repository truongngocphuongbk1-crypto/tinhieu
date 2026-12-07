# -*- coding: utf-8 -*-
"""
ROBOT TẢI DỮ LIỆU NẾN NGÀY cho AI.

- Đọc danh sách mã ở file ai/danh-sach-ma.txt
- Lần đầu: tải khoảng SO_NAM năm lịch sử cho mỗi mã.
- Các lần sau: chỉ tải thêm các phiên mới rồi gộp vào file cũ (lấy 1 lần, dùng nhiều lần).
- Lưu mỗi mã thành 1 file: data/ngay/<MÃ>.csv  (cột: ngay,mo,cao,thap,dong,kl)
  Giá cổ phiếu tính theo NGHÌN đồng (giống bot chính).

Chạy trên máy:   python ai/tai_du_lieu.py
"""
import csv, json, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

SO_NAM = 10                 # số năm lịch sử tải lần đầu
TAI_LAI_NGAY = 15           # mỗi lần cập nhật, tải lại 15 ngày gần nhất để sửa phiên chưa chốt
CHI_SO = {"VNINDEX", "VN30", "HNXINDEX", "UPCOMINDEX", "VN100"}

VN = timezone(timedelta(hours=7))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THU_MUC = os.path.join(ROOT, "data", "ngay")
DS_FILE = os.path.join(ROOT, "ai", "danh-sach-ma.txt")
UA = {"User-Agent": "Mozilla/5.0 (ai-du-doan)"}


def doc_danh_sach():
    ds = []
    for dong in open(DS_FILE, encoding="utf-8"):
        dong = dong.split("#")[0].strip().upper()
        ds += dong.split()
    return list(dict.fromkeys(ds))


def http_json(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def dnse(ma, tu, den):
    """Nến ngày từ DNSE (Entrade), tải từng đoạn 2 năm cho chắc."""
    loai = "index" if ma in CHI_SO else "stock"
    hang = {}
    a = tu
    while a < den:
        b = min(den, a + 86400 * 730)
        url = (f"https://services.entrade.com.vn/chart-api/v2/ohlcs/{loai}?symbol={ma}"
               f"&resolution=1D&from={a}&to={b}")
        j = http_json(url)
        for i, t in enumerate(j.get("t") or []):
            ngay = datetime.fromtimestamp(t, VN).strftime("%Y-%m-%d")
            hang[ngay] = [j["o"][i], j["h"][i], j["l"][i], j["c"][i], j["v"][i]]
        a = b
    return hang


def tcbs(ma, tu, den):
    """Nguồn dự phòng TCBS."""
    loai = "index" if ma in CHI_SO else "stock"
    so_phien = int((den - tu) / 86400 * 0.72) + 10
    url = (f"https://apipubaws.tcbs.com.vn/stock-insight/v2/stock/bars-long-term?ticker={ma}"
           f"&type={loai}&resolution=D&to={den}&countBack={so_phien}")
    k = 1 if loai == "index" else 1000.0
    hang = {}
    for r in http_json(url).get("data") or []:
        hang[r["tradingDate"][:10]] = [r["open"] / k, r["high"] / k, r["low"] / k, r["close"] / k, r["volume"]]
    return hang


def doc_file(ma):
    f = os.path.join(THU_MUC, ma + ".csv")
    if not os.path.exists(f):
        return {}
    hang = {}
    with open(f, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            hang[r["ngay"]] = [float(r["mo"]), float(r["cao"]), float(r["thap"]), float(r["dong"]), float(r["kl"])]
    return hang


def ghi_file(ma, hang):
    f = os.path.join(THU_MUC, ma + ".csv")
    with open(f, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["ngay", "mo", "cao", "thap", "dong", "kl"])
        for ngay in sorted(hang):
            o, h, l, c, v = hang[ngay]
            w.writerow([ngay, round(o, 4), round(h, 4), round(l, 4), round(c, 4), int(v)])


def cap_nhat(ma):
    cu = doc_file(ma)
    den = int(time.time()) + 86400
    if cu:
        tu = int(datetime.strptime(max(cu), "%Y-%m-%d").replace(tzinfo=VN).timestamp()) - 86400 * TAI_LAI_NGAY
    else:
        tu = den - 86400 * 365 * SO_NAM - 86400 * 3
    loi = []
    for ten, fn in (("DNSE", dnse), ("TCBS", tcbs)):
        for _ in range(3):
            try:
                moi = fn(ma, tu, den)
                if not moi:
                    raise ValueError("rỗng")
                # Nếu giá cũ bị điều chỉnh (chia cổ tức, tách cổ phiếu) -> giá phiên trùng lệch nhiều thì tải lại từ đầu
                trung = [d for d in moi if d in cu]
                if cu and trung and any(abs(moi[d][3] / cu[d][3] - 1) > 0.005 for d in trung[:5]):
                    print(f"  {ma}: giá cũ đã được điều chỉnh -> tải lại toàn bộ")
                    moi = fn(ma, den - 86400 * 365 * SO_NAM, den)
                    cu = {}
                cu.update(moi)
                ghi_file(ma, cu)
                return ma, ten, len(cu), min(cu), max(cu)
            except Exception as e:
                loi.append(f"{ten}: {e}")
                time.sleep(1)
    return ma, "LỖI", 0, "; ".join(loi[-2:]), ""


def main():
    os.makedirs(THU_MUC, exist_ok=True)
    ds = doc_danh_sach()
    if "--test" in sys.argv:
        ds = ds[:4]
    print(f"Tải dữ liệu cho {len(ds)} mã...")
    with ThreadPoolExecutor(max_workers=6) as ex:
        kq = list(ex.map(cap_nhat, ds))
    loi = 0
    for ma, nguon, n, a, b in kq:
        if nguon == "LỖI":
            loi += 1
            print(f"  ✗ {ma}: {a}")
        else:
            print(f"  ✓ {ma}: {n} phiên ({a} → {b}) từ {nguon}")
    print(f"Xong. Lỗi {loi}/{len(ds)} mã.")
    if loi == len(ds):
        sys.exit(1)


if __name__ == "__main__":
    main()
