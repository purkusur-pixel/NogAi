// D3 ile etkileşimli iki boyutlu grafik: yakınlaştırma, kaydırma, değer okuma, kaydırıcı, tablo.
(() => {
  const tur = VERI.tur, K = document.getElementById('kok'), p = VERI.kaydirici.map((k) => k.deger), acik = VERI.seriler.map(() => true);
  const ifade = ISLEV.length > 0, polar = tur === 'kutupsal', esit = ['parametrik', 'kutupsal', 'kapali', 'vektor'].includes(tur);
  const G = 960, Y = 540, B = { sol: 62, sag: 20, ust: 16, alt: 46 }, ic = [G - B.sol - B.sag, Y - B.ust - B.alt];
  const efsane = E('div', { className: 'efsane' }), alan = E('div', { className: 'alan' }), tablo = E('div', { className: 'tablo', hidden: true, tabIndex: 0 });
  const svg = d3.select(alan).append('svg').attr('viewBox', `0 0 ${G} ${Y}`).attr('xmlns', 'http://www.w3.org/2000/svg').attr('role', 'img').attr('aria-label', document.title).attr('font-family', 'Segoe UI, Liberation Sans, sans-serif').attr('font-size', 13);
  const kategorik = tur === 'cubuk';

  // ---------------------------------------------------------------- veri
  const orn = (s, k, a, b, n) => {
    if (s.ornek) return s.ornek;
    const u = d3.range(n).map((i) => a + ((b - a) * i) / (n - 1));
    return [u, ...ISLEV[k].map((f) => u.map((t) => { const v = f(t, p); return Number.isFinite(v) ? v : null; }))];
  };
  function noktalar(k, dx, yay) {
    const s = VERI.seriler[k];
    if (!ifade) return s.x.map((x, i) => [x, s.y[i]]);
    if (tur === 'fonksiyon') {
      const [u, v] = orn(s, k, dx[0], dx[1], 1200), f = s.ornek ? null : (t) => ISLEV[k][0](t, p), out = [];
      for (let i = 0; i < u.length; i++) {
        if (i && v[i] !== null && v[i - 1] !== null && Math.abs(v[i] - v[i - 1]) > 0.02 * yay) {
          let kopuk = Math.abs(v[i] - v[i - 1]) > yay;
          if (f) {                                   // aralık küçülünce fark küçülmüyorsa eğri kopuktur
            let a = u[i - 1], b = u[i], fa = v[i - 1], fb = v[i];
            for (let j = 0; j < 16; j++) { const m = (a + b) / 2, fm = f(m); if (!Number.isFinite(fm)) { fb = Infinity; break; } if (Math.abs(fm - fa) > Math.abs(fb - fm)) { b = m; fb = fm; } else { a = m; fa = fm; } }
            kopuk = Math.abs(fb - fa) > 0.5 * Math.abs(v[i] - v[i - 1]);
          }
          if (kopuk) out.push([u[i], null]);
        }
        out.push([u[i], v[i]]);
      }
      return out;
    }
    const o = orn(s, k, VERI.at[0], VERI.at[1], 2000);
    return polar ? o[0].map((t, i) => (o[1][i] === null ? [null, null, t] : [o[1][i] * Math.cos(t), o[1][i] * Math.sin(t), t])) : o[0].map((t, i) => [o[1][i], o[2][i], t]);
  }
  function izgara(k, dx, dy, n, m = 0) {
    const s = VERI.seriler[k];
    if (s.deger) return { n: s.izgara, d: s.deger[m].map((v) => (v === null ? NaN : v)), ax: VERI.ax, ay: VERI.ay };
    const d = new Float64Array(n * n), f = ISLEV[k][m];
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) d[j * n + i] = f(dx[0] + ((dx[1] - dx[0]) * i) / (n - 1), dy[0] + ((dy[1] - dy[0]) * j) / (n - 1), p);
    return { n, d, ax: dx, ay: dy };
  }

  // ---------------------------------------------------------------- başlangıç aralığı
  let ax = VERI.ax, ay = VERI.ay;
  const genislet = ([a, b], o = 0.05) => (a === b ? [a - 1, b + 1] : [a - (b - a) * o, b + (b - a) * o]);
  if (!ax || !ay || tur === 'parametrik' || polar) {
    const l = VERI.seriler.flatMap((_, k) => noktalar(k, ax || [0, 1], 1)).filter((q) => q[0] !== null && q[1] !== null);
    if (!kategorik) ax = VERI.ax && tur !== 'parametrik' && !polar ? ax : genislet(d3.extent(l, (q) => +q[0]));
    if (!VERI.ay) ay = genislet(d3.extent(l, (q) => q[1]));
    if (kategorik) ay = [Math.min(0, d3.min(l, (q) => q[1])), Math.max(0, d3.max(l, (q) => q[1]))].map((v, i, a) => v + (i ? 1 : -1) * (v ? 0.05 * (a[1] - a[0]) : 0));
  }
  if (esit) { const o = Math.max((ax[1] - ax[0]) / ic[0], (ay[1] - ay[0]) / ic[1]), m = [(ax[0] + ax[1]) / 2, (ay[0] + ay[1]) / 2]; if (tur !== 'kapali' || !VERI.seriler[0].deger) { ax = [m[0] - (o * ic[0]) / 2, m[0] + (o * ic[0]) / 2]; ay = [m[1] - (o * ic[1]) / 2, m[1] + (o * ic[1]) / 2]; } }
  const adlar = kategorik ? [...new Set(VERI.seriler.flatMap((s) => s.x.map(String)))] : null;
  const X0 = kategorik ? d3.scaleBand(adlar, [0, ic[0]]).padding(0.2) : d3.scaleLinear(ax, [0, ic[0]]), Y0 = d3.scaleLinear(ay, [ic[1], 0]);
  let xo = X0, yo = Y0;

  // ---------------------------------------------------------------- çizim
  svg.append('defs').append('clipPath').attr('id', 'kirp').append('rect').attr('width', ic[0]).attr('height', ic[1]);
  const zemin = svg.append('rect').attr('width', G).attr('height', Y), ana = svg.append('g').attr('transform', `translate(${B.sol},${B.ust})`);
  const gI = ana.append('g'), gV = ana.append('g').attr('clip-path', 'url(#kirp)'), gE = ana.append('g'), gH = ana.append('g').attr('clip-path', 'url(#kirp)').attr('pointer-events', 'none');
  const eksenAdi = (a, v) => VERI[a] || (ifade ? v : '');
  let son = [], C = {}, gor;
  function sirali(l) { const koyu = d3.lab(C.kart).l < 50; return d3.scaleSequential(l, d3.interpolateRgbBasis(koyu ? ['#16345c', '#338ced', '#d6e8ff'] : ['#eef4fc', '#257de0', '#0d3a70'])); }
  function ciz() {
    C = Object.fromEntries(['kart', 'metin', 'soluk', 'izgara', 'eksen'].map((k) => [k, renk(k)])); const R = RENKLER();
    zemin.attr('fill', C.kart);
    const dx = kategorik ? null : xo.domain(), dy = yo.domain(), tx = kategorik ? adlar : xo.ticks(10), ty = yo.ticks(8);
    gI.selectAll('*').remove(); gE.selectAll('*').remove(); gV.selectAll('*').remove(); gH.selectAll('*').remove();
    if (!kategorik) gI.append('g').selectAll('line').data(tx).join('line').attr('x1', xo).attr('x2', xo).attr('y2', ic[1]).attr('stroke', C.izgara);
    gI.append('g').selectAll('line').data(ty).join('line').attr('y1', yo).attr('y2', yo).attr('x2', ic[0]).attr('stroke', C.izgara);
    if (!kategorik && dx[0] < 0 && dx[1] > 0) gI.append('line').attr('x1', xo(0)).attr('x2', xo(0)).attr('y2', ic[1]).attr('stroke', C.eksen);
    if (dy[0] < 0 && dy[1] > 0) gI.append('line').attr('y1', yo(0)).attr('y2', yo(0)).attr('x2', ic[0]).attr('stroke', C.eksen);
    const atla = kategorik ? Math.ceil(adlar.length / 24) : 1;
    gE.append('g').selectAll('text').data(kategorik ? tx.filter((_, i) => i % atla === 0) : tx).join('text').attr('x', (v) => (kategorik ? xo(v) + xo.bandwidth() / 2 : xo(v))).attr('y', ic[1] + 18).attr('text-anchor', 'middle').attr('fill', C.soluk).text((v) => (kategorik ? (v.length > 14 ? v.slice(0, 13) + '…' : v) : bicimle(+v.toPrecision(12))));
    gE.append('g').selectAll('text').data(ty).join('text').attr('x', -8).attr('y', yo).attr('dy', '0.32em').attr('text-anchor', 'end').attr('fill', C.soluk).text((v) => bicimle(+v.toPrecision(12)));
    gE.append('text').attr('x', ic[0] / 2).attr('y', ic[1] + 39).attr('text-anchor', 'middle').attr('fill', C.metin).text(eksenAdi('x_adi', 'x'));
    gE.append('text').attr('transform', `translate(-48,${ic[1] / 2}) rotate(-90)`).attr('text-anchor', 'middle').attr('fill', C.metin).text(eksenAdi('y_adi', 'y'));
    const cz = d3.line().defined((q) => q[0] !== null && q[1] !== null).x((q) => xo(q[0])).y((q) => Math.max(-1e5, Math.min(1e5, yo(q[1]))));
    son = [];
    VERI.seriler.forEach((s, k) => {
      if (!acik[k]) return;
      if (tur === 'kapali' || tur === 'kontur') {
        const g = izgara(k, dx, dy, tur === 'kapali' ? 260 : 180), sx = d3.scaleLinear([0.5, g.n - 0.5], g.ax), sy = d3.scaleLinear([0.5, g.n - 0.5], g.ay);
        const yol = d3.geoPath(d3.geoTransform({ point(a, b) { this.stream.point(xo(sx(a)), yo(sy(b))); } }));
        if (tur === 'kapali') {
          // Eşdüzey çokgeni görüş alanı kenarını da çizer; kenar parçaları atılıp yalnızca F = 0 çizgisi bırakılır.
          const c = d3.contours().size([g.n, g.n]).smooth(true).contour(Array.from(g.d, (v) => (Number.isFinite(v) ? v : -1e-300)), 0), kenar = (q) => q[0] <= 0.5 || q[1] <= 0.5 || q[0] >= g.n - 0.5 || q[1] >= g.n - 0.5;
          const cizgiler = c.coordinates.flat().flatMap((h) => { const l = [[]]; h.forEach((q, i) => { if (i && kenar(q) && kenar(h[i - 1])) l.push([]); l.at(-1).push(q); }); return l.filter((m) => m.length > 1); });
          gV.append('path').attr('d', yol({ type: 'MultiLineString', coordinates: cizgiler })).attr('fill', 'none').attr('stroke', R[k]).attr('stroke-width', 2);
        } else {
          const l = Array.from(g.d).filter(Number.isFinite).sort(d3.ascending), a = d3.quantileSorted(l, 0.01), b = d3.quantileSorted(l, 0.99), es = d3.ticks(a, b, 12), rs = sirali([a, b]);
          gV.append('rect').attr('width', ic[0]).attr('height', ic[1]).attr('fill', rs(a));
          gV.append('g').selectAll('path').data(d3.contours().size([g.n, g.n]).thresholds(es)(Array.from(g.d, (v) => (Number.isFinite(v) ? v : -1e300)))).join('path').attr('d', yol).attr('fill', (c) => rs(c.value)).attr('stroke', C.kart).attr('stroke-width', 0.6);
          efsane.replaceChildren(E('span', { className: 'soluk', textContent: `${VERI.z_adi || s.ad}: ${bicimle(a, 3)} ` }), (() => { const c = E('span'); c.style.cssText = `width:160px;height:12px;border-radius:3px;background:linear-gradient(90deg,${d3.range(0, 1.01, 0.1).map((t) => rs(a + t * (b - a))).join(',')})`; return c; })(), E('span', { className: 'soluk', textContent: bicimle(b, 3) }));
          efsane.style.alignItems = 'center';
        }
        son.push({ k, tur: 'alan' });
      } else if (tur === 'vektor') {
        const n = 21, u = izgara(k, dx, dy, n), v = izgara(k, dx, dy, n, 1), h = Array.from(u.d, (q, i) => Math.hypot(q, v.d[i])), rs = d3.scaleSequential([0, d3.max(h.filter(Number.isFinite))], d3.interpolateRgb(d3.interpolateRgb(C.kart, R[0])(0.45), d3.lab(C.kart).l < 50 ? '#d6e8ff' : '#0d3a70'));
        const uz = Math.min(ic[0], ic[1]) / n * 0.85;
        gV.append('g').selectAll('path').data(h.map((q, i) => ({ q, i })).filter((o) => o.q > 0)).join('path').attr('fill', 'none').attr('stroke', (o) => rs(o.q)).attr('stroke-width', 1.6).attr('d', (o) => {
          const px = xo(u.ax[0] + ((u.ax[1] - u.ax[0]) * (o.i % n)) / (n - 1)), py = yo(u.ay[0] + ((u.ay[1] - u.ay[0]) * Math.floor(o.i / n)) / (n - 1)), a = Math.atan2(-v.d[o.i], u.d[o.i]), c = Math.cos(a) * uz / 2, d = Math.sin(a) * uz / 2, b = uz * 0.3, uc = (t) => `${px + c - b * Math.cos(a + t)},${py + d - b * Math.sin(a + t)}`;
          return `M${px - c},${py - d}L${px + c},${py + d}M${uc(0.5)}L${px + c},${py + d}L${uc(-0.5)}`;
        });
        son.push({ k, tur: 'vektor' });
      } else if (kategorik) {
        const gn = acik.filter(Boolean).length, sira = acik.slice(0, k).filter(Boolean).length, w = xo.bandwidth() / gn;
        gV.append('g').selectAll('rect').data(s.x.map((a, i) => [String(a), s.y[i]]).filter((q) => q[1] !== null)).join('rect').attr('x', (q) => xo(q[0]) + sira * w + 1).attr('width', Math.max(1, w - 2)).attr('y', (q) => Math.min(yo(q[1]), yo(0))).attr('height', (q) => Math.abs(yo(q[1]) - yo(0))).attr('rx', Math.min(3, w / 4)).attr('fill', R[k])
          .on('pointermove', (ev, q) => ipucuGoster(ev, q[0], [[R[k], `${s.ad}: ${bicimle(q[1])}`]])).on('pointerleave', ipucuGizle);
      } else {
        const l = noktalar(k, dx, dy[1] - dy[0]);
        if (tur === 'fonksiyon' && k === 0 && VERI.alan) { const f = l.filter((q) => q[0] >= VERI.alan[0] && q[0] <= VERI.alan[1]); gV.append('path').attr('d', d3.area().defined((q) => q[1] !== null).x((q) => xo(q[0])).y0(yo(0)).y1((q) => yo(q[1]))(f)).attr('fill', R[0]).attr('fill-opacity', 0.18); }
        if (tur !== 'sacilim') gV.append('path').attr('d', cz(l)).attr('fill', 'none').attr('stroke', R[k]).attr('stroke-width', 2.2).attr('stroke-linejoin', 'round');
        if (tur === 'sacilim' || (tur === 'cizgi' && l.length <= 60)) gV.append('g').selectAll('circle').data(l.filter((q) => q[1] !== null)).join('circle').attr('cx', (q) => xo(q[0])).attr('cy', (q) => yo(q[1])).attr('r', 4.5).attr('fill', R[k]).attr('stroke', C.kart).attr('stroke-width', 1);
        son.push({ k, l });
      }
    });
    for (const [a, b, ad] of VERI.noktalar) { gV.append('circle').attr('cx', xo(a)).attr('cy', yo(b)).attr('r', 5).attr('fill', C.metin).attr('stroke', C.kart).attr('stroke-width', 1.5); if (ad) gV.append('text').attr('x', xo(a) + 9).attr('y', yo(b) - 8).attr('fill', C.metin).text(ad); }
    if (!tablo.hidden) tabloYaz();
  }

  // ---------------------------------------------------------------- değer okuma
  function oku(ev) {
    if (kategorik) return;
    const [mx, my] = d3.pointer(ev, ana.node()); gH.selectAll('*').remove();
    if (mx < 0 || my < 0 || mx > ic[0] || my > ic[1]) return ipucuGizle();
    const R = RENKLER(), x = xo.invert(mx), y = yo.invert(my);
    if (tur === 'fonksiyon' || tur === 'cizgi') {
      const l = [];
      let bx = x;
      if (tur === 'cizgi') { const h = son.flatMap((s) => s.l.map((q) => q[0])); bx = h.reduce((a, b) => (Math.abs(b - x) < Math.abs(a - x) ? b : a), h[0]); }
      for (const s of son) {
        const q = VERI.seriler[s.k], v = tur === 'cizgi' ? s.l.find((o) => o[0] === bx)?.[1] ?? null : q.ornek ? s.l[d3.bisector((o) => o[0]).center(s.l, x)]?.[1] : ISLEV[s.k][0](x, p);
        l.push([R[s.k], `${q.ad}: ${bicimle(Number.isFinite(v) ? v : null)}`]);
        if (Number.isFinite(v)) gH.append('circle').attr('cx', xo(bx)).attr('cy', yo(v)).attr('r', 5).attr('fill', R[s.k]).attr('stroke', C.kart).attr('stroke-width', 2);
      }
      gH.insert('line', ':first-child').attr('x1', xo(bx)).attr('x2', xo(bx)).attr('y2', ic[1]).attr('stroke', C.soluk).attr('stroke-dasharray', '3 3');
      return ipucuGoster(ev, `x = ${bicimle(bx)}`, l);
    }
    if (tur === 'kontur' || tur === 'vektor') { const f = ISLEV[0]; return ipucuGoster(ev, `x = ${bicimle(x)}, y = ${bicimle(y)}`, f ? [[null, tur === 'kontur' ? `z = ${bicimle(f[0](x, y, p))}` : `(${bicimle(f[0](x, y, p))}; ${bicimle(f[1](x, y, p))})`]] : []); }
    if (tur === 'kapali') return ipucuGoster(ev, `x = ${bicimle(x)}, y = ${bicimle(y)}`, []);
    let en = null;                                                  // en yakın nokta
    for (const s of son) for (const q of s.l) { if (q[0] === null || q[1] === null) continue; const d = (xo(q[0]) - mx) ** 2 + (yo(q[1]) - my) ** 2; if (d < 900 && (!en || d < en.d)) en = { d, q, k: s.k }; }
    if (!en) return ipucuGizle();
    gH.append('circle').attr('cx', xo(en.q[0])).attr('cy', yo(en.q[1])).attr('r', 6).attr('fill', R[en.k]).attr('stroke', C.metin).attr('stroke-width', 1.5);
    ipucuGoster(ev, VERI.seriler[en.k].ad, [[R[en.k], polar ? `θ = ${bicimle(en.q[2])}, r = ${bicimle(Math.hypot(en.q[0], en.q[1]))}` : `(${bicimle(en.q[0])}; ${bicimle(en.q[1])})${en.q[2] !== undefined ? `, t = ${bicimle(en.q[2])}` : ''}`]]);
  }

  // ---------------------------------------------------------------- tablo
  function tabloVeri() {
    if (kategorik) return [['', ...VERI.seriler.map((s) => s.ad)], ...adlar.map((a) => [a, ...VERI.seriler.map((s) => s.y[s.x.map(String).indexOf(a)] ?? null)])];
    if (tur === 'fonksiyon') { const [a, b] = xo.domain(), u = VERI.seriler[0].ornek ? VERI.seriler[0].ornek[0].filter((_, i) => i % 30 === 0) : d3.range(51).map((i) => a + ((b - a) * i) / 50); return [['x', ...VERI.seriler.map((s) => s.ad)], ...u.map((t, i) => [t, ...VERI.seriler.map((s, k) => { const v = s.ornek ? s.ornek[1][i * 30] : ISLEV[k][0](t, p); return Number.isFinite(v) ? v : null; })])]; }
    if (['kapali', 'kontur', 'vektor'].includes(tur)) return null;
    return [[TR ? 'Seri' : 'Series', 'x', 'y'], ...son.flatMap((s) => s.l.filter((_, i) => i % Math.ceil(s.l.length / 200) === 0).map((q) => [VERI.seriler[s.k].ad, q[0], q[1]]))];
  }
  function tabloYaz() { const v = tabloVeri(); tablo.replaceChildren(E('table', {}, E('thead', {}, E('tr', {}, ...v[0].map((h) => E('th', { textContent: h })))), E('tbody', {}, ...v.slice(1).map((s) => E('tr', {}, ...s.map((h) => E('td', { textContent: typeof h === 'string' ? h : bicimle(h, 6) }))))))); }

  // ---------------------------------------------------------------- arayüz
  const yakin = d3.zoom().scaleExtent([0.05, 500]).on('zoom', (ev) => { gor = ev.transform; if (kategorik) return; xo = gor.rescaleX(X0); yo = gor.rescaleY(Y0); ipucuGizle(); ciz(); });
  if (!kategorik) svg.call(yakin); else void gor;
  svg.on('pointermove', oku).on('pointerleave', () => { ipucuGizle(); gH.selectAll('*').remove(); });
  if (VERI.seriler.length > 1) VERI.seriler.forEach((s, k) => { const i = E('i'); i.style.background = `var(--s${k + 1})`; const d = E('button', { type: 'button', 'aria-pressed': 'true', onclick() { acik[k] = !acik[k]; d.setAttribute('aria-pressed', acik[k]); ciz(); } }, i, s.ad); efsane.append(d); });
  else if (ifade && tur !== 'kontur') { const i = E('i'); i.style.background = 'var(--s1)'; efsane.append(E('span', { className: 'soluk' }, i, ' ' + VERI.seriler[0].ad)); }
  const t = tabloVeri();
  K.append(E('div', { className: 'ust' }, E('h1', { textContent: VERI.baslik || document.title }),
    kategorik ? null : E('button', { type: 'button', textContent: TR ? 'Görünümü sıfırla' : 'Reset view', onclick: () => svg.transition().duration(250).call(yakin.transform, d3.zoomIdentity) }),
    t ? E('button', { type: 'button', textContent: TR ? 'Tablo' : 'Table', 'aria-pressed': 'false', onclick(ev) { tablo.hidden = !tablo.hidden; ev.currentTarget.setAttribute('aria-pressed', !tablo.hidden); if (!tablo.hidden) tabloYaz(); } }) : null,
    t ? E('button', { type: 'button', textContent: 'CSV', onclick: () => indir(dosyaAdi() + '.csv', '\ufeff' + tabloVeri().map((s) => s.map((h) => (typeof h === 'number' ? String(h).replace('.', TR ? ',' : '.') : `"${String(h ?? '').replace(/"/g, '""')}"`)).join(TR ? ';' : ',')).join('\r\n'), 'text/csv') }) : null,
    E('button', { type: 'button', textContent: 'SVG', onclick: () => indir(dosyaAdi() + '.svg', new XMLSerializer().serializeToString(svg.node()), 'image/svg+xml') }),
    E('button', { type: 'button', textContent: 'PNG', onclick: () => svgPng(svg.node()) }), temaDugmesi()),
  VERI.kaydirici.length ? kaydiriciKur(VERI.kaydirici, p, ciz) : '', efsane, alan,
  E('p', { className: 'not', textContent: kategorik ? (TR ? 'Değer için çubuğun üzerine gelin.' : 'Hover a bar for its value.') : TR ? 'Tekerlek yakınlaştırır, sürükleyince kayar. Değer için üzerine gelin.' : 'Scroll to zoom, drag to pan, hover for values.' }), tablo);
  ciz(); temaDinle(ciz);
})();
