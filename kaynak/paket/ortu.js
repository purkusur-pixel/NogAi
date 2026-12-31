/* NogAi Studio: açılışta ajan ekranı hazır olana kadar pencereyi örter; VS Code'un boş düzeni görünmez. workbench.js'in başına eklenir. */
function evrenOrtu(a) {
  const p = a.partsSplash, acik = a.autoDetectColorScheme ? !a.colorScheme.dark : p?.baseTheme === 'vs' || p?.baseTheme === 'hc-light';
  const NS = 'http://www.w3.org/2000/svg', d = document.createElement('div'), s = document.createElementNS(NS, 'svg');
  d.id = 'evrenOrtu';
  d.style.cssText = `position:fixed;inset:0;z-index:2147483000;display:flex;align-items:center;justify-content:center;background:${acik ? '#FFFFFF' : '#0C0D0F'};transition:opacity .14s;-webkit-app-region:drag`;
  s.setAttribute('viewBox', '0 0 64 64'); s.setAttribute('width', '56'); s.setAttribute('height', '56');
  const e = (ad, o) => { const x = document.createElementNS(NS, ad); for (const k in o) x.setAttribute(k, o[k]); s.append(x); };
  e('path', { d: 'M15 52V17.5L49 52V29', fill: 'none', stroke: '#4F82F0', 'stroke-width': 8.5, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' });
  e('circle', { cx: 49, cy: 13.5, r: 5.5, fill: '#F2B45C' });
  d.append(s); document.body.append(d);
  const bas = Date.now();
  const bak = setInterval(() => {
    // Ajan ekranı çizildi, kullanıcıya bir soru soruluyor veya bir şey ters gitti: örtü kalkar.
    const hazir = document.querySelector('iframe.webview.ready'), soru = document.querySelector('.monaco-dialog-modal-block');
    if (!hazir && !soru && Date.now() - bas < 15000) return;
    clearInterval(bak);
    setTimeout(() => { d.style.opacity = '0'; d.style.pointerEvents = 'none'; setTimeout(() => d.remove(), 160); }, soru ? 0 : 250);
  }, 40);
}
