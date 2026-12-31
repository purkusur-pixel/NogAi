// Kaydedilmiş adımları oynatır: kod, çağrı yığını, değişkenler, görev kuyrukları, konsol.
(() => {
  const K = document.getElementById('kok'); let iz = VERI.iz, i = 0, saat = 0;
  const js = VERI.dil_kod === 'javascript', yorumla = (kod) => Yorumlayici.yorumla(kod, { acorn, enCokAdim: VERI.enCokAdim || 1000 });
  if (!iz) iz = yorumla(VERI.kod);
  const kod = E('div', { className: 'kod', tabIndex: 0 }), ack = E('div', { className: 'ack', 'aria-live': 'polite' }), yigin = E('div'), konsol = E('pre', { className: 'kn' }), mikro = E('ol', { className: 'kr' }), makro = E('ol', { className: 'kr' }), uyari = E('div');
  const cub = E('input', { type: 'range', min: 0, value: 0, 'aria-label': 'Adım', oninput() { dur(); git(+cub.value); } }), say = E('span', { className: 'soluk' });
  const D = (m, f) => E('button', { type: 'button', textContent: m, onclick() { if (f !== oynat) dur(); f(); } });
  const b = { ilk: D('Başa', () => git(0)), geri: D('Geri', () => git(i - 1)), oyn: D('Oynat', oynat), ileri: D('İleri', () => git(i + 1)), son: D('Sona', () => git(iz.adimlar.length - 1)) };
  const hiz = E('select', { 'aria-label': 'Hız' }, ...[['Yavaş', 1400], ['Normal', 700], ['Hızlı', 220]].map(([m, v]) => E('option', { value: v, textContent: m, selected: v === 700 }))); hiz.style.cssText = 'font:inherit;padding:5px;border-radius:6px;border:1px solid var(--cizgi);background:var(--kart);color:var(--metin)';
  hiz.onchange = () => { if (saat) { dur(); oynat(); } };
  function dur() { clearInterval(saat); saat = 0; b.oyn.textContent = 'Oynat'; }
  function oynat() { if (saat) return dur(); if (i >= iz.adimlar.length - 1) git(0); b.oyn.textContent = 'Dur'; saat = setInterval(() => { if (i >= iz.adimlar.length - 1) dur(); else git(i + 1); }, +hiz.value); }
  const cer = (c) => (typeof c === 'number' ? iz.cerceveler[c] : c);
  const kart = (h, e) => E('section', { className: 'kt' }, E('h2', { textContent: h }), e);
  function yukle() {
    kod.replaceChildren(...iz.kod.replace(/\n$/, '').split('\n').map((s, n) => E('div', {}, E('span', { textContent: n + 1 }), E('span', { textContent: s || ' ' }))));
    cub.max = Math.max(0, iz.adimlar.length - 1);
    uyari.replaceChildren(...[iz.hata && `${iz.hata.satir ? iz.hata.satir + '. satır: ' : ''}${iz.hata.metin}`, iz.kesildi].filter(Boolean).map((m) => E('div', { className: 'hata', textContent: m })));
    git(0);
  }
  function git(n) {
    i = Math.max(0, Math.min(iz.adimlar.length - 1, n)); const a = iz.adimlar[i]; cub.value = i; say.textContent = iz.adimlar.length ? `${i + 1} / ${iz.adimlar.length}` : 'adım yok';
    b.ilk.disabled = b.geri.disabled = i <= 0; b.ileri.disabled = b.son.disabled = i >= iz.adimlar.length - 1;
    if (!a) { ack.textContent = 'Kod çalışmadı.'; return; }
    ack.textContent = a.metin; const y = a.yigin.map(cer), once = i ? iz.adimlar[i - 1].yigin.map(cer) : [];
    [...kod.children].forEach((e, k) => { e.className = k + 1 === a.satir ? 'su' : y.some((c) => c.satir === k + 1) && a.satir ? 'cg' : ''; });
    const su = kod.children[a.satir - 1]; if (su) { const r = su.offsetTop - kod.offsetTop; if (r < kod.scrollTop || r > kod.scrollTop + kod.clientHeight - 40) kod.scrollTop = r - kod.clientHeight / 2; }
    yigin.replaceChildren(...(y.length ? [...y].reverse().map((c, k) => {
      const e = new Map((once.find((o) => o.no === c.no)?.d || []).map((v) => [v[2] + v[0], v[1]]));
      return E('div', { className: 'cr' + (k === 0 ? ' et' : '') }, E('b', { textContent: c.ad }), E('span', { className: 'soluk', textContent: c.satir ? `  ${c.satir}. satır` : '' }),
        c.d.length ? E('table', {}, ...c.d.map(([ad, v, g]) => E('tr', { className: e.get(g + ad) !== v ? 'dg' : '' }, E('td', { className: 'ad', textContent: ad + (g === 'kapanış' ? ' (kapanış)' : '') }), E('td', { className: 'dg', textContent: v })))) : E('div', { className: 'soluk', textContent: 'değişken yok' }));
    }) : [E('div', { className: 'cr soluk', textContent: 'Çağrı yığını boş' })]));
    konsol.replaceChildren(...iz.konsol.slice(0, a.konsol).map((s) => E('div', { className: s.tur === 'log' ? '' : 'h', textContent: s.metin }))); konsol.scrollTop = 1e6;
    mikro.replaceChildren(...a.mikro.map((m) => E('li', { textContent: m }))); makro.replaceChildren(...a.makro.map(([m, z]) => E('li', { textContent: `${m} (${z} ms)` })));
  }
  const metin = E('textarea', { spellcheck: false, 'aria-label': 'Kod', hidden: true });
  const duz = js ? E('button', { type: 'button', textContent: 'Kodu düzenle', onclick() { dur(); if (metin.hidden) { metin.value = iz.kod; metin.hidden = false; kod.hidden = true; duz.textContent = 'Çalıştır'; metin.focus(); } else { iz = yorumla(metin.value); metin.hidden = true; kod.hidden = false; duz.textContent = 'Kodu düzenle'; yukle(); } } }) : null;
  const sag = [kart('Çağrı yığını ve değişkenler', yigin)]; if (js) sag.push(E('div', { className: 'ky' }, kart('Mikro görevler (Promise)', mikro), kart('Zamanlayıcılar', makro)));
  K.append(E('div', { className: 'ust' }, E('h1', { textContent: document.title }), duz, temaDugmesi()), uyari, E('div', { className: 'kmt' }, b.ilk, b.geri, b.oyn, b.ileri, b.son, cub, say, hiz), ack,
    E('div', { className: 'dz' }, E('div', {}, kart(js ? 'JavaScript' : 'Python', E('div', {}, kod, metin)), kart('Konsol', konsol)), E('div', {}, ...sag)),
    E('p', { className: 'soluk', textContent: '#1, #2 gibi numaralar aynı nesneyi gösterir: iki değişkende aynı numara varsa ikisi de aynı nesneye bakar. Klavye: sol ve sağ ok, boşluk.' }));
  addEventListener('keydown', (e) => { if (/TEXTAREA|INPUT|SELECT|BUTTON/.test(e.target.tagName)) return; if (e.key === 'ArrowRight') { dur(); git(i + 1); } else if (e.key === 'ArrowLeft') { dur(); git(i - 1); } else if (e.key === ' ') { e.preventDefault(); oynat(); } });
  yukle(); if (VERI.adim) git(VERI.adim);
})();
