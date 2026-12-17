"""Backtest các mẫu hình Price Action kinh điển trên cổ phiếu VN (nến ngày, 2017 → nay).

Nhận diện tự động bằng đỉnh/đáy "pivot" (cao/thấp nhất trong 5 phiên mỗi bên). Một pivot chỉ được dùng sau khi đã đủ
5 phiên bên phải (không nhìn trước tương lai). Tín hiệu = phiên đầu tiên giá ĐÓNG CỬA vượt (mẫu mua) / thủng (mẫu bán) đường cổ.

MẪU MUA: Hai đáy (W), Ba đáy, Vai-đầu-vai ngược, Tam giác tăng, Tam giác cân (phá lên), Nêm giảm (phá lên),
         Chữ nhật (phá lên), Cờ tăng, Đáy tròn / cốc, Đáy chữ V.
MẪU BÁN: Hai đỉnh (M), Ba đỉnh, Vai-đầu-vai, Tam giác giảm, Tam giác cân (phá xuống), Nêm tăng (phá xuống),
         Chữ nhật (phá xuống), Cờ giảm, Đỉnh chữ V.
(Kim cương và mở rộng không nhận diện được ổn định nên bỏ qua.)

Đo: lợi nhuận 10/20 phiên sau tín hiệu so với "mua bừa" mọi mã mọi ngày (mốc), theo thời tiết, học 2017–2021 / thử 2022–nay.
Mẫu mua còn thử 3 cách bán: cổ điển (cắt lỗ đáy mẫu, chốt = chiều cao mẫu), giữ 20 phiên, theo SuperTrend.
Chạy: python ai/backtest_mau_hinh.py -> KET_QUA_MAU_HINH.md"""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest_hoi_dong as B
import backtest_xu_huong as X

PHI = 0.004
K = 5
CUA = 100          # mẫu hình nằm trong tối đa 100 phiên


def pivots(h, l):
    n = len(h); ph, pl = [], []
    for p in range(K, n - K):
        if h[p] == h[p - K:p + K + 1].max() and h[p] > h[p - 1]:
            ph.append(p)
        if l[p] == l[p - K:p + K + 1].min() and l[p] < l[p - 1]:
            pl.append(p)
    return np.array(ph), np.array(pl)


def line(p1, v1, p2, v2, i):
    return v1 + (v2 - v1) * (i - p1) / (p2 - p1)


def nhan_dien(o, h, l, c):
    """Trả về dict tên mẫu -> list (i, mức_phá, đáy_hoặc_đỉnh_mẫu)."""
    n = len(c); ph, pl = pivots(h, l); S = {}
    def add(k, i, lv, ext):
        S.setdefault(k, []).append((i, lv, ext))
    da = set()
    jh = jl = 0
    for i in range(30, n):
        while jh < len(ph) and ph[jh] + K <= i: jh += 1
        while jl < len(pl) and pl[jl] + K <= i: jl += 1
        H = [p for p in ph[max(0, jh - 4):jh] if i - p <= CUA]; L = [p for p in pl[max(0, jl - 4):jl] if i - p <= CUA]
        def cat_len(lv, lv0=None):
            lv0 = lv if lv0 is None else lv0
            return c[i] > lv and c[i - 1] <= lv0
        def cat_xuong(lv, lv0=None):
            lv0 = lv if lv0 is None else lv0
            return c[i] < lv and c[i - 1] >= lv0
        def mot_lan(k, key):
            if (k, key) in da: return False
            da.add((k, key)); return True
        # ---- 2 đáy / 2 đỉnh ----
        if len(L) >= 2:
            a, b = L[-2], L[-1]
            if 10 <= b - a <= 80 and abs(l[b] / l[a] - 1) <= 0.03 and i - b <= 40:
                nk = h[a:b + 1].max()
                if nk >= max(l[a], l[b]) * 1.05 and cat_len(nk) and mot_lan("Hai đáy (W)", b):
                    add("Hai đáy (W)", i, nk, min(l[a], l[b]))
        if len(H) >= 2:
            a, b = H[-2], H[-1]
            if 10 <= b - a <= 80 and abs(h[b] / h[a] - 1) <= 0.03 and i - b <= 40:
                nk = l[a:b + 1].min()
                if nk <= min(h[a], h[b]) * 0.95 and cat_xuong(nk) and mot_lan("Hai đỉnh (M)", b):
                    add("Hai đỉnh (M)", i, nk, max(h[a], h[b]))
        # ---- 3 đáy / 3 đỉnh ----
        if len(L) >= 3:
            a, b, d = L[-3], L[-2], L[-1]; v = l[[a, b, d]]
            if d - a <= CUA and v.max() / v.min() - 1 <= 0.03 and i - d <= 40:
                nk = h[a:d + 1].max()
                if nk >= v.max() * 1.05 and cat_len(nk) and mot_lan("Ba đáy", d):
                    add("Ba đáy", i, nk, v.min())
        if len(H) >= 3:
            a, b, d = H[-3], H[-2], H[-1]; v = h[[a, b, d]]
            if d - a <= CUA and v.max() / v.min() - 1 <= 0.03 and i - d <= 40:
                nk = l[a:d + 1].min()
                if nk <= v.min() * 0.95 and cat_xuong(nk) and mot_lan("Ba đỉnh", d):
                    add("Ba đỉnh", i, nk, v.max())
        # ---- vai đầu vai ----
        if len(L) >= 3:
            a, b, d = L[-3], L[-2], L[-1]
            if d - a <= CUA and l[b] < min(l[a], l[d]) * 0.97 and abs(l[a] / l[d] - 1) <= 0.05 and i - d <= 30:
                nk = max(h[a:b + 1].max(), h[b:d + 1].max())
                if cat_len(nk) and mot_lan("Vai-đầu-vai ngược", d):
                    add("Vai-đầu-vai ngược", i, nk, l[b])
        if len(H) >= 3:
            a, b, d = H[-3], H[-2], H[-1]
            if d - a <= CUA and h[b] > max(h[a], h[d]) * 1.03 and abs(h[a] / h[d] - 1) <= 0.05 and i - d <= 30:
                nk = min(l[a:b + 1].min(), l[b:d + 1].min())
                if cat_xuong(nk) and mot_lan("Vai-đầu-vai", d):
                    add("Vai-đầu-vai", i, nk, h[b])
        # ---- tam giác / nêm / chữ nhật (2 đỉnh + 2 đáy gần nhất) ----
        if len(H) >= 2 and len(L) >= 2:
            h1, h2, l1, l2 = H[-2], H[-1], L[-2], L[-1]
            if min(h1, l1) >= i - CUA and i - max(h2, l2) <= 30:
                cao, thap = max(h[h1], h[h2]), min(l[l1], l[l2])
                key = (h2, l2)
                phang_tren = abs(h[h2] / h[h1] - 1) <= 0.02; phang_duoi = abs(l[l2] / l[l1] - 1) <= 0.02
                tren_i, tren_0 = line(h1, h[h1], h2, h[h2], i), line(h1, h[h1], h2, h[h2], i - 1)
                duoi_i, duoi_0 = line(l1, l[l1], l2, l[l2], i), line(l1, l[l1], l2, l[l2], i - 1)
                if phang_tren and l[l2] > l[l1] * 1.02 and cat_len(cao) and mot_lan("Tam giác tăng", key):
                    add("Tam giác tăng", i, cao, l[l1])
                if phang_duoi and h[h2] < h[h1] * 0.98 and cat_xuong(thap) and mot_lan("Tam giác giảm", key):
                    add("Tam giác giảm", i, thap, h[h1])
                if h[h2] < h[h1] * 0.98 and l[l2] > l[l1] * 1.02:
                    if cat_len(tren_i, tren_0) and mot_lan("Tam giác cân (phá lên)", key):
                        add("Tam giác cân (phá lên)", i, tren_i, l[l1])
                    if cat_xuong(duoi_i, duoi_0) and mot_lan("Tam giác cân (phá xuống)", key):
                        add("Tam giác cân (phá xuống)", i, duoi_i, h[h1])
                if h[h2] < h[h1] * 0.97 and l[l2] < l[l1] * 0.99 and (h[h1] - h[h2]) / h[h1] > (l[l1] - l[l2]) / l[l1]:
                    if cat_len(tren_i, tren_0) and mot_lan("Nêm giảm (phá lên)", key):
                        add("Nêm giảm (phá lên)", i, tren_i, l[l2])
                if l[l2] > l[l1] * 1.03 and h[h2] > h[h1] * 1.01 and (l[l2] - l[l1]) / l[l1] > (h[h2] - h[h1]) / h[h1]:
                    if cat_xuong(duoi_i, duoi_0) and mot_lan("Nêm tăng (phá xuống)", key):
                        add("Nêm tăng (phá xuống)", i, duoi_i, h[h2])
                if phang_tren and phang_duoi and 0.06 <= cao / thap - 1 <= 0.25:
                    if cat_len(cao) and mot_lan("Chữ nhật (phá lên)", key):
                        add("Chữ nhật (phá lên)", i, cao, thap)
                    if cat_xuong(thap) and mot_lan("Chữ nhật (phá xuống)", key):
                        add("Chữ nhật (phá xuống)", i, thap, cao)
        # ---- cờ tăng / cờ giảm: cán cờ >= 15% trong <= 15 phiên, nghỉ 3–12 phiên, hồi < 50% ----
        for p in range(i - 12, i - 2):
            s0 = max(0, p - 15)
            if c[p] == c[s0:p + 1].max() and c[p] / c[s0:p + 1].min() >= 1.15:
                goc = c[s0:p + 1].min(); dinh = h[p:i].max()
                if l[p:i].min() >= c[p] - 0.5 * (c[p] - goc) and cat_len(dinh, dinh) and c[i - 1] <= dinh and mot_lan("Cờ tăng", p):
                    add("Cờ tăng", i, dinh, l[p:i].min())
                break
        for p in range(i - 12, i - 2):
            s0 = max(0, p - 15)
            if c[p] == c[s0:p + 1].min() and c[p] / c[s0:p + 1].max() <= 0.85:
                goc = c[s0:p + 1].max(); day = l[p:i].min()
                if h[p:i].max() <= c[p] + 0.5 * (goc - c[p]) and c[i] < day and c[i - 1] >= day and mot_lan("Cờ giảm", p):
                    add("Cờ giảm", i, day, h[p:i].max())
                break
        # ---- đáy tròn / cốc: vành trái (100–60 phiên trước), đáy giữa thấp hơn >= 20%, phá lên vành trái ----
        if i >= 100:
            vanh = h[i - 100:i - 60].max(); m = i - 60 + int(np.argmin(l[i - 60:i - 20])); day = l[m]
            if day <= vanh * 0.8 and l[m:i].min() >= day and h[i - 20:i].max() <= vanh * 1.0 and cat_len(vanh) and mot_lan("Đáy tròn / cốc", m):
                add("Đáy tròn / cốc", i, vanh, day)
        # ---- chữ V ----
        if i >= 20:
            m = i - 10 + int(np.argmin(c[i - 10:i])); top = c[max(0, m - 10):m + 1].max()
            if top / c[m] >= 1.15:
                lv = c[m] + (top - c[m]) * 2 / 3
                if cat_len(lv) and mot_lan("Đáy chữ V", m):
                    add("Đáy chữ V", i, lv, l[m])
            m = i - 10 + int(np.argmax(c[i - 10:i])); bot = c[max(0, m - 10):m + 1].min()
            if c[m] / bot >= 1.15:
                lv = c[m] - (c[m] - bot) * 2 / 3
                if cat_xuong(lv) and mot_lan("Đỉnh chữ V", m):
                    add("Đỉnh chữ V", i, lv, h[m])
    return S


MUA = ["Hai đáy (W)", "Ba đáy", "Vai-đầu-vai ngược", "Tam giác tăng", "Tam giác cân (phá lên)", "Nêm giảm (phá lên)",
       "Chữ nhật (phá lên)", "Cờ tăng", "Đáy tròn / cốc", "Đáy chữ V"]
BAN = ["Hai đỉnh (M)", "Ba đỉnh", "Vai-đầu-vai", "Tam giác giảm", "Tam giác cân (phá xuống)", "Nêm tăng (phá xuống)",
       "Chữ nhật (phá xuống)", "Cờ giảm", "Đỉnh chữ V"]


def ban_co_dien(o, h, l, c, i, day, cao_mau, toi_da=60):
    vao = c[i]; sl = min(max(day, vao * 0.90), vao * 0.97); tp = vao + max(cao_mau, vao * 0.05)
    for j in range(i + 2, min(len(c), i + toi_da)):
        if l[j] <= sl: return j, min(o[j], sl)
        if h[j] >= tp: return j, max(o[j], tp)
    j = min(len(c) - 1, i + toi_da - 1); return j, c[j]


def ban_st(o, h, l, c, xu, i, toi_da=250):
    sl = c[i] * 0.93
    for j in range(i + 2, min(len(c), i + toi_da)):
        if c[j] < sl or xu[j] == -1: return j, c[j]
    return len(c) - 1, c[-1]


def main():
    C = B.nap(); tt = B.thoi_tiet(C)
    gia = {m: dict(zip(s["ngay"], s["c"] * 1.0)) for m, s in C["S"].items()}
    ngay_all = sorted(set(d for m in gia for d in gia[m] if d >= "2017-01-01"))
    vd = dict(zip(C["vni"].ngay.values, C["vni"].dong.values.astype(float)))
    SIG = {k: [] for k in MUA + BAN}; MOC = {"TOT": [], "TT": [], "XAU": []}; moc10 = []
    LENH = {(k, b): [] for k in MUA for b in ("cổ điển", "giữ 20", "SuperTrend")}
    for m, s in C["S"].items():
        o, h, l, c, ngay, gt = s["o"] * 1.0, s["h"] * 1.0, s["l"] * 1.0, s["c"] * 1.0, s["ngay"], s["gt"]
        n = len(c); bat = int(np.searchsorted(ngay, "2017-01-01"))
        f20 = np.full(n, np.nan); f20[:-20] = c[20:] / c[:-20] - 1 - PHI
        f10 = np.full(n, np.nan); f10[:-10] = c[10:] / c[:-10] - 1 - PHI
        for i in range(max(bat, 60), n - 20, 3):          # mốc: mua bừa (lấy mẫu mỗi 3 phiên)
            if gt[i] >= 1:
                MOC[tt.get(ngay[i], "TT")].append((ngay[i], f20[i])); moc10.append(f10[i])
        xu = X.supertrend(h, l, c, 10, 2)
        for k, L in nhan_dien(o, h, l, c).items():
            for i, lv, ext in L:
                if i < max(bat, 60) or gt[i] < 1: continue
                SIG[k].append(dict(ma=m, d=ngay[i], tt=tt.get(ngay[i], "TT"), f10=f10[i], f20=f20[i]))
                if k in MUA:
                    for b in ("cổ điển", "giữ 20", "SuperTrend"):
                        if b == "cổ điển": j, p = ban_co_dien(o, h, l, c, i, ext, lv - ext)
                        elif b == "giữ 20": j = min(n - 1, i + 20); p = c[j]
                        else: j, p = ban_st(o, h, l, c, xu, i)
                        LENH[(k, b)].append(dict(ma=m, d=ngay[i], d_ra=ngay[j], gv=c[i], gr=p, r=p / c[i] - 1 - PHI,
                                                 mo=j >= n - 1, tt=tt.get(ngay[i], "TT"), uu=float(gt[i])))
    m_all = np.array([v for a in MOC.values() for _, v in a]); m20 = np.nanmean(m_all) * 100
    mtt = {k: np.nanmean([v for _, v in a]) * 100 for k, a in MOC.items()}
    m_hoc = np.nanmean([v for a in MOC.values() for d, v in a if d <= X.HOC_HET]) * 100
    m_thu = np.nanmean([v for a in MOC.values() for d, v in a if d > X.HOC_HET]) * 100
    print(f"MỐC mua bừa 20 phiên: {m20:+.2f}% (học {m_hoc:+.2f}, thử {m_thu:+.2f}) · TỐT {mtt['TOT']:+.2f} TT {mtt['TT']:+.2f} XẤU {mtt['XAU']:+.2f}")
    def tb(a): a = [x for x in a if x == x]; return np.mean(a) * 100 if a else float("nan")
    out = ["# Mẫu hình Price Action trên cổ phiếu VN\n",
           f"{len(C['S'])} mã, nến ngày, 2017 → {ngay_all[-1]}, phí 0,4%, mã ≥ 1 tỷ/phiên. Nhận diện tự động bằng pivot 5 phiên, không nhìn trước tương lai.\n",
           f"**Mốc so sánh – mua bừa mọi mã mọi ngày, giữ 20 phiên: {m20:+.2f}%** (học {m_hoc:+.2f}%, thử {m_thu:+.2f}%; TỐT {mtt['TOT']:+.2f}%, TRUNG TÍNH {mtt['TT']:+.2f}%, XẤU {mtt['XAU']:+.2f}%).",
           "Mẫu MUA có ích nếu lãi 20 phiên **cao hơn** mốc; mẫu BÁN có ích nếu **thấp hơn** mốc (cảnh báo nên bán).\n",
           "## 1. Lợi nhuận sau tín hiệu (giữ 20 phiên)\n",
           "| Mẫu | Loại | Số lần | Tăng sau 20 phiên | Lãi TB 20 phiên | Hơn/kém mốc | Học | Thử | TỐT | TRUNG TÍNH | XẤU |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    print("\n== 20 phiên sau tín hiệu (so mốc) ==")
    for k in MUA + BAN:
        A = SIG[k]
        if not A: continue
        r = tb([x["f20"] for x in A]); w = np.nanmean([x["f20"] > 0 for x in A if x["f20"] == x["f20"]]) * 100
        hoc = tb([x["f20"] for x in A if x["d"] <= X.HOC_HET]) - m_hoc; thu = tb([x["f20"] for x in A if x["d"] > X.HOC_HET]) - m_thu
        reg = [tb([x["f20"] for x in A if x["tt"] == g]) - mtt[g] for g in ("TOT", "TT", "XAU")]
        loai = "MUA" if k in MUA else "BÁN"
        out.append(f"| {k} | {loai} | {len(A)} | {w:.0f}% | {r:+.2f}% | **{r - m20:+.2f}** | {hoc:+.2f} | {thu:+.2f} | " + " | ".join(f"{v:+.2f}" for v in reg) + " |")
        print(f"{loai} {k:26s} n={len(A):5d} tăng {w:3.0f}% TB {r:+6.2f} | so mốc {r - m20:+6.2f} | học {hoc:+6.2f} thử {thu:+6.2f} | TỐT {reg[0]:+6.2f} TT {reg[1]:+6.2f} XẤU {reg[2]:+6.2f}")
    out += ["\n(Các cột Học/Thử/TỐT/TRUNG TÍNH/XẤU là mức hơn/kém mốc cùng giai đoạn, đơn vị điểm %.)\n",
            "## 2. Mẫu MUA – 3 cách bán\n", "Cổ điển = cắt lỗ dưới đáy mẫu (3–10%), chốt lời = chiều cao mẫu (tối thiểu 5%), tối đa 60 phiên. SuperTrend = giữ tới khi SuperTrend(10,2) chuyển đỏ, cắt lỗ 7%.\n",
            "| Mẫu | Cách bán | Số lệnh | Thắng | Lãi TB/lệnh | Học: lãi/năm | Học: sụt | Thử: lãi/năm | Thử: sụt |", "|---|---|---|---|---|---|---|---|---|"]
    print("\n== Tài khoản 10 mã ==")
    vn_nav = [(d, vd[d]) for d in sorted(vd) if d >= "2017-01-01"]; vh, vt = X.chi_so(vn_nav, None, X.HOC_HET), X.chi_so(vn_nav, "2022-01-01")
    out.append(f"| VN-Index | – | – | – | – | {vh['cagr']:+}% | {vh['dd']}% | {vt['cagr']:+}% | {vt['dd']}% |")
    KQ = []
    for (k, b), L in LENH.items():
        D = [x for x in L if not x["mo"]]
        if len(D) < 20: continue
        r = np.array([x["r"] for x in D]) * 100
        nav, _ = X.tai_khoan(L, gia, ngay_all); a, bb = X.chi_so(nav, None, X.HOC_HET), X.chi_so(nav, "2022-01-01")
        KQ.append((k, b, len(D), (r > 0).mean() * 100, r.mean(), a, bb))
    KQ.sort(key=lambda z: -min(z[5]["cagr"], z[6]["cagr"]))
    for k, b, n, w, rm, a, bb in KQ:
        out.append(f"| {k} | {b} | {n} | {w:.0f}% | {rm:+.2f}% | {a['cagr']:+}% | {a['dd']}% | {bb['cagr']:+}% | {bb['dd']}% |")
        print(f"{k:26s} {b:10s} n={n:5d} thắng {w:3.0f}% TB {rm:+6.2f} | học {a['cagr']:+6.1f} {a['dd']:6.1f} | thử {bb['cagr']:+6.1f} {bb['dd']:6.1f}")
    # gộp mọi mẫu mua, bán theo SuperTrend
    allL = [x for (k, b), L in LENH.items() if b == "SuperTrend" for x in L]
    nav, _ = X.tai_khoan(allL, gia, ngay_all); a, bb = X.chi_so(nav, None, X.HOC_HET), X.chi_so(nav, "2022-01-01")
    out.append(f"| **Gộp mọi mẫu mua** | SuperTrend | {len(allL)} | | | {a['cagr']:+}% | {a['dd']}% | {bb['cagr']:+}% | {bb['dd']}% |")
    print("GỘP mọi mẫu mua + SuperTrend: học", a, "thử", bb)
    open(os.path.join(B.GOC, "KET_QUA_MAU_HINH.md"), "w").write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
