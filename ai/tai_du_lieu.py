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
import csv, json, os, socket, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone

SO_NAM = 10                 # số năm lịch sử tải lần đầu
TAI_LAI_NGAY = 15           # mỗi lần cập nhật, tải lại 15 ngày gần nhất để sửa phiên chưa chốt
NGAN_SACH_GIAY = 30 * 60    # mỗi lần chạy chỉ tải tối đa 30 phút; mã chưa kịp tải sẽ được tải ở lần chạy sau
SO_LUONG = 1                # số mã tải cùng lúc (ít thôi để nguồn dữ liệu không chặn)
NGHI = 3.0                  # nghỉ 3 giây sau mỗi lần gọi (DNSE chặn nếu gọi dồn dập)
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
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def dnse(ma, tu, den):
    """Nến ngày từ DNSE (Entrade): 1 lần gọi cho cả khoảng thời gian (ít lần gọi -> ít bị chặn)."""
    loai = "index" if ma in CHI_SO else "stock"
    url = (f"https://services.entrade.com.vn/chart-api/v2/ohlcs/{loai}?symbol={ma}"
           f"&resolution=1D&from={tu}&to={den}")
    j = http_json(url)
    hang = {}
    for i, t in enumerate(j.get("t") or []):
        ngay = datetime.fromtimestamp(t, VN).strftime("%Y-%m-%d")
        hang[ngay] = [j["o"][i], j["h"][i], j["l"][i], j["c"][i], j["v"][i]]
    time.sleep(NGHI)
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


HAN_CHOT = time.time() + NGAN_SACH_GIAY
MOI_NHAT = None


def cap_nhat(ma):
    if time.time() > HAN_CHOT:
        return ma, "HẸN", 0, "hết thời gian lượt này, tải ở lần sau", ""
    bat_dau = time.time()
    cu = doc_file(ma)
    if cu and MOI_NHAT and max(cu) >= MOI_NHAT:
        return ma, "ĐỦ", len(cu), "", ""          # đã có phiên mới nhất -> không cần gọi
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
                return ma, ten, len(cu), min(cu), f"{max(cu)}, {time.time() - bat_dau:.0f}s"
            except Exception as e:
                loi.append(f"{ten}: {e}")
                time.sleep(30 if ten == "DNSE" else 1)     # bị chặn thì nghỉ lâu hơn rồi thử lại
    return ma, "LỖI", 0, "; ".join(dict.fromkeys(loi)), ""


def bo_sung_hom_nay(ds):
    """DNSE thường chỉ có nến ngày của hôm nay sau khi hết phiên một lúc.
    Nếu chưa có, lấy nến hôm nay từ ai_live.json do bot tín hiệu ghi mỗi 5 phút (đã chốt sau 14h45).
    Lần chạy sau robot tải lại 15 ngày gần nhất từ DNSE nên nến này sẽ được thay bằng số liệu chính thức."""
    now = datetime.now(VN)
    hom_nay = now.strftime("%Y-%m-%d")
    if now.weekday() >= 5 or now.hour * 60 + now.minute < 14 * 60 + 50:
        return
    repo = os.environ.get("GITHUB_REPOSITORY", "truongngocphuongbk1-crypto/tinhieu")
    chu, ten = repo.split("/")
    try:
        j = http_json(f"https://{chu}.github.io/{ten}/ai_live.json?t={int(time.time())}")
    except Exception as e:
        print("Không đọc được ai_live.json:", e, flush=True)
        return
    asof = j.get("asof", "")                       # "HH:MM dd/mm/YYYY"
    try:
        t_asof = datetime.strptime(asof, "%H:%M %d/%m/%Y")
    except ValueError:
        return
    if t_asof.strftime("%Y-%m-%d") != hom_nay or t_asof.hour * 60 + t_asof.minute < 14 * 60 + 46:
        print(f"ai_live.json chưa chốt phiên hôm nay ({asof}) -> bỏ qua", flush=True)
        return
    them = 0
    for ma in ds:
        L = (j.get("ma") or {}).get(ma)
        if not L or L[0] != hom_nay:
            continue
        cu = doc_file(ma)
        if not cu or hom_nay in cu:
            continue
        cu[hom_nay] = [L[1], L[2], L[3], L[4], L[5]]
        ghi_file(ma, cu)
        them += 1
    print(f"Bổ sung nến hôm nay từ bot tín hiệu ({asof}) cho {them} mã", flush=True)


def main():
    os.makedirs(THU_MUC, exist_ok=True)
    ds = doc_danh_sach()
    if "--test" in sys.argv:
        ds = ds[:4]
    socket.setdefaulttimeout(20)
    # Mã đã có dữ liệu (chỉ cần tải vài phiên mới) chạy trước, mã mới (tải 10 năm) chạy sau
    ds.sort(key=lambda m: not os.path.exists(os.path.join(THU_MUC, m + ".csv")))
    # Tải VNINDEX trước để biết phiên mới nhất là ngày nào
    global MOI_NHAT
    if "VNINDEX" in ds:
        ds.remove("VNINDEX")
        kq = cap_nhat("VNINDEX")
        print("  ✓ VNINDEX:", kq[2], "phiên", flush=True)
        vni = doc_file("VNINDEX")
        MOI_NHAT = max(vni) if vni else None
    print(f"Tải dữ liệu cho {len(ds)} mã...", flush=True)
    dem = {"LỖI": 0, "HẸN": 0, "ĐỦ": 0}
    with ThreadPoolExecutor(max_workers=SO_LUONG) as ex:
        for i, f in enumerate(as_completed([ex.submit(cap_nhat, m) for m in ds]), 1):
            ma, nguon, n, a, b = f.result()
            if nguon in dem:
                dem[nguon] += 1
                if nguon == "LỖI":
                    print(f"  [{i}/{len(ds)}] ✗ {ma}: {a}", flush=True)
            else:
                print(f"  [{i}/{len(ds)}] ✓ {ma}: {n} phiên ({a} → {b}) từ {nguon}", flush=True)
    bo_sung_hom_nay(ds)
    print(f"Xong. Đã đủ sẵn {dem['ĐỦ']} mã, lỗi {dem['LỖI']} mã, hẹn lần sau {dem['HẸN']} mã.", flush=True)
    if dem["LỖI"] == len(ds):
        sys.exit(1)


if __name__ == "__main__":
    main()
