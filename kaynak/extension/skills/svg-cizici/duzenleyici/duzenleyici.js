'use strict';
// NogAi SVG düzenleyicisi. Aynı dosya hem skill'in yerel sunucusunda hem NogAi Studio içinde çalışır;
// kaydetme ve aktarma yalnızca Kopru üzerinden yapılır.
(() => {
const NS = 'http://www.w3.org/2000/svg', XL = 'http://www.w3.org/1999/xlink';
// svg_temizle.py ile aynı izin listesi (test/deneme.py eşitliği denetler).
const OGELER = new Set('circle clipPath defs desc ellipse feBlend feColorMatrix feComponentTransfer feComposite feConvolveMatrix feDiffuseLighting feDisplacementMap feDistantLight feDropShadow feFlood feFuncA feFuncB feFuncG feFuncR feGaussianBlur feImage feMerge feMergeNode feMorphology feOffset fePointLight feSpecularLighting feSpotLight feTile feTurbulence filter g image line linearGradient marker mask metadata path pattern polygon polyline radialGradient rect stop style svg switch symbol text textPath title tspan use'.split(' '));
const NITELIKLER = new Set('alignment-baseline amplitude azimuth baseFrequency baseline-shift bias class clip-path clip-rule clipPathUnits color color-interpolation color-interpolation-filters cx cy d diffuseConstant direction display divisor dominant-baseline dx dy edgeMode elevation exponent fill fill-opacity fill-rule filter filterUnits flood-color flood-opacity font-family font-size font-size-adjust font-stretch font-style font-variant font-weight fr fx fy gradientTransform gradientUnits height href id image-rendering in in2 intercept k1 k2 k3 k4 kernelMatrix lengthAdjust letter-spacing lighting-color limitingConeAngle marker-end marker-mid marker-start markerHeight markerUnits markerWidth mask maskContentUnits maskUnits method mix-blend-mode mode numOctaves offset opacity operator order orient overflow paint-order pathLength patternContentUnits patternTransform patternUnits points pointsAtX pointsAtY pointsAtZ preserveAlpha preserveAspectRatio primitiveUnits r radius refX refY result role rotate rx ry scale seed shape-rendering slope spacing specularConstant specularExponent spreadMethod startOffset stdDeviation stitchTiles stop-color stop-opacity stroke stroke-dasharray stroke-dashoffset stroke-linecap stroke-linejoin stroke-miterlimit stroke-opacity stroke-width style surfaceScale tableValues targetX targetY text-anchor text-decoration text-rendering textLength transform type unicode-bidi values vector-effect version viewBox visibility width word-spacing writing-mode x x1 x2 xChannelSelector y y1 y2 yChannelSelector'.split(' '));
const RENKLER = { beyaz: ['#ffffff', '#2b2b2b', '#111111'], gri: ['#f1f2f4', '#6b7280', '#1f2937'], mavi: ['#e3eefb', '#2a65ad', '#12335c'], yesil: ['#e2f3e8', '#2c7a4b', '#143d26'], sari: ['#fdf1cf', '#a87708', '#4d3603'], kirmizi: ['#fbe4e2', '#b3372e', '#5c1a15'], mor: ['#ede7f8', '#6b4fa8', '#33225a'], turkuaz: ['#ddf2f2', '#1f7a80', '#0e3f43'], turuncu: ['#fde8d7', '#b85c14', '#582a06'], koyu: ['#334155', '#1e293b', '#ffffff'] };
const SEKIL_ADI = { zemin: 'Arka plan', dugum: 'Kutu', baglanti: 'Bağlantı', yazi: 'Yazı', ok: 'Çizgi', cizgi: 'Çizgi', grup: 'Çerçeve', izgara: 'Izgara' };

// ---------------------------------------------------------------- yardımcılar
const h = (ad, oz = {}, ...c) => {
  const e = document.createElement(ad);
  for (const [k, v] of Object.entries(oz)) if (v == null || v === false) continue; else if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else if (k in e && k !== 'list') e[k] = v; else e.setAttribute(k, v);
  e.append(...c.flat().filter((x) => x != null && x !== false)); return e;
};
const S = (ad, oz = {}, ...c) => { const e = document.createElementNS(NS, ad); for (const [k, v] of Object.entries(oz)) if (v != null) e.setAttribute(k, typeof v === 'number' ? n2(v) : v); e.append(...c); return e; };
const n2 = (v) => String(Math.round(v * 100) / 100);
const uzak = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
const sayilar = (t) => (String(t || '').match(/[-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?/gi) || []).map(Number);
const IKON = {
  sec: 'M4 2.5l9.5 6-4.3 1L7 13.8z', kutu: 'M2.5 4h13v10h-13z', yuvarlak: 'M5.500 4h7a3 3 0 0 1 3 3v4a3 3 0 0 1-3 3h-7a3 3 0 0 1-3-3V7a3 3 0 0 1 3-3z', elips: 'M9 4a6.500 5 0 1 0 0 10a6.500 5 0 1 0 0-10', karar: 'M9 2.500l6.500 6.500L9 15.500 2.500 9z', cizgi: 'M3 15L15 3', ok: 'M3 15L15 3M8.500 3H15v6.500', bag: 'M2.500 3h5v4h-5zM10.500 11h5v4h-5zM5 7v6h5.500', yazi: 'M3.500 5V3.500h11V5M9 3.500v11M7 14.500h4', kalem: 'M3 15l1-3.500L12.500 3l2.500 2.500L6.500 14z', resim: 'M2.500 3.500h13v11h-13zM2.500 12l3.500-3.500 3 3 2.500-2.500 4 4M11.500 6.500h.01', geri: 'M6.500 4L3 7.500 6.500 11M3 7.500h8a4 4 0 0 1 0 8H8', ileri: 'M11.500 4L15 7.500 11.500 11M15 7.500H7a4 4 0 0 0 0 8h3', arti: 'M9 4v10M4 9h10', eksi: 'M4 9h10', sigdir: 'M3 7V3h4M11 3h4v4M15 11v4h-4M7 15H3v-4',
  sola: 'M3 2.500v13M5.500 5h9v3h-9zM5.500 10.500h6v3h-6z', ortala: 'M9 2.500v13M4 5h10v3H4zM6 10.500h6v3H6z', saga: 'M15 2.500v13M3.500 5h9v3h-9zM6.500 10.500h6v3h-6z', uste: 'M2.500 3h13M5 5.500h3v9H5zM10.500 5.500h3v6h-3z', ortayat: 'M2.500 9h13M5 4h3v10H5zM10.500 6h3v6h-3z', alta: 'M2.500 15h13M5 3.500h3v9H5zM10.500 6.500h3v6h-3z', dagitx: 'M2.500 3v12M15.500 3v12M7 5h4v8H7z', dagity: 'M3 2.500h12M3 15.500h12M5 7h8v4H5z',
  one: 'M6 6h9v9H6zM3 11V3h8', arkaya: 'M3 3h9v9H3zM15 7v8H7', cogalt: 'M6.500 6.500h9v9h-9zM11.500 6.500v-4h-9v9h4', sil: 'M3.500 5h11M7 5V3h4v2M5 5l.7 10h6.600L13 5', grupla: 'M2.500 2.500h3M12.500 2.500h3v3M15.500 12.500v3h-3M5.500 15.500h-3v-3M2.500 5.500v-3M5.500 5.500h4v4h-4zM8.500 8.500h4v4h-4z', coz: 'M3 3h5v5H3zM10 10h5v5h-5z',
};
const ikon = (ad) => { const s = S('svg', { viewBox: '0 0 18 18', class: 's', 'aria-hidden': 'true' }); s.append(S('path', { d: IKON[ad] })); return s; };
const dg = (ad, ipucu, tik, oz = {}) => h('button', { type: 'button', title: ipucu, 'aria-label': ipucu, onclick: tik, ...oz }, ikon(ad));

// ---------------------------------------------------------------- temizleme (svg_temizle.py ile aynı kurallar)
const cssGuvenli = (d) => !/\\|\/\*|javascript:|expression\s*\(|image-set|-moz-binding|behavior\s*:|@import|src\s*\(/i.test(d) && [...d.matchAll(/url\s*\(([^)]*)\)?/gi)].every((m) => /^\s*["']?#[\w.:-]+["']?\s*$/.test(m[1]));
const veriGorsel = (d) => /^data:image\/(png|jpeg|jpg|gif|webp);base64,[A-Za-z0-9+/=\s]+$/i.test(d);
function temizle(metin) {
  if (/<!(DOCTYPE[^>]*\[|ENTITY)/i.test(metin)) throw new Error('SVG içinde varlık tanımı var, açılmadı.');
  const b = new DOMParser().parseFromString(metin, 'image/svg+xml');
  if (b.querySelector('parsererror') || b.documentElement.localName !== 'svg') throw new Error('Dosya geçerli bir SVG değil.');
  const isle = (e) => {
    if (e.namespaceURI !== NS) return false;
    if (e.localName === 'a') { const g = document.createElementNS(NS, 'g'); g.append(...e.childNodes); e.replaceWith(g); e = g; }
    if (!OGELER.has(e.localName) || (e.localName === 'metadata' && e.id !== 'evren-kaynak')) return false;
    for (const a of [...e.attributes]) {
      const ad = a.localName, d = a.value;
      let kal = NITELIKLER.has(ad) && (!a.namespaceURI || a.namespaceURI === XL) && cssGuvenli(d);
      if (/^(data|aria)-[a-z-]+$/.test(a.name)) kal = true;
      if (ad === 'href') kal = /^#[\w.:-]+$/.test(d.trim()) || (/^(image|feImage)$/.test(e.localName) && veriGorsel(d.trim()));
      if (a.name === 'xmlns' || a.name === 'xmlns:xlink' || a.name === 'xml:space') kal = true;
      if (!kal) e.removeAttributeNode(a);
    }
    if (e.localName === 'style') { if (/@|\\/.test(e.textContent) || !cssGuvenli(e.textContent)) return false; }
    for (const c of [...e.children]) if (!isle(c)) c.remove();
    return true;
  };
  isle(b.documentElement);
  return document.importNode(b.documentElement, true);
}

// ---------------------------------------------------------------- köprü: yerel sunucu veya NogAi Studio
const Kopru = typeof acquireVsCodeApi === 'function' ? (() => {
  const vs = acquireVsCodeApi(), bekleyen = new Map(); let no = 0, dinleyen = null, ilk = null;
  addEventListener('message', ({ data: m }) => {
    if (m.t === 'yanit') { const b = bekleyen.get(m.no); bekleyen.delete(m.no); if (m.hata) b?.[1](new Error(m.hata)); else b?.[0](m.sonuc); }
    else if (m.t === 'veri') { if (ilk) { ilk(m); ilk = null; } else dinleyen?.(m); }
  });
  const iste = (t, ek) => new Promise((c, r) => { bekleyen.set(++no, [c, r]); vs.postMessage({ t, no, ...ek }); });
  return { yukle: () => new Promise((c) => { ilk = c; vs.postMessage({ t: 'hazir' }); }), kaydet: (svg) => iste('kaydet', { svg }), aktar: (a) => iste('aktar', a), dinle: (f) => { dinleyen = f; }, kirli: () => {} };
})() : (() => {
  let surum = '';
  const cek = async (yol, govde) => {
    let y; try { y = await fetch(yol, govde && { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(govde) }); } catch { throw new Error('Düzenleme ekranının bağlantısı kapandı. Sohbetten yeniden açın; kaydedilmemiş değişiklikler bu sekmede duruyor.'); }
    const v = await y.json(); if (!y.ok) throw Object.assign(new Error(v.hata || 'İşlem yapılamadı.'), { durum: y.status }); return v;
  };
  return {
    yukle: async () => { const v = await cek('veri'); surum = v.surum; return v; },
    kaydet: async (svg, zorla) => { const v = await cek('kaydet', { svg, surum, zorla }); surum = v.surum; return v; },
    aktar: (a) => cek('aktar', a),
    dinle: (f) => setInterval(async () => { try { const v = await cek('veri?surum=' + surum); if (!v.ayni && v.surum !== surum) f(v, () => { surum = v.surum; }); } catch { /* sonraki turda yeniden */ } }, 2000),
  };
})();

// ---------------------------------------------------------------- ekran
const kaydir = h('div', { className: 'kaydir', tabIndex: 0, 'aria-label': 'Çizim alanı' }), sahne = h('div', { className: 'sahne' }), belgeKap = h('div', { className: 'belge' }), kaplama = S('svg', { class: 'kaplama' });
const golge = belgeKap.attachShadow({ mode: 'open' });
sahne.append(belgeKap, kaplama); kaydir.append(sahne);
const adYazi = h('b'), durum = h('span', { className: 'durum', role: 'status' }), zoomYazi = h('output'), sag = h('aside', { className: 'sag', 'aria-label': 'Özellikler' });
const bGeri = dg('geri', 'Geri al (Ctrl+Z)', () => gecmisGit(-1)), bIleri = dg('ileri', 'Yinele (Ctrl+Y)', () => gecmisGit(1)), bKaydet = h('button', { type: 'button', className: 'ana', onclick: () => kaydet() }, 'Kaydet');
const cubuk = h('div', { className: 'cubuk', hidden: true, role: 'alert' });
const ARACLAR = [['sec', 'Seç (V)'], ['kutu', 'Kutu (R)'], ['yuvarlak', 'Yuvarlak kutu'], ['elips', 'Elips (E)'], ['karar', 'Karar kutusu (K)'], ['yazi', 'Yazı (T)'], null, ['bag', 'Kutuları bağla (B)'], ['ok', 'Ok (A)'], ['cizgi', 'Çizgi (L)'], ['kalem', 'Serbest çizim (P)'], ['resim', 'Resim ekle']];
const aracDugme = {};
const sol = h('nav', { className: 'sol', 'aria-label': 'Araçlar' }, ARACLAR.map((a) => (a ? (aracDugme[a[0]] = dg(a[0], a[1], () => aracSec(a[0]))) : h('hr'))));
document.getElementById('kok').append(
  h('header', { className: 'ust' }, adYazi, durum, h('span', { className: 'bos' }), bGeri, bIleri, dg('eksi', 'Uzaklaştır (Ctrl+-)', () => zoomla(1 / 1.2)), zoomYazi, dg('arti', 'Yakınlaştır (Ctrl++)', () => zoomla(1.2)), dg('sigdir', 'Ekrana sığdır (Ctrl+0)', () => ekranaSigdir()), h('button', { type: 'button', onclick: () => aktarAc() }, 'Aktar'), bKaydet),
  sol, h('main', { className: 'orta' }, kaydir, cubuk), sag);

let svg = null, secili = [], arac = 'sec', zoom = 1, VB = [0, 0, 800, 600], icGrup = null, izgara = false, sayacId = 1;
let gecmis = [], yer = -1, kayitli = '', metinKutu = null, pano = [];
const PAY = 160;

function mesaj(m, dugmeler = [], hata = false) { cubuk.replaceChildren(h('span', { className: hata ? 'hata' : '' }, m), ...dugmeler, h('button', { type: 'button', onclick: () => { cubuk.hidden = true; } }, 'Kapat')); cubuk.hidden = false; clearTimeout(mesaj.z); if (!hata && !dugmeler.length) mesaj.z = setTimeout(() => { cubuk.hidden = true; }, 5000); }
const sar = (f) => async (...a) => { try { return await f(...a); } catch (e) { mesaj(e.message, [], true); } };

// ---------------------------------------------------------------- belge
function yukle(metin, koru) {
  const yeni = temizle(metin);
  const kim = koru ? secili.map((e) => e.id) : [];
  golge.replaceChildren(yeni); svg = yeni; svg.style.cssText = 'width:100%;height:100%;display:block;overflow:visible'; icGrup = null;
  const v = sayilar(svg.getAttribute('viewBox')); VB = v.length === 4 ? v : [0, 0, parseFloat(svg.getAttribute('width')) || 800, parseFloat(svg.getAttribute('height')) || 600];
  for (const e of hedefler()) if (!e.id) e.id = yeniId();
  belgeKap.classList.toggle('seffaf', !zemin());
  secili = kim.map((k) => svg.getElementById?.(k) || svg.querySelector('#' + CSS.escape(k))).filter(Boolean);
  boyutla(); ciz();
}
const zemin = () => svg.querySelector('[data-evren=zemin]');
const metinAl = () => { const k = svg.cloneNode(true); k.removeAttribute('style'); return new XMLSerializer().serializeToString(k) + '\n'; };
function yeniId() { let k; do k = 'e' + sayacId++; while (svg.querySelector('#' + k)); return k; }
const GIZLI = new Set(['defs', 'symbol', 'title', 'desc', 'metadata', 'style', 'linearGradient', 'radialGradient', 'clipPath', 'mask', 'pattern', 'marker', 'filter']);
const hedefler = (ust = icGrup || svg) => [...ust.children].filter((e) => e.namespaceURI === NS && !GIZLI.has(e.localName) && e.dataset.evren !== 'zemin');

function kaydetGecmis() {
  const m = metinAl(); if (gecmis[yer] === m) return;
  gecmis = gecmis.slice(Math.max(0, yer - 99), yer + 1); gecmis.push(m); yer = gecmis.length - 1; durumCiz();
}
function gecmisGit(y) { metinBitir(); if (gecmis[yer + y] == null) return; yer += y; yukle(gecmis[yer], true); durumCiz(); }
const kirli = () => gecmis[yer] !== kayitli;
function durumCiz() { bGeri.disabled = yer <= 0; bIleri.disabled = yer >= gecmis.length - 1; bKaydet.disabled = !kirli(); durum.textContent = kirli() ? 'Kaydedilmemiş değişiklik var' : 'Kaydedildi'; Kopru.kirli?.(kirli()); }
addEventListener('beforeunload', (e) => { if (svg && kirli() && typeof acquireVsCodeApi !== 'function') e.preventDefault(); });

/** Değişikliği uygular, geçmişe yazar ve ekranı tazeler. */
function degistir(f) { f?.(); tuvalBuyut(); kaydetGecmis(); ciz(); }

// ---------------------------------------------------------------- ölçü ve görünüm
function boyutla() {
  const w = VB[2] * zoom, y = VB[3] * zoom;
  const sx = Math.max(PAY, (kaydir.clientWidth - w) / 2), sy = Math.max(PAY, (kaydir.clientHeight - y) / 2);
  sahne.style.width = w + 2 * sx + 'px'; sahne.style.height = y + 2 * sy + 'px';
  for (const e of [belgeKap, kaplama]) Object.assign(e.style, { left: sx + 'px', top: sy + 'px', width: w + 'px', height: y + 'px' });
  svg.setAttribute('viewBox', VB.map(n2).join(' ')); kaplama.setAttribute('viewBox', VB.join(' ')); kaplama.setAttribute('preserveAspectRatio', 'none');
  zoomYazi.textContent = '%' + Math.round(zoom * 100);
}
function zoomla(k, ex, ey) {
  const r = kaydir.getBoundingClientRect(); ex ??= r.left + r.width / 2; ey ??= r.top + r.height / 2;
  const p = nokta({ clientX: ex, clientY: ey }); zoom = Math.min(16, Math.max(0.05, zoom * k)); boyutla();
  const q = ekran(p); kaydir.scrollLeft += q[0] - ex; kaydir.scrollTop += q[1] - ey; ciz(false);
}
function ekranaSigdir() { zoom = Math.min(3, Math.max(0.05, Math.min((kaydir.clientWidth - 60) / VB[2], (kaydir.clientHeight - 60) / VB[3]))); boyutla(); kaydir.scrollLeft = (sahne.offsetWidth - kaydir.clientWidth) / 2; kaydir.scrollTop = (sahne.offsetHeight - kaydir.clientHeight) / 2; ciz(false); }
const nokta = (e) => { const p = new DOMPoint(e.clientX, e.clientY).matrixTransform(svg.getScreenCTM().inverse()); return [p.x, p.y]; };
const ekran = (p) => { const q = new DOMPoint(p[0], p[1]).matrixTransform(svg.getScreenCTM()); return [q.x, q.y]; };
const matris = (e) => (e === svg ? new DOMMatrix() : DOMMatrix.fromMatrix(svg.getScreenCTM()).inverse().multiply(DOMMatrix.fromMatrix(e.getScreenCTM())));
/** Tuval koordinatında [x, y, w, h]. */
function kutu(e) {
  if (e.dataset?.kutu) return sayilar(e.dataset.kutu);
  let b; try { b = e.getBBox(); } catch { return [0, 0, 0, 0]; }
  const m = matris(e), p = [[b.x, b.y], [b.x + b.width, b.y], [b.x, b.y + b.height], [b.x + b.width, b.y + b.height]].map(([x, y]) => { const q = new DOMPoint(x, y).matrixTransform(m); return [q.x, q.y]; });
  const xs = p.map((q) => q[0]), ys = p.map((q) => q[1]), x = Math.min(...xs), y = Math.min(...ys);
  return [x, y, Math.max(...xs) - x, Math.max(...ys) - y];
}
const birlesik = (l) => { const k = l.map(kutu); const x = Math.min(...k.map((a) => a[0])), y = Math.min(...k.map((a) => a[1])); return [x, y, Math.max(...k.map((a) => a[0] + a[2])) - x, Math.max(...k.map((a) => a[1] + a[3])) - y]; };
function tuvalBuyut() {
  const z = zemin(); if (!z) return;
  const l = hedefler(svg); if (!l.length) return;
  const b = birlesik(l), x = Math.min(VB[0], b[0] - 16), y = Math.min(VB[1], b[1] - 16), sg = Math.max(VB[0] + VB[2], b[0] + b[2] + 16), al = Math.max(VB[1] + VB[3], b[1] + b[3] + 16);
  if (sg - x > VB[2] + .5 || al - y > VB[3] + .5) tuvalYaz([x, y, sg - x, al - y]);
}
function tuvalYaz(v) {
  const k = (parseFloat(svg.getAttribute('width')) || VB[2]) / VB[2]; const birim = /[a-z]+$/.exec(svg.getAttribute('width') || '')?.[0] || '';
  VB = v; svg.setAttribute('width', n2(v[2] * k) + birim); svg.setAttribute('height', n2(v[3] * k) + birim);
  const z = zemin(); if (z) ['x', 'y', 'width', 'height'].forEach((a, i) => z.setAttribute(a, n2(v[i])));
  const eski = [kaydir.scrollLeft, kaydir.scrollTop], o = belgeKap.getBoundingClientRect(); boyutla(); void o; [kaydir.scrollLeft, kaydir.scrollTop] = eski;
}

// ---------------------------------------------------------------- kutular ve bağlantılar (svg_belge.py ile aynı kural)
const rol = (g, ...r) => [...g.querySelectorAll('[data-rol]')].filter((c) => r.includes(c.dataset.rol));
const dugum = (g) => { const [x, y, w, y2] = sayilar(g.dataset.kutu); return { x: x + w / 2, y: y + y2 / 2, w, h: y2, sekil: g.dataset.sekil }; };
const dugumBul = (ad) => (ad ? svg.querySelector(`[data-kutu][data-ad="${CSS.escape(ad)}"]`) : null);
function sinir(d, hx, hy) {
  const dx = hx - d.x, dy = hy - d.y, a = d.w / 2, b = d.h / 2; if (!dx && !dy) return [d.x, d.y];
  const t = d.sekil === 'karar' ? 1 / (Math.abs(dx) / a + Math.abs(dy) / b) : d.sekil === 'elips' ? 1 / Math.hypot(dx / a, dy / b) : Math.min(dx ? a / Math.abs(dx) : Infinity, dy ? b / Math.abs(dy) : Infinity);
  return [d.x + dx * t, d.y + dy * t];
}
const geriNokta = (a, b, d) => { const u = uzak(a, b) || 1; d = Math.min(d, u * .8); return [b[0] - (b[0] - a[0]) * d / u, b[1] - (b[1] - a[1]) * d / u]; };
function sade(p) { const o = []; for (const q of p) { if (o.length && uzak(o.at(-1), q) < .6) continue; if (o.length > 1) { const [a, b] = o.slice(-2); if (Math.abs((b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])) < .5 * Math.max(1, uzak(a, q)) && (b[0] - a[0]) * (q[0] - b[0]) + (b[1] - a[1]) * (q[1] - b[1]) >= 0) { o[o.length - 1] = q; continue; } } o.push(q); } return o.length > 1 ? o : p.slice(0, 2); }
function basitYol(a, b, dik) {
  if (!dik) return [sinir(a, b.x, b.y), sinir(b, a.x, a.y)];
  const dx = b.x - a.x, dy = b.y - a.y;
  if (Math.abs(dy) - (a.h + b.h) / 2 >= Math.abs(dx) - (a.w + b.w) / 2) { const i = dy >= 0 ? 1 : -1, p = [a.x, a.y + i * a.h / 2], q = [b.x, b.y - i * b.h / 2], o = (p[1] + q[1]) / 2; return sade([p, [p[0], o], [q[0], o], q]); }
  const i = dx >= 0 ? 1 : -1, p = [a.x + i * a.w / 2, a.y], q = [b.x - i * b.w / 2, b.y], o = (p[0] + q[0]) / 2; return sade([p, [o, p[1]], [o, q[1]], q]);
}
function yumusak(p, r) {
  let d = `M${n2(p[0][0])} ${n2(p[0][1])}`;
  for (let i = 1; i < p.length - 1; i++) { const q = Math.min(r, uzak(p[i - 1], p[i]) / 2, uzak(p[i], p[i + 1]) / 2); if (q < .5) { d += ` L${n2(p[i][0])} ${n2(p[i][1])}`; continue; } const a = geriNokta(p[i - 1], p[i], q), b = geriNokta(p[i + 1], p[i], q); d += ` L${n2(a[0])} ${n2(a[1])} Q${n2(p[i][0])} ${n2(p[i][1])} ${n2(b[0])} ${n2(b[1])}`; }
  return d + ` L${n2(p.at(-1)[0])} ${n2(p.at(-1)[1])}`;
}
const ucNokta = (m, n) => { const t = Math.atan2(n[1] - m[1], n[0] - m[0]); return [n, ...[1, -1].map((i) => [n[0] - 9 * Math.cos(t) + i * 3.6 * Math.sin(t), n[1] - 9 * Math.sin(t) - i * 3.6 * Math.cos(t)])].map((q) => q.map(n2).join(',')).join(' '); };
/** Bir bağlantı veya çizgi grubunu p noktalarından yeniden kurar. */
function yolYaz(g, p, egri) {
  const uc = g.dataset.uc || 'son', yol = rol(g, 'yol')[0], tur = g.dataset.yol, renk = yol.getAttribute('stroke') || '#2b2b2b', k = p.slice();
  if (!egri) { if (uc !== 'yok') k[k.length - 1] = geriNokta(p.at(-2), p.at(-1), 7); if (uc === 'cift') k[0] = geriNokta(p[1], p[0], 7); }
  yol.setAttribute('d', egri || yumusak(k, tur === 'dik' ? 5 : 0));
  const l = uc === 'yok' ? [] : uc === 'cift' ? [[p.at(-2), p.at(-1)], [p[1], p[0]]] : [[p.at(-2), p.at(-1)]], var_ = rol(g, 'uc');
  l.forEach(([m, n], i) => { const u = var_[i] || yol.parentNode.insertBefore(S('polygon', { 'data-rol': 'uc', fill: renk }), yol.nextSibling); u.setAttribute('points', ucNokta(m, n)); });
  var_.slice(l.length).forEach((u) => u.remove());
  const et = rol(g, 'etiket')[0], z = et && rol(et, 'zemin')[0];
  if (z) { let s = [p[0], p[1]]; for (let i = 1; i < p.length; i++) if (uzak(p[i - 1], p[i]) > uzak(...s)) s = [p[i - 1], p[i]]; const a = (n) => +z.getAttribute(n); et.setAttribute('transform', `translate(${n2((s[0][0] + s[1][0]) / 2 - a('x') - a('width') / 2)} ${n2((s[0][1] + s[1][1]) / 2 - a('y') - a('height') / 2)})`); }
}
function bagYenile(g) {
  const A = dugumBul(g.dataset.kaynak), B = dugumBul(g.dataset.hedef); if (!A || !rol(g, 'yol')[0]) return;
  const a = dugum(A), tur = g.dataset.yol; g.removeAttribute('transform');
  if (!B) { const u = rol(g, 'uc')[0]; if (!u) return; const q = sayilar(u.getAttribute('points')).slice(0, 2); return yolYaz(g, [sinir(a, ...q), q]); }
  const b = dugum(B);
  if (tur === 'egri') { const i = b.x >= a.x ? 1 : -1, p = [a.x + i * a.w / 2, a.y], q = [b.x - i * b.w / 2, b.y], o = (p[0] + q[0]) / 2; return yolYaz(g, [p, [o, p[1]], [o, q[1]], q], `M${n2(p[0])} ${n2(p[1])} C${n2(o)} ${n2(p[1])} ${n2(o)} ${n2(q[1])} ${n2(q[0])} ${n2(q[1])}`); }
  yolYaz(g, basitYol(a, b, tur === 'dik'));
}
const baglari = (adlar) => [...svg.querySelectorAll('[data-evren=baglanti]')].filter((g) => adlar.has(g.dataset.kaynak) || adlar.has(g.dataset.hedef));
function tasinanBaglar(l) { const ad = new Set(l.flatMap((e) => [e, ...e.querySelectorAll('[data-ad]')]).map((e) => e.dataset?.ad).filter(Boolean)); if (ad.size) baglari(ad).forEach(bagYenile); }

function donusumEkle(e, m) {                       // m: tuval koordinatında uygulanacak dönüşüm
  const u = matris(e.parentNode), t = u.inverse().multiply(m).multiply(u), eski = e.transform?.baseVal.consolidate()?.matrix, s = eski ? t.multiply(DOMMatrix.fromMatrix(eski)) : t;
  const kucuk = (v) => Math.abs(v) < 1e-6; const r = (v) => String(Math.round(v * 1e5) / 1e5);
  if (kucuk(s.a - 1) && kucuk(s.d - 1) && kucuk(s.b) && kucuk(s.c)) { if (kucuk(s.e) && kucuk(s.f)) e.removeAttribute('transform'); else e.setAttribute('transform', `translate(${n2(s.e)} ${n2(s.f)})`); } else e.setAttribute('transform', `matrix(${[s.a, s.b, s.c, s.d, s.e, s.f].map(r).join(' ')})`);
}
function tasi(e, dx, dy) {
  donusumEkle(e, new DOMMatrix().translate(dx, dy));
  for (const d of [e, ...e.querySelectorAll('[data-kutu]')]) if (d.dataset.kutu) { const [x, y, w, y2] = sayilar(d.dataset.kutu); d.dataset.kutu = [x + dx, y + dy, w, y2].map(n2).join(' '); d.dataset.elle = '1'; }
}
/** Kutuyu yeni sınırlarına getirir: şekil ölçeklenir, yazı ölçeklenmeden ortada kalır. */
function kutuBoyut(g, y) {
  const e = sayilar(g.dataset.kutu), m = matris(g).inverse(), don = (x, z) => { const q = new DOMPoint(x, z).matrixTransform(m); return [q.x, q.y]; };
  const o = don(e[0], e[1]), n = don(y[0], y[1]), kx = y[2] / e[2], ky = y[3] / e[3], k = (x, z) => [n[0] + (x - o[0]) * kx, n[1] + (z - o[1]) * ky];
  for (const c of rol(g, 'sekil')) {
    const a = (q) => +c.getAttribute(q) || 0;
    if (c.localName === 'rect') { const [x, z] = k(a('x'), a('y')); c.setAttribute('x', n2(x)); c.setAttribute('y', n2(z)); c.setAttribute('width', n2(a('width') * kx)); c.setAttribute('height', n2(a('height') * ky)); if (g.dataset.sekil === 'hap') c.setAttribute('rx', n2(Math.min(y[2], y[3]) / 2)); }
    else if (c.localName === 'ellipse') { const [x, z] = k(a('cx'), a('cy')); c.setAttribute('cx', n2(x)); c.setAttribute('cy', n2(z)); c.setAttribute('rx', n2(a('rx') * kx)); c.setAttribute('ry', n2(a('ry') * ky)); }
    else if (c.localName === 'polygon') { const p = sayilar(c.getAttribute('points')), s = []; for (let i = 0; i + 1 < p.length; i += 2) s.push(k(p[i], p[i + 1]).map(n2).join(',')); c.setAttribute('points', s.join(' ')); }
    else if (c.localName === 'path') c.setAttribute('d', c.getAttribute('d').replace(/([MLC])([^MLCZ]*)/g, (_, h_, ic) => { const p = sayilar(ic), s = []; for (let i = 0; i + 1 < p.length; i += 2) s.push(k(p[i], p[i + 1]).map(n2).join(' ')); return h_ + s.join(' ') + ' '; }));
  }
  const ec = don(e[0] + e[2] / 2, e[1] + e[3] / 2), nc = don(y[0] + y[2] / 2, y[1] + y[3] / 2), sola = g.querySelector('text')?.getAttribute('text-anchor') === 'start', dx = sola ? n[0] - o[0] : nc[0] - ec[0], dy = nc[1] - ec[1];
  for (const t of g.querySelectorAll('text')) for (const c of [t, ...t.querySelectorAll('tspan')]) { if (c.hasAttribute('x')) c.setAttribute('x', n2(+c.getAttribute('x') + dx)); if (c.hasAttribute('y')) c.setAttribute('y', n2(+c.getAttribute('y') + dy)); }
  g.dataset.kutu = y.map(n2).join(' '); g.dataset.elle = '1';
}
function yeniBoyut(e, b) {                          // b: istenen [x, y, w, h]
  if (e.dataset.kutu && e.dataset.sekil !== 'serbest') return kutuBoyut(e, [b[0], b[1], Math.max(12, b[2]), Math.max(12, b[3])]);
  const k = kutu(e), sx = k[2] ? Math.max(.01, b[2] / k[2]) : 1, sy = k[3] ? Math.max(.01, b[3] / k[3]) : 1;
  if (e.localName === 'rect' && !e.hasAttribute('transform') && e.parentNode === svg) { ['x', 'y', 'width', 'height'].forEach((a, i) => e.setAttribute(a, n2(b[i]))); return; }
  donusumEkle(e, new DOMMatrix().translate(b[0], b[1]).scale(sx, sy).translate(-k[0], -k[1]));
  if (e.dataset.kutu) e.dataset.kutu = b.map(n2).join(' ');
}

// ---------------------------------------------------------------- yazı
const tuv = document.createElement('canvas').getContext('2d');
const olc = (m, t) => { const c = getComputedStyle(t); tuv.font = `${c.fontStyle} ${c.fontWeight} ${boyAl(t)}px ${c.fontFamily}`; return tuv.measureText(m).width; };
const boyAl = (t) => parseFloat(getComputedStyle(t).fontSize) || 16;
const metinOku = (t) => { const s = [...t.querySelectorAll(':scope > tspan')]; return s.length ? s.map((c) => c.textContent).join('\n') : t.textContent.trim(); };
function satirBol(m, en, t) { return m.split('\n').flatMap((p) => { const o = []; let s = ''; for (const k of p.split(' ')) { const a = s ? s + ' ' + k : k; if (s && olc(a, t) > en) { o.push(s); s = k; } else s = a; } o.push(s); return o; }); }
function metinYaz(t, metin) {
  const g = t.closest('[data-kutu]'), f = boyAl(t), ts = [...t.querySelectorAll(':scope > tspan')], ys = ts.length ? ts.map((c) => +c.getAttribute('y') || 0) : [+t.getAttribute('y') || 0], x = ts[0]?.getAttribute('x') ?? t.getAttribute('x') ?? '0';
  const kutulu = g && g.dataset.sekil !== 'serbest', k = kutulu && dugum(g), dar = kutulu && /karar|elips/.test(g.dataset.sekil);
  const kodlu = g && rol(g, 'kod')[0], kodMu = kodlu === t;          // açıklama + kod kutusu
  const satir = kutulu && !kodMu ? satirBol(metin, Math.max(110, k.w * (dar ? .62 : 1) - 18), t) : metin.split('\n');
  const orta = (ys[0] + ys.at(-1)) / 2, ks = kodlu && !kodMu ? [...kodlu.querySelectorAll(':scope > tspan')] : [], kf = ks.length ? boyAl(kodlu) : 0, toplam = satir.length * f * 1.3 + 14 + ks.length * kf * 1.35;
  const ilk = ks.length ? k.y - toplam / 2 + f : t.closest('[data-evren]') || ts.length > 1 ? orta - (satir.length - 1) * f * 1.3 / 2 : ys[0];
  const kalin = ts[0]?.getAttribute('font-weight');
  t.replaceChildren(...satir.map((m, i) => S('tspan', { x, y: ilk + i * f * 1.3, 'font-weight': kalin }, m)));
  t.removeAttribute('dominant-baseline');
  if (ks.length) {
    const kay = k.y + toplam / 2 - 4 - kf * .325 - +ks.at(-1).getAttribute('y');
    for (const c of [...ks, ...rol(g, 'kod-zemin')]) c.setAttribute('y', n2(+c.getAttribute('y') + kay));
    const w = Math.max(...satir.map((m) => olc(m, t))), nw = Math.max(k.w, dar ? w * 1.9 + 14 : w + 26), nh = Math.max(k.h, dar ? toplam * 2.1 + 8 : toplam + 18);
    if (nw > k.w || nh > k.h) kutuBoyut(g, [k.x - nw / 2, k.y - nh / 2, nw, nh]);
  }
  else if (kutulu && !kodMu) { const w = Math.max(...satir.map((m) => olc(m, t))), y = satir.length * f * 1.3, gw = dar ? w * 1.9 + 14 : w + 26, gh = dar ? y * 2.1 + 8 : y + 18; if (gw > k.w || gh > k.h) { const nw = Math.max(gw, k.w), nh = Math.max(gh, k.h); kutuBoyut(g, [k.x - nw / 2, k.y - nh / 2, nw, nh]); } }
  const et = t.closest('[data-rol=etiket]'), z = et && rol(et, 'zemin')[0];
  if (z) { const w = Math.max(...satir.map((m) => olc(m, t))) + 8, y = satir.length * f * 1.3 + 2; z.setAttribute('x', n2(+x - w / 2)); z.setAttribute('width', n2(w)); z.setAttribute('y', n2(orta - f * .35 - y / 2)); z.setAttribute('height', n2(y)); if (!metin.trim()) et.remove(); }
}
function metinDuzenle(t) {
  metinBitir(); if (!t) return;
  const r = t.getBoundingClientRect(), o = kaydir.getBoundingClientRect(), f = boyAl(t) * zoom, en = Math.max(90, r.width + 30);
  const k = h('textarea', { className: 'metinkutu', value: metinOku(t), 'aria-label': 'Yazıyı düzenle' });
  Object.assign(k.style, { left: r.left + r.width / 2 - en / 2 - o.left + kaydir.scrollLeft + 'px', top: r.top - o.top + kaydir.scrollTop - 5 + 'px', width: en + 'px', height: Math.max(r.height, f * 1.3) + 12 + 'px', fontSize: Math.max(11, Math.min(f, 60)) + 'px' });
  k.addEventListener('input', () => { k.style.height = 'auto'; k.style.height = k.scrollHeight + 4 + 'px'; });
  k.addEventListener('keydown', (e) => { e.stopPropagation(); if (e.key === 'Escape') { k.value = k.dataset.ilk; metinBitir(); } else if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); metinBitir(); } });
  k.addEventListener('blur', () => metinBitir());
  k.dataset.ilk = k.value; metinKutu = { k, t }; kaydir.append(k); k.focus(); k.select();
}
function metinBitir() {
  if (!metinKutu) return; const { k, t } = metinKutu; metinKutu = null; const m = k.value.replace(/\s+$/, ''); k.remove();
  if (!t.isConnected) return;
  if (!m && !t.closest('[data-evren]')) return degistir(() => { t.remove(); secili = []; });
  if (m === k.dataset.ilk && !k.dataset.yeni) return;
  const g = t.closest('[data-kutu]'); degistir(() => { metinYaz(t, m); if (g) tasinanBaglar([g]); });
}
const yazisi = (e) => (e.localName === 'text' ? e : e.querySelector('text'));

// ---------------------------------------------------------------- seçim ve kaplama
function sec(l, ekle) { secili = ekle ? (l.every((e) => secili.includes(e)) ? secili.filter((e) => !l.includes(e)) : [...new Set([...secili, ...l])]) : l; ciz(); }
/** İşaretçi yakalandığında tarayıcı olayı kaydırma alanına yollar; o zaman noktadaki öğe aranır. */
function yolBul(ev) { const y = ev.composedPath(); if (y.includes(svg) || y[0] !== kaydir) return y; const o = []; for (let e = golge.elementFromPoint(ev.clientX, ev.clientY); e; e = e.parentElement) o.push(e); return o; }
function hedefBul(ev) {
  const yol = yolBul(ev), ust = icGrup && yol.includes(icGrup) ? icGrup : svg; if (icGrup && ust === svg && yol.includes(svg)) icGrup = null;
  if (ev.altKey) { const e = yol[0]; if (e.closest && e !== svg && e.localName !== 'svg') return e.closest('text') || e; }
  const i = yol.indexOf(ust), e = i > 0 ? yol[i - 1] : null;
  return e && e.dataset?.evren !== 'zemin' && e.namespaceURI === NS && ust.contains(e) ? e : null;
}
const TUT = [[0, 0, 'nwse'], [.5, 0, 'ns'], [1, 0, 'nesw'], [1, .5, 'ew'], [1, 1, 'nwse'], [.5, 1, 'ns'], [0, 1, 'nesw'], [0, .5, 'ew']];
let kilavuz = [];
function ciz(panel = true) {
  const p = 1 / zoom, l = [], vurgu = '#2f7cf6';
  if (izgara && 8 * zoom > 5) { const d = 'gr'; l.push(S('defs', {}, S('pattern', { id: d, width: 8, height: 8, patternUnits: 'userSpaceOnUse' }, S('path', { d: 'M8 0H0V8', fill: 'none', stroke: '#8fa3bd', 'stroke-width': .5 * p, opacity: .5 }))), S('rect', { x: VB[0], y: VB[1], width: VB[2], height: VB[3], fill: `url(#${d})` })); }
  if (secili.length > 1) for (const e of secili) { const b = kutu(e); l.push(S('rect', { x: b[0], y: b[1], width: b[2], height: b[3], fill: 'none', stroke: vurgu, 'stroke-width': p, opacity: .6 })); }
  if (secili.length && arac === 'sec') {
    const b = birlesik(secili), tek = secili.length === 1 ? secili[0] : null, tur = tek?.dataset.evren;
    if (tur === 'ok') { const m = matris(tek), q = sayilar(tek.dataset.p); [0, 2].forEach((i) => { const a = new DOMPoint(q[i], q[i + 1]).matrixTransform(m); l.push(S('circle', { class: 'tut', cx: a.x, cy: a.y, r: 5 * p, fill: '#fff', stroke: vurgu, 'stroke-width': 1.5 * p, 'data-uc': i, style: 'cursor:move' })); }); }
    else {
      l.push(S('rect', { x: b[0], y: b[1], width: b[2], height: b[3], fill: 'none', stroke: vurgu, 'stroke-width': 1.2 * p, 'stroke-dasharray': tur === 'baglanti' ? `${4 * p}` : null }));
      if (tur !== 'baglanti') TUT.forEach(([x, y, c], i) => l.push(S('rect', { class: 'tut', x: b[0] + b[2] * x - 4 * p, y: b[1] + b[3] * y - 4 * p, width: 8 * p, height: 8 * p, fill: '#fff', stroke: vurgu, 'stroke-width': 1.3 * p, 'data-tut': i, style: `cursor:${c}-resize` })));
      if (tek && !tur && !tek.querySelector('[data-kutu]')) l.push(S('path', { d: `M${b[0] + b[2] / 2} ${b[1]}v${-18 * p}`, stroke: vurgu, 'stroke-width': p }), S('circle', { class: 'tut', cx: b[0] + b[2] / 2, cy: b[1] - 22 * p, r: 5 * p, fill: '#fff', stroke: vurgu, 'stroke-width': 1.3 * p, 'data-don': 1, style: 'cursor:grab' }));
    }
  }
  for (const [x1, y1, x2, y2] of kilavuz) l.push(S('path', { d: `M${x1} ${y1}L${x2} ${y2}`, stroke: '#e0408a', 'stroke-width': p, 'stroke-dasharray': `${3 * p}` }));
  if (ciz.ek) l.push(ciz.ek);
  kaplama.replaceChildren(...l);
  if (panel) panelCiz();
}

/** Taşırken diğer öğelerin kenar ve merkezlerine yapışır. */
function yapis(b, dis) {
  if (izgara) return [Math.round(b[0] / 8) * 8 - b[0], Math.round(b[1] / 8) * 8 - b[1]];
  const e = 6 / zoom, en = [e, e], d = [0, 0]; kilavuz = [];
  const cizgi = [null, null];
  for (const o of dis) for (const x of [0, 1]) for (const a of [0, .5, 1]) for (const c of a === .5 ? [.5] : [0, 1]) {
    const f = o[x] + o[x + 2] * c - (b[x] + b[x + 2] * a);
    if (Math.abs(f) < en[x]) { en[x] = Math.abs(f); d[x] = f; const s = o[x] + o[x + 2] * c, y = 1 - x, i = Math.min(o[y], b[y]), j = Math.max(o[y] + o[y + 2], b[y] + b[y + 2]); cizgi[x] = x ? [i, s, j, s] : [s, i, s, j]; }
  }
  kilavuz = cizgi.filter(Boolean); return d;
}

// ---------------------------------------------------------------- çizim araçları
function aracSec(a) { metinBitir(); if (a === 'resim') return resimSec(); arac = a; for (const [k, d] of Object.entries(aracDugme)) d.classList.toggle('secili', k === a); document.body.classList.toggle('imlec-ciz', a !== 'sec'); if (a !== 'sec') secili = []; ciz(); }
const yeniAd = () => { let k, i = 1; do k = 'Y' + i++; while (dugumBul(k)); return k; };
const varsayilanYazi = () => { const t = svg.querySelector('text'); return { boy: t ? boyAl(t) : 14, aile: svg.getAttribute('font-family') || t?.getAttribute('font-family') }; };
function kutuYap(sekil, b) {
  const [dol, ciz_, yaz] = (() => { const v = svg.querySelector('[data-evren=dugum] [data-rol=sekil]'), t = svg.querySelector('[data-evren=dugum] text'); return v ? [v.getAttribute('fill'), v.getAttribute('stroke'), t?.getAttribute('fill') || '#111111'] : RENKLER.mavi; })(), ad = yeniAd(), [x, y, w, y2] = b, o = { fill: dol, stroke: ciz_, 'stroke-width': 1.4, 'data-rol': 'sekil' }, v = varsayilanYazi();
  const s = sekil === 'elips' ? S('ellipse', { cx: x + w / 2, cy: y + y2 / 2, rx: w / 2, ry: y2 / 2, ...o }) : sekil === 'karar' ? S('polygon', { points: [[x + w / 2, y], [x + w, y + y2 / 2], [x + w / 2, y + y2], [x, y + y2 / 2]].map((p) => p.map(n2).join(',')).join(' '), ...o }) : S('rect', { x, y, width: w, height: y2, rx: sekil === 'yuvarlak' ? Math.min(12, y2 / 2) : 3, ...o });
  return S('g', { id: 'd-' + ad, 'data-evren': 'dugum', 'data-ad': ad, 'data-kutu': b.map(n2).join(' '), 'data-sekil': sekil, 'data-elle': '1' }, s, S('text', { 'font-size': v.boy, 'text-anchor': 'middle', fill: yaz, 'font-family': svg.hasAttribute('font-family') ? null : v.aile || 'Arial, Helvetica, sans-serif' }, S('tspan', { x: x + w / 2, y: y + y2 / 2 + v.boy * .35 }, '')));
}
const cizgiRengi = () => svg.querySelector('[data-rol=yol]')?.getAttribute('stroke') || '#2b2b2b';
function okYap(uc) { return S('g', { id: yeniId(), 'data-evren': 'ok', 'data-uc': uc, 'data-yol': 'duz' }, S('path', { fill: 'none', stroke: cizgiRengi(), 'stroke-width': 1.4, 'data-rol': 'yol' })); }
function okYaz(g, p) { g.dataset.p = p.map(n2).join(' '); yolYaz(g, [[p[0], p[1]], [p[2], p[3]]]); }
const katman = () => icGrup || svg;
function etiketEkle(g, metin) {
  let t = g.querySelector('text');
  if (!t) { if (!metin) return; const f = varsayilanYazi().boy * .88, r = zemin()?.getAttribute('fill') || '#ffffff'; t = S('text', { 'font-size': f, 'text-anchor': 'middle', fill: '#1f2937' }, S('tspan', { x: 0, y: f * .35 }, '')); g.append(S('g', { 'data-rol': 'etiket' }, S('rect', { x: 0, y: 0, width: 1, height: 1, fill: r, 'data-rol': 'zemin' }), t)); }
  metinYaz(t, metin);
  if (g.dataset.evren === 'ok') okYaz(g, sayilar(g.dataset.p)); else bagYenile(g);
}
function resimSec() {
  const i = h('input', { type: 'file', accept: 'image/png,image/jpeg,image/webp,image/gif', onchange: () => {
    const f = i.files[0]; if (!f) return; if (f.size > 5e6) return mesaj('Resim 5 MB sınırını aşıyor.', [], true);
    const o = new FileReader(); o.onload = () => { const r = new Image(); r.onload = () => { const k = Math.min(1, VB[2] * .5 / r.width, VB[3] * .5 / r.height), w = r.width * k, y = r.height * k, e = S('image', { id: yeniId(), x: VB[0] + (VB[2] - w) / 2, y: VB[1] + (VB[3] - y) / 2, width: w, height: y, href: o.result }); degistir(() => { katman().append(e); aracSec('sec'); secili = [e]; }); }; r.onerror = () => mesaj('Resim açılamadı.', [], true); r.src = o.result; }; o.readAsDataURL(f);
  } }); i.click();
}

// ---------------------------------------------------------------- işaretçi
let is = null, bosluk = false;
kaydir.addEventListener('pointerdown', (ev) => {
  if (ev.target.closest?.('.metinkutu')) return; metinBitir(); if (ev.button === 2) return;
  const r = kaydir.getBoundingClientRect(); if (ev.clientX > r.left + kaydir.clientWidth || ev.clientY > r.top + kaydir.clientHeight) return;
  kaydir.focus({ preventScroll: true }); kaydir.setPointerCapture(ev.pointerId); const p = nokta(ev);
  if (ev.button === 1 || bosluk) { ev.preventDefault(); is = { t: 'kay', x: ev.clientX, y: ev.clientY, l: kaydir.scrollLeft, u: kaydir.scrollTop }; return; }
  const tut = ev.composedPath()[0]?.dataset || {};
  if (tut.tut != null) { const b = birlesik(secili); is = { t: 'boy', i: +tut.tut, p, b, once: secili.map((e) => [e, kutu(e)]), ilk: metinAl() }; return; }
  if (tut.uc != null && ev.composedPath()[0].classList.contains('tut')) { is = { t: 'uc', i: +tut.uc, p, e: secili[0] }; return; }
  if (tut.don != null) { const b = birlesik(secili); is = { t: 'don', c: [b[0] + b[2] / 2, b[1] + b[3] / 2], a: 0, e: secili[0], tr: secili[0].getAttribute('transform') }; return; }
  if (arac === 'sec') {
    const e = hedefBul(ev);
    if (!e) { if (!ev.shiftKey) sec([]); is = { t: 'alan', p, once: secili.slice() }; return; }
    if (ev.shiftKey) return sec([e], true);
    if (!secili.includes(e)) sec([e]);
    const l = secili.filter((x) => x.dataset.evren !== 'baglanti'); is = { t: 'tasi', p, l, b: l.length && birlesik(l), dx: 0, dy: 0, dis: hedefler().filter((x) => !secili.includes(x) && x.dataset.evren !== 'baglanti').map(kutu) }; return;
  }
  if (arac === 'bag') { const e = hedefBul(ev); if (!e?.dataset.kutu) return mesaj('Bağlantıyı bir kutunun üzerinden başlatıp diğer kutuya sürükleyin.'); is = { t: 'bag', a: e, p }; return; }
  if (arac === 'yazi') { const f = varsayilanYazi(), t = S('text', { id: yeniId(), 'font-size': f.boy, 'text-anchor': 'middle', fill: '#111111', 'font-family': svg.hasAttribute('font-family') ? null : f.aile || 'Arial, Helvetica, sans-serif' }, S('tspan', { x: p[0], y: p[1] + f.boy * .35 }, ' ')); katman().append(t); aracSec('sec'); secili = [t]; ciz(); ev.preventDefault(); setTimeout(() => { metinDuzenle(t); if (metinKutu) { metinKutu.k.value = ''; metinKutu.k.dataset.yeni = '1'; metinKutu.k.dataset.ilk = ''; } }); return; }
  if (arac === 'kalem') { const e = S('path', { id: yeniId(), fill: 'none', stroke: cizgiRengi(), 'stroke-width': 2, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', d: `M${n2(p[0])} ${n2(p[1])}` }); katman().append(e); is = { t: 'kalem', e, l: [p] }; return; }
  if (arac === 'ok' || arac === 'cizgi') { const e = okYap(arac === 'ok' ? 'son' : 'yok'); katman().append(e); okYaz(e, [...p, p[0] + .1, p[1]]); is = { t: 'ok', e, p }; return; }
  is = { t: 'kutu', s: arac, p, b: null };
});
kaydir.addEventListener('pointermove', (ev) => {
  if (!is) return; const p = nokta(ev);
  if (is.t === 'kay') { kaydir.scrollLeft = is.l - ev.clientX + is.x; kaydir.scrollTop = is.u - ev.clientY + is.y; return; }
  if (is.t === 'tasi') {
    if (!is.l.length) return; let dx = p[0] - is.p[0], dy = p[1] - is.p[1]; if (!is.basladi && Math.hypot(dx, dy) * zoom < 4) return; is.basladi = true;
    if (ev.shiftKey) { if (Math.abs(dx) > Math.abs(dy)) dy = 0; else dx = 0; }
    kilavuz = []; if (!ev.ctrlKey) { const y = yapis([is.b[0] + dx, is.b[1] + dy, is.b[2], is.b[3]], is.dis); dx += y[0]; dy += y[1]; }
    is.l.forEach((e) => tasi(e, dx - is.dx, dy - is.dy)); is.dx = dx; is.dy = dy; tasinanBaglar(is.l); ciz(false);
  } else if (is.t === 'boy') {
    const [hx, hy] = TUT[is.i], b = is.b.slice(), dx = p[0] - is.p[0], dy = p[1] - is.p[1];
    if (hx === 0) { b[0] += dx; b[2] -= dx; } if (hx === 1) b[2] += dx; if (hy === 0) { b[1] += dy; b[3] -= dy; } if (hy === 1) b[3] += dy;
    if ((ev.shiftKey || secili.length === 1 && secili[0].localName === 'image') && hx !== .5 && hy !== .5 && is.b[2] && is.b[3]) { const k = Math.max(b[2] / is.b[2], b[3] / is.b[3]); const w = is.b[2] * k, y = is.b[3] * k; if (hx === 0) b[0] = is.b[0] + is.b[2] - w; if (hy === 0) b[1] = is.b[1] + is.b[3] - y; b[2] = w; b[3] = y; }
    if (b[2] < 4 || b[3] < 4) { if (is.b[2] > 4 && b[2] < 4 || is.b[3] > 4 && b[3] < 4) return; } is.basladi = true;
    const kx = is.b[2] ? b[2] / is.b[2] : 1, ky = is.b[3] ? b[3] / is.b[3] : 1;
    for (const [e, o] of is.once) if (e.dataset.evren !== 'baglanti') yeniBoyut(e, [b[0] + (o[0] - is.b[0]) * kx, b[1] + (o[1] - is.b[1]) * ky, o[2] * kx, o[3] * ky]);
    tasinanBaglar(secili); ciz(false);
  } else if (is.t === 'uc') { const m = matris(is.e).inverse(), q = new DOMPoint(p[0], p[1]).matrixTransform(m), v = sayilar(is.e.dataset.p); v[is.i] = q.x; v[is.i + 1] = q.y; okYaz(is.e, v); is.basladi = true; ciz(false); }
  else if (is.t === 'don') { let a = Math.atan2(p[1] - is.c[1], p[0] - is.c[0]) * 180 / Math.PI + 90; if (ev.shiftKey) a = Math.round(a / 15) * 15; if (is.tr == null) is.e.removeAttribute('transform'); else is.e.setAttribute('transform', is.tr); donusumEkle(is.e, new DOMMatrix().translate(...is.c).rotate(a).translate(-is.c[0], -is.c[1])); is.basladi = true; ciz(false); }
  else if (is.t === 'alan') { const b = [Math.min(p[0], is.p[0]), Math.min(p[1], is.p[1]), Math.abs(p[0] - is.p[0]), Math.abs(p[1] - is.p[1])]; ciz.ek = S('rect', { x: b[0], y: b[1], width: b[2], height: b[3], fill: '#2f7cf622', stroke: '#2f7cf6', 'stroke-width': 1 / zoom }); secili = [...new Set([...is.once, ...hedefler().filter((e) => { const k = kutu(e); return k[0] >= b[0] && k[1] >= b[1] && k[0] + k[2] <= b[0] + b[2] && k[1] + k[3] <= b[1] + b[3]; })])]; ciz(false); }
  else if (is.t === 'bag') { const a = dugum(is.a); ciz.ek = S('path', { d: `M${a.x} ${a.y}L${p[0]} ${p[1]}`, stroke: '#2f7cf6', 'stroke-width': 2 / zoom, fill: 'none', 'stroke-dasharray': `${5 / zoom}` }); ciz(false); }
  else if (is.t === 'ok') { let q = p; if (ev.shiftKey) { const a = Math.round(Math.atan2(p[1] - is.p[1], p[0] - is.p[0]) / (Math.PI / 12)) * Math.PI / 12, u = uzak(p, is.p); q = [is.p[0] + u * Math.cos(a), is.p[1] + u * Math.sin(a)]; } okYaz(is.e, [...is.p, ...q]); is.basladi = uzak(is.p, q) * zoom > 6; }
  else if (is.t === 'kalem') { if (uzak(is.l.at(-1), p) * zoom < 3) return; is.l.push(p); const l = is.l; let d = `M${n2(l[0][0])} ${n2(l[0][1])}`; for (let i = 1; i < l.length - 1; i++) d += ` Q${n2(l[i][0])} ${n2(l[i][1])} ${n2((l[i][0] + l[i + 1][0]) / 2)} ${n2((l[i][1] + l[i + 1][1]) / 2)}`; is.e.setAttribute('d', d + ` L${n2(p[0])} ${n2(p[1])}`); is.basladi = true; }
  else if (is.t === 'kutu') { let w = p[0] - is.p[0], y = p[1] - is.p[1]; if (ev.shiftKey) { const k = Math.max(Math.abs(w), Math.abs(y)); w = Math.sign(w) * k; y = Math.sign(y) * k; } is.b = [Math.min(is.p[0], is.p[0] + w), Math.min(is.p[1], is.p[1] + y), Math.abs(w), Math.abs(y)]; ciz.ek = S('rect', { x: is.b[0], y: is.b[1], width: is.b[2], height: is.b[3], fill: 'none', stroke: '#2f7cf6', 'stroke-width': 1.3 / zoom, 'stroke-dasharray': `${4 / zoom}` }); ciz(false); }
});
const birak = (ev) => {
  if (!is) return; const s = is; is = null; kilavuz = []; ciz.ek = null;
  if (s.t === 'kay') return;
  if (s.t === 'kutu') { const b = s.b && s.b[2] * zoom > 8 && s.b[3] * zoom > 8 ? s.b : [s.p[0] - 60, s.p[1] - (s.s === 'karar' ? 32 : 20), 120, s.s === 'karar' ? 64 : 40]; const e = kutuYap(s.s, b); degistir(() => { katman().append(e); aracSec('sec'); secili = [e]; }); metinDuzenle(e.querySelector('text')); return; }
  if (s.t === 'bag') {
    const p = nokta(ev), B = [...svg.querySelectorAll('[data-evren=dugum]')].reverse().find((e) => { const k = kutu(e); return e !== s.a && p[0] >= k[0] && p[0] <= k[0] + k[2] && p[1] >= k[1] && p[1] <= k[1] + k[3]; });
    if (!B) return ciz(); const ornek = svg.querySelector('[data-evren=baglanti]');
    const g = S('g', { id: yeniId(), 'data-evren': 'baglanti', 'data-kaynak': s.a.dataset.ad, 'data-hedef': B.dataset.ad, 'data-uc': 'son', 'data-yol': ornek?.dataset.yol === 'duz' ? 'duz' : 'dik' }, S('path', { fill: 'none', stroke: cizgiRengi(), 'stroke-width': 1.4, 'stroke-linejoin': 'round', 'data-rol': 'yol' }));
    return degistir(() => { const ilk = svg.querySelector('[data-evren=dugum]'); let u = ilk; while (u && u.parentNode !== svg) u = u.parentNode; svg.insertBefore(g, u); bagYenile(g); secili = [g]; });
  }
  if (s.t === 'ok' || s.t === 'kalem') { if (!s.basladi) { s.e.remove(); return ciz(); } return degistir(() => { aracSec(s.t === 'kalem' ? 'kalem' : 'sec'); if (s.t === 'ok') secili = [s.e]; }); }
  if (s.basladi) degistir(); else ciz();
};
kaydir.addEventListener('pointerup', birak); kaydir.addEventListener('pointercancel', birak);
kaydir.addEventListener('dblclick', (ev) => { if (arac !== 'sec') return; const e = hedefBul(ev); if (!e) return; const ic = yolBul(ev)[0]?.closest?.('text'); if (e.localName === 'g' && !e.dataset.evren) { icGrup = e; for (const x of hedefler()) if (!x.id) x.id = yeniId(); const y = hedefBul(ev); sec(y ? [y] : []); return; } const t = ic && e.contains(ic) ? ic : yazisi(e); if (t) metinDuzenle(t); else if (['baglanti', 'ok'].includes(e.dataset.evren)) sag.querySelector('#etiket')?.focus(); });
kaydir.addEventListener('wheel', (e) => { if (e.ctrlKey || e.metaKey) { e.preventDefault(); zoomla(Math.exp(-e.deltaY * .002), e.clientX, e.clientY); } }, { passive: false });
addEventListener('resize', () => { if (svg) { boyutla(); ciz(false); } });

// ---------------------------------------------------------------- komutlar
function sil() { if (!secili.length) return; degistir(() => { for (const e of secili) { const ad = new Set([e, ...e.querySelectorAll('[data-ad]')].map((x) => x.dataset?.ad).filter(Boolean)); if (ad.size) baglari(ad).forEach((b) => b.remove()); e.remove(); } secili = []; }); }
function kopyaYap(l, d = 16) {
  const es = new Map(), yeni = [];
  for (const e of l) { const k = e.cloneNode(true); for (const x of [k, ...k.querySelectorAll('[id]')]) if (x.id) { const eski = x.id; x.id = yeniId(); es.set('#' + eski, x.id); } yeni.push(k); katman().append(k); }
  const adlar = new Map(); for (const k of yeni) for (const x of [k, ...k.querySelectorAll('[data-ad]')]) if (x.dataset.ad && x.dataset.kutu) { const a = yeniAd(); adlar.set(x.dataset.ad, a); x.dataset.ad = a; x.id = 'd-' + a; }
  const kal = yeni.filter((k) => { if (k.dataset.evren !== 'baglanti') return true; const a = adlar.get(k.dataset.kaynak), b = adlar.get(k.dataset.hedef); if (!a || !b) { k.remove(); return false; } k.dataset.kaynak = a; k.dataset.hedef = b; return true; });
  kal.filter((k) => k.dataset.evren !== 'baglanti').forEach((k) => tasi(k, d, d)); tasinanBaglar(kal); return kal;
}
const cogalt = () => secili.length && degistir(() => { secili = kopyaYap(secili); });
function grupla() { if (secili.length < 2) return; degistir(() => { const l = [...katman().children].filter((e) => secili.includes(e)), g = S('g', { id: yeniId() }); l.at(-1).after(g); g.append(...l); secili = [g]; }); }
function coz() { degistir(() => { secili = secili.flatMap((g) => { if (g.localName !== 'g' || g.dataset.evren) return [g]; const m = g.getAttribute('transform'), c = [...g.children]; for (const e of c) if (m) e.setAttribute('transform', `${m} ${e.getAttribute('transform') || ''}`.trim()); g.replaceWith(...c); return c.filter((e) => !GIZLI.has(e.localName)); }); for (const e of secili) if (!e.id) e.id = yeniId(); }); }
const sirala = (one) => degistir(() => { const l = [...katman().children].filter((e) => secili.includes(e)); if (one) katman().append(...l); else { const z = katman().querySelector(':scope > [data-evren=zemin]'); if (z) z.after(...l); else katman().prepend(...l); } });
function hizala(ne) {
  const l = secili.filter((e) => e.dataset.evren !== 'baglanti'); if (!l.length) return; const b = l.length > 1 ? birlesik(l) : VB;
  degistir(() => {
    if (ne.startsWith('dagit')) { const x = ne === 'dagitx' ? 0 : 1, s = l.map((e) => [e, kutu(e)]).sort((p, q) => p[1][x] - q[1][x]), bos = (b[x + 2] - s.reduce((t, [, k]) => t + k[x + 2], 0)) / (s.length - 1); let y = b[x]; for (const [e, k] of s) { const d = y - k[x]; tasi(e, x ? 0 : d, x ? d : 0); y += k[x + 2] + bos; } }
    else for (const e of l) { const k = kutu(e), [x, o] = { sola: [0, 0], ortala: [0, .5], saga: [0, 1], uste: [1, 0], ortayat: [1, .5], alta: [1, 1] }[ne], d = b[x] + b[x + 2] * o - k[x] - k[x + 2] * o; tasi(e, x ? 0 : d, x ? d : 0); }
    tasinanBaglar(l);
  });
}
addEventListener('keydown', (e) => {
  const c = e.ctrlKey || e.metaKey, k = e.key.toLowerCase();
  if (c && k === 's') { e.preventDefault(); metinBitir(); return void kaydet(); }
  if (/^(input|textarea|select)$/i.test(e.target.tagName) || document.querySelector('dialog[open]') || !svg) return;
  const is_ = c ? { z: () => gecmisGit(e.shiftKey ? 1 : -1), y: () => gecmisGit(1), d: cogalt, a: () => sec(hedefler()), g: () => (e.shiftKey ? coz() : grupla()), c: () => { pano = secili.map((x) => x.cloneNode(true)); pano.kaynak = secili.slice(); }, x: () => { pano = secili.map((x) => x.cloneNode(true)); sil(); }, v: () => pano.length && degistir(() => { secili = kopyaYap(pano); pano = secili.map((x) => x.cloneNode(true)); }), 0: ekranaSigdir, '+': () => zoomla(1.2), '=': () => zoomla(1.2), '-': () => zoomla(1 / 1.2) }[k]
    : { delete: sil, backspace: sil, escape: () => { if (arac !== 'sec') aracSec('sec'); else { icGrup = null; sec([]); } }, enter: () => secili.length === 1 && yazisi(secili[0]) && metinDuzenle(yazisi(secili[0])), v: () => aracSec('sec'), r: () => aracSec('kutu'), e: () => aracSec('elips'), k: () => aracSec('karar'), t: () => aracSec('yazi'), b: () => aracSec('bag'), a: () => aracSec('ok'), l: () => aracSec('cizgi'), p: () => aracSec('kalem') }[k];
  if (is_) { e.preventDefault(); is_(); }
  const y = { arrowleft: [-1, 0], arrowright: [1, 0], arrowup: [0, -1], arrowdown: [0, 1] }[k];
  if (y && secili.length && !c) { e.preventDefault(); const m = e.shiftKey ? 10 : 1, l = secili.filter((x) => x.dataset.evren !== 'baglanti'); degistir(() => { l.forEach((x) => tasi(x, y[0] * m, y[1] * m)); tasinanBaglar(l); }); }
  if (e.key === ' ' && e.target === kaydir) { e.preventDefault(); bosluk = true; document.body.classList.add('imlec-kay'); }
});
addEventListener('keyup', (e) => { if (e.key === ' ') { bosluk = false; document.body.classList.remove('imlec-kay'); } });

// ---------------------------------------------------------------- özellik paneli
const hex = (r) => { const m = /^rgba?\((\d+), (\d+), (\d+)(?:, ([\d.]+))?/.exec(r || ''); return m && m[4] !== '0' ? '#' + [1, 2, 3].map((i) => (+m[i]).toString(16).padStart(2, '0')).join('') : ''; };
const SEK = 'rect,circle,ellipse,polygon,polyline,path,line';
const yapraklar = (e, tur) => {
  const l = e.localName === 'g' ? [...e.querySelectorAll(SEK)].filter((c) => c.dataset.rol !== 'zemin') : e.matches(SEK) ? [e] : [];
  const r = l.some((c) => ['sekil', 'yol'].includes(c.dataset.rol)) ? l.filter((c) => ['sekil', 'yol'].includes(c.dataset.rol)) : l;
  return tur === 'fill' ? r.filter((c) => c === e || c.dataset.rol === 'sekil' && c.getAttribute('fill') !== 'none' || !c.dataset.rol && getComputedStyle(c).fill !== 'none' || r.length === 1 && c.dataset.rol !== 'yol') : r;
};
const nitYaz = (e, a, v) => { e.style?.removeProperty(a); if (!e.getAttribute('style')) e.removeAttribute('style'); if (v == null) e.removeAttribute(a); else e.setAttribute(a, v); };
const uygula = (f) => degistir(() => secili.forEach(f));
const satir = (ad, ...c) => { const id = 'a' + Math.random().toString(36).slice(2, 8), x = c.flat(); const g = x.find((e) => e.matches?.('input,select,textarea')); if (g && !g.id) g.id = id; return h('div', { className: 'satir' }, h('label', { htmlFor: g?.id }, ad), ...x); };
const sayi = (v, f, oz = {}) => h('input', { type: 'number', value: Number.isFinite(v) ? String(Math.round(v * 100) / 100) : '', onchange: (e) => e.target.value !== '' && Number.isFinite(+e.target.value) && f(+e.target.value), ...oz });
const secim = (v, l, f, oz) => { const s = h('select', { onchange: () => f(s.value), ...oz }, l.map(([a, b]) => h('option', { value: a }, b))); s.value = v; return s; };
function renkSatiri(ad, tur, ornek) {
  const v = ornek ? getComputedStyle(ornek)[tur] : '', yok = v === 'none', x = hex(v);
  const yaz = (r) => uygula((e) => { yapraklar(e, tur).forEach((c) => nitYaz(c, tur, r)); if (tur === 'stroke') rol(e, 'uc').forEach((u) => nitYaz(u, 'fill', r)); });
  return satir(ad, h('input', { type: 'color', value: x || '#ffffff', onchange: (e) => yaz(e.target.value) }), h('span', { className: 'doldur' }, yok ? 'Yok' : x || 'Geçişli'), h('button', { type: 'button', className: yok ? 'secili' : '', onclick: () => yaz('none') }, 'Yok'));
}
function panelCiz() {
  if (!svg) return; const l = [], tek = secili.length === 1 ? secili[0] : null, e0 = secili[0];
  if (!secili.length) {
    const z = zemin(), b = (i, v) => degistir(() => tuvalYaz(VB.map((x, j) => (j === i ? Math.max(8, v) : x))));
    l.push(h('h2', {}, 'Tuval'), h('div', { className: 'dortlu' }, h('label', {}, 'Gen', sayi(VB[2], (v) => b(2, v), { 'aria-label': 'Tuval genişliği' })), h('label', {}, 'Yük', sayi(VB[3], (v) => b(3, v), { 'aria-label': 'Tuval yüksekliği' }))),
      satir('Arka plan', h('input', { type: 'color', value: z ? hex(getComputedStyle(z).fill) || '#ffffff' : '#ffffff', onchange: (e) => degistir(() => { let q = zemin(); if (!q) { q = S('rect', { id: 'zemin', 'data-evren': 'zemin', x: VB[0], y: VB[1], width: VB[2], height: VB[3] }); (hedefler(svg)[0] ? svg.insertBefore(q, hedefler(svg)[0]) : svg.append(q)); } nitYaz(q, 'fill', e.target.value); belgeKap.classList.remove('seffaf'); }) }), h('span', { className: 'doldur' }, z ? '' : 'Saydam'), z && h('button', { type: 'button', onclick: () => degistir(() => { zemin().remove(); belgeKap.classList.add('seffaf'); }) }, 'Kaldır')),
      satir('Izgara', h('input', { type: 'checkbox', checked: izgara, onchange: (e) => { izgara = e.target.checked; ciz(false); } }), h('span', { className: 'doldur' }, 'Göster ve yapıştır')),
      h('button', { type: 'button', onclick: () => degistir(() => { const q = hedefler(svg); if (q.length) { const k = birlesik(q); tuvalYaz([k[0] - 16, k[1] - 16, k[2] + 32, k[3] + 32]); } }) }, 'Tuvali içeriğe sığdır'),
      h('h2', {}, 'Öğeler'), h('ul', { className: 'liste' }, hedefler(svg).slice(-200).reverse().map((e) => h('li', {}, h('button', { type: 'button', onclick: () => sec([e]) }, ogeAdi(e))))));
    return sag.replaceChildren(...l);
  }
  const b = birlesik(secili), bag = secili.every((e) => e.dataset.evren === 'baglanti'), cizgi = secili.every((e) => ['baglanti', 'ok'].includes(e.dataset.evren));
  l.push(h('h2', {}, tek ? ogeAdi(tek) : `${secili.length} öğe seçili`));
  l.push(h('div', { className: 'simgeler' }, dg('cogalt', 'Çoğalt (Ctrl+D)', cogalt), dg('one', 'Öne getir', () => sirala(true)), dg('arkaya', 'Arkaya gönder', () => sirala(false)), secili.length > 1 && dg('grupla', 'Grupla (Ctrl+G)', grupla), secili.some((e) => e.localName === 'g' && !e.dataset.evren) && dg('coz', 'Grubu çöz (Ctrl+Shift+G)', coz), dg('sil', 'Sil (Delete)', sil)));
  if (!bag) {
    l.push(h('h2', {}, secili.length > 1 ? 'Hizala' : 'Tuvale hizala'), h('div', { className: 'simgeler' }, [['sola', 'Sola'], ['ortala', 'Yatayda ortala'], ['saga', 'Sağa'], ['uste', 'Üste'], ['ortayat', 'Dikeyde ortala'], ['alta', 'Alta'], ...(secili.length > 2 ? [['dagitx', 'Yatay eşit aralık'], ['dagity', 'Dikey eşit aralık']] : [])].map(([a, t]) => dg(a, t, () => hizala(a)))));
    const yaz = (i, v) => degistir(() => { const y = b.slice(); y[i] = i > 1 ? Math.max(1, v) : v; if (secili.length === 1 && i > 1) yeniBoyut(tek, y); else if (i < 2) secili.forEach((e) => tasi(e, i ? 0 : v - b[0], i ? v - b[1] : 0)); tasinanBaglar(secili); });
    l.push(h('h2', {}, 'Yer ve boyut'), h('div', { className: 'dortlu' }, ['X', 'Y', 'G', 'Y'].map((a, i) => h('label', { title: ['Soldan', 'Üstten', 'Genişlik', 'Yükseklik'][i] }, a === 'Y' && i === 3 ? 'Yük' : a === 'G' ? 'Gen' : a, sayi(b[i], (v) => yaz(i, v), { disabled: i > 1 && secili.length > 1, 'aria-label': ['X', 'Y', 'Genişlik', 'Yükseklik'][i] })))));
  }
  const fs = secili.flatMap((e) => yapraklar(e, 'fill')), ss = secili.flatMap((e) => yapraklar(e, 'stroke')), ts = secili.flatMap((e) => (e.localName === 'text' ? [e] : [...e.querySelectorAll('text')]));
  if (fs.length || ss.length) {
    l.push(h('h2', {}, 'Görünüm'));
    if (fs.length && !cizgi) l.push(h('div', { className: 'renkler' }, Object.entries(RENKLER).map(([ad, [d, c, y]]) => { const k = h('button', { type: 'button', title: ad, 'aria-label': 'Renk: ' + ad, onclick: () => uygula((e) => { yapraklar(e, 'fill').forEach((q) => nitYaz(q, 'fill', d)); yapraklar(e, 'stroke').forEach((q) => nitYaz(q, 'stroke', c)); if (e.localName !== 'text') e.querySelectorAll('text').forEach((q) => nitYaz(q, 'fill', y)); }) }); k.style.background = d; k.style.borderColor = c; return k; })), renkSatiri('Dolgu', 'fill', fs[0]));
    if (ss.length) {
      l.push(renkSatiri(cizgi ? 'Renk' : 'Kenar', 'stroke', ss[0]), satir('Kalınlık', sayi(parseFloat(getComputedStyle(ss[0]).strokeWidth), (v) => uygula((e) => yapraklar(e, 'stroke').forEach((q) => nitYaz(q, 'stroke-width', Math.max(0, v)))), { min: 0, step: .2 })));
      const da = ss[0].getAttribute('stroke-dasharray') || ''; l.push(satir('Çizgi', secim(!da || da === 'none' ? '' : sayilar(da)[0] < 3 ? '1.5 3.5' : '5 4', [['', 'Düz'], ['5 4', 'Kesik'], ['1.5 3.5', 'Noktalı']], (v) => uygula((e) => yapraklar(e, 'stroke').forEach((q) => nitYaz(q, 'stroke-dasharray', v || null))))));
    }
    if (tek && cizgi) {
      const yenile = () => (tek.dataset.evren === 'ok' ? okYaz(tek, sayilar(tek.dataset.p)) : bagYenile(tek));
      l.push(satir('Ok ucu', secim(tek.dataset.uc || 'son', [['son', 'Sonda'], ['cift', 'İki uçta'], ['yok', 'Yok']], (v) => degistir(() => { tek.dataset.uc = v; yenile(); }))));
      if (bag && dugumBul(tek.dataset.hedef)) l.push(satir('Yol', secim(tek.dataset.yol, [['dik', 'Dik açılı'], ['duz', 'Düz'], ['egri', 'Eğri']], (v) => degistir(() => { tek.dataset.yol = v; yenile(); }))));
      l.push(satir('Etiket', h('input', { type: 'text', id: 'etiket', value: tek.querySelector('text') ? metinOku(tek.querySelector('text')).replace(/\n/g, ' ') : '', onchange: (e) => degistir(() => etiketEkle(tek, e.target.value.trim())) })));
    }
    if (secili.length === 1 && fs[0]?.localName === 'rect') l.push(satir('Köşe', sayi(parseFloat(fs[0].getAttribute('rx')) || 0, (v) => uygula(() => nitYaz(fs[0], 'rx', Math.max(0, v))), { min: 0 })));
  }
  l.push(satir('Opaklık', h('input', { type: 'range', min: 5, max: 100, value: Math.round((parseFloat(getComputedStyle(e0).opacity) || 1) * 100), onchange: (e) => uygula((x) => nitYaz(x, 'opacity', +e.target.value === 100 ? null : e.target.value / 100)) })));
  if (ts.length) {
    const t = ts[0], c = getComputedStyle(t), kal = +c.fontWeight >= 600 || t.querySelector('tspan[font-weight=bold]');
    l.push(h('h2', {}, 'Yazı')); if (tek && !cizgi && ts.length === 1) l.push(h('textarea', { value: metinOku(t), 'aria-label': 'Yazı içeriği', onchange: (e) => { const m = e.target.value.trim(); if (m) degistir(() => { metinYaz(t, m); tasinanBaglar([tek]); }); } }));
    const her = (f) => degistir(() => { ts.forEach(f); });
    l.push(satir('Boyut', sayi(boyAl(t), (v) => her((q) => { const m = metinOku(q); nitYaz(q, 'font-size', Math.max(4, v)); metinYaz(q, m); }), { min: 4 }), h('input', { type: 'color', value: hex(c.fill) || '#111111', 'aria-label': 'Yazı rengi', onchange: (e) => her((q) => nitYaz(q, 'fill', e.target.value)) })),
      satir('Biçim', h('button', { type: 'button', className: kal ? 'secili' : '', 'aria-pressed': !!kal, onclick: () => her((q) => { nitYaz(q, 'font-weight', kal ? null : 'bold'); q.querySelectorAll('tspan').forEach((s) => nitYaz(s, 'font-weight', null)); }) }, 'Kalın'), h('button', { type: 'button', className: c.fontStyle === 'italic' ? 'secili' : '', 'aria-pressed': c.fontStyle === 'italic', onclick: () => her((q) => nitYaz(q, 'font-style', c.fontStyle === 'italic' ? null : 'italic')) }, 'Eğik')),
      satir('Yazı tipi', secim(/times|(^|[^-])serif/i.test(c.fontFamily) && !/arial/i.test(c.fontFamily) ? 'serif' : 'sans', [['sans', 'Arial'], ['serif', 'Times New Roman']], (v) => her((q) => nitYaz(q, 'font-family', v === 'serif' ? 'Times New Roman, Liberation Serif, Times, serif' : 'Arial, Liberation Sans, Helvetica, sans-serif')))));
  }
  sag.replaceChildren(...l);
}
function ogeAdi(e) { const t = e.dataset.evren === 'baglanti' ? [e.dataset.kaynak, e.dataset.hedef].map((k) => dugumBul(k)?.querySelector('text')).map((q) => (q ? metinOku(q).replace(/\n/g, ' ').slice(0, 18) : '')).filter(Boolean).join(' → ') : e.localName === 'text' ? metinOku(e) : [...e.querySelectorAll('text')].map(metinOku).join(' '); const tur = SEKIL_ADI[e.dataset.evren] || { g: 'Grup', text: 'Yazı', image: 'Resim', path: 'Çizim', rect: 'Dikdörtgen', circle: 'Daire', ellipse: 'Elips', line: 'Çizgi', polygon: 'Çokgen', polyline: 'Çizgi' }[e.localName] || e.localName; const y = t.replace(/\s+/g, ' ').trim().slice(0, 44); return y ? `${tur}: ${y}` : /^[ogye]\d+$/.test(e.id) || !e.id ? tur : `${tur}: ${e.id}`; }

// ---------------------------------------------------------------- kaydetme ve aktarma
const kaydet = sar(async (zorla) => {
  metinBitir(); if (!kirli() && !zorla) return; const m = gecmis[yer];
  try { await Kopru.kaydet(m, zorla === true); } catch (e) { if (e.durum !== 409) throw e; return mesaj(e.message, [h('button', { type: 'button', onclick: () => { cubuk.hidden = true; kaydet(true); } }, 'Benimkini kaydet'), h('button', { type: 'button', onclick: sar(async () => { cubuk.hidden = true; ac(await Kopru.yukle()); }) }, 'Dosyadakini aç')]); }
  kayitli = m; durumCiz();
});
function aktarAc() {
  metinBitir(); const sonuc = h('p', { className: 'sonuc', role: 'status' }), bic = secim('png', [['png', 'PNG'], ['pdf', 'PDF'], ['tiff', 'TIFF (dergi baskısı)'], ['jpg', 'JPG'], ['webp', 'WebP'], ['svg', 'SVG kopyası']], () => goster()), dpi = secim('300', [['96', '96 (ekran)'], ['150', '150'], ['300', '300 (baskı)'], ['600', '600 (çizgi şekil)'], ['1200', '1200']], () => {}), mm = h('input', { type: 'number', min: 5, max: 2000, placeholder: 'Kendi boyutu' }), arka = h('input', { type: 'checkbox' });
  const sDpi = satir('Çözünürlük', dpi), sMm = satir('Genişlik', mm, 'mm'), sArka = satir('Saydam', arka, h('span', { className: 'doldur' }, 'Arka planı kaldır')), goster = () => { sDpi.hidden = ['pdf', 'svg'].includes(bic.value); sDpi.style.display = sDpi.hidden ? 'none' : ''; sMm.style.display = bic.value === 'svg' ? 'none' : ''; sArka.style.display = ['png', 'webp', 'svg', 'pdf'].includes(bic.value) && zemin() ? '' : 'none'; };
  const yap = h('button', { type: 'button', className: 'ana', onclick: async () => {
    yap.disabled = true; sonuc.className = 'sonuc'; sonuc.textContent = 'Hazırlanıyor…';
    try { const k = svg.cloneNode(true); k.removeAttribute('style'); if (arka.checked) k.querySelector('[data-evren=zemin]')?.remove(); const v = await Kopru.aktar({ svg: new XMLSerializer().serializeToString(k), bicim: bic.value, dpi: +dpi.value, mm: +mm.value || 0 }); sonuc.textContent = `Kaydedildi: ${v.yol} (${v.aciklama})`; } catch (e) { sonuc.className = 'sonuc hata'; sonuc.textContent = e.message; }
    yap.disabled = false;
  } }, 'Aktar');
  const d = h('dialog', { onclose: () => d.remove() }, h('h1', {}, 'Çizimi aktar'), satir('Biçim', bic), sDpi, sMm, sArka, h('p', { style: 'color:var(--soluk);margin:10px 0 0' }, 'Dergi sütunu için sık istenen genişlikler: 85 mm tek, 175 mm çift sütun.'), sonuc, h('div', { className: 'son' }, h('button', { type: 'button', onclick: () => d.close() }, 'Kapat'), yap));
  document.body.append(d); goster(); d.showModal();
}
function ac(v) { yukle(v.svg); gecmis = [metinAl()]; yer = 0; kayitli = gecmis[0]; adYazi.textContent = v.ad; adYazi.title = v.yol || v.ad; document.title = v.ad; durumCiz(); ekranaSigdir(); panelCiz(); if (v.uyari) mesaj(v.uyari); }
sar(async () => {
  aracDugme.sec.classList.add('secili'); ac(await Kopru.yukle());
  let bekleyen = null;
  Kopru.dinle(sar((v, tamam) => {
    const al = () => { yukle(v.svg, true); kaydetGecmis(); kayitli = gecmis[yer]; tamam?.(); durumCiz(); bekleyen = null; };
    if (!kirli() && !metinKutu && !is) { al(); mesaj('Çizim sohbetten güncellendi.'); }
    else if (bekleyen !== v.svg) { bekleyen = v.svg; mesaj('Dosya sohbetten değişti, burada kaydedilmemiş değişiklikler var.', [h('button', { type: 'button', onclick: () => { cubuk.hidden = true; al(); } }, 'Dosyadakini al')]); }
  }));
})();
})();
