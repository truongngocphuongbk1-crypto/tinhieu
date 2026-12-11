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
KIEM_TRA_MOI_NGAY = 15      # mỗi ngày tải lại 15 phiên gần nhất của 15 mã từ DNSE để phát hiện giá bị điều chỉnh (chia cổ tức...)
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


def cap_nhat(ma, bat_buoc=False):
    if time.time() > HAN_CHOT:
        return ma, "HẸN", 0, "hết thời gian lượt này, tải ở lần sau", ""
    bat_dau = time.time()
    cu = doc_file(ma)
    if cu and not bat_buoc and MOI_NHAT and max(cu) >= MOI_NHAT:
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


def doc_ai_live():
    """Nến mới nhất của mọi mã do bot tín hiệu ghi mỗi 5 phút (ai_live.json trên trang web).
    Chỉ dùng khi nến đã CHỐT: thời điểm ghi sau 14h46 của chính ngày đó, hoặc sang ngày sau."""
    repo = os.environ.get("GITHUB_REPOSITORY", "truongngocphuongbk1-crypto/tinhieu")
    chu, ten = repo.split("/")
    try:
        j = http_json(f"https://{chu}.github.io/{ten}/ai_live.json?t={int(time.time())}")
        t_asof = datetime.strptime(j.get("asof", ""), "%H:%M %d/%m/%Y")
    except Exception as e:
        print("Không đọc được ai_live.json:", e, flush=True)
        return {}, ""
    ngay_asof = t_asof.strftime("%Y-%m-%d")
    chot = {}
    for ma, L in (j.get("ma") or {}).items():
        if L and (L[0] < ngay_asof or (L[0] == ngay_asof and t_asof.hour * 60 + t_asof.minute >= 14 * 60 + 46)):
            chot[ma] = L
    return chot, j.get("asof", "")


def bo_sung_tu_bot(ds, live, ngay_vni, asof=""):
    """Thêm nến đã chốt từ bot tín hiệu vào file của từng mã (không cần gọi DNSE).
    Chỉ thêm khi file đã có đủ tới phiên giao dịch liền trước (không để lỗ hổng ngày)."""
    them, sua = [], []
    try:
        t = datetime.strptime(asof, "%H:%M %d/%m/%Y")
        muon = t.hour * 60 + t.minute >= 15 * 60          # ảnh chụp từ 15h trở đi đã có giá khớp ATC
    except Exception:
        muon = False
    for ma in ds:
        L = live.get(ma)
        cu = doc_file(ma)
        if not L or not cu or L[0] < max(cu):
            continue
        if L[0] in cu:
            # Nến hôm nay đã thêm lúc ~14h50 (có thể TRƯỚC khi có giá khớp ATC) -> lượt sau 15h ghi đè bằng giá chốt
            moi = [L[1], L[2], L[3], L[4], L[5]]
            if muon and L[0] == max(cu) and any(abs(float(a) - float(b)) > 1e-9 for a, b in zip(cu[L[0]][:4], moi[:4])):
                cu[L[0]] = moi
                ghi_file(ma, cu)
                sua.append(ma)
            continue
        truoc = [d for d in ngay_vni if d < L[0]]
        if truoc and max(cu) < max(truoc):
            continue                              # thiếu phiên ở giữa -> để DNSE tải bù
        cu[L[0]] = [L[1], L[2], L[3], L[4], L[5]]
        ghi_file(ma, cu)
        them.append(ma)
    if sua:
        print(f"Sửa nến cuối phiên theo giá chốt ATC cho {len(sua)} mã: {', '.join(sua[:20])}{'…' if len(sua) > 20 else ''}", flush=True)
    return them


def main():
    global MOI_NHAT
    os.makedirs(THU_MUC, exist_ok=True)
    ds = doc_danh_sach()
    if "--test" in sys.argv:
        ds = ds[:4]
    socket.setdefaulttimeout(20)
    # 1) Chỉ số thị trường: luôn tải từ DNSE (chỉ 2 lần gọi)
    for cs in [m for m in ds if m in CHI_SO]:
        kq = cap_nhat(cs, bat_buoc=True)
        print(f"  {'✗' if kq[1] == 'LỖI' else '✓'} {cs}: {kq[2]} phiên {kq[3] if kq[1] == 'LỖI' else kq[4]}", flush=True)
    vni = sorted(doc_file("VNINDEX"))
    cp = [m for m in ds if m not in CHI_SO]
    # 2) Nến hằng ngày của cổ phiếu: lấy từ bot tín hiệu (không gọi DNSE -> không bị chặn)
    live, asof = doc_ai_live()
    them = bo_sung_tu_bot(cp, live, vni, asof)
    print(f"Lấy nến từ bot tín hiệu ({asof}): thêm cho {len(them)} mã", flush=True)
    moc = ([vni[-1]] if vni else []) + [L[0] for L in live.values()]
    moi_nhat = max(moc) if moc else None            # phiên mới nhất đã chốt
    MOI_NHAT = moi_nhat
    # 3) Cần DNSE: mã mới chưa có file, mã còn thiếu phiên, và 15 mã kiểm tra xoay vòng (phát hiện giá điều chỉnh)
    kt_file = os.path.join(THU_MUC, "_kiem_tra.json")
    try:
        kiem_tra = json.load(open(kt_file, encoding="utf-8"))
    except Exception:
        kiem_tra = {}
    thieu = [m for m in cp if not doc_file(m) or (moi_nhat and max(doc_file(m)) < moi_nhat)]
    xoay = sorted([m for m in cp if m not in thieu], key=lambda m: kiem_tra.get(m, ""))[:KIEM_TRA_MOI_NGAY]
    viec = [(m, False) for m in sorted(thieu, key=lambda m: os.path.exists(os.path.join(THU_MUC, m + ".csv")), reverse=True)] + [(m, True) for m in xoay]
    print(f"Gọi DNSE cho {len(thieu)} mã thiếu dữ liệu + {len(xoay)} mã kiểm tra xoay vòng...", flush=True)
    dem = {"LỖI": 0, "HẸN": 0, "ĐỦ": 0}
    hom_nay = datetime.now(VN).strftime("%Y-%m-%d")
    with ThreadPoolExecutor(max_workers=SO_LUONG) as ex:
        tasks = [ex.submit(cap_nhat, m, bb) for m, bb in viec]
        for i, f in enumerate(as_completed(tasks), 1):
            ma, nguon, n, a, b = f.result()
            if nguon in dem:
                dem[nguon] += 1
                if nguon == "LỖI":
                    print(f"  [{i}/{len(viec)}] ✗ {ma}: {a}", flush=True)
            else:
                kiem_tra[ma] = hom_nay
                print(f"  [{i}/{len(viec)}] ✓ {ma}: {n} phiên ({a} → {b}) từ {nguon}", flush=True)
    json.dump(kiem_tra, open(kt_file, "w", encoding="utf-8"), indent=0, sort_keys=True)
    # 4) Mã vừa tải bù từ DNSE nhưng DNSE chưa có nến hôm nay -> thêm lại từ bot
    them2 = bo_sung_tu_bot(cp, live, sorted(doc_file("VNINDEX")))
    print(f"Xong. Từ bot: {len(them) + len(them2)} mã · DNSE lỗi {dem['LỖI']} mã, hẹn lần sau {dem['HẸN']} mã.", flush=True)


if __name__ == "__main__":
    main()
