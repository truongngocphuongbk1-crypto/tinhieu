/* BIỂU ĐỒ PRO cho app Trạm Xanh Đỏ. Tự vẽ bằng canvas, không cần thư viện ngoài.
   Dùng: const bd = taoBieuDo(hộpChứa, api);  bd.nap({ma, ten, ...}) mỗi khi đổi mã hoặc có giá mới.
   Mục lục: 1 Cài đặt · 2 Khung giao diện · 3 Tính chỉ báo · 4 Vẽ biểu đồ · 5 Hình vẽ · 6 Chuột và cảm ứng · 7 Bảng chi tiết mã */
(() => {
'use strict';
const kep = (x, a, b) => Math.max(a, Math.min(b, x)), N = x => Math.round(x) + .5;
const so = (x, n = 2) => x == null || !isFinite(x) ? '–' : (Math.abs(x) < .5 / 10 ** n ? 0 : x).toLocaleString('vi-VN', { minimumFractionDigits: n, maximumFractionDigits: n });
const pt = (x, n = 2) => x == null || !isFinite(x) ? '–' : (x > 0 ? '+' : x < 0 ? '−' : '') + so(Math.abs(x), n) + '%';
const kl = v => v >= 1e9 ? so(v / 1e9, 2) + ' tỷ' : v >= 1e6 ? so(v / 1e6, 2) + ' tr' : v >= 1e3 ? so(v / 1e3, 0) + ' N' : so(v, 0);
const ngayD = d => d.slice(8) + '/' + d.slice(5, 7) + '/' + d.slice(0, 4);
const THU = ['CN', 'T2', 'T3', 'T4', 'T5', 'T6', 'T7'], thu = d => THU[new Date(d + 'T00:00:00Z').getUTCDay()];
const esc = s => String(s).replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';');
const CHU = ' "Be Vietnam Pro",system-ui,sans-serif';

/* ========== 1. CÀI ĐẶT ========== */
const MAU = {
  toi: { nen: '#131722', luoi: '#232838', chu: '#d6dae5', mo: '#8b93a7', vien: '#363c4e', len: '#22ab94', xuong: '#f23645', nhan: '#4a5168', xanh: 'rgba(52,199,89,.17)', do: 'rgba(255,82,110,.17)' },
  sang: { nen: '#ffffff', luoi: '#eceff5', chu: '#131722', mo: '#5d6476', vien: '#d5d9e4', len: '#0b8f7a', xuong: '#e02a3a', nhan: '#131722', xanh: 'rgba(52,199,89,.2)', do: 'rgba(255,82,110,.18)' }
};
const KIEU = { nen: 'Nến Nhật', rong: 'Nến rỗng', ha: 'Heikin Ashi', thanh: 'Thanh OHLC', duong: 'Đường', vung: 'Vùng' };
/* mã chỉ báo: [tên, số kỳ mặc định, màu, nhóm] */
const CB = {
  ma1: ['Trung bình (MA)', 10, '#ff9800', 'tren'], ma2: ['Trung bình (MA)', 20, '#2f7bff', 'tren'], ma3: ['Trung bình (MA)', 50, '#ab47bc', 'tren'], ma4: ['Trung bình (MA)', 200, '#ef5350', 'tren'],
  e1: ['Trung bình mũ (EMA)', 9, '#00bcd4', 'tren'], e2: ['Trung bình mũ (EMA)', 21, '#ffca28', 'tren'],
  bb: ['Bollinger', 20, '#5c8dff', 'tren'], st: ['SuperTrend (hệ số 3)', 10, '#22ab94', 'tren'], may: ['Mây Ichimoku', 0, '#26a69a', 'tren'], ss: ['So với VN-Index', 0, '#e0b400', 'tren'],
  dai: ['Dải xanh đỏ', 0, '#34c759', 'app'], th: ['Cờ tín hiệu', 0, '#1f6bff', 'app'], sr: ['Hỗ trợ, kháng cự', 0, '#1f6bff', 'app'], ct: ['Cấu trúc BOS, CHoCH', 0, '#22ab94', 'app'], bd: ['Bắt Đáy', 0, '#ff9f1a', 'app'], wy: ['Wyckoff', 0, '#0aa5b8', 'app'], lenh: ['Mức lệnh đang theo dõi', 0, '#1f6bff', 'app'],
  kl: ['Khối lượng', 0, '#22ab94', 'duoi'], mc: ['Dòng tiền ba nhóm', 0, '#f41414', 'duoi'], rsi: ['RSI', 14, '#8e6bff', 'duoi'], macd: ['MACD 12, 26, 9', 0, '#2f7bff', 'duoi'], stoch: ['Stochastic', 14, '#2f7bff', 'duoi'], obv: ['OBV', 0, '#2f7bff', 'duoi'], tien: ['Dòng tiền ước tính', 0, '#22ab94', 'duoi'], bw: ['Độ bó Bollinger', 0, '#8e6bff', 'duoi']
};
const NHOM = { tren: 'Vẽ trên giá', app: 'Tín hiệu Trạm Xanh Đỏ', duoi: 'Khung dưới' }, KHUNGDUOI = ['mc', 'rsi', 'macd', 'stoch', 'obv', 'tien', 'bw'];
const I = p => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${p}"/></svg>`;
/* công cụ vẽ: [tên, biểu tượng, số điểm cần bấm] */
const CONGCU = {
  '': ['Con trỏ (Esc)', 'M12 3v18M3 12h18', 0], xh: ['Đường xu hướng (Alt+T)', 'M5 19L19 5M3 19a2 2 0 1 0 4 0 2 2 0 1 0-4 0M17 5a2 2 0 1 0 4 0 2 2 0 1 0-4 0', 2], tia: ['Tia kéo dài', 'M4 19L21 4M2.500 19a2 2 0 1 0 4 0 2 2 0 1 0-4 0M10.500 12a2 2 0 1 0 4 0 2 2 0 1 0-4 0', 2],
  ngang: ['Đường ngang (Alt+H)', 'M2 12h20M10 12a2 2 0 1 0 4 0 2 2 0 1 0-4 0', 1], doc: ['Đường dọc (Alt+V)', 'M12 2v20M10 12a2 2 0 1 0 4 0 2 2 0 1 0-4 0', 1], kenh: ['Kênh song song', 'M3 15L17 4M7 20L21 9', 3],
  hcn: ['Hình chữ nhật', 'M4 6h16v12H4z', 2], fib: ['Fibonacci thoái lui (Alt+F)', 'M3 4h18M3 9h18M3 14h18M3 20h18', 2], mua: ['Vị thế mua: lãi, lỗ, tỉ lệ', 'M4 4h16v8H4zM4 12h16v8H4zM12 10V6M10 8l2-2 2 2', 1],
  but: ['Bút vẽ tự do', 'M4 20l4-1L20 7l-3-3L5 16z', 0], chu: ['Ghi chú', 'M5 6V4h14v2M12 4v16M9 20h6', 1], do: ['Thước đo', 'M3 16L16 3l5 5L8 21zM7 12l2 2M10 9l3 3M13 6l2 2', 2]
};
const FIB = [[0, '#8b93a7'], [.236, '#f23645'], [.382, '#ff9800'], [.5, '#22ab94'], [.618, '#0aa5b8'], [.786, '#2f7bff'], [1, '#8b93a7'], [1.618, '#ab47bc']], BANGMAU = ['#2f7bff', '#f23645', '#22ab94', '#ff9800', '#ab47bc', '#8b93a7'];

const CSS = `
.bp{--n:#131722;--c:#d6dae5;--m:#8b93a7;--v:#363c4e;--h:#262c3d;--a:#2f7bff;position:relative;display:flex;flex-direction:column;background:var(--n);color:var(--c);border:1px solid var(--v);border-radius:12px;overflow:hidden;margin:4px 8px;font-size:14px;height:clamp(500px,calc(100vh - 84px),900px)}
.bp[data-mau=sang]{--n:#fff;--c:#131722;--m:#5d6476;--v:#d5d9e4;--h:#eceff5}
.bp *{box-sizing:border-box}.bp button{color:inherit;border-radius:6px;min-height:36px;padding:0 10px;white-space:nowrap;font-size:14px;font-weight:500}.bp button:hover{background:var(--h)}.bp button[aria-pressed=true]{color:var(--a);background:var(--h);font-weight:700}.bp button:disabled{opacity:.35}
.bp svg{width:21px;height:21px;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round;display:block}
.bp-tren,.bp-duoi{display:flex;align-items:center;gap:2px;flex:none;overflow-x:auto;scrollbar-width:none;padding:3px 6px}.bp-tren::-webkit-scrollbar,.bp-duoi::-webkit-scrollbar,.bp-cc::-webkit-scrollbar{display:none}.bp-tren{border-bottom:1px solid var(--v)}.bp-duoi{border-top:1px solid var(--v)}.bp-tren>*,.bp-duoi>*{flex:none}.bp-tren u,.bp-duoi u{width:1px;height:20px;background:var(--v);margin:0 5px}.bp .day{margin-left:auto}
.bp-ma{font-weight:800!important;font-size:16px!important}
.bp-giua{flex:1;display:flex;min-height:0}.bp-cc{flex:none;width:46px;border-right:1px solid var(--v);display:flex;flex-direction:column;align-items:center;gap:1px;padding:4px 0;overflow-y:auto;scrollbar-width:none}.bp-cc button{width:38px;padding:0;flex:none;display:grid;place-items:center}.bp-cc hr{width:26px;border:0;border-top:1px solid var(--v);margin:4px 0;flex:none}
.bp-ve{position:relative;flex:1;min-width:0;outline:0}.bp-ve canvas{position:absolute;inset:0;width:100%;height:100%;touch-action:pan-y}.bp-ve.khoa canvas,.bp-full .bp-ve canvas{touch-action:none}
.bp-cg{position:absolute;left:10px;top:7px;pointer-events:none;font-size:13px;line-height:1.55;max-width:calc(100% - 84px);z-index:2}.bp-cg b{font-weight:700;font-size:14px}.bp-cg span{margin-right:9px;white-space:nowrap}.bp-cg div{text-shadow:0 0 3px var(--n),0 0 3px var(--n)}
.bp-hd{position:absolute;z-index:4;display:flex;align-items:center;gap:2px;background:var(--n);border:1px solid var(--v);border-radius:8px;padding:2px 5px;box-shadow:0 6px 20px #0006;left:50%;top:44px;transform:translateX(-50%)}.bp-hd [data-mauve]{width:28px;padding:0;display:grid;place-items:center}.bp-hd i{width:16px;height:16px;border-radius:50%}.bp-hd [aria-pressed=true] i{outline:2px solid var(--c);outline-offset:2px}
.bp-menu{position:absolute;z-index:6;top:46px;background:var(--n);border:1px solid var(--v);border-radius:10px;box-shadow:0 12px 34px #0008;padding:8px;max-height:calc(100% - 60px);overflow:auto;width:min(330px,calc(100% - 16px))}.bp-menu h4{margin:8px 8px 2px;font-size:13px;color:var(--m);font-weight:600}.bp-menu button{display:block;width:100%;text-align:left}.bp-menu label{display:flex;align-items:center;gap:9px;min-height:38px;padding:0 8px;border-radius:6px;cursor:pointer}.bp-menu label:hover{background:var(--h)}.bp-menu label i{width:10px;height:10px;border-radius:3px;flex:none}.bp-menu input[type=checkbox]{width:18px;height:18px;accent-color:var(--a);flex:none}.bp-dg{display:flex;align-items:center}.bp-dg label{flex:1}.bp-menu input[type=number]{width:66px;height:34px;border:1px solid var(--v);border-radius:6px;background:var(--h);color:var(--c);padding:0 6px;font-size:16px}
.bp-nhap{position:absolute;z-index:5;width:200px;height:38px;font-size:16px;border:1px solid var(--a);border-radius:6px;background:var(--n);color:var(--c);padding:0 8px}
.bp-ghi{color:var(--m);font-size:13px;padding:0 8px}.bp-full{position:fixed;inset:0;margin:0;border:0;border-radius:0;height:auto;z-index:40}body.bp-khoa{overflow:hidden}
.bp-mota{position:absolute;left:54px;bottom:34px;z-index:3;background:var(--a);color:#fff;border-radius:6px;padding:6px 10px;font-size:13px;pointer-events:none}
@media(max-width:699px){.bp{margin:4px 0;border-radius:0;border-inline:0;height:clamp(460px,calc(100vh - 190px),640px)}.bp-full{height:auto}.bp-cc{display:none;width:48px}.bp.ve .bp-cc{display:flex}.bp button{min-height:44px}.bp-cg{font-size:13px;line-height:1.4}.bp-mota{left:10px}}
@media(min-width:700px){.bp .chidt{display:none}}
.ctm{display:grid;grid-template-columns:minmax(0,1fr);gap:22px 32px}@media(min-width:760px){.ctm{grid-template-columns:repeat(3,minmax(0,1fr))}}.ctm h3{font-size:16px;margin:0 0 10px}.ctm .tr{display:flex;justify-content:space-between;gap:10px;font-size:14px;padding:6px 0;border-top:1px solid var(--ln);color:inherit}.ctm .tr b{font-weight:700}.ctm .bien{margin-bottom:14px;font-size:14px}.ctm .bien div{display:flex;justify-content:space-between}.ctm .bien u{display:block;position:relative;height:6px;border-radius:6px;background:var(--ln);margin:7px 0}.ctm .bien u i{position:absolute;top:-4px;width:4px;height:14px;border-radius:3px;background:var(--ac);transform:translateX(-50%)}
.ctm .hs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}.ctm .hs div{border-radius:10px;padding:10px 4px;text-align:center;font-size:13px}.ctm .hs b{display:block;font-size:15px;font-weight:800}.ctm .dh{display:block;width:100%;max-width:230px;margin:0 auto}.ctm .kq{text-align:center;font-size:19px;font-weight:800;margin:0 0 8px}`;

window.taoBieuDo = (goc, api) => {
const ct = api.congthuc;
let S = { nen: 'nen', khung: 'N', kieutruc: 'thuong', mau: 'toi', hut: 1, an: 0, mauve: '#2f7bff', bat: { ma2: 1, dai: 1, th: 1, sr: 1, lenh: 1, kl: 1, mc: 1 }, so: {}, cao: {} }, VE = {};
try { const z = JSON.parse(localStorage.getItem('txd-pro') || '{}'); S = { ...S, ...z }; VE = JSON.parse(localStorage.getItem('txd-ve') || '{}') || {} } catch (e) { }
if (!KIEU[S.nen]) S.nen = 'nen';
const luu = () => { try { localStorage.setItem('txd-pro', JSON.stringify(S)); localStorage.setItem('txd-ve', JSON.stringify(VE)) } catch (e) { } };
const ky = k => S.so[k] || CB[k][1];

/* ========== 2. KHUNG GIAO DIỆN ========== */
const st = document.createElement('style'); st.textContent = CSS; document.head.append(st);
goc.className = 'bp';
goc.innerHTML = `<div class="bp-tren"><button class="bp-ma" data-lenh="tim" title="Tìm mã khác"></button><u></u><button data-khung="N">Ngày</button><button data-khung="T">Tuần</button><u></u><button data-lenh="nen" aria-haspopup="true"></button><button data-lenh="cb" aria-haspopup="true">Chỉ báo</button><button class="chidt" data-lenh="ve">Vẽ</button><u></u><button data-lenh="hoan" title="Hoàn tác (Ctrl+Z)" aria-label="Hoàn tác">${I('M9 14L4 9l5-5M4 9h10a6 6 0 0 1 0 12h-3')}</button><button data-lenh="lai" title="Làm lại (Ctrl+Y)" aria-label="Làm lại">${I('M15 14l5-5-5-5M20 9H10a6 6 0 0 0 0 12h3')}</button><button class="day" data-lenh="mau"></button><button data-lenh="full" title="Toàn màn hình" aria-label="Toàn màn hình">${I('M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5')}</button></div>
<div class="bp-giua"><div class="bp-cc" role="toolbar" aria-label="Công cụ vẽ">${Object.entries(CONGCU).map(([k, x]) => `<button data-cc="${k}" title="${x[0]}" aria-label="${x[0]}">${I(x[1])}</button>`).join('')}<hr><button data-lenh="hut" title="Nam châm: bám vào giá mở, cao, thấp, đóng" aria-label="Nam châm">${I('M6 4v8a6 6 0 0 0 12 0V4M6 8h4M14 8h4M10 4v8a2 2 0 0 0 4 0V4')}</button><button data-lenh="an" title="Ẩn hoặc hiện hình vẽ" aria-label="Ẩn hình vẽ">${I('M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM9 12a3 3 0 1 0 6 0 3 3 0 1 0-6 0')}</button><button data-lenh="xoahet" title="Xóa mọi hình vẽ của mã này (hoàn tác được)" aria-label="Xóa mọi hình vẽ">${I('M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13')}</button></div>
<div class="bp-ve" tabindex="0" aria-label="Biểu đồ giá. Phím mũi tên để dời, cộng trừ để phóng"><canvas></canvas><canvas></canvas><div class="bp-cg"></div><div class="bp-hd" hidden></div><div class="bp-mota" hidden></div></div></div>
<div class="bp-duoi">${[['22', '1T'], ['66', '3T'], ['126', '6T'], ['nam', 'Từ đầu năm'], ['250', '1N'], ['5n', '5N']].map(x => `<button data-kc="${x[0]}">${x[1]}</button>`).join('')}<span class="bp-ghi"></span><button class="day" data-lenh="tudong" title="Tự co giãn trục giá">Tự động</button><button data-truc="log" title="Thang logarit">Log</button><button data-truc="pt" title="Thang phần trăm">%</button><button data-lenh="moi" title="Về nến mới nhất">Về mới nhất</button></div><div class="bp-menu" hidden></div>`;
const $ = s => goc.querySelector(s), ho = $('.bp-ve'), [c1, c2] = goc.querySelectorAll('canvas'), menu = $('.bp-menu'), cg = $('.bp-cg'), hd = $('.bp-hd'), mota = $('.bp-mota');
let g = c1.getContext('2d'); const g1 = g, g2 = c2.getContext('2d');

let dl = null, q = null, n = 0, V = null, T = {}, dsn = 2;            // dữ liệu và chỉ báo đã tính
let W = 0, H = 0, pw = 0, bw = 8, phai = 0, tay = null, L = {}, O = [];   // khung nhìn; tay = thang giá chỉnh tay
let cc = '', tam = null, chon = -1, doTam = null, tro = null, UN = [], RE = [], khoaNhin = '';
const hinh = () => VE[dl.ma] || (VE[dl.ma] = []);
const M = () => MAU[S.mau] || MAU.toi;

function capNut() {
  goc.dataset.mau = S.mau; $('.bp-ma').textContent = dl ? dl.ma : ''; $('[data-lenh=nen]').textContent = KIEU[S.nen]; $('[data-lenh=mau]').textContent = S.mau === 'toi' ? 'Nền sáng' : 'Nền tối';
  const p = (e, v) => e.setAttribute('aria-pressed', !!v);
  goc.querySelectorAll('[data-khung]').forEach(b => p(b, b.dataset.khung === S.khung)); goc.querySelectorAll('[data-cc]').forEach(b => p(b, b.dataset.cc === cc)); goc.querySelectorAll('[data-truc]').forEach(b => p(b, b.dataset.truc === S.kieutruc));
  p($('[data-lenh=hut]'), S.hut); p($('[data-lenh=an]'), S.an); p($('[data-lenh=tudong]'), !tay); p($('[data-lenh=ve]'), goc.classList.contains('ve')); $('[data-lenh=hoan]').disabled = !UN.length; $('[data-lenh=lai]').disabled = !RE.length;
  ho.classList.toggle('khoa', !!cc); c2.style.cursor = cc ? 'crosshair' : ''; mota.hidden = !cc;
  if (cc) { const s = CONGCU[cc][2]; mota.textContent = cc === 'but' ? 'Giữ và kéo để vẽ' : s === 1 ? 'Bấm một điểm trên biểu đồ' : `Bấm điểm ${tam ? tam.buoc + 1 : 1} trên ${s}` }
  veThanhHinh();
}
function moMenu(loai, nut) {
  if (!menu.hidden && menu.dataset.loai === loai) { menu.hidden = true; return }
  menu.dataset.loai = loai;
  menu.innerHTML = loai === 'nen' ? Object.entries(KIEU).map(([k, t]) => `<button data-nen="${k}" aria-pressed="${S.nen === k}">${t}</button>`).join('')
    : Object.entries(NHOM).map(([m, t]) => `<h4>${t}</h4>` + Object.entries(CB).filter(x => x[1][3] === m).map(([k, x]) => `<div class="bp-dg"><label><input type="checkbox" id="bp-${k}" data-cb="${k}"${S.bat[k] ? ' checked' : ''}><i style="background:${x[2]}"></i>${x[0]}</label>${x[1] ? `<input type="number" id="bp-so-${k}" data-so="${k}" min="2" max="250" value="${ky(k)}" aria-label="Số kỳ ${x[0]}">` : ''}</div>`).join('')).join('');
  menu.hidden = false; const r = nut.getBoundingClientRect(), R = goc.getBoundingClientRect(); menu.style.left = kep(r.left - R.left, 8, Math.max(8, R.width - menu.offsetWidth - 8)) + 'px';
}

/* ========== 3. TÍNH CHỈ BÁO ========== */
function heikin(q) { const o = [], h = [], l = [], c = []; q.c.forEach((x, i) => { c[i] = (q.o[i] + q.h[i] + q.l[i] + x) / 4; o[i] = i ? (o[i - 1] + c[i - 1]) / 2 : (q.o[i] + x) / 2; h[i] = Math.max(q.h[i], o[i], c[i]); l[i] = Math.min(q.l[i], o[i], c[i]) }); return { o, h, l, c } }
function sieuXuHuong(q, k, m) { const tr = q.c.map((x, i) => i ? Math.max(q.h[i] - q.l[i], Math.abs(q.h[i] - q.c[i - 1]), Math.abs(q.l[i] - q.c[i - 1])) : q.h[i] - q.l[i]), a = ct.rma(tr, k), len = [], xg = []; let u, d, s = 1; q.c.forEach((x, i) => { const mid = (q.h[i] + q.l[i]) / 2, u0 = mid + m * a[i], d0 = mid - m * a[i], p = i ? q.c[i - 1] : x; u = i && !(u0 < u || p > u) ? u : u0; d = i && !(d0 > d || p < d) ? d : d0; if (s > 0 && x < d) s = -1; else if (s < 0 && x > u) s = 1; len[i] = i >= k && s > 0 ? d : null; xg[i] = i >= k && s < 0 ? u : null }); return { len, xg } }
const bienDo = (q, k, i) => { if (i < k - 1) return null; let x = -Infinity, y = Infinity; for (let j = i - k + 1; j <= i; j++) { x = Math.max(x, q.h[j]); y = Math.min(y, q.l[j]) } return [y, x] };
function stoch(q, k) { const r = q.c.map((x, i) => { const b = bienDo(q, k, i); return b ? (b[1] > b[0] ? (x - b[0]) / (b[1] - b[0]) * 100 : 50) : null }), tb = a => a.map((x, i) => i < 2 || a[i - 2] == null ? null : (a[i] + a[i - 1] + a[i - 2]) / 3), K = tb(r); return { K, D: tb(K) } }
const macd = c => { const a = ct.ema(c, 12), b = ct.ema(c, 26), m = a.map((x, i) => x - b[i]), s = ct.ema(m, 9); return { m, s, h: m.map((x, i) => x - s[i]) } };

function tinh() {
  const c = q.c, B = S.bat; T = { duong: [], duoi: {} }; V = S.nen === 'ha' ? heikin(q) : q;
  for (const k of ['ma1', 'ma2', 'ma3', 'ma4']) if (B[k]) T.duong.push({ ten: 'MA ' + ky(k), a: ct.sma(c, ky(k)), c: CB[k][2] });
  for (const k of ['e1', 'e2']) if (B[k]) T.duong.push({ ten: 'EMA ' + ky(k), a: ct.ema(c, ky(k)), c: CB[k][2] });
  if (B.bb) { const k = ky('bb'), m = ct.sma(c, k), u = [], d = []; m.forEach((x, i) => { if (x == null) { u[i] = d[i] = null; return } let s = 0; for (let j = i - k + 1; j <= i; j++) s += (c[j] - x) ** 2; s = Math.sqrt(s / k); u[i] = x + 2 * s; d[i] = x - 2 * s }); T.bb = { u, d }; T.duong.push({ ten: 'BB trên', a: u, c: CB.bb[2] }, { ten: 'giữa', a: m, c: '#ff9800' }, { ten: 'dưới', a: d, c: CB.bb[2] }) }
  if (B.st) { const s = sieuXuHuong(q, ky('st'), 3); T.duong.push({ ten: 'SuperTrend', a: s.len, c: '#22ab94', w: 2, bo: 1 }, { ten: 'SuperTrend', a: s.xg, c: '#f23645', w: 2, bo: 1 }) }
  if (B.may) { const tb = (k, i) => { const b = i >= 0 && bienDo(q, k, i); return b ? (b[0] + b[1]) / 2 : null }, a = [], b = []; for (let i = 0; i < n + 26; i++) { const x = tb(9, i - 26), y = tb(26, i - 26); a[i] = x != null && y != null ? (x + y) / 2 : null; b[i] = tb(52, i - 26) } T.may = { a, b }; T.duong.push({ ten: 'Tenkan', a: c.map((_, i) => tb(9, i)), c: '#2f7bff' }, { ten: 'Kijun', a: c.map((_, i) => tb(26, i)), c: '#c0392b' }) }
  if (B.ss && dl.ma !== 'VNINDEX') { const x = dl.layQ('VNINDEX', S.khung), m = {}; x.t.forEach((d, i) => m[d] = x.c[i]); T.ss = q.t.map(d => m[d] ?? null) }
  T.b = dl.mau(c); T.dai = B.dai ? ct.bollv(c) : null;
  if (T.dai) T.duong.push({ ten: 'Dải trên', a: T.dai.u, c: '#4fc46a', chi: 1 }, { ten: 'Dải dưới', a: T.dai.d, c: '#4fc46a', chi: 1 });
  T.fl = !B.th ? [] : dl.co && S.khung === 'N' ? dl.co.map(([d, x]) => [q.t.indexOf(d), x]).filter(x => x[0] >= 0) : T.b.fl;
  if (B.sr || B.ct) T.truc = ct.truc(q); if (B.bd) T.bd = ct.batday(q); if (B.wy && S.khung === 'N') T.wy = ct.wyckoff(q);
  const D = T.duoi, dv = dl.chiso ? 1 : 0;
  if (B.mc) { const a = ct.rsi(c, 50), b = ct.rsi(c, 40), x = a.map(v => kep(1.5 * (v - 50), 0, 20)), y = b.map((v, i) => Math.max(x[i], kep(.7 * (v - 30), 0, 20))); D.mc = { ten: 'Dòng tiền ba nhóm', chong: [x, y], lo: 0, hi: 20, duong: [[ct.ema(x, 8), '#7d5bff']], gt: i => [['Cá mập ' + so(x[i], 1), '#f4504f'], ['Đầu cơ ' + so(y[i] - x[i], 1), '#d9a800'], ['Nhỏ lẻ ' + so(20 - y[i], 1), '#1ba34a']] } }
  if (B.rsi) { const a = ct.rsi(c, ky('rsi')); D.rsi = { ten: 'RSI ' + ky('rsi'), lo: 0, hi: 100, muc: [30, 50, 70], nen: [30, 70], duong: [[a, CB.rsi[2]]], gt: i => [[so(a[i]), CB.rsi[2]]] } }
  if (B.macd) { const m = macd(c); D.macd = { ten: 'MACD 12, 26, 9', cot: m.h, duong: [[m.m, '#2f7bff'], [m.s, '#ff9800']], gt: i => [[so(m.m[i]), '#2f7bff'], [so(m.s[i]), '#ff9800'], [so(m.h[i]), m.h[i] >= 0 ? '#22ab94' : '#f23645']] } }
  if (B.stoch) { const s = stoch(q, ky('stoch')); D.stoch = { ten: `Stochastic ${ky('stoch')}, 3, 3`, lo: 0, hi: 100, muc: [20, 80], nen: [20, 80], duong: [[s.K, '#2f7bff'], [s.D, '#ff9800']], gt: i => [['%K ' + so(s.K[i], 1), '#2f7bff'], ['%D ' + so(s.D[i], 1), '#ff9800']] } }
  if (B.obv) { let s = 0; const a = c.map((x, i) => s += i ? Math.sign(x - c[i - 1]) * q.v[i] : 0); D.obv = { ten: 'OBV', duong: [[a, '#2f7bff']], gt: i => [[(a[i] < 0 ? '−' : '') + kl(Math.abs(a[i])), '#2f7bff']], nhan: v => (v < 0 ? '−' : '') + kl(Math.abs(v)) } }
  if (B.tien) { const a = c.map((x, i) => { const p = i ? c[i - 1] : x, A = Math.max(q.h[i], p), Z = Math.min(q.l[i], p); return A > Z ? (2 * x - A - Z) / (A - Z) * q.v[i] * (dv ? 1 : x) / 1e6 : 0 }); D.tien = { ten: `Mua trừ bán ước tính (${dv ? 'triệu CP' : 'tỷ'})`, cot: a, duong: [], gt: i => [[so(a[i], 1), a[i] >= 0 ? '#22ab94' : '#f23645']] } }
  if (B.bw) { const b = ct.bollv(c), a = b.u.map((x, i) => (x - b.d[i]) / b.m[i] * 100); D.bw = { ten: 'Độ bó Bollinger', lo: 0, duong: [[a, CB.bw[2]]], gt: i => [[so(a[i], 1) + '%', CB.bw[2]]] } }
}

/* ========== 4. VẼ BIỂU ĐỒ ========== */
const X = i => pw - (phai - i) * bw, viTri = x => phai - (pw - x) / bw;
const ln = p => S.kieutruc === 'log' ? Math.log(Math.max(p, 1e-6)) : p, nl = v => S.kieutruc === 'log' ? Math.exp(v) : v;
const Y = p => L.t + (L.hi - ln(p)) / (L.hi - L.lo) * L.h, giaTai = y => nl(L.hi - (y - L.t) / L.h * (L.hi - L.lo));
const chu = (t, x, y, c, al = 'left', fo = '500 12px') => { g.font = fo + CHU; g.textAlign = al; g.textBaseline = 'middle'; g.fillStyle = c; g.fillText(t, x, y) };
const ke = (x1, y1, x2, y2, c, d, w = 1) => { g.strokeStyle = c; g.lineWidth = w; g.setLineDash(d || []); g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke(); g.setLineDash([]) };
const hop = (x, y, w, h, c, r = 3) => { g.fillStyle = c; g.beginPath(); g.roundRect(x, y, w, h, r); g.fill() };
const net = (a, y, c, w, i0, i1) => { g.strokeStyle = c; g.lineWidth = w; g.lineJoin = 'round'; g.beginPath(); let m = 0; for (let i = i0; i <= i1; i++) { if (a[i] == null) { m = 0; continue } m ? g.lineTo(X(i), y(a[i])) : g.moveTo(X(i), y(a[i])); m = 1 } g.stroke() };
const vung = (u, d, i0, i1, c) => { g.fillStyle = c; g.beginPath(); for (let i = i0; i <= i1; i++) g.lineTo(X(i), Y(u[i])); for (let i = i1; i >= i0; i--) g.lineTo(X(i), Y(d[i])); g.fill() };
function buoc(r, so_) { const s = r / so_, m = 10 ** Math.floor(Math.log10(s)); return [1, 2, 2.5, 5, 10].find(x => x * m >= s) * m }
const nhanGia = p => S.kieutruc === 'pt' ? pt((p / L.goc - 1) * 100) : so(p, dsn);
let cho = 0; const veLai = () => { if (!cho) cho = requestAnimationFrame(() => { cho = 0; ve(); veTro() }) };

function boCuc() {
  W = ho.clientWidth; H = ho.clientHeight; if (W < 80 || H < 80) return false;
  const d = Math.max(1, devicePixelRatio || 1); for (const c of [c1, c2]) { const a = Math.round(W * d), b = Math.round(H * d); if (c.width !== a || c.height !== b) { c.width = a; c.height = b } }
  g1.setTransform(d, 0, 0, d, 0, 0); g2.setTransform(d, 0, 0, d, 0, 0); pw = W - (W < 500 ? 58 : 66); return true;
}
const gioiHan = () => { bw = kep(bw, Math.min(1, pw / (n + 5)), 70); phai = kep(phai, Math.min(8, n - 1), n - 1 + pw / bw * .8) };
function xemSo(k) { const du = Math.max(3, k * (W < 600 ? .24 : .07)); bw = pw / (k + du); phai = n - 1 + du; tay = null; gioiHan() }

function ve() {
  if (!q || !boCuc()) return; gioiHan(); g = g1; const C = M(), D = H - 26, i0 = Math.max(0, Math.floor(viTri(0))), i1 = Math.min(n - 1, Math.ceil(viTri(pw)));
  g.clearRect(0, 0, W, H); g.fillStyle = C.nen; g.fillRect(0, 0, W, H);
  /* chia khung */
  const ds = KHUNGDUOI.filter(k => T.duoi[k]); let cao = ds.map(k => (S.cao[k] || .17) * D), tong = cao.reduce((a, b) => a + b, 0); if (tong > D * .62) { cao = cao.map(x => x * D * .62 / tong); tong = D * .62 }
  let y = D - tong; O = [{ k: 'gia', t: 0, h: y }]; ds.forEach((k, i) => { O.push({ k, t: y, h: cao[i], p: T.duoi[k] }); y += cao[i] });
  const hg = O[0].h, dinh = hg > 330 ? 56 : 30; L.t = dinh; L.h = hg - dinh - (S.bat.kl ? hg * .13 : 12); L.goc = q.c[Math.min(i0, n - 1)];
  let ssA = null; if (T.ss) { let a = i0; while (a < i1 && T.ss[a] == null) a++; ssA = T.ss.map(v => v == null || !T.ss[a] ? null : v / T.ss[a] * q.c[a]) }
  if (tay) { L.lo = tay.lo; L.hi = tay.hi } else {
    let lo = Infinity, hi = -Infinity; const xet = v => { if (v != null && v > 0) { lo = Math.min(lo, v); hi = Math.max(hi, v) } };
    for (let i = i0; i <= i1; i++) { xet(V.l[i]); xet(V.h[i]); if (T.dai) { xet(T.dai.u[i]); xet(T.dai.d[i]) } if (T.bb) { xet(T.bb.u[i]); xet(T.bb.d[i]) } if (ssA) xet(ssA[i]) }
    if (!isFinite(lo)) { lo = q.c[n - 1] * .9; hi = q.c[n - 1] * 1.1 } lo = ln(lo); hi = ln(hi); const p = Math.max((hi - lo) * .05, 1e-4); L.lo = lo - p; L.hi = hi + p;
  }
  /* lưới giá */
  const day = hg - 8, moc = []; if (S.kieutruc === 'log') { for (let yy = day; yy > 12; yy -= 46) { const p = giaTai(yy), m = 10 ** (Math.floor(Math.log10(p)) - 1), v = Math.round(p / m) * m; if (moc.at(-1) !== v) moc.push(v) } }
  else { const top = giaTai(8), bot = giaTai(day), hs = S.kieutruc === 'pt' ? L.goc / 100 : 1, g0 = S.kieutruc === 'pt' ? L.goc : 0, b = buoc((top - bot) / hs, Math.max(2, hg / 58)); for (let v = Math.ceil((bot - g0) / hs / b) * b; v * hs + g0 < top; v += b) { const p = v * hs + g0; if (p > 0) moc.push(p) } }
  for (const p of moc) ke(0, N(Y(p)), pw, N(Y(p)), C.luoi);
  /* trục giờ: ưu tiên mốc năm, quý, tháng rồi tới ngày */
  const uu = []; for (let i = Math.max(1, i0); i <= i1; i++) { const a = q.t[i], b = q.t[i - 1], m = +a.slice(5, 7); let z = 0; while (z < 7 && !(i >> z & 1)) z++; uu.push([i, a.slice(0, 4) !== b.slice(0, 4) ? 100 : a.slice(5, 7) !== b.slice(5, 7) ? (m % 3 === 1 ? 90 : 80) : z]) } uu.sort((a, b) => b[1] - a[1] || a[0] - b[0]);
  const nhan = []; for (const [i, w] of uu) { const x = X(i); if (x < 14 || x > pw - 14 || nhan.some(z => Math.abs(z[0] - x) < 56)) continue; nhan.push([x, i, w]) }
  L.nhanX = nhan.map(z => z[0]);
  for (const [x, i, w] of nhan) { ke(N(x), 0, N(x), D, C.luoi); const d = q.t[i]; chu(w === 100 ? d.slice(0, 4) : w >= 80 ? 'Th' + +d.slice(5, 7) : d.slice(8) + '/' + d.slice(5, 7), x, D + 13, w >= 80 ? C.chu : C.mo, 'center', w >= 80 ? '700 12px' : '500 12px') }
  /* chữ chìm */
  g.globalAlpha = .05; chu(dl.ma, pw / 2, hg / 2, C.chu, 'center', `800 ${Math.min(130, pw / 5)}px`); g.globalAlpha = 1;

  g.save(); g.beginPath(); g.rect(0, 0, pw, hg); g.clip();
  if (S.bat.kl) { let mv = 1; for (let i = i0; i <= i1; i++) mv = Math.max(mv, q.v[i]); const r = Math.max(1, Math.floor(bw * .74)); g.globalAlpha = .42; for (let i = i0; i <= i1; i++) { const h = q.v[i] / mv * hg * .17; g.fillStyle = q.c[i] >= q.o[i] ? C.len : C.xuong; g.fillRect(Math.round(X(i) - r / 2), hg - h, r, h) } g.globalAlpha = 1 }
  if (T.dai) { const s = T.b.st.map((v, i) => v || (q.c[i] >= T.dai.m[i] ? 1 : -1)); let p = i0; for (let i = p + 1; i <= i1 + 1; i++) if (i > i1 || s[i] !== s[p]) { const e = Math.min(i, i1), x = s[p] > 0; vung(T.dai.u, T.dai.d, p, e, x ? C.xanh : C.do); for (const a of [T.dai.u, T.dai.d]) net(a, Y, x ? '#4fc46a' : '#f0647a', 1, p, e); p = i } for (let i = i0 + 1; i <= i1; i++) vung(T.b.a, T.b.z, i - 1, i, T.b.a[i] > T.b.z[i] ? 'rgba(47,123,255,.75)' : 'rgba(242,74,68,.75)') }
  if (T.may) { const { a, b } = T.may; for (let i = Math.max(1, i0); i <= Math.min(n + 25, i1 + 27); i++) if (a[i] != null && b[i] != null && a[i - 1] != null && b[i - 1] != null) vung(a, b, i - 1, i, a[i] > b[i] ? 'rgba(34,171,148,.24)' : 'rgba(242,54,69,.22)') }
  if (T.bb && !T.dai) { let a = i0; while (T.bb.u[a] == null && a < i1) a++; if (T.bb.u[a] != null) vung(T.bb.u, T.bb.d, a, i1, 'rgba(92,141,255,.09)') }
  const nhanPhai = []; if (S.bat.sr) for (const [s, m, t] of [[T.truc.R, '242,54,69', 'KC'], [T.truc.H, '47,123,255', 'HT']]) s.forEach((p, i) => { const yy = Y(p); if (yy < 12 || yy > hg - 6) return; const x = Math.max(0, X(n - 1) - Math.max(bw * 16, pw * .3)), gr = g.createLinearGradient(x, 0, pw, 0); gr.addColorStop(0, `rgba(${m},0)`); gr.addColorStop(1, `rgba(${m},.3)`); g.fillStyle = gr; g.fillRect(x, yy - 5, pw - x, 10); nhanPhai.push([`${t}${i + 1} ${so(p, dsn)}`, yy, `rgb(${m})`]) });
  for (const d of T.duong) if (!d.chi) net(d.a, Y, d.c, d.w || 1.5, i0, i1); if (ssA) net(ssA, Y, CB.ss[2], 1.8, i0, i1);
  if (S.bat.ct) for (const [i, j, p, d, t] of T.truc.S.filter(e => e[1] >= i0 && e[0] <= i1).slice(-8)) { const c = d > 0 ? C.len : C.xuong; ke(X(i), N(Y(p)), X(j), N(Y(p)), c, [4, 3]); if (X(j) - X(i) > 40) chu(t, (X(i) + X(j)) / 2, Y(p) + (d > 0 ? -8 : 9), c, 'center', '600 11px') }
  veNen(i0, i1, C, hg); veTinHieu(i0, i1, C, hg);
  if (S.bat.lenh && dl.lenh && S.khung === 'N') for (const [t, p, c] of [['Mua', dl.lenh.vao, '#1f6bff'], ['Cắt lỗ', dl.lenh.sl_hien ?? dl.lenh.sl, '#d3123f'], ['Chốt 1', dl.lenh.t1, '#0b8a50'], ['Chốt 2', dl.lenh.t2, '#0b8a50']]) { const yy = Y(p); if (!p || yy < 6 || yy > hg - 6) continue; ke(0, N(yy), pw, N(yy), c, [7, 4]); const s = t + ' ' + so(p, dsn); g.font = '700 11px' + CHU; const w = g.measureText(s).width + 10; hop(4, yy - 9, w, 18, c); chu(s, 9, yy + .5, '#fff', 'left', '700 11px') }
  for (const [t, yy, c] of nhanPhai) { g.font = '700 11px' + CHU; const w = g.measureText(t).width; g.globalAlpha = .75; hop(pw - w - 9, yy - 8, w + 8, 16, C.nen); g.globalAlpha = 1; chu(t, pw - 5, yy + .5, c, 'right', '700 11px') }
  if (!S.an) hinh().forEach((h, i) => veHinh(h, i === chon)); if (tam) veHinh(tam, true); if (doTam) veHinh(doTam, false);
  g.restore();
  for (const o of O.slice(1)) vePhu(o, i0, i1, C);
  /* trục giá */
  g.fillStyle = C.nen; g.fillRect(pw, 0, W - pw, hg); const yl = Y(q.c[n - 1]); for (const p of moc) if (Y(p) > 8 && Y(p) < hg - 4 && Math.abs(Y(p) - yl) > 14) chu(nhanGia(p), pw + 6, Y(p), C.mo);
  ke(N(pw), 0, N(pw), H, C.vien); ke(0, N(D), W, N(D), C.vien);
  if (yl > 0 && yl < hg) { const c = q.c[n - 1] >= (q.c[n - 2] ?? 0) ? C.len : C.xuong; ke(0, N(yl), pw, N(yl), c, [2, 3]); hop(pw + 1, yl - 10, W - pw - 2, 20, c); chu(nhanGia(q.c[n - 1]), pw + 6, yl + .5, '#fff', 'left', '700 12px') }
  hd.hidden = chon < 0 || !hinh()[chon];
}
function veNen(i0, i1, C, hg) {
  if (S.nen === 'duong' || S.nen === 'vung') { if (S.nen === 'vung') { const gr = g.createLinearGradient(0, L.t, 0, hg); gr.addColorStop(0, 'rgba(47,123,255,.36)'); gr.addColorStop(1, 'rgba(47,123,255,0)'); g.fillStyle = gr; g.beginPath(); g.moveTo(X(i0), hg); for (let i = i0; i <= i1; i++) g.lineTo(X(i), Y(q.c[i])); g.lineTo(X(i1), hg); g.fill() } net(q.c, Y, '#2f7bff', 2, i0, i1); return }
  let w = Math.max(1, Math.floor(bw * .74)); if (w > 2 && w % 2 === 0) w--;
  for (let i = i0; i <= i1; i++) {
    const len = V.c[i] >= V.o[i], c = len ? C.len : C.xuong, x = Math.round(X(i) - w / 2), m = x + w / 2, a = Y(Math.max(V.o[i], V.c[i])), b = Math.max(a + 1.2, Y(Math.min(V.o[i], V.c[i]))); g.fillStyle = c;
    if (S.nen === 'thanh') { const d = Math.max(1, Math.min(2.4, bw * .22)); g.fillRect(m - d / 2, Y(V.h[i]), d, Math.max(1, Y(V.l[i]) - Y(V.h[i]))); g.fillRect(x, Y(V.o[i]) - d / 2, w / 2, d); g.fillRect(m, Y(V.c[i]) - d / 2, w / 2, d); continue }
    const rong = w > 3 && (S.nen === 'rong' && len || q.tam && i === n - 1); g.fillRect(m - .6, Y(V.h[i]), 1.2, a - Y(V.h[i])); g.fillRect(m - .6, b, 1.2, Y(V.l[i]) - b);
    if (rong) { g.strokeStyle = c; g.lineWidth = 1.4; g.lineJoin = 'miter'; g.strokeRect(x + .7, a, w - 1.4, b - a) } else g.fillRect(x, a, w, b - a);
  }
}
function veTinHieu(i0, i1, C, hg) {
  const tg = (x, y, d, c) => { g.fillStyle = c; g.beginPath(); g.moveTo(x, y); g.lineTo(x - 5, y + d * 7); g.lineTo(x + 5, y + d * 7); g.fill() };
  if (T.bd) { for (const i of T.bd.ch) if (i >= i0 && i <= i1) { g.fillStyle = CB.bd[2]; g.beginPath(); g.arc(X(i), Y(q.l[i]) + 8, 3, 0, 7); g.fill() } for (const i of T.bd.mu) if (i >= i0 && i <= i1) tg(X(i), Y(q.l[i]) + 6, 1.4, C.len) }
  const cho = []; for (const [i, d] of T.fl.slice().reverse()) if (i >= i0 && i <= i1) {
    const c = d > 0 ? '#1456e8' : '#d3123f', t = so(q.c[i], dsn), ds = [i - 2, i - 1, i, i + 1, i + 2].filter(j => j >= 0 && j < n), y0 = d > 0 ? Math.max(...ds.map(j => Y(V.l[j]))) : Math.min(...ds.map(j => Y(V.h[j]))); g.font = '700 11px' + CHU; const w = Math.max(g.measureText(t).width, 30) + 10, x = kep(X(i) - w / 2, 2, pw - w - 2), y = d > 0 ? y0 + 12 : y0 - 43;
    if (bw < 3 || y < 2 || y > hg - 32 || cho.some(o => x < o[0] + o[2] + 3 && o[0] < x + w + 3 && Math.abs(o[1] - y) < 33)) { tg(X(i), d > 0 ? Y(V.l[i]) + 4 : Y(V.h[i]) - 4, d, c); continue }
    cho.push([x, y, w]); hop(x, y, w, 30, c, 5); tg(X(i), d > 0 ? y - 6 : y + 36, d, c); chu(dl.co && S.khung === 'N' ? (d > 0 ? 'MUA' : 'BÁN') : d > 0 ? 'XANH' : 'ĐỎ', x + w / 2, y + 9, '#fff', 'center', '700 10px'); chu(t, x + w / 2, y + 21, '#fff', 'center', '700 11px')
  }
  if (T.wy) { for (const y of [T.wy.T, T.wy.B]) ke(Math.max(0, X(T.wy.k)), N(Y(y)), pw, N(Y(y)), CB.wy[2], [6, 4]); for (const e of T.wy.E) if (e.i >= i0 && e.i <= i1) { g.font = '700 11px' + CHU; const w = g.measureText(e.t).width + 8, x = X(e.i) - w / 2, y = Y(e.y) + (e.d > 0 ? 16 : -16); hop(x, y - 8, w, 16, '#067f8f', 4); chu(e.t, X(e.i), y + .5, '#fff', 'center', '700 11px') } }
}
function vePhu(o, i0, i1, C) {
  const p = o.p, t = o.t, h = o.h; g.fillStyle = C.nen; g.fillRect(0, t, W, h); for (const x of L.nhanX) ke(N(x), t, N(x), t + h, C.luoi);
  let lo = p.lo, hi = p.hi; if (lo == null || hi == null) { let a = Infinity, b = -Infinity; const xet = v => { if (v != null) { a = Math.min(a, v); b = Math.max(b, v) } }; for (let i = i0; i <= i1; i++) { p.duong.forEach(d => xet(d[0][i])); if (p.cot) { xet(p.cot[i]); xet(0) } } if (!isFinite(a)) { a = 0; b = 1 } const e = (b - a || 1) * .08; lo = p.lo ?? a - e; hi = p.hi ?? b + e }
  const dau = p.chong ? 26 : 8, y = v => t + dau + (hi - v) / (hi - lo) * (h - dau - 5); o.y = y; o.inv = yy => hi - (yy - t - dau) / (h - dau - 5) * (hi - lo);
  g.save(); g.beginPath(); g.rect(0, t, pw, h); g.clip(); const w = Math.max(1, Math.floor(bw * .74));
  if (p.nen) { g.fillStyle = 'rgba(126,87,255,.1)'; g.fillRect(0, y(p.nen[1]), pw, y(p.nen[0]) - y(p.nen[1])) } for (const m of p.muc || []) ke(0, N(y(m)), pw, N(y(m)), C.vien, [4, 4]);
  if (p.chong) for (let i = i0; i <= i1; i++) { const x = Math.round(X(i) - w / 2), k = [0, p.chong[0][i], p.chong[1][i], 20]; ['#f0322f', '#f5d90a', '#12903a'].forEach((c, j) => { g.fillStyle = c; g.fillRect(x, y(k[j + 1]), w, y(k[j]) - y(k[j + 1])) }) }
  if (p.cot) for (let i = i0; i <= i1; i++) { g.fillStyle = p.cot[i] >= 0 ? C.len : C.xuong; const a = y(Math.max(0, p.cot[i])); g.fillRect(Math.round(X(i) - w / 2), a, w, Math.max(1, y(Math.min(0, p.cot[i])) - a)) }
  for (const [a, c] of p.duong) net(a, y, c, 1.7, i0, i1); g.restore();
  const nh = p.muc || (p.chong ? [0, 10, 20] : (() => { const b = buoc(hi - lo, Math.max(2, h / 34)), r = []; for (let v = Math.ceil(lo / b) * b; v <= hi; v += b) r.push(v); return r })()); const nho = Math.max(...nh.map(Math.abs)); let cu = -99; for (const v of nh) if (y(v) > t + 7 && y(v) < t + h - 3 && Math.abs(y(v) - cu) > 13) { cu = y(v); chu(p.nhan ? p.nhan(v) : so(v, nho >= 10 ? 0 : 2), pw + 6, cu, C.mo) }
  ke(0, N(t), W, N(t), C.vien);
}
/* lớp trên: đường chữ thập và số liệu theo con trỏ */
function veTro() {
  if (!q || !W) return; g = g2; g.clearRect(0, 0, W, H); const C = M(), D = H - 26; let i = n - 1;
  if (tro && tro.x < pw && tro.y < D) {
    const j = Math.round(viTri(tro.x)); i = kep(j, 0, n - 1); const x = N(X(j)); ke(x, 0, x, D, C.mo, [4, 4]); ke(0, N(tro.y), pw, N(tro.y), C.mo, [4, 4]);
    const o = O.find(o => tro.y >= o.t && tro.y < o.t + o.h), v = o && (o.k === 'gia' ? nhanGia(giaTai(tro.y)) : o.inv ? (o.p.nhan ? o.p.nhan(o.inv(tro.y)) : so(o.inv(tro.y))) : ''); hop(pw + 1, tro.y - 10, W - pw - 2, 20, C.nhan); chu(v, pw + 6, tro.y + .5, '#fff', 'left', '600 12px');
    const t = j >= n ? `+${j - n + 1} ${S.khung === 'N' ? 'phiên' : 'tuần'}` : j < 0 ? '' : thu(q.t[j]) + ' ' + ngayD(q.t[j]); if (t) { g.font = '600 12px' + CHU; const w = g.measureText(t).width + 14, xx = kep(x - w / 2, 0, pw - w); hop(xx, D + 2, w, 22, C.nhan); chu(t, xx + 7, D + 13.5, '#fff', 'left', '600 12px') }
  }
  for (const o of O.slice(1)) { let x = 8; const v = [[o.p.ten, C.chu], ...o.p.gt(i)]; g.font = '600 12px' + CHU; const w = v.reduce((s, z) => s + g.measureText(z[0]).width + 10, 0); g.globalAlpha = .82; hop(4, o.t + 4, Math.min(w, pw - 8), 19, C.nen); g.globalAlpha = 1; for (const [t, c] of v) { if (x + g.measureText(t).width > pw - 4) break; chu(t, x, o.t + 14, c, 'left', '600 12px'); x += g.measureText(t).width + 10 } }
  const p = i ? q.c[i - 1] : q.o[i], ch = q.c[i] - p, m = ch >= 0 ? C.len : C.xuong, s = (t, v) => ` <span>${t} <span style="color:${m};margin:0">${v}</span></span> `;
  cg.innerHTML = `<div><b>${esc(dl.ma)}</b> <span style="color:var(--m)">${W < 600 ? '' : esc(dl.ten) + ' · '}${S.khung === 'N' ? 'Ngày' : 'Tuần'}</span>${s('Mở', so(q.o[i], dsn))}${s('Cao', so(q.h[i], dsn))}${s('Thấp', so(q.l[i], dsn))}${s('Đóng', so(q.c[i], dsn))}<span style="color:${m}">${ch > 0 ? '+' : ch < 0 ? '−' : ''}${so(Math.abs(ch), dsn)} (${pt(p ? ch / p * 100 : 0)})</span>${s('KL', q.tam && i === n - 1 && !q.v[i] ? 'chưa có' : kl(q.v[i]))}</div>` + (T.duong.length || T.ss ? `<div>${T.duong.filter(d => !(d.bo && d.a[i] == null)).map(d => `<span style="color:${d.c}">${d.ten} ${so(d.a[i], dsn)}</span>`).join(' ')}${T.ss ? `<span style="color:${CB.ss[2]}">VN-Index ${so(T.ss[i])}</span>` : ''}</div>` : '');
}

/* ========== 5. HÌNH VẼ ==========
   Mỗi điểm lưu ngày + số nến vượt quá nến cuối + giá, nên đổi khung Ngày/Tuần hình vẫn đúng chỗ. */
const diem = (i, v) => { i = Math.max(0, Math.round(i)); return i < n ? { d: q.t[i], k: 0, v } : { d: q.t[n - 1], k: i - n + 1, v } };
const chiSo = p => { let a = 0, b = n - 1; while (a < b) { const m = a + b >> 1; q.t[m] >= p.d ? b = m : a = m + 1 } return a + (p.k || 0) };
const td = p => [X(chiSo(p)), Y(p.v)];
function diemTu(x, y, hut = S.hut) { const i = Math.round(viTri(x)); let v = giaTai(y); if (hut && q.c[i] != null) { const g0 = [q.o[i], q.h[i], q.l[i], q.c[i]].map(z => [Math.abs(Y(z) - y), z]).sort((a, b) => a[0] - b[0])[0]; if (g0[0] < 14) v = g0[1] } return diem(i, v) }
function doan(h) {
  const P = h.p.map(td), [a, b, c] = P;
  switch (h.l) {
    case 'xh': return b ? [[a, b]] : [];
    case 'tia': { if (!b) return []; const dx = b[0] - a[0], dy = b[1] - a[1], k = Math.abs(dx) < .01 ? 1e4 : Math.max(1, ((dx > 0 ? pw + 50 : -50) - a[0]) / dx); return [[a, [a[0] + dx * k, a[1] + dy * k]]] }
    case 'ngang': return [[[0, a[1]], [pw, a[1]]]]; case 'doc': return [[[a[0], 0], [a[0], O[0].h]]];
    case 'kenh': { if (!b) return []; const r = [[a, b]]; if (c) { const y = a[1] + (Math.abs(b[0] - a[0]) < .01 ? 0 : (c[0] - a[0]) / (b[0] - a[0]) * (b[1] - a[1])), d = c[1] - y; r.push([[a[0], a[1] + d], [b[0], b[1] + d]]) } return r }
    case 'hcn': case 'do': return b ? [[a, [b[0], a[1]]], [[b[0], a[1]], b], [b, [a[0], b[1]]], [[a[0], b[1]], a]] : [];
    case 'fib': return b ? [[a, b], ...FIB.map(([k]) => { const y = Y(h.p[1].v + (h.p[0].v - h.p[1].v) * k), x = Math.min(a[0], b[0]); return [[x, y], [Math.max(a[0], b[0], x + 60), y]] })] : [];
    case 'mua': return [[a, [b[0], a[1]]], [[a[0], b[1]], b], [[a[0], c[1]], c], [[a[0], b[1]], [a[0], c[1]]], [b, c]];
    case 'but': return P.slice(1).map((p, i) => [P[i], p]); case 'chu': { const w = h.rong || 60; return [[[a[0], a[1]], [a[0] + w, a[1]]]] }
  } return [];
}
function veHinh(h, dang) {
  const P = h.p.map(td), [a, b, c] = P, D = doan(h), m = h.m || '#2f7bff', C = M(), nhanH = (t, x, y, mau, al = 'center') => { g.font = '600 12px' + CHU; const w = g.measureText(t).width + 12, xx = al === 'center' ? x - w / 2 : x; hop(xx, y - 11, w, 22, mau, 4); chu(t, xx + 6, y + .5, '#fff', 'left', '600 12px') };
  if (h.l === 'hcn' && b) { g.globalAlpha = .16; g.fillStyle = m; g.fillRect(a[0], a[1], b[0] - a[0], b[1] - a[1]); g.globalAlpha = 1 }
  if (h.l === 'kenh' && c) { const [s, t] = D; g.globalAlpha = .12; g.fillStyle = m; g.beginPath(); for (const p of [s[0], s[1], t[1], t[0]]) g.lineTo(...p); g.fill(); g.globalAlpha = 1 }
  if (h.l === 'fib' && b) { ke(...a, ...b, C.mo, [4, 4]); const [x0, x1] = [D[1][0][0], D[1][1][0]]; let cu = null; FIB.forEach(([k, cl]) => { const v = h.p[1].v + (h.p[0].v - h.p[1].v) * k, y = Y(v); if (cu != null) { g.globalAlpha = .1; g.fillStyle = cl; g.fillRect(x0, cu, x1 - x0, y - cu); g.globalAlpha = 1 } cu = y; ke(x0, y, x1, y, cl, null, 1.3); chu(`${so(k, 3)} (${so(v, dsn)})`, x0 > 118 ? x0 - 6 : x0 + 4, x0 > 118 ? y : y - 8, cl, x0 > 118 ? 'right' : 'left', '600 11px') }) }
  else if (h.l === 'mua') { const e = h.p[0].v, t = h.p[1].v, s = h.p[2].v, w = b[0] - a[0], mx = a[0] + w / 2; g.globalAlpha = .2; g.fillStyle = C.len; g.fillRect(a[0], a[1], w, b[1] - a[1]); g.fillStyle = C.xuong; g.fillRect(a[0], a[1], w, c[1] - a[1]); g.globalAlpha = 1; ke(a[0], a[1], b[0], a[1], C.mo, null, 1.5); nhanH(`Chốt ${so(t, dsn)} (${pt((t / e - 1) * 100, 1)})`, mx, b[1] - 13, '#087a63'); nhanH(`Cắt ${so(s, dsn)} (${pt((s / e - 1) * 100, 1)})`, mx, c[1] + 13, '#c21f30'); nhanH(`Mua ${so(e, dsn)}, lãi/lỗ ${e > s ? so((t - e) / (e - s), 1) : '–'}`, mx, a[1], '#454d63') }
  else if (h.l === 'do' && b) { const i = chiSo(h.p[0]), j = chiSo(h.p[1]), d = h.p[1].v - h.p[0].v, mau = d >= 0 ? '#2f7bff' : '#d9303f'; let v = 0; for (let k = Math.min(i, j); k <= Math.min(n - 1, Math.max(i, j)); k++) v += q.v[k]; g.globalAlpha = .18; g.fillStyle = mau; g.fillRect(a[0], a[1], b[0] - a[0], b[1] - a[1]); g.globalAlpha = 1; const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2; ke(mx, a[1], mx, b[1], mau, null, 1.5); ke(a[0], my, b[0], my, mau, null, 1.5); const y = d >= 0 ? b[1] - 28 : b[1] + 28, kx = kep(mx, 92, pw - 92); nhanH(`${d >= 0 ? '+' : '−'}${so(Math.abs(d), dsn)} (${pt(d / h.p[0].v * 100)})`, kx, y - 11, mau); nhanH(`${Math.abs(j - i)} nến, KL ${kl(v)}`, kx, y + 11, mau) }
  else if (h.l === 'chu') { g.font = `600 ${12 + (h.w || 2)}px` + CHU; h.rong = g.measureText(h.t || '').width; chu(h.t || '', a[0], a[1], m, 'left', `600 ${12 + (h.w || 2)}px`) }
  else { g.lineCap = 'round'; for (const [s, t] of D) ke(...s, ...t, m, null, h.w || 2); g.lineCap = 'butt'; if (h.l === 'ngang') { g.font = '700 11px' + CHU; const t = so(h.p[0].v, dsn), w = g.measureText(t).width + 10; hop(pw - w - 3, a[1] - 9, w, 18, m); chu(t, pw - w + 2, a[1] + .5, '#fff', 'left', '700 11px') } }
  if (dang && h.l !== 'but') for (const p of P) { g.fillStyle = C.nen; g.strokeStyle = '#2f7bff'; g.lineWidth = 2; g.beginPath(); g.arc(p[0], p[1], 5, 0, 7); g.fill(); g.stroke() }
}
const cachDoan = (x, y, [a, b]) => { const dx = b[0] - a[0], dy = b[1] - a[1], k = kep(((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy || 1), 0, 1); return Math.hypot(x - a[0] - k * dx, y - a[1] - k * dy) };
function trung(x, y, r) { if (S.an || y > O[0].h) return null; const A = hinh(); if (A[chon] && A[chon].l !== 'but') { const j = A[chon].p.findIndex(p => { const [a, b] = td(p); return Math.hypot(a - x, b - y) < r + 5 }); if (j >= 0) return [chon, j] } for (let i = A.length - 1; i >= 0; i--) if (doan(A[i]).some(d => cachDoan(x, y, d) < r + (A[i].l === 'chu' ? 5 : 0))) return [i, -1]; return null }
const ghiNho = () => { UN.push(JSON.stringify(hinh())); if (UN.length > 60) UN.shift(); RE = [] };
const luiLai = (a, b) => { if (!a.length) return; b.push(JSON.stringify(hinh())); VE[dl.ma] = JSON.parse(a.pop()); chon = -1; luu(); capNut(); veLai() };
function xoaChon() { if (chon < 0) return; ghiNho(); hinh().splice(chon, 1); chon = -1; luu(); capNut(); veLai() }
function xong(h) { ghiNho(); delete h.buoc; hinh().push(h); chon = h.l === 'but' ? -1 : hinh().length - 1; if (h.l !== 'but') cc = ''; tam = null; luu(); capNut(); veLai() }
function veThanhHinh() {
  const h = dl && hinh()[chon]; hd.hidden = !h; if (!h) return; const coMau = !['fib', 'mua'].includes(h.l);
  hd.innerHTML = (coMau ? BANGMAU.map(m => `<button data-mauve="${m}" aria-label="Màu ${m}" aria-pressed="${h.m === m}"><i style="background:${m}"></i></button>`).join('') + `<button data-net title="Đổi độ dày">Nét ${h.w || 2}</button>` : '') + (h.l === 'chu' ? '<button data-sua>Sửa chữ</button>' : '') + '<button data-xoa>Xóa</button>';
}
function nhapChu(x, y, cu, xongChu) { ho.querySelector('.bp-nhap')?.remove(); const e = document.createElement('input'); e.className = 'bp-nhap'; e.id = 'bp-chu'; e.maxLength = 80; e.placeholder = 'Gõ rồi nhấn Enter'; e.setAttribute('aria-label', 'Ghi chú'); e.value = cu || ''; e.style.left = kep(x, 4, Math.max(4, W - 206)) + 'px'; e.style.top = kep(y - 19, 4, H - 44) + 'px'; ho.append(e); setTimeout(() => e.focus(), 0); let hetRoi = false; const het = ok => { if (hetRoi) return; hetRoi = true; const t = e.value.trim(); e.remove(); if (ok && t) xongChu(t) }; e.onkeydown = v => { v.stopPropagation(); if (v.key === 'Enter') het(true); if (v.key === 'Escape') het(false) }; e.onblur = () => het(true) }

/* ========== 6. CHUỘT VÀ CẢM ỨNG ========== */
const NG = new Map(); let K = null; const vt = e => { const r = c2.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top } };
const giuThang = () => { if (!tay) { tay = { lo: L.lo, hi: L.hi }; capNut() } };
const vungTai = p => { if (p.x > pw) return p.y < O[0].h ? 'gia' : ''; if (p.y > H - 26) return 'gio'; const o = O.slice(1).find(o => Math.abs(p.y - o.t) < 5); return o ? 'chia' : 'nen' };
const phong = (he, x) => { const i = viTri(x); bw *= he; gioiHan(); phai = i + (pw - x) / bw; gioiHan() };
c2.addEventListener('pointerdown', e => {
  if (e.button || !q) return; ho.focus({ preventScroll: true }); menu.hidden = true; const p = vt(e); NG.set(e.pointerId, p); try { c2.setPointerCapture(e.pointerId) } catch (_) { }
  if (NG.size === 2) { const [a, b] = [...NG.values()]; K = { l: 'chum', d: Math.hypot(a.x - b.x, a.y - b.y), bw, x: (a.x + b.x) / 2, i: viTri((a.x + b.x) / 2) }; tam = null; return }
  tro = p; if (doTam) { doTam = null; if (!cc) veLai() } const v = vungTai(p);
  if (cc && v === 'nen' && p.y < O[0].h) {
    const s = diemTu(p.x, p.y);
    if (cc === 'chu') { nhapChu(p.x, p.y, '', t => xong({ l: 'chu', p: [s], m: S.mauve, t })); cc = ''; capNut(); return }
    if (cc === 'mua') { const i = chiSo(s), j = i + Math.max(8, Math.round(Math.min(170, pw * .35) / bw)); xong({ l: 'mua', p: [s, diem(j, s.v * 1.1), diem(j, s.v * .95)] }); return }
    if (cc === 'but') { tam = { l: 'but', p: [diemTu(p.x, p.y, 0)], m: S.mauve }; K = { l: 'but' }; return }
    if (CONGCU[cc][2] === 1) { xong({ l: cc, p: [s], m: S.mauve }); return }
    if (!tam) tam = { l: cc, p: [s, s], m: S.mauve, buoc: 1 }; else tam.p[tam.buoc] = s; K = { l: 'dat', x: p.x, y: p.y }; capNut(); veLai(); return
  }
  if (v === 'gia') { giuThang(); K = { l: 'gia', y: p.y, lo: tay.lo, hi: tay.hi }; return } if (v === 'gio') { K = { l: 'gio', x: p.x, bw }; return }
  if (v === 'chia') { const o = O.slice(1).find(o => Math.abs(p.y - o.t) < 5); K = { l: 'chia', k: o.k, y: p.y, h: o.h }; return }
  const t = trung(p.x, p.y, e.pointerType === 'mouse' ? 6 : 14); if (t) { chon = t[0]; K = { l: 'hinh', j: t[1], x: p.x, y: p.y, goc: JSON.stringify(hinh()[chon]), moi: 0 }; c2.style.touchAction = 'none'; capNut(); veLai(); return }
  if (chon >= 0) { chon = -1; capNut() } K = { l: 'keo', x: p.x, y: p.y, phai, lo: L.lo, hi: L.hi, doc: p.y < O[0].h }; c2.style.cursor = 'grabbing'; veLai();
});
c2.addEventListener('pointermove', e => {
  if (!q) return; const p = vt(e); if (NG.has(e.pointerId)) NG.set(e.pointerId, p); tro = p;
  if (K?.l === 'chum' && NG.size === 2) { const [a, b] = [...NG.values()], x = (a.x + b.x) / 2; bw = K.bw * Math.hypot(a.x - b.x, a.y - b.y) / (K.d || 1); gioiHan(); phai = K.i + (pw - x) / bw; veLai(); return }
  if (tam && tam.l !== 'but') { tam.p[tam.buoc] = diemTu(p.x, p.y); veLai(); return }
  if (!K) { if (!cc) c2.style.cursor = { gia: 'ns-resize', gio: 'ew-resize', chia: 'row-resize' }[vungTai(p)] || (trung(p.x, p.y, 6) ? 'pointer' : 'crosshair'); veTro(); return }
  if (K.l === 'keo') { phai = K.phai - (p.x - K.x) / bw; if (tay && K.doc) { const d = (p.y - K.y) / L.h * (K.hi - K.lo); tay = { lo: K.lo + d, hi: K.hi + d } } }
  else if (K.l === 'gia') { const m = (K.lo + K.hi) / 2, r = (K.hi - K.lo) / 2 * Math.exp((p.y - K.y) * .005); tay = { lo: m - r, hi: m + r } }
  else if (K.l === 'gio') { bw = K.bw * Math.exp((K.x - p.x) * -.005); gioiHan() }
  else if (K.l === 'chia') S.cao[K.k] = kep((K.h + K.y - p.y) / (H - 26), .07, .5);
  else if (K.l === 'but') tam.p.push(diemTu(p.x, p.y, 0));
  else if (K.l === 'hinh') {
    if (!K.moi) { if (Math.hypot(p.x - K.x, p.y - K.y) < 3) return; ghiNho(); K.moi = 1; capNut() } const h = JSON.parse(K.goc);
    if (K.j >= 0) { const s = diemTu(p.x, p.y); h.p[K.j] = s; if (h.l === 'mua') { const [E, A, B] = h.p; if (K.j === 1) { A.v = Math.max(A.v, E.v); B.d = A.d; B.k = A.k } if (K.j === 2) { B.v = Math.min(B.v, E.v); A.d = B.d; A.k = B.k } if (K.j === 0) E.v = kep(E.v, B.v, A.v) } }
    else { const di = Math.round((p.x - K.x) / bw), dy = p.y - K.y; h.p = h.p.map(z => diem(chiSo(z) + di, giaTai(Y(z.v) + dy))) } hinh()[chon] = h
  } veLai();
});
const buong = e => {
  NG.delete(e.pointerId); const p = vt(e), k = K; if (k?.l === 'chum') { if (!NG.size) K = null; return } K = null; c2.style.cursor = cc ? 'crosshair' : ''; c2.style.touchAction = '';
  if (e.type === 'pointercancel') { if (tam?.l === 'but') tam = null; veLai(); return }
  if (k?.l === 'dat' && tam) { const keo = Math.hypot(p.x - k.x, p.y - k.y) > 6; if (tam.buoc > 1 || tam.sau || keo) { const can = CONGCU[tam.l][2]; if (tam.buoc + 1 >= can) { const h = tam; delete h.sau; if (h.l === 'do') { delete h.buoc; doTam = h; tam = null; cc = ''; capNut(); veLai() } else xong(h); return } tam.buoc++; tam.p[tam.buoc] = tam.p[tam.buoc - 1] } else tam.sau = 1; capNut(); veLai() }
  if (k?.l === 'but' && tam) { const h = tam; tam = null; if (h.p.length > 2) xong(h) } if (k?.l === 'hinh' && k.moi || k?.l === 'chia') luu();
};
c2.addEventListener('pointerup', buong); c2.addEventListener('pointercancel', buong); c2.addEventListener('pointerleave', () => { if (!K) { tro = null; veTro() } });
c2.addEventListener('dblclick', e => { const p = vt(e), v = vungTai(p); if (v === 'gia') { tay = null; capNut() } else if (v === 'gio') xemSo(W < 600 ? 70 : 130); veLai() });
c2.addEventListener('wheel', e => { if (!q) return; e.preventDefault(); const p = vt(e), d = e.deltaMode ? 30 : 1; if (vungTai(p) === 'gia') { giuThang(); const m = (tay.lo + tay.hi) / 2, r = (tay.hi - tay.lo) / 2 * Math.exp(e.deltaY * d * .0012); tay = { lo: m - r, hi: m + r } } else if (e.shiftKey || Math.abs(e.deltaX) > Math.abs(e.deltaY)) phai += (e.deltaX || e.deltaY) * d / bw * .6; else phong(Math.exp(-kep(e.deltaY * d, -160, 160) * .0016), Math.min(p.x, pw)); veLai() }, { passive: false });
const datCC = k => { cc = cc === k ? '' : k; tam = null; doTam = null; chon = -1; capNut(); veLai() };
ho.addEventListener('keydown', e => {
  if (!q || e.target.matches('input')) return; const k = e.key.toLowerCase(), c = e.ctrlKey || e.metaKey; let ok = true;
  if (c && k === 'z' && !e.shiftKey) luiLai(UN, RE); else if (c && (k === 'y' || k === 'z')) luiLai(RE, UN); else if (e.altKey && { t: 1, h: 1, v: 1, f: 1 }[k]) datCC({ t: 'xh', h: 'ngang', v: 'doc', f: 'fib' }[k]); else if (c || e.altKey) ok = false;
  else if (k === 'arrowleft') phai -= Math.max(1, 20 / bw); else if (k === 'arrowright') phai += Math.max(1, 20 / bw); else if (k === '+' || k === '=') phong(1.2, pw); else if (k === '-') phong(1 / 1.2, pw); else if (k === 'delete' || k === 'backspace') xoaChon();
  else if (k === 'escape') { if (cc || tam || chon >= 0 || doTam) { cc = ''; tam = doTam = null; chon = -1; capNut() } else toan(false) } else ok = false;
  if (ok) { e.preventDefault(); veLai() }
});
function toan(b) { goc.classList.toggle('bp-full', b); document.body.classList.toggle('bp-khoa', b); const e = $('[data-lenh=full]'); e.setAttribute('aria-pressed', b); e.title = b ? 'Thoát toàn màn hình (Esc)' : 'Toàn màn hình'; veLai() }
function doiKhung(k) { S.khung = k; khoaNhin = ''; luu(); nap(dl) }
goc.addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b || !q) { return } const d = b.dataset;
  if (d.lenh !== 'nen' && d.lenh !== 'cb' && !menu.contains(b)) menu.hidden = true;
  if ('cc' in d) datCC(d.cc); else if (d.khung) doiKhung(d.khung); else if (d.nen) { S.nen = d.nen; menu.hidden = true; tinh(); luu(); capNut(); veLai() }
  else if (d.truc) { S.kieutruc = S.kieutruc === d.truc ? 'thuong' : d.truc; tay = null; luu(); capNut(); veLai() }
  else if (d.kc) { if (d.kc === '5n') { if (S.khung !== 'T') doiKhung('T'); xemSo(n) } else { if (S.khung !== 'N') doiKhung('N'); xemSo(d.kc === 'nam' ? n - q.t.findIndex(t => t.slice(0, 4) === q.t[n - 1].slice(0, 4)) : Math.min(n, +d.kc)) } capNut(); veLai() }
  else if (d.mauve) { ghiNho(); hinh()[chon].m = S.mauve = d.mauve; luu(); capNut(); veLai() } else if ('net' in d) { ghiNho(); const h = hinh()[chon]; h.w = (h.w || 2) % 4 + 1; luu(); capNut(); veLai() } else if ('xoa' in d) xoaChon();
  else if ('sua' in d) { const h = hinh()[chon], [x, y] = td(h.p[0]); nhapChu(x, y, h.t, t => { ghiNho(); h.t = t; luu(); veLai() }) }
  else switch (d.lenh) {
    case 'tim': api.moTim(); break; case 'nen': case 'cb': moMenu(d.lenh, b); break; case 've': goc.classList.toggle('ve'); capNut(); break; case 'hoan': luiLai(UN, RE); break; case 'lai': luiLai(RE, UN); break;
    case 'mau': S.mau = S.mau === 'toi' ? 'sang' : 'toi'; luu(); capNut(); veLai(); break; case 'full': toan(!goc.classList.contains('bp-full')); break; case 'hut': S.hut = S.hut ? 0 : 1; luu(); capNut(); break; case 'an': S.an = S.an ? 0 : 1; chon = -1; luu(); capNut(); veLai(); break;
    case 'xoahet': if (hinh().length) { ghiNho(); VE[dl.ma] = []; chon = -1; luu(); capNut(); veLai() } break; case 'tudong': if (tay) tay = null; else giuThang(); capNut(); veLai(); break; case 'moi': xemSo(Math.min(n, W < 600 ? 70 : 130)); capNut(); veLai()
  }
});
menu.addEventListener('change', e => { const d = e.target.dataset; if (d.cb) S.bat[d.cb] = e.target.checked ? 1 : 0; else if (d.so) { S.so[d.so] = kep(Math.round(+e.target.value) || CB[d.so][1], 2, 250); e.target.value = S.so[d.so] } else return; tinh(); luu(); veLai() });
menu.addEventListener('keydown', e => { if (e.key === 'Escape') { menu.hidden = true; e.preventDefault() } });
document.addEventListener('keydown', e => { if (e.key === 'Escape' && !e.defaultPrevented && goc.classList.contains('bp-full') && !document.querySelector('dialog[open]')) { if (menu.hidden) toan(false); else menu.hidden = true } });
document.addEventListener('pointerdown', e => { if (!menu.hidden && !goc.contains(e.target)) menu.hidden = true });
const theoDoi = new ResizeObserver(() => { if (q) { const cu = pw; if (cu < 1 && boCuc()) xemSo(Math.min(n, W < 600 ? 70 : 130)); veLai() } }); theoDoi.observe(ho);

function nap(x) {
  const doiMa = dl?.ma !== x.ma; dl = x; q = x.layQ(x.ma, S.khung); n = q.c.length; if (doiMa) { UN = []; RE = []; chon = -1; tam = doTam = null; cc = '' }
  const mx = q.c[n - 1]; dsn = mx >= 500 ? 2 : mx >= 100 ? 1 : 2; tinh(); const k = x.ma + S.khung + n; $('.bp-ghi').textContent = 'Dữ liệu tới ' + ngayD(q.t[n - 1]);
  if (k !== khoaNhin) { khoaNhin = k; tay = null; if (boCuc()) xemSo(Math.min(n, W < 600 ? 70 : 130)) } capNut(); veLai();
}
return { nap, toan, ve: veLai, _t: () => ({ X, Y, n, pw, H, O, S, VE, bw }) };
};

/* ========== 7. BẢNG CHI TIẾT MÃ (biên độ, hiệu suất, tổng hợp kỹ thuật) ========== */
window.veChiTiet = (el, q, o, ct) => {
  const c = q.c, n = c.length, p = c[n - 1], tr = c[n - 2] ?? p, ds = p >= 500 ? 2 : p >= 100 ? 1 : 2, a52 = Math.max(0, n - 250), hi = Math.max(...q.h.slice(a52)), lo = Math.min(...q.l.slice(a52)), tb = (a, k) => { const x = a.slice(-k); return x.reduce((s, v) => s + v, 0) / x.length };
  const bien = (t, a, b) => `<div class="bien"><div><span>${t}</span></div><u><i style="left:${b > a ? kep((p - a) / (b - a) * 100, 0, 100) : 50}%"></i></u><div><b>${so(a, ds)}</b><b>${so(b, ds)}</b></div></div>`, dong = (t, v) => `<div class="tr"><span>${t}</span><b>${v}</b></div>`;
  const y0 = q.t.findLastIndex(d => d.slice(0, 4) < q.t[n - 1].slice(0, 4)), hs = [['1 tuần', n - 6], ['1 tháng', n - 22], ['3 tháng', n - 64], ['6 tháng', n - 127], ['Đầu năm', y0], ['1 năm', n - 251]].map(([t, i]) => [t, i >= 0 ? (p / c[i] - 1) * 100 : null]);
  /* chấm điểm: 12 đường trung bình + 6 chỉ báo dao động */
  const TB = [], DD = []; for (const k of [10, 20, 30, 50, 100, 200]) if (n > k) for (const v of [ct.sma(c, k)[n - 1], ct.ema(c, k)[n - 1]]) TB.push(p > v ? 1 : p < v ? -1 : 0);
  const e1 = ct.ema(c, 12), e2 = ct.ema(c, 26), m = e1.map((x, i) => x - e2[i]), sg = ct.ema(m, 9), r = ct.rsi(c, 14)[n - 1], h14 = Math.max(...q.h.slice(-14)), l14 = Math.min(...q.l.slice(-14)), wr = h14 > l14 ? (p - l14) / (h14 - l14) * 100 : 50, tp = c.map((x, i) => (x + q.h[i] + q.l[i]) / 3), t20 = tb(tp, 20), md = tb(tp.slice(-20).map(x => Math.abs(x - t20)), 20), cci = md ? (tp[n - 1] - t20) / (.015 * md) : 0, kn = (v, a, b) => v < a ? 1 : v > b ? -1 : 0;
  DD.push(kn(r, 30, 70), kn(wr, 20, 80), kn(cci, -100, 100), Math.sign(m[n - 1] - sg[n - 1]), Math.sign(p - c[n - 11]), Math.sign(m[n - 1]));
  const A = [...TB, ...DD], dem = (a, v) => a.filter(x => x === v).length, d = A.reduce((s, v) => s + v, 0) / A.length, kq = d > .5 ? 'Nghiêng mua mạnh' : d > .1 ? 'Nghiêng mua' : d < -.5 ? 'Nghiêng bán mạnh' : d < -.1 ? 'Nghiêng bán' : 'Trung lập', g = Math.PI * (1 - (d + 1) / 2), mau = d > .1 ? 'var(--up)' : d < -.1 ? 'var(--dn)' : 'var(--mut)', cung = (a, b, c) => { const P = t => `${(100 + 80 * Math.cos(Math.PI * (1 - t))).toFixed(1)} ${(96 - 80 * Math.sin(Math.PI * (1 - t))).toFixed(1)}`; return `<path d="M${P(a)}A80 80 0 0 1 ${P(b)}" fill="none" stroke="${c}" stroke-width="13"/>` };
  el.innerHTML = `<h2>${esc(o.ma)}: chi tiết mã</h2><div class="ctm"><div><h3>Biên độ giá</h3>${bien('Trong phiên', q.l[n - 1], q.h[n - 1])}${bien('52 tuần', lo, hi)}${dong('Giá trước đó', so(tr, ds))}${dong('Mở cửa', so(q.o[n - 1], ds))}${dong('Khối lượng', q.v[n - 1] ? kl(q.v[n - 1]) : 'chưa có')}${dong('Khối lượng TB 30 phiên', kl(tb(q.v, 30)))}${o.chiso ? '' : dong('Giá trị giao dịch', q.v[n - 1] ? so(q.v[n - 1] * p / 1e6, 1) + ' tỷ' : 'chưa có')}</div>
<div><h3>Hiệu suất</h3><div class="hs">${hs.map(([t, v]) => `<div style="background:var(${v == null ? '--zone' : v >= 0 ? '--gu' : '--gd'})"><b class="${v == null ? 'mut' : v >= 0 ? 'up' : 'dn'}">${pt(v, 1)}</b>${t}</div>`).join('')}</div></div>
<div><h3>Tổng hợp kỹ thuật (khung ngày)</h3><svg class="dh" viewBox="0 0 200 108" aria-hidden="true">${cung(0, .24, '#e02a3a')}${cung(.255, .445, '#f39aa2')}${cung(.46, .54, '#a9b0c0')}${cung(.555, .745, '#86d3a5')}${cung(.76, 1, '#12944a')}<path d="M100 96L${(100 + 62 * Math.cos(g)).toFixed(1)} ${(96 - 62 * Math.sin(g)).toFixed(1)}" stroke="var(--ink)" stroke-width="4" stroke-linecap="round"/><circle cx="100" cy="96" r="6" fill="var(--ink)"/></svg><p class="kq" style="color:${mau}">${kq}</p>${dong('Đường trung bình', `${dem(TB, 1)} mua, ${dem(TB, -1)} bán`)}${dong('Chỉ báo dao động', `${dem(DD, 1)} mua, ${dem(DD, 0)} trung lập, ${dem(DD, -1)} bán`)}<p class="nho mut" style="margin:8px 0 0">Đếm từ công thức chỉ báo, không phải khuyến nghị mua bán.</p></div></div>`;
};
})();
