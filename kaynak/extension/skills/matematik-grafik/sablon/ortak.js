'use strict';
// Sayfaların ortak parçaları.
const DIL = VERI.dil === 'en' ? 'en-US' : 'tr-TR', TR = DIL === 'tr-TR';
const E = (ad, oz = {}, ...cocuk) => {
  const e = document.createElement(ad);
  for (const [k, v] of Object.entries(oz)) { if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else if (k in e && k !== 'list') e[k] = v; else e.setAttribute(k, v); }
  e.append(...cocuk.filter((c) => c !== null && c !== undefined));
  return e;
};
const bicimle = (v, n = 5) => (v === null || v === undefined || Number.isNaN(v) ? '–' : Math.abs(v) >= 1e7 || (v !== 0 && Math.abs(v) < 1e-4) ? v.toExponential(3).replace('.', TR ? ',' : '.') : (v === 0 ? 0 : v).toLocaleString(DIL, { maximumSignificantDigits: n })).replace('-', '−');
const renk = (ad) => getComputedStyle(document.documentElement).getPropertyValue('--' + ad).trim();
const RENKLER = () => [1, 2, 3, 4, 5, 6, 7, 8].map((i) => renk('s' + i));
function indir(ad, veri, tur) {
  const u = URL.createObjectURL(veri instanceof Blob ? veri : new Blob([veri], { type: tur }));
  const a = E('a', { href: u, download: ad }); document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 5000);
}
const dosyaAdi = () => (document.title.replace(/[<>:"/\\|?*\x00-\x1f]/g, '_').trim().slice(0, 60) || 'grafik');
function hataGoster(m) { const k = document.getElementById('kok') || document.body; k.prepend(E('div', { className: 'hata', role: 'alert', textContent: m })); }
addEventListener('error', (e) => hataGoster((TR ? 'Sayfada hata: ' : 'Page error: ') + e.message));
addEventListener('unhandledrejection', (e) => hataGoster((TR ? 'Sayfada hata: ' : 'Page error: ') + (e.reason?.message || e.reason)));
const temaDinle = (f) => { matchMedia('(prefers-color-scheme: dark)').addEventListener('change', f); new MutationObserver(f).observe(document.documentElement, { attributes: true, attributeFilter: ['data-tema'] }); };
const temaDugmesi = () => E('button', { type: 'button', textContent: TR ? 'Açık/koyu' : 'Light/dark', onclick() { const k = document.documentElement, koyu = k.dataset.tema ? k.dataset.tema === 'koyu' : matchMedia('(prefers-color-scheme: dark)').matches; k.dataset.tema = koyu ? 'acik' : 'koyu'; } });
const ipucu = E('div', { className: 'ipucu', hidden: true });
addEventListener('DOMContentLoaded', () => document.body.append(ipucu));
function ipucuGoster(ev, baslik, satirlar) {
  if (!ipucu.isConnected) document.body.append(ipucu);
  ipucu.replaceChildren(E('div', { className: 'soluk', textContent: baslik }), ...satirlar.map(([r, m]) => { const i = E('i'); if (r) i.style.background = r; return E('div', { className: 's' }, r ? i : null, m); }));
  ipucu.hidden = false;
  const g = ipucu.getBoundingClientRect();
  ipucu.style.left = Math.max(4, ev.clientX + 14 + g.width > innerWidth ? ev.clientX - g.width - 14 : ev.clientX + 14) + 'px';
  ipucu.style.top = Math.max(4, Math.min(ev.clientY + 14, innerHeight - g.height - 6)) + 'px';
}
const ipucuGizle = () => { ipucu.hidden = true; };
function svgPng(svg, olcek = 2) {
  const g = svg.viewBox.baseVal, u = URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(svg)], { type: 'image/svg+xml' })), r = new Image();
  r.onload = () => { const c = E('canvas', { width: g.width * olcek, height: g.height * olcek }); c.getContext('2d').drawImage(r, 0, 0, c.width, c.height); c.toBlob((b) => indir(dosyaAdi() + '.png', b)); URL.revokeObjectURL(u); };
  r.src = u;
}
/** Kaydırıcı satırı. deger dizisi yerinde güncellenir. */
function kaydiriciKur(liste, deger, ciz) {
  const k = E('div', { className: 'kaydirici' });
  liste.forEach((q, i) => {
    const adim = (q.ust - q.alt) / 200, yaz = E('span', { textContent: bicimle(q.deger, 4) });
    const g = E('input', { type: 'range', min: q.alt, max: q.ust, step: adim, value: q.deger, 'aria-label': q.ad, oninput() { deger[i] = +g.value; yaz.textContent = bicimle(deger[i], 4); ciz(); } });
    g.value = q.deger;
    let zaman = 0, yon = 1;
    const d = E('button', { type: 'button', textContent: TR ? 'Oynat' : 'Play', onclick() {
      if (zaman) { clearInterval(zaman); zaman = 0; d.textContent = TR ? 'Oynat' : 'Play'; return; }
      d.textContent = TR ? 'Dur' : 'Stop';
      zaman = setInterval(() => { let v = +g.value + yon * adim * 1.5; if (v >= q.ust || v <= q.alt) { yon = -yon; v = Math.min(q.ust, Math.max(q.alt, v)); } g.value = v; g.dispatchEvent(new Event('input')); }, 40);
    } });
    k.append(E('label', {}, E('b', { textContent: q.ad }), g, yaz, d));
  });
  return k;
}
