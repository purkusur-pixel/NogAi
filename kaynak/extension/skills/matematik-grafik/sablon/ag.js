// Graphviz yerleşimini (Viz.js) gezilebilir SVG olarak gösterir.
(async () => {
  const K = document.getElementById('kok'), alan = E('div', { className: 'alan' });
  let m = VERI.svg;
  if (!m) { const r = (await Viz.instance()).render(VERI.dot, { format: 'svg', engine: VERI.motor }); if (r.status !== 'success') { hataGoster('Şema çizilemedi: ' + r.errors.map((e) => e.message).join('; ')); return; } m = r.output; }
  const svg = document.importNode(new DOMParser().parseFromString(m, 'image/svg+xml').documentElement, true);
  svg.querySelectorAll('script,foreignObject').forEach((e) => e.remove());
  svg.querySelectorAll('*').forEach((e) => { for (const a of [...e.attributes]) if (/^on/i.test(a.name) || (/href$/i.test(a.name) && !/^(https?:|#)/i.test(a.value))) e.removeAttributeNode(a); });
  const g = svg.querySelector('g.graph'), v = svg.viewBox.baseVal, tb = [v.x, v.y, v.width, v.height]; svg.removeAttribute('width'); svg.removeAttribute('height');
  const temiz = svg.cloneNode(true); temiz.setAttribute('width', tb[2]); temiz.setAttribute('height', tb[3]);
  const dis = document.createElementNS('http://www.w3.org/2000/svg', 'g'); g.replaceWith(dis); dis.append(g); alan.append(svg);
  const S = d3.select(svg), yak = d3.zoom().scaleExtent([0.1, 40]).on('zoom', (e) => dis.setAttribute('transform', e.transform)); S.call(yak);
  const ad = (e) => e.querySelector('title')?.textContent || '', dg = [...svg.querySelectorAll('g.node')], kn = [...svg.querySelectorAll('g.edge')].map((e) => ({ e, u: ad(e).split(/->|--/).map((t) => t.replace(/:.*$/, '')) }));
  let secili = null;
  const goster = (l) => { dg.forEach((n) => n.classList.toggle('sonuk', !!l && !l.has(ad(n)))); kn.forEach((k) => k.e.classList.toggle('sonuk', !!l && (secili ? !k.u.includes(secili) : !k.u.every((t) => l.has(t))))); };
  dg.forEach((n) => n.addEventListener('click', () => { const a = ad(n); secili = secili === a ? null : a; goster(secili && new Set([a, ...kn.filter((k) => k.u.includes(a)).flatMap((k) => k.u)])); }));
  const ara = E('input', { type: 'search', placeholder: 'Düğüm ara', 'aria-label': 'Düğüm ara', oninput() { secili = null; const q = ara.value.trim().toLocaleLowerCase('tr'); goster(q ? new Set(dg.filter((n) => n.textContent.toLocaleLowerCase('tr').includes(q)).map(ad)) : null); } });
  K.append(E('div', { className: 'ust' }, E('h1', { textContent: document.title }), ara, E('button', { type: 'button', textContent: 'Görünümü sıfırla', onclick() { secili = null; ara.value = ''; goster(null); S.transition().duration(250).call(yak.transform, d3.zoomIdentity); } }),
    E('button', { type: 'button', textContent: 'SVG', onclick: () => indir(dosyaAdi() + '.svg', new XMLSerializer().serializeToString(temiz), 'image/svg+xml') }), E('button', { type: 'button', textContent: 'PNG', onclick: () => svgPng(temiz, Math.min(4, 6000 / Math.max(tb[2], tb[3]))) }), temaDugmesi()), alan,
  E('p', { className: 'soluk', textContent: `${dg.length} düğüm, ${kn.length} bağlantı. Düğüme tıklayınca yalnızca komşuları kalır; tekerlek yakınlaştırır.` }));
})();
