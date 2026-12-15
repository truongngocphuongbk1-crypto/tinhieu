"""Tín hiệu Bắt Đáy (hạng A: thị trường TT/XẤU) mà giá chạy > 3% so với giá tín hiệu trong 3 phiên sau ("đã chạy").
So các cách xử lý: bỏ qua / mua đuổi / đặt lệnh chờ mua khi giá điều chỉnh về vùng.
Quản trị lệnh chung: bán 3 phần (1/3 T1, 1/3 T2, 1/3 khi giảm 10% từ đỉnh), cắt lỗ ban đầu tối đa −7%,
20 phiên chưa tới T1 thì bán, phí 0,4%, T+2. Chạy: python ai/backtest_da_chay.py
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = sys.argv[:1]
import backtest_hoi_dong as B
PHI = 0.004

def ban3(o, h, l, c, i, vao, sl0, t1, t2):
    n = len(c); sl = sl0; da = []; tp1 = tp2 = False; dinh = 0
    for j in range(i + 1, n):
        if j - i < 2: continue
        if not tp1 and h[j] >= t1: tp1 = True; da.append((1/3, max(t1, o[j]))); sl = max(sl, vao)
        if tp1 and not tp2 and h[j] >= t2: tp2 = True; da.append((1/3, max(t2, o[j]))); sl = max(sl, t1); dinh = c[j]
        if tp2: dinh = max(dinh, c[j])
        con = 1 - sum(f for f, _ in da)
        if c[j] < sl or (tp2 and c[j] < dinh * 0.9) or (not tp1 and j - i >= 20):
            da.append((con, c[j])); return sum(f * p for f, p in da) / vao - 1 - PHI, j
    return None

def kh(vao, stop, giua, tren):
    sl = max(stop if stop == stop else 0, vao * 0.93); sl = min(sl, vao * 0.97); R = vao - sl
    t1 = max(vao + 2 * R, vao * 1.05, giua); t2 = max(vao + 4 * R, vao * 1.10, tren, t1 * 1.02)
    return sl, t1, t2

def main():
    C = B.nap(); tt = B.thoi_tiet(C)
    KQ = {k: [] for k in ("binh_thuong", "bo_qua", "duoi", "cho_3", "cho_0", "cho_ema5", "cho_giua")}
    sieu = []
    for m, s in C["S"].items():
        o, h, l, c, gt = s["o"], s["h"], s["l"], s["c"], s["gt"]; n = len(c); T = s["tin"]["batday"]
        giua = B.ema(c, 50); tren = giua + 2.5 * B.atr(h, l, c, 50); e5 = B.ema(c, 5)
        for i in range(60, n - 25):
            if not (T["buy"][i] and gt[i] >= 1 and tt.get(s["ngay"][i], "TT") != "TOT"): continue
            g0 = c[i]; sl0, t10, t20 = kh(g0, T["stop"][i], giua[i], tren[i])
            # phiên đầu tiên trong 3 phiên sau mà giá đóng cửa > +3% -> "đã chạy"
            k = next((j for j in range(i + 1, min(n, i + 4)) if c[j] > g0 * 1.03), None)
            r0 = ban3(o, h, l, c, i, g0, sl0, t10, t20)
            if k is None:
                if r0: KQ["binh_thuong"].append(r0[0])
                continue
            if r0: KQ["bo_qua"].append(r0[0])            # = nếu đã mua đúng giá tín hiệu (không bỏ qua)
            mx = h[i:min(n, i + 60)].max() / g0 - 1; sieu.append(mx)
            # mua đuổi tại giá đóng cửa phiên k, cắt lỗ giữ mức cũ nhưng tối đa −7%
            sl, t1, t2 = kh(c[k], sl0, giua[k], tren[k]); r = ban3(o, h, l, c, k, c[k], sl, t1, t2)
            if r: KQ["duoi"].append(r[0])
            # lệnh chờ mua trong 10 phiên sau k
            for ten, muc in (("cho_3", lambda j: g0 * 1.03), ("cho_0", lambda j: g0), ("cho_ema5", lambda j: e5[j - 1]), ("cho_giua", lambda j: (g0 + c[k]) / 2)):
                for j in range(k + 1, min(n - 2, k + 11)):
                    lm = muc(j)
                    if l[j] <= lm:
                        vao = min(o[j], lm)
                        if vao <= sl0: break
                        sl, t1, t2 = kh(vao, sl0, giua[j], tren[j])
                        # khớp trong phiên j: coi như mua giá vao, bán sớm nhất T+2 từ j
                        cc = c.copy(); cc_j = cc[j]; cc[j] = vao
                        r = ban3(o, h, l, cc, j, vao, sl, t1, t2); cc[j] = cc_j
                        if r: KQ[ten].append(r[0])
                        break
    sieu = np.array(sieu)
    print(f"Tín hiệu hạng A đã chạy >3% trong 3 phiên: {len(sieu)} · trong 60 phiên đạt +30%: {(sieu>=.3).mean()*100:.0f}% · +50%: {(sieu>=.5).mean()*100:.0f}%")
    TEN = dict(binh_thuong="Tín hiệu không chạy (mua bình thường)", bo_qua="Đã chạy – nếu ĐÃ mua đúng giá tín hiệu", duoi="Đã chạy – mua đuổi giá đóng cửa",
               cho_3="Đã chạy – chờ mua khi về ≤ giá tín hiệu +3%", cho_0="Đã chạy – chờ mua khi về giá tín hiệu", cho_ema5="Đã chạy – chờ mua khi chạm EMA5",
               cho_giua="Đã chạy – chờ mua ở giữa (giá tín hiệu ↔ giá đã chạy)")
    for k, v in KQ.items():
        v = np.array(v); print(f"| {TEN[k]} | {len(v)} | {(v>0).mean()*100:.1f}% | **{v.mean()*100:+.2f}%** |")

if __name__ == "__main__":
    main()
