'use strict';
/* global acquireVsCodeApi */
const vs = acquireVsCodeApi();
const el = (etiket, oz = {}, ...cocuk) => {
  const e = document.createElement(etiket);
  for (const [k, v] of Object.entries(oz)) {
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k === 'sinif') e.className = v;
    else if (k in e && k !== 'list') e[k] = v; else e.setAttribute(k, v);
  }
  e.append(...cocuk.flat(Infinity).filter((c) => c !== null && c !== undefined && c !== false));
  return e;
};
const simge = (ad, sinif = '') => el('i', { sinif: `codicon codicon-${ad} ${sinif}`, 'aria-hidden': 'true' });
const kacis = (t) => t.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);

// Küçük markdown çevirici: önce kaçış, sonra bilinen kalıplar. Ham HTML hiçbir zaman geçmez.
function satirIci(t) {
  const kod = [];
  t = t.replace(/`([^`]+)`/g, (_, k) => `\u0001${kod.push(k) - 1}\u0001`);
  t = kacis(t)
    .replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, '<a data-adres="$2">$1</a>')
    .replace(/(^|[\s(])(https?:\/\/[^\s<)]+[^\s<).,;:])/g, '$1<a data-adres="$2">$2</a>')
    .replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/(^|[^\w*])\*([^\s*][^*]*?)\*(?![\w*])/g, '$1<i>$2</i>');
  return t.replace(/\u0001(\d+)\u0001/g, (_, i) => `<code>${kacis(kod[i])}</code>`);
}
function markdown(t) {
  const out = [], st = t.replace(/\r/g, '').split('\n');
  let i = 0;
  while (i < st.length) {
    const s = st[i];
    let m;
    if ((m = /^\s*```\s*([\w+#.-]*)/.exec(s))) {
      const b = []; i++;
      while (i < st.length && !/^\s*```\s*$/.test(st[i])) b.push(st[i++]);
      i++;
      out.push(`<div class="kodblok"><div><span>${kacis(m[1])}</span><button class="simge" data-is="yerlestir" title="Dosyaya yerleştir"><i class="codicon codicon-insert"></i></button><button class="simge" data-is="kopyala" title="Kopyala"><i class="codicon codicon-copy"></i></button></div><pre><code>${kacis(b.join('\n'))}</code></pre></div>`);
    } else if ((m = /^(#{1,6})\s+(.*)/.exec(s))) { const n = Math.min(3, m[1].length); out.push(`<h${n}>${satirIci(m[2])}</h${n}>`); i++; }
    else if (/^\s*\|.*\|\s*$/.test(s) && /^\s*\|[\s:|-]+\|\s*$/.test(st[i + 1] || '')) {
      const h = (x) => x.trim().replace(/^\||\|$/g, '').split('|').map((c) => satirIci(c.trim()));
      const bas = h(s); i += 2; const r = [];
      while (i < st.length && /^\s*\|/.test(st[i])) r.push(h(st[i++]));
      out.push(`<table><tr>${bas.map((c) => `<th>${c}</th>`).join('')}</tr>${r.map((x) => `<tr>${x.map((c) => `<td>${c}</td>`).join('')}</tr>`).join('')}</table>`);
    } else if (/^\s*([-*•]|\d+[.)])\s+/.test(s)) {
      const sirali = /^\s*\d/.test(s), l = [], ilk = parseInt(s.trim(), 10);
      while (i < st.length && (m = /^(\s*)([-*•]|\d+[.)])\s+(.*)/.exec(st[i])) && (m[1].length > 1 || /\d/.test(m[2]) === sirali)) { l.push([m[1].length > 1, m[3]]); i++; }
      out.push(`<${sirali ? `ol start="${ilk}"` : 'ul'}>${l.map(([ic, x]) => `<li${ic ? ' style="margin-left:18px"' : ''}>${satirIci(x)}</li>`).join('')}</${sirali ? 'ol' : 'ul'}>`);
    } else if (/^\s*>/.test(s)) { const b = []; while (i < st.length && /^\s*>/.test(st[i])) b.push(satirIci(st[i++].replace(/^\s*>\s?/, ''))); out.push(`<blockquote>${b.join('<br>')}</blockquote>`); }
    else if (!s.trim() || /^\s*-{3,}\s*$/.test(s)) i++;
    else { const b = []; while (i < st.length && st[i].trim() && !/^\s*(```|#{1,6}\s|>|\||[-*•]\s|\d+[.)]\s)/.test(st[i])) b.push(satirIci(st[i++])); if (!b.length) b.push(satirIci(st[i++])); out.push(`<p>${b.join('<br>')}</p>`); }
  }
  return out.join('');
}
document.addEventListener('click', (e) => {
  const a = e.target.closest?.('a[data-adres]');
  if (a) vs.postMessage({ t: 'baglanti', adres: a.dataset.adres });
  const b = e.target.closest?.('[data-is]');
  if (!b) return;
  const metin = b.closest('.kodblok').querySelector('code').textContent;
  if (b.dataset.is === 'kopyala') navigator.clipboard.writeText(metin).then(() => { b.firstChild.className = 'codicon codicon-check'; setTimeout(() => (b.firstChild.className = 'codicon codicon-copy'), 1200); });
  else vs.postMessage({ t: 'yerlestir', metin });
});
