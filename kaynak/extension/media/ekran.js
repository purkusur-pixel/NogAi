'use strict';
/* global el, simge, markdown, G, y, yan, alt, oturumlar, kok, yazi, boyla, dosyaSimge */
// Ajan ekranının sayfaları. sohbet.js'ten sonra yüklenir ve onun öğelerini kullanır.
const beklenen = new Map(); let sayac = 0;
const cagir = (ad, veri) => new Promise((coz, at) => { beklenen.set(++sayac, { coz, at }); y('cagir', { no: sayac, ad, veri }); });
const guven = el('div', { sinif: 'guven', hidden: true }, 'Ajan bu klasörde henüz çalışamaz. Dosya değiştirip komut çalıştırabildiği için önce klasöre güvenmeniz gerekir.', el('button', { sinif: 'dugme', onclick: () => cagir('guven') }, 'Bu klasöre güven'));
alt.prepend(guven);
const sayfaKutusu = el('section', { sinif: 'sayfa' }), oniz = el('aside', { sinif: 'oniz', 'aria-label': 'Önizleme' });
kok.prepend(el('div', { sinif: 'zemin' })); kok.append(sayfaKutusu, oniz);
let sayfa = 'sohbet';

const SAYFA = {
  literatur: ['search', 'Literatür', literaturCiz], kaynakca: ['references', 'Kaynakçam', kaynakcaCiz],
  makale: ['edit', 'Makale', makaleCiz], veri: ['graph', 'Veri analizi', veriCiz],
  dosyalar: ['folder', 'Dosyalar', () => dosyalarCiz('')], proje: ['checklist', 'Proje gereksinimleri', projeCiz],
};
const ARACLAR = ['literatur', 'kaynakca', 'makale', 'veri', 'proje'];
const araclar = el('details', { sinif: 'araclar' }, el('summary', { sinif: 'gez' }, simge('tools'), el('span', {}, 'Araçlar'), simge('chevron-right', 'ok')), el('div'));
const sohbetAra = el('input', { type: 'search', sinif: 'sohbetAra', placeholder: 'Sohbetlerde ara', 'aria-label': 'Sohbetlerde ara', hidden: true, oninput: () => { if (sohbetAra.value.trim()) y('ara', { metin: sohbetAra.value }); else { G.bulunan = null; oturumCiz(); } } });
const acikProje = new Map();      // elle açılıp kapanan klasörler
let hepsiAcik = false;

/** Kenarı gizler veya gösterir; seçim hatırlanır. */
function kenar(acik) { document.body.classList.toggle('kenarsiz', !acik); vs.setState({ ...vs.getState(), kenarsiz: !acik }); }
if (vs.getState()?.kenarsiz) kenar(false);
function aramaAc() { sohbetAra.hidden = !sohbetAra.hidden; if (!sohbetAra.hidden) return sohbetAra.focus(); sohbetAra.value = ''; G.bulunan = null; oturumCiz(); }

function gez(s, ad, tik, oz = {}, sayi = 0) { return el('button', { sinif: 'gez', onclick: tik, ...oz }, simge(s), el('span', {}, ad), sayi ? el('b', { sinif: 'sayi' }, sayi) : null); }
function yanCiz() {
  const yaziyor = document.activeElement === sohbetAra;
  yan.replaceChildren(...[el('div', { sinif: 'marka' }, el('img', { src: document.body.dataset.logo, alt: 'NogAi Studio' }), dugme('layout-sidebar-left', 'Kenarı gizle', () => kenar(false)), dugme('search', 'Sohbetlerde ara', aramaAc)),
    sohbetAra,
    gez('add', 'Yeni sohbet', () => { git('sohbet'); y('yeni'); }, { sinif: 'gez yeni' }),
    araclar, gez('extensions', "Skill'ler", () => y('ayarlar', { bolum: 'skiller', paketler: !!G.yeniSkill }), G.yeniSkill ? { title: `GitHub'da ${G.yeniSkill} yeni veya güncel skill var` } : {}, G.yeniSkill),
    el('div', { sinif: 'baslik' }, el('h2', {}, 'Projeler'), dugme('new-folder', 'Başka klasör aç', () => cagir('klasorSec'))), oturumlar,
    G.yeniSurum && gez('cloud-download', `Güncelleme al (${G.yeniSurum})`, () => cagir('guncelle').catch(() => {})),
    gez('settings-gear', 'Ayarlar', () => y('ayarlar'))].filter(Boolean));
  if (yaziyor) sohbetAra.focus();
  araclar.lastChild.replaceChildren(...ARACLAR.map((k) => gez(SAYFA[k][0], SAYFA[k][1], () => git(k), { 'aria-current': sayfa === k ? 'page' : null })));
  ustCiz();
}

/** Klasörler ve altlarında sohbetleri. Açık klasör kendiliğinden açılır. */
window.projeCiz = () => {
  const ara = G.bulunan, ayni = (a, b) => a === b || (/^[a-z]:/i.test(a || '') && a.toLowerCase() === (b || '').toLowerCase());
  const satir = (o, p) => el('div', { sinif: 'oturum' + (o.id === G.id ? ' secili' : '') },
    el('button', { title: o.baslik, onclick: () => { git('sohbet'); y('projeAc', { kok: p.kok, id: o.id }); } }, el('span', {}, o.baslik), (G.mesgul ? G.id : G.calisan?.id) === o.id ? noktalar() : el('small', {}, kisaZaman(o.zaman))),
    dugme('ellipsis', 'Adlandır, kaydet veya sil', () => y('sohbetMenu', { id: o.id })));
  const l = (G.projeler || []).map((p) => {
    const s = G.oturumlar.filter((o) => (o.kok ? ayni(o.kok, p.kok) : p.acik) && (!ara || ara.includes(o.id)));
    if (ara && !s.length) return null;
    const acik = ara ? true : acikProje.get(p.kok) ?? p.acik, cok = !ara && !hepsiAcik && s.length > 8;
    return el('div', { sinif: 'proje' }, el('button', { sinif: 'gez' + (p.acik ? ' acik' : ''), title: p.kok, 'aria-expanded': String(acik), onclick: () => { acikProje.set(p.kok, !acik); oturumCiz(); } }, simge(acik ? 'folder-opened' : 'folder'), el('span', {}, p.ad)),
      !p.acik && dugme('arrow-right', 'Bu projeye geç', () => y('projeAc', { kok: p.kok })),
      acik && el('div', { sinif: 'altlar' }, (cok ? s.slice(0, 8) : s).map((o) => satir(o, p)), cok && el('button', { sinif: 'bag', onclick: () => { hepsiAcik = true; oturumCiz(); } }, `${s.length - 8} sohbet daha`), !s.length && el('small', { sinif: 'bilgi' }, 'Henüz sohbet yok')));
  }).filter(Boolean);
  oturumlar.replaceChildren(...(l.length ? l : [el('div', { sinif: 'bilgi', style: 'padding:8px 10px' }, 'Eşleşen sohbet yok.')]));
};

/** Üst satır: proje / sohbet adı, telefon eşleşme uyarısı (varsa), sağda menü, dosyalar ve terminal. */
const telUyari = el('div', { sinif: 'telUyari', hidden: true, role: 'status' });
const ustDugme = el('span', { sinif: 'ustDugme' }); ust.append(telUyari, ustDugme);
function ustCiz() {
  yol.replaceChildren(el('button', { title: 'Sohbete dön', onclick: () => git('sohbet') }, G.klasor || ''), (sayfa !== 'sohbet' || G.baslik) ? ' / ' : '');
  baslik.textContent = sayfa === 'sohbet' ? G.baslik || '' : SAYFA[sayfa][1];
  const t = G.telefon;
  telUyari.hidden = !t?.esli;
  if (t?.esli) {
    telUyari.classList.toggle('bagli', !!t.bagli);
    const etiket = t.bagli
      ? `Bu NogAi telefon tarafından da kontrol ediliyor${t.cihaz ? ` (${t.cihaz})` : ''}`
      : 'Bu NogAi bir telefonla eşli (uzaktan kontrol açık)';
    telUyari.replaceChildren(
      simge('device-mobile'),
      el('span', { title: etiket }, etiket),
      el('button', { sinif: 'telKopar', title: 'Kendi eşleşmeniz değilse telefon bağlantısını hemen koparın', onclick: () => y('telefonKopar') }, 'Bağlantıyı Kopar'),
      dugme('settings-gear', 'Telefon (P2P) ayarları', () => y('ayarlar', { bolum: 'telefon' }))
    );
  }
  const dosya = dugme('files', 'Dosyalar', () => git(sayfa === 'dosyalar' ? 'sohbet' : 'dosyalar')); dosya.setAttribute('aria-pressed', String(sayfa === 'dosyalar'));
  ustDugme.replaceChildren(dugme('kebab-vertical', 'Sohbet menüsü', () => y('sohbetMenu', { id: G.id, kipler: true })), dugme('terminal', 'Terminal', () => cagir('terminal')), dosya);
}
window.ustCiz = ustCiz;
function git(k) {
  if (k !== sayfa) document.body.classList.remove('onizde');
  sayfa = k;
  document.body.classList.toggle('sayfada', k !== 'sohbet');
  yanCiz();
  if (k !== 'sohbet') { sayfaKutusu.scrollTop = 0; SAYFA[k][2](); } else yazi.focus();
}
function ajanaYaz(metin, gonderilsin) { git('sohbet'); if (gonderilsin) y('gonder', { metin, ekler: [] }); else { yazi.value = metin; boyla(); } }
window.ekranDurum = () => { yanCiz(); oturumCiz(); guven.hidden = G.guvenli; if (sayfa === 'dosyalar') dosyalarCiz(dosyaYolu); };

/** İş sürerken düğmeyi kapatır; hatayı mesaj satırına yazar. */
function dug(ad, fn, { mesaj, surerken, ana } = {}) {
  const b = el('button', { sinif: 'dugme' + (ana ? ' ana' : ''), onclick: async () => {
    const eski = [...b.childNodes]; b.disabled = true; if (surerken) b.textContent = surerken;
    if (mesaj) { mesaj.className = 'mesaj'; mesaj.textContent = ''; }
    try { await fn(b); } catch (e) { hataYaz(mesaj, e); } finally { b.disabled = false; if (surerken) b.replaceChildren(...eski); }
  } }, ad);
  return b;
}
function hataYaz(m, e) { if (m) { m.className = 'mesaj kotu'; m.textContent = e.message; } }
const baglan = (adres) => y('baglanti', { adres });

// ------------------------------------------------------------------ literatür
const L = { vt: null, secili: null, sonuc: null, sorgu: '' };
async function literaturCiz() {
  const mesaj = el('div', { sinif: 'mesaj', role: 'status' }), liste = el('div');
  const q = el('input', { type: 'text', value: L.sorgu, placeholder: 'Konu, yazar veya DOI', 'aria-label': 'Arama sözcükleri', onkeydown: (e) => e.key === 'Enter' && !araDugme.disabled && araDugme.click() });
  const bas = el('input', { type: 'number', placeholder: 'ilk', 'aria-label': 'İlk yıl', value: L.bas || '' }), son = el('input', { type: 'number', placeholder: 'son', 'aria-label': 'Son yıl', value: L.son || '' });
  const sira = el('select', { 'aria-label': 'Sıralama' }, [['ilgi', 'İlgiye göre'], ['atif', 'En çok atıf alan'], ['yeni', 'En yeni']].map(([v, t]) => el('option', { value: v }, t))); sira.value = L.sira || 'ilgi';
  const acik = el('input', { type: 'checkbox', checked: !!L.acik });
  const vtler = el('details', { sinif: 'vtler' });
  const vtCiz = () => { const o = vtler.open; vtler.replaceChildren(el('summary', {}, L.vt ? `${L.secili.size} veritabanı aranacak` : 'Veritabanları yükleniyor…'),
    el('div', {}, (L.vt || []).map((v) => el('label', { sinif: v.etkin ? '' : 'kapali', title: v.etkin ? '' : 'Ayarlardan API anahtarı girilince açılır' }, el('input', { type: 'checkbox', checked: L.secili.has(v.id), disabled: !v.etkin, onchange: (e) => { if (e.target.checked) L.secili.add(v.id); else L.secili.delete(v.id); vtler.firstChild.textContent = `${L.secili.size} veritabanı aranacak`; } }), v.etkin ? v.ad : `${v.ad} (anahtar gerekli)`))),
    el('button', { sinif: 'dugme', onclick: () => y('ayarlar', { bolum: 'skill:akademik-arama' }) }, 'Anahtar ve kütüphane erişimi')); vtler.open = o; };
  const araDugme = dug('Ara', async () => {
    if (!q.value.trim()) return q.focus();
    if (!L.secili?.size) throw new Error('En az bir veritabanı seçin.');
    Object.assign(L, { sorgu: q.value.trim(), bas: +bas.value || 0, son: +son.value || 0, sira: sira.value, acik: acik.checked });
    liste.replaceChildren(); mesaj.textContent = 'Veritabanları aranıyor…';
    L.sonuc = await cagir('ara', { sorgu: L.sorgu, veritabanlari: [...L.secili], yil_bas: L.bas, yil_son: L.son, siralama: L.sira, acik_erisim: L.acik, adet: 15 });
    mesaj.textContent = ''; sonucCiz();
  }, { ana: true, mesaj, surerken: 'Aranıyor…' });
  const sonucCiz = () => {
    if (!L.sonuc) return liste.replaceChildren();
    const d = Object.values(L.sonuc.durum), h = d.filter((x) => x.hata);
    liste.replaceChildren(el('details', { sinif: 'durumlar' }, el('summary', {}, `${L.sonuc.yayinlar.length} ayrı yayın, ${d.length - h.length} veritabanı yanıt verdi${h.length ? `, ${h.length} veritabanına ulaşılamadı` : ''}`), el('ul', {}, d.map((x) => el('li', {}, `${x.ad}: ${x.hata || x.adet + ' kayıt'}`)))),
      ...L.sonuc.yayinlar.map((k) => yayinCiz(k)), !L.sonuc.yayinlar.length ? el('p', {}, 'Sonuç yok. Sorguyu kısaltın veya İngilizce deneyin.') : '');
  };
  sayfaKutusu.replaceChildren(el('h1', {}, 'Literatür'), el('p', {}, 'Akademik veritabanlarını aynı anda arar. Tam metin kendi tarayıcınızda açılır, üniversite ağındaysanız kurum aboneliğiniz geçerli olur.'),
    el('div', { sinif: 'araba' }, q, araDugme), el('div', { sinif: 'suzgec' }, el('label', {}, 'Yıl', bas, son), sira, el('label', {}, acik, 'Yalnızca açık erişim')), vtler, mesaj, liste);
  vtCiz(); sonucCiz(); q.focus();
  try { const r = await cagir('literatur'); const ilk = !L.vt; L.vt = r.veritabanlari; if (ilk) L.secili = new Set(L.vt.filter((v) => v.etkin).map((v) => v.id)); vtCiz(); } catch (e) { hataYaz(mesaj, e); }
}
function yayinCiz(k) {
  const mesaj = el('div', { sinif: 'mesaj' });
  const yz = k.yazarlar.slice(0, 5).map((x) => x.split(',')[0]).join(', ') + (k.yazarlar.length > 5 ? ' vd.' : '');
  const oz = k.oz && el('p', { sinif: 'oz kisa', title: 'Tamamını göster', onclick: () => oz.classList.toggle('kisa') }, k.oz);
  const ekle = dug(k.ekli ? 'Kaynakçada' : 'Kaynakçaya ekle', async () => { await cagir('kaynakcaEkle', { kimlik: k.kimlik }); k.ekli = true; ekle.replaceWith(el('span', { sinif: 'bilgi' }, simge('check', 'tamam'), ' Kaynakçada')); }, { mesaj });
  return el('article', { sinif: 'yayin' }, el('h3', {}, k.baslik), el('p', { sinif: 'kunye' }, [yz, k.yil, k.dergi, k.atif !== null && k.atif !== undefined ? `${k.atif} atıf` : '', k.acik_pdf ? 'açık erişim' : ''].filter(Boolean).join(' · ')), oz,
    el('div', { sinif: 'sira' }, k.ekli ? el('span', { sinif: 'bilgi' }, simge('check', 'tamam'), ' Kaynakçada') : ekle, k.tam_metin && el('button', { sinif: 'dugme', onclick: () => baglan(k.tam_metin) }, 'Tam metni aç'),
      (k.acik_pdf || k.no?.trdizin_pdf) && dug('PDF indir', async () => { const d = await cagir('pdfIndir', { kimlik: k.kimlik }); mesaj.replaceChildren(el('button', { sinif: 'cip', onclick: () => y('dosyaAc', { yol: d }) }, simge('file-pdf'), 'PDF\'i aç')); }, { mesaj, surerken: 'İndiriliyor…' }),
      el('button', { sinif: 'dugme', onclick: () => ajanaYaz(`Şu yayını incele ve çalışmam için neden önemli olabileceğini anlat: ${k.baslik} [${k.kimlik}]`) }, 'Ajana sor')), mesaj);
}

// ------------------------------------------------------------------ kaynakça
const S = { stil: 'apa', dil: 'tr' };
async function kaynakcaCiz() {
  const mesaj = el('div', { sinif: 'mesaj', role: 'status' }), liste = el('div'), stil = el('select', { 'aria-label': 'Kaynakça stili' }), dil = el('select', { 'aria-label': 'Kaynakça dili' }, el('option', { value: 'tr' }, 'Türkçe'), el('option', { value: 'en' }, 'İngilizce'));
  const yenile = async () => {
    const r = await cagir('kaynakca', S);
    stil.replaceChildren(...Object.entries(r.stiller).map(([v, t]) => el('option', { value: v }, t))); stil.value = S.stil; dil.value = S.dil;
    const duz = (k) => k.girdi.map(([t]) => t).join('');
    liste.replaceChildren(...(r.yayinlar.length ? r.yayinlar.map((k) => el('article', { sinif: 'yayin' }, el('p', { sinif: 'girdi' }, k.girdi.map(([t, i]) => (i ? el('i', {}, t) : t))),
      el('div', { sinif: 'sira' }, kopya('Kaynağı kopyala', () => duz(k)), kopya(`Metin içi: ${k.atif_metni}`, () => k.atif_metni), k.tam_metin && el('button', { sinif: 'dugme', onclick: () => baglan(k.tam_metin) }, 'Tam metni aç'),
        dug('Çıkar', async () => { await cagir('kaynakcaCikar', { kimlik: k.kimlik }); await yenile(); }, { mesaj })))) : [el('p', {}, 'Bu klasörün kaynakçası boş. Literatür sayfasından yayın ekleyin veya elinizdeki .bib, .ris dosyasını ya da makaleyi aktarın.')]));
    L.sonuc?.yayinlar.forEach((k) => { k.ekli = r.yayinlar.some((x) => x.kimlik === k.kimlik); });
  };
  const sec = () => { S.stil = stil.value; S.dil = dil.value; yenile().catch((e) => hataYaz(mesaj, e)); };
  stil.addEventListener('change', sec); dil.addEventListener('change', sec);
  const yaz = (ad, bicim) => dug(ad, async () => { const f = await cagir('kaynakcaYaz', { bicim, ...S }); mesaj.replaceChildren(el('button', { sinif: 'cip', onclick: () => y('dosyaAc', { yol: f }) }, simge('file'), f.split(/[\\/]/).pop())); }, { mesaj });
  sayfaKutusu.replaceChildren(el('h1', {}, 'Kaynakçam'), el('p', {}, 'Stili değiştirdiğinizde bütün kaynaklar ve metin içi atıflar yeni biçime çevrilir. Ajanın yazdığı Word belgelerinde de aynı değişikliği isteyebilirsiniz.'),
    el('div', { sinif: 'suzgec' }, stil, dil, dug('İçe aktar', async () => { mesaj.textContent = 'Aktarılıyor…'; const r = await cagir('kaynakcaAl'); await yenile(); mesaj.textContent = r || ''; }, { mesaj }), dug('Kaynakları denetle', async () => { mesaj.textContent = 'Kaynaklar gerçek kayıtlarla karşılaştırılıyor…'; const r = await cagir('kaynakDenetle'); mesaj.replaceChildren(el('div', { sinif: 'md', innerHTML: markdown(r.sonuc) }), ...r.dosyalar.map((f) => el('button', { sinif: 'cip', onclick: () => y('dosyaAc', { yol: f }) }, simge('file'), f.split(/[\\/]/).pop()))); }, { mesaj }), yaz('Metin olarak kaydet', 'metin'), yaz('BibTeX', 'bibtex'), yaz('RIS', 'ris')), mesaj, liste);
  yenile().catch((e) => hataYaz(mesaj, e));
}
function kopya(ad, metin) { const b = el('button', { sinif: 'dugme', onclick: () => navigator.clipboard.writeText(metin()).then(() => { b.textContent = 'Kopyalandı'; setTimeout(() => (b.textContent = ad), 1200); }) }, ad); return b; }

// ------------------------------------------------------------------ dosyalar
let dosyaYolu = '';
async function dosyalarCiz(yol) {
  let r; try { r = await cagir('dosyalar', { yol }); } catch (e) { const m = el('div'); hataYaz(m, e); return sayfaKutusu.replaceChildren(m); }
  if (sayfa !== 'dosyalar') return;
  dosyaYolu = r.yol;
  const boy = (b) => (b === undefined ? '' : b < 1024 ? `${b} B` : b < 1048576 ? `${Math.round(b / 1024)} KB` : `${(b / 1048576).toFixed(1)} MB`);
  sayfaKutusu.replaceChildren(el('h1', {}, r.yol || G.klasor), el('p', {}, r.kok), el('div', { sinif: 'dosyalist' },
    r.yol && el('div', {}, el('button', { onclick: () => dosyalarCiz(r.yol.split(/[\\/]/).slice(0, -1).join('/')) }, simge('arrow-up'), 'Üst klasör')),
    r.dosyalar.map((d) => el('div', {}, el('button', { onclick: () => (d.klasor ? dosyalarCiz(d.yol) : dosyaGoster(d.yol)) }, simge(d.klasor ? 'folder' : dosyaSimge(d.ad)), el('span', {}, d.ad), el('small', {}, boy(d.boyut))),
      !d.klasor && el('button', { sinif: 'simge', title: 'Klasörde göster', 'aria-label': 'Klasörde göster', onclick: () => y('klasorde', { yol: d.yol }) }, simge('go-to-file')))),
    !r.dosyalar.length && el('p', { sinif: 'bilgi' }, 'Klasör boş.')));
}
async function dosyaGoster(yol) {
  let r; try { r = await cagir('onizle', { yol }); } catch (e) { r = { ad: yol.split(/[\\/]/).pop(), yol, tur: 'hata', veri: e.message }; }
  if (!r) return y('dosyaAc', { yol, dis: true });
  const govde = el('div', { sinif: 'govde' });
  if (r.tur === 'gorsel') govde.append(el('img', { src: r.veri, alt: r.ad }));
  else if (r.tur === 'md') govde.append(el('div', { sinif: 'md', innerHTML: markdown(r.veri) }));
  else if (r.tur === 'tablo') govde.append(tabloYap(r.veri));
  else govde.append(el('pre', {}, r.veri));
  const d = (s, t, fn) => el('button', { sinif: 'simge', title: t, 'aria-label': t, onclick: fn }, simge(s));
  oniz.replaceChildren(el('header', {}, el('b', {}, r.ad), d('edit', 'Yanda aç ve düzenle', () => { document.body.classList.remove('onizde'); return cagir('duzenleyicideAc', { yol: r.yol }); }), d('go-to-file', 'Klasörde göster', () => y('klasorde', { yol: r.yol })), d('close', 'Kapat', () => document.body.classList.remove('onizde'))), govde);
  document.body.classList.add('onizde');
}
function tabloYap(t) {
  const ay = ['\t', ';', ','].map((a) => [a, t.split('\n')[0].split(a).length]).sort((a, b) => b[1] - a[1])[0][0];
  const satir = [[]]; let h = '', tir = false;
  for (let i = 0; i < t.length && satir.length <= 301; i++) {
    const c = t[i];
    if (tir) { if (c === '"' && t[i + 1] === '"') { h += '"'; i++; } else if (c === '"') tir = false; else h += c; } else if (c === '"') tir = true;
    else if (c === ay) { satir.at(-1).push(h); h = ''; } else if (c === '\n') { satir.at(-1).push(h.replace(/\r$/, '')); h = ''; satir.push([]); } else h += c;
  }
  if (h || satir.at(-1).length) satir.at(-1).push(h);
  const l = satir.filter((s) => s.length);
  return el('div', {}, l.length > 301 ? el('p', { sinif: 'bilgi' }, 'İlk 300 satır gösteriliyor.') : null, el('table', { sinif: 'tablo' }, l.slice(0, 301).map((s, i) => el('tr', {}, s.slice(0, 60).map((x) => el(i ? 'td' : 'th', {}, x))))));
}

// ------------------------------------------------------------------ dosya seçici (makale ve veri)
function dosyaSecici(yontem, tur, bosluk, ac, mesaj) {
  const s = el('select', { 'aria-label': 'Dosya', onchange: () => s.value && ac(s.value) }, el('option', { value: '' }, 'Klasördeki dosyalar…'));
  cagir(yontem).then((l) => { s.append(...l.map((d) => el('option', { value: d.yol }, d.ad))); if (!l.length) s.firstChild.textContent = bosluk; }).catch((e) => hataYaz(mesaj, e));
  return el('div', { sinif: 'suzgec' }, s, dug('Başka dosya seç', async () => { const f = await cagir('dosyaSec', { tur }); if (f) await ac(f); }, { mesaj }));
}
const cip = (f) => el('button', { sinif: 'cip', onclick: () => y('dosyaAc', { yol: f }) }, simge(dosyaSimge(f)), f.split(/[\\/]/).pop());

// ------------------------------------------------------------------ makale
const M = { yol: '', d: null, hakem: '' };
function makaleCiz() {
  const mesaj = el('div', { sinif: 'mesaj', role: 'status' }), govde = el('div');
  const ac = async (yol) => { mesaj.className = 'mesaj'; mesaj.textContent = 'Belge okunuyor…'; try { M.d = await cagir('makale', { dosya: yol }); M.yol = M.d.yol; mesaj.textContent = ''; ciz(); } catch (e) { hataYaz(mesaj, e); } };
  const iste = (t) => ajanaYaz(`${t}\n\nMakale: ${M.yol}`, true);
  const sonuclandir = (ad, islem) => dug(ad, async () => { const r = await cagir('makaleIsle', { is: 'degisiklikleri_sonuclandir', args: { dosya: M.yol, islem } }); if (r.dosyalar[0]) await ac(r.dosyalar[0]); mesaj.textContent = r.metin; }, { mesaj });
  const ciz = () => {
    if (!M.d) return govde.replaceChildren();
    const rapor = el('div', { sinif: 'md' });
    const hakem = el('textarea', { rows: 6, placeholder: 'Hakem ve editör yorumlarını buraya yapıştırın', 'aria-label': 'Hakem yorumları', value: M.hakem, oninput: () => { M.hakem = hakem.value; } });
    govde.replaceChildren(el('div', { sinif: 'belgebas' }, el('h2', {}, M.d.ad), el('span', { sinif: 'bilgi' }, M.d.izli ? `${M.d.izli} izlenen değişiklik` : ''), el('button', { sinif: 'dugme', onclick: () => y('dosyaAc', { yol: M.yol, dis: true }) }, "Word'de aç")),
      el('div', { sinif: 'suzgec' },
        el('button', { sinif: 'dugme ana', onclick: () => iste('Bu makalenin dilini ve anlatımını düzelt. Anlamı, bulguları ve atıfları değiştirme. Düzeltmeleri izlenen değişiklik olarak işle, tartışmalı olanlara gerekçe yorumu ekle.') }, 'Dili düzelt'),
        el('button', { sinif: 'dugme', onclick: () => iste('Bu makaleyi titiz bir hakem gibi değerlendir: katkı, yöntem, bulgular, tartışma ve sınırlılıklar. Metni değiştirme; önerilerini ilgili paragraflara yorum olarak ekle ve en önemli beşini özetle.') }, 'Hakem gözüyle oku'),
        dug('Tutarlılığı denetle', async () => { rapor.innerHTML = markdown((await cagir('makaleIsle', { is: 'makale_denetle', args: { dosya: M.yol } })).metin); }, { mesaj, surerken: 'Denetleniyor…' }),
        M.d.izli > 0 && sonuclandir('Tümünü kabul et', 'kabul'), M.d.izli > 0 && sonuclandir('Tümünü reddet', 'ret')), rapor,
      el('details', { sinif: 'revizyon', open: !!M.hakem }, el('summary', {}, 'Hakem revizyonu'), hakem, el('div', { sinif: 'sira' }, el('button', { sinif: 'dugme ana', onclick: () => { if (!hakem.value.trim()) return hakem.focus(); iste(`Hakem revizyonunu yap. Yorumları tek tek numaralandır, her biri için ne yapacağını önce bana göster. Sonra metinde izlenen değişiklik olarak uygula ve hakem yanıt mektubunu hazırla. Yeni veri veya analiz gereken yorumları yapılmış gibi yazma, bana sor.\n\n<hakem_yorumlari>\n${hakem.value.trim()}\n</hakem_yorumlari>`); } }, 'Revizyona başla'))),
      el('div', { sinif: 'makale' }, M.d.paragraflar.map((p) => el('div', { sinif: 'par' + (p.baslik ? ' bas' : '') }, el('small', {}, String(p.no)), el('div', {}, el('p', {}, p.parca.map(([k, t]) => (k ? el(k === 'sil' ? 'del' : 'ins', {}, t) : t))), p.yorum.map(([a, t]) => el('p', { sinif: 'yorum' }, simge('comment'), ` ${a}: ${t}`))),
        el('button', { sinif: 'simge', title: 'Bu paragraf için ajandan iste', 'aria-label': `${p.no}. paragraf için ajandan iste`, onclick: () => ajanaYaz(`${M.yol} belgesinde ${p.no}. paragrafı `) }, simge('sparkle'))))));
  };
  sayfaKutusu.replaceChildren(el('h1', {}, 'Makale'), el('p', {}, 'Word makalenizi düzeltin, denetleyin ve hakem revizyonunu yürütün. Değişiklikler Word\'de kabul veya reddedebileceğiniz biçimde yeni bir kopyaya işlenir.'), dosyaSecici('makaleler', 'makale', 'Klasörde .docx yok', ac, mesaj), mesaj, govde);
  if (M.yol) ac(M.yol);
}

// ------------------------------------------------------------------ veri analizi
// Birden çok dosya: tabloları tanı, konuyu metin kutusuyla iste, bağlantıları göster, işi ajana ver.
const B = { dosyalar: null, secili: new Set(), ek: [], t: null, konu: '', soru: '', red: new Set(), sunucular: [] };
const VT_TUR = { mssql: 'SQL Server', mysql: 'MySQL / MariaDB', postgres: 'PostgreSQL' }, SUN = 'sunucu:';
/** Veritabanı sunucusu formu. bitti(ad): bağlantı kaydedildi. Parola yalnızca kaydederken gönderilir, geri okunmaz. */
function sunucuFormu(ilk, bitti, vazgec) {
  const m = el('div', { sinif: 'mesaj', role: 'status' }), bulunan = el('div');
  const d = { tur: 'mssql', sunucu: '', port: '', windows: false, kullanici: '', parola: '', veritabani: '', guven: false, ...ilk }; let kaynak = ilk?.ad || '', dbler = null;
  const alan = (k, ad, oz = {}) => { const x = el('input', { type: 'text', autocomplete: 'off', spellcheck: false, value: d[k], oninput: () => { d[k] = x.value; if (k !== 'veritabani') dbler = null; }, ...oz }); return el('label', { sinif: 'girdi1' }, el('span', {}, ad), x); };
  const isaret = (k, ad, fn) => el('label', { sinif: 'isaret' }, el('input', { type: 'checkbox', checked: d[k], onchange: (e) => { d[k] = e.target.checked; fn?.(); } }), ad);
  const govde = el('div', { sinif: 'form' });
  const ciz = () => {
    const tur = el('select', { onchange: () => { d.tur = tur.value; if (d.tur !== 'mssql') d.windows = false; dbler = null; ciz(); } }, Object.entries(VT_TUR).map(([k, t]) => el('option', { value: k }, t))); tur.value = d.tur;
    let vt;
    if (dbler) { const s = el('select', { onchange: () => { d.veritabani = s.value; } }, el('option', { value: '' }, 'Seçin…'), dbler.map((x) => el('option', { value: x }, x))); s.value = d.veritabani; vt = el('label', { sinif: 'girdi1' }, el('span', {}, 'Veritabanı'), s); } else vt = alan('veritabani', 'Veritabanı', { placeholder: 'Boş bırakırsanız listelenir' });
    govde.replaceChildren(...[el('label', { sinif: 'girdi1' }, el('span', {}, 'Tür'), tur), alan('sunucu', 'Sunucu', { placeholder: d.tur === 'mssql' ? 'Ör. PC1\\SQLEXPRESS' : 'Ör. localhost' }), alan('port', 'Kapı (port)', { placeholder: `Varsayılan${d.tur === 'mssql' ? '' : { mysql: ' 3306', postgres: ' 5432' }[d.tur]}`, inputMode: 'numeric' }),
      !d.windows && alan('kullanici', 'Kullanıcı'), !d.windows && alan('parola', 'Parola', { type: 'password', autocomplete: 'new-password', placeholder: d.parolaVar ? 'Kayıtlı parola kullanılacak' : '' }), vt,
      d.tur === 'mssql' && isaret('windows', 'Windows oturumumla bağlan', ciz), isaret('guven', 'Sertifikayı doğrulamadan bağlan (yalnızca güvendiğiniz kurum içi sunucuda)')].filter(Boolean));
  };
  const baglan = async () => {
    m.className = 'mesaj'; m.textContent = 'Bağlanılıyor…';
    const { ad, parolaVar, ...baglanti } = d, r = await cagir('vtDene', { baglanti, kaynak });
    if (!d.veritabani && r.veritabanlari.length === 1) { d.veritabani = r.veritabanlari[0]; return baglan(); }
    if (!d.veritabani) { if (!r.veritabanlari.length) throw new Error('Bağlandı, ama bu hesabın açabildiği veritabanı yok.'); dbler = r.veritabanlari; ciz(); m.textContent = 'Bağlandı. Veritabanını seçip yeniden "Bağlan" deyin.'; return null; }
    const yeni = await cagir('vtKaydet', { ad: ilk?.ad || '', baglanti, kaynak });
    return bitti(yeni);
  };
  const dugme = dug('Bağlan', baglan, { ana: true, mesaj: m, surerken: 'Bağlanılıyor…' });
  ciz();
  if (!ilk) cagir('vtBul').then((l) => { if (l.length) bulunan.replaceChildren(el('p', { sinif: 'bilgi' }, 'Projenizde yazılı bağlantılar:'), el('div', { sinif: 'sira' }, l.map((x) => el('button', { sinif: 'cip', title: x.dosya, onclick: () => { Object.assign(d, x, { parola: '' }); kaynak = x.kaynak; dbler = null; ciz(); dugme.click(); } }, simge('database'), `${x.veritabani || x.ad} (${VT_TUR[x.tur]}, ${x.sunucu})`)))); }).catch(() => { /* öneri bulunamazsa form elle doldurulur */ });
  return el('div', { sinif: 'sunucuform', onkeydown: (e) => { if (e.key === 'Enter' && e.target.tagName === 'INPUT') { e.preventDefault(); dugme.click(); } } }, el('h2', {}, ilk ? `${ilk.ad} bağlantısını düzenle` : 'Veritabanı sunucusuna bağlan'), bulunan, govde,
    el('p', { sinif: 'bilgi' }, 'NogAi veritabanında yalnızca okur, hiçbir kaydı değiştirmez. Parola bu bilgisayarın güvenli kasasında saklanır, yapay zekâya gönderilmez. Varsa yalnızca okuma yetkili bir hesap kullanın.'),
    el('div', { sinif: 'sira' }, dugme, el('button', { sinif: 'dugme', onclick: vazgec }, 'Vazgeç')), m);
}
const TUR_AD = { 'çok-bir': 'çok kayıt, tek karşılık', 'bir-bir': 'bire bir', 'çok-çok': 'iki yanda da yineleniyor' };
function veriTaniCiz(tekAc) {
  const mesaj = el('div', { sinif: 'mesaj', role: 'status' }), liste = el('div', { sinif: 'veriler' }), govde = el('div'), form = el('div'), ad = (f) => f.split(/[\\/]/).pop();
  const sec = (yol, acik) => { const s = yol.startsWith(SUN); for (const x of [...B.secili]) if (s || x.startsWith(SUN)) B.secili.delete(x); if (acik) B.secili.add(yol); else B.secili.delete(yol); };      // sunucu tek başına incelenir
  const listeCiz = () => {
    const l = [...(B.dosyalar || []), ...B.ek.map((yol) => ({ yol, ad: ad(yol) }))];
    const kutu = (yol, ...ic) => el('label', {}, el('input', { type: 'checkbox', checked: B.secili.has(yol), onchange: (e) => { const s = yol.startsWith(SUN) || [...B.secili].some((x) => x.startsWith(SUN)); if (s) sec(yol, e.target.checked); else if (e.target.checked) B.secili.add(yol); else B.secili.delete(yol); if (s) listeCiz(); } }), ...ic);
    liste.replaceChildren(...B.sunucular.map((s) => el('div', { sinif: 'sunucu' }, kutu(SUN + s.ad, simge('database'), el('span', {}, s.ad, el('small', {}, `${VT_TUR[s.tur]}, ${s.sunucu}, ${s.veritabani}`))),
      el('button', { sinif: 'simge', title: 'Düzenle', 'aria-label': `${s.ad} bağlantısını düzenle`, onclick: () => formAc(s) }, simge('edit')),
      el('button', { sinif: 'simge', title: 'Bağlantıyı unut', 'aria-label': `${s.ad} bağlantısını unut`, onclick: () => cagir('vtSil', { ad: s.ad }).then(() => { B.secili.delete(SUN + s.ad); if (B.t?.kaynaklar[0] === SUN + s.ad) { B.t = null; ciz(); } return sunucuYenile(); }).catch((e) => hataYaz(mesaj, e)) }, simge('trash')))),
      ...(l.length ? l.map((d) => kutu(d.yol, d.ad)) : [el('p', { sinif: 'bilgi' }, B.dosyalar ? 'Klasörde veri dosyası yok. "Dosya ekle" ile seçin veya bir veritabanı sunucusuna bağlanın.' : 'Dosyalar aranıyor…')]));
  };
  const sunucuYenile = () => cagir('vtListe').then((l) => { B.sunucular = l; listeCiz(); });
  const formAc = (s) => { form.replaceChildren(sunucuFormu(s, async (yeni) => { form.replaceChildren(); if (s) B.secili.delete(SUN + s.ad); sec(SUN + yeni, true); await sunucuYenile(); incelenen.click(); }, () => form.replaceChildren())); form.querySelector('input')?.focus(); };
  const incele = async () => {
    if (!B.secili.size) throw new Error('En az bir veri dosyası veya sunucu seçin.');
    mesaj.className = 'mesaj'; mesaj.textContent = 'Tablolar okunuyor, aralarındaki bağlantılar aranıyor…';
    const t = await cagir('veriTani', { kaynaklar: [...B.secili] });
    Object.assign(B, { t, konu: t.konu || '', soru: t.soru || '', red: new Set(t.reddedilen) }); mesaj.textContent = ''; ciz();
  };
  const kaydet = () => cagir('veriBaglam', { kaynaklar: B.t.kaynaklar, konu: B.konu, soru: B.soru, reddedilen: [...B.red] });
  const ciz = () => {
    const t = B.t; if (!t) return govde.replaceChildren();
    const m2 = el('div', { sinif: 'mesaj', role: 'status' });
    const kutu = (k, baslik, ornek) => { const x = el('textarea', { rows: 2, placeholder: ornek, value: B[k], oninput: () => { B[k] = x.value; } }); return el('label', { sinif: 'konu' }, el('span', {}, baslik), x); };
    const konu = kutu('konu', 'Bu veriler ne ile ilgili?', 'Ör. 2024 güz döneminde öğrencilerin ders notları ve devamsızlıkları'), soru = kutu('soru', 'Neyi öğrenmek istiyorsunuz? (isteğe bağlı)', 'Ör. Devamsızlık notları etkiliyor mu, hangi bölümde daha belirgin?');
    const satirlar = t.tablolar.reduce((a, x) => a + x.satir, 0);
    const bag = t.iliskiler.map((r) => el('label', { sinif: 'bagsatir' }, el('input', { type: 'checkbox', checked: !B.red.has(r.id), onchange: (e) => { if (e.target.checked) B.red.delete(r.id); else B.red.add(r.id); } }),
      el('span', {}, el('b', {}, `${r.sol}.${r.sol_sutun.join(' + ')}`), ' → ', el('b', {}, `${r.sag}.${r.sag_sutun.join(' + ')}`), el('small', {}, [TUR_AD[r.tur], `%${Math.floor(1000 * r.kapsam) / 10} eşleşiyor`.replace('.', ','), r.karsiliksiz ? `${r.karsiliksiz} satırın karşılığı yok` : '', r.yinelenen ? `${r.sag} içinde ${r.yinelenen} yinelenen anahtar` : '', r.donusum ? 'yazım farkı giderildi' : '', r.guven === 'orta' ? 'emin değilim, denetleyin' : ''].filter(Boolean).join(' · ')))));
    govde.replaceChildren(el('p', { sinif: 'bilgi' }, `${t.tablolar.length} tablo, toplam ${satirlar.toLocaleString('tr-TR')} satır`),
      ...t.tablolar.map((x) => el('details', { sinif: 'durumlar' }, el('summary', {}, `${x.ad}: ${x.satir.toLocaleString('tr-TR')} satır, ${x.sutunlar.length} sütun`), el('p', { sinif: 'bilgi' }, [x.dosya, x.tablo].filter(Boolean).join(' / ')), el('div', { sinif: 'kaydir' }, el('table', { sinif: 'tablo' }, el('tr', {}, ['Sütun', 'Tür', 'Farklı', 'Eksik', 'Özet'].map((h) => el('th', {}, h))), x.sutunlar.map((s) => el('tr', {}, [s.ad, s.tur, s.farkli, s.eksik, s.ozet].map((h) => el('td', {}, String(h))))))))),
      t.kalan?.length ? el('details', { sinif: 'durumlar' }, el('summary', {}, `İncelenmeyen ${t.kalan.length} tablo ve görünüm`), el('p', { sinif: 'bilgi' }, 'Boş tablolar, görünümler ve en çok bağlantısı olan ilk 50 tablonun dışında kalanlar. Gerekirse adını ajana yazın.'), el('p', {}, t.kalan.join(', '))) : '',
      konu, soru, t.tablolar.length > 1 ? el('h2', {}, 'Bulunan bağlantılar') : '', t.tablolar.length > 1 && !bag.length ? el('p', { sinif: 'bilgi' }, 'Tablolar arasında güvenilir bir bağlantı bulunamadı. Hangi sütunların aynı şeyi gösterdiğini yukarıya yazabilirsiniz.') : '', bag.length ? el('p', { sinif: 'bilgi' }, 'Yanlış olanın işaretini kaldırın.') : '', ...bag,
      t.uyarilar.length ? el('ul', { sinif: 'bilgi' }, t.uyarilar.map((u) => el('li', {}, u))) : '',
      el('div', { sinif: 'sira' }, dug('Analiz et', async () => {
        if (!B.konu.trim() && !G.turbo) { konu.querySelector('textarea').focus(); throw new Error('Verilerin ne ile ilgili olduğunu kısaca yazın.'); }
        await kaydet();
        ajanaYaz(`veri-analizi skill'iyle şu verileri birlikte analiz et: ${t.kaynaklar.join(', ')}\n\n${B.konu.trim() ? `Konu: ${B.konu.trim()}` : 'Konuyu yazmadım; tablolardan çıkar ve varsayımını belirt.'}\n${B.soru.trim() ? `Öğrenmek istediğim: ${B.soru.trim()}` : 'Belirli bir sorum yok; konuya göre en anlamlı soruları sen seç ve yanıtla.'}`, true);
      }, { ana: true, mesaj: m2, surerken: 'Hazırlanıyor…' }),
      t.iliskiler.length ? dug('Birleşik tablo oluştur', async () => { await kaydet(); const r = await cagir('veriBirlestir', { kaynaklar: t.kaynaklar }); m2.replaceChildren(el('div', { sinif: 'md', innerHTML: markdown(r.metin.replace(/^.*kaydedildi:.*\n/, '')) }), cip(r.dosya), el('button', { sinif: 'dugme', onclick: () => tekAc(r.dosya) }, 'Bu tabloda hesapla')); }, { mesaj: m2, surerken: 'Birleştiriliyor…' }) : ''), m2);
  };
  if (!B.dosyalar) cagir('veriDosyalari').then((l) => { B.dosyalar = l.filter((d) => !/^ciktilar[\\/]/.test(d.ad)); if (!B.secili.size && B.dosyalar.length <= 12) B.secili = new Set(B.dosyalar.map((d) => d.yol)); listeCiz(); }).catch((e) => hataYaz(mesaj, e));
  const incelenen = dug('Verileri incele', incele, { ana: true, mesaj, surerken: 'İnceleniyor…' });
  listeCiz(); ciz(); sunucuYenile().catch((e) => hataYaz(mesaj, e));
  return el('div', {}, liste, el('div', { sinif: 'sira' }, incelenen, dug('Dosya ekle', async () => { const yeni = await cagir('veriSec'); if (yeni.length) for (const x of [...B.secili]) if (x.startsWith(SUN)) B.secili.delete(x); for (const f of yeni) { if (!B.dosyalar?.some((d) => d.yol === f) && !B.ek.includes(f)) B.ek.push(f); B.secili.add(f); } listeCiz(); }, { mesaj }), el('button', { sinif: 'dugme', onclick: () => formAc() }, simge('database'), 'Sunucuya bağlan')), form, mesaj, govde);
}
const V = { yol: '', tablo: '', d: null, sekme: 'istatistik', secim: {}, sonuclar: [] };
const TUR = [['sutun', 'Sütun'], ['cizgi', 'Çizgi'], ['sacilim', 'Saçılım'], ['kutu', 'Kutu'], ['keman', 'Keman'], ['histogram', 'Histogram'], ['korelasyon', 'Korelasyon haritası'], ['qq', 'Q-Q']];
const SEKME = { istatistik: 'İstatistik', grafik_ciz: 'Grafik', makine_ogrenmesi: 'Makine öğrenmesi', kumeleme: 'Kümeleme', boyut_indirgeme: 'Temel bileşenler' };
function veriCiz() {
  const mesaj = el('div', { sinif: 'mesaj', role: 'status' }), govde = el('div');
  const ac = async (yol, tablo = '') => { mesaj.className = 'mesaj'; mesaj.textContent = 'Veri okunuyor…'; if (yol !== V.yol) Object.assign(V, { secim: {}, sonuclar: [] }); try { V.d = await cagir('veri', { dosya: yol, tablo }); Object.assign(V, { yol, tablo }); mesaj.textContent = ''; ciz(); } catch (e) { hataYaz(mesaj, e); } };
  const ciz = () => {
    if (!V.d) return govde.replaceChildren();
    const s = V.secim, ad = V.d.sutunlar.map((x) => x.ad), say = V.d.sutunlar.filter((x) => x.sayi).map((x) => x.ad);
    const tek = (k, t, l, bos) => { const x = el('select', { onchange: () => { s[k] = x.value; } }, bos !== undefined && el('option', { value: '' }, bos), l.map((o) => (Array.isArray(o) ? el('option', { value: o[0] }, o[1]) : el('option', { value: o }, o)))); x.value = s[k] ?? x.options[0]?.value ?? ''; s[k] = x.value; return el('label', { sinif: 'girdi1' }, el('span', {}, t), x); };
    const cok = (k, t, l) => el('fieldset', { sinif: 'coklu' }, el('legend', {}, t), l.map((o) => el('label', {}, el('input', { type: 'checkbox', checked: (s[k] || []).includes(o), onchange: (e) => { s[k] = e.target.checked ? [...(s[k] || []), o] : s[k].filter((z) => z !== o); } }), o)));
    const form = { istatistik: () => [tek('analiz', 'Analiz', Object.entries(V.d.analizler)), cok('degiskenler', 'Değişkenler', ad), tek('grup', 'Grup', ad, 'Yok'), cok('bagimsiz', 'Bağımsız değişkenler (regresyon, iki yönlü ANOVA)', ad)],
      grafik_ciz: () => [tek('tur', 'Tür', TUR), tek('x', 'Yatay eksen', ad, 'Yok'), cok('y', 'Değerler', say), tek('grup', 'Renk grubu', ad, 'Yok'), tek('hata', 'Aralık', [['ga95', '%95 güven aralığı'], ['ss', 'Standart sapma'], ['sh', 'Standart hata'], ['yok', 'Gösterme']]), tek('bicim', 'Biçim', ['png', 'svg'])],
      makine_ogrenmesi: () => [tek('hedef', 'Tahmin edilecek sütun', ad), cok('ozellikler', 'Özellikler (boş: uygun olanların hepsi)', ad)],
      kumeleme: () => [cok('ozellikler', 'Özellikler (boş: bütün sayısal sütunlar)', say)], boyut_indirgeme: () => [cok('ozellikler', 'Değişkenler (boş: bütün sayısal sütunlar)', say), tek('renk', 'Renk grubu', ad, 'Yok')] }[V.sekme]();
    const alanlar = { istatistik: ['analiz', 'degiskenler', 'grup', 'bagimsiz'], grafik_ciz: ['tur', 'x', 'y', 'grup', 'hata', 'bicim'], makine_ogrenmesi: ['hedef', 'ozellikler'], kumeleme: ['ozellikler'], boyut_indirgeme: ['ozellikler', 'renk'] }[V.sekme];
    const calis = dug('Hesapla', async () => {
      const args = { dosya: V.yol, tablo: V.tablo };
      for (const k of alanlar) if (s[k]?.length) args[k] = s[k];
      const r = await cagir('veriIsle', { is: V.sekme, args });
      V.sonuclar.unshift({ ...r, baslik: SEKME[V.sekme] }); V.sonuclar.length = Math.min(V.sonuclar.length, 20); sonucCiz();
    }, { ana: true, mesaj, surerken: 'Hesaplanıyor…' });
    const sonuc = el('div');
    const sonucCiz = () => sonuc.replaceChildren(...V.sonuclar.map((r) => el('article', { sinif: 'yayin' }, r.gorsel && el('img', { sinif: 'sekil', src: r.gorsel.veri, alt: r.baslik }), el('div', { sinif: 'md', innerHTML: markdown(r.metin) }), el('div', { sinif: 'sira' }, r.dosyalar.map(cip), kopya('Kopyala', () => r.metin), el('button', { sinif: 'dugme', onclick: () => ajanaYaz(`Şu analiz çıktısını makalenin bulgular bölümü için yorumla. Yalnızca buradaki sayıları kullan.\n\nVeri: ${V.yol}\n\n${r.metin}`) }, 'Ajana yorumlat')))));
    govde.replaceChildren(el('p', { sinif: 'bilgi' }, `${V.yol.split(/[\\/]/).pop()}: ${V.d.satir.toLocaleString('tr-TR')} satır, ${ad.length} sütun`), V.d.tablolar.length > 1 ? (() => { const x = el('select', { 'aria-label': 'Tablo', onchange: () => ac(V.yol, x.value) }, V.d.tablolar.map((t) => el('option', { value: t }, t))); x.value = V.d.secilen; return x; })() : '',
      el('details', { sinif: 'durumlar' }, el('summary', {}, 'Veriyi göster'), el('div', { sinif: 'kaydir' }, el('table', { sinif: 'tablo' }, el('tr', {}, ad.map((a) => el('th', {}, a))), V.d.ornek.map((r) => el('tr', {}, r.map((h) => el('td', {}, h === null ? '' : String(h)))))))),
      el('div', { sinif: 'sekmeler', role: 'group' }, Object.entries(SEKME).map(([k, t]) => el('button', { 'aria-pressed': String(k === V.sekme), onclick: () => { V.sekme = k; ciz(); } }, t))),
      el('div', { sinif: 'form' }, form), el('div', { sinif: 'sira' }, calis, el('button', { sinif: 'dugme', onclick: () => ajanaYaz(`${V.yol} verisini kullanarak `) }, 'Ajana sor')), sonuc);
    sonucCiz();
  };
  const tekli = el('details', { sinif: 'tekli', open: !!V.yol }, el('summary', {}, 'Tek tabloda test, grafik ve model'), el('p', { sinif: 'bilgi' }, 'CSV, Excel, SPSS, SQLite ve Word tablolarını okur. Sonuçlar bu bilgisayarda hesaplanır, modele tahmin ettirilmez.'), dosyaSecici('veriDosyalari', 'veri', 'Klasörde veri dosyası yok', ac, mesaj), mesaj, govde);
  sayfaKutusu.replaceChildren(el('h1', {}, 'Veri analizi'), el('p', {}, 'Birlikte incelenecek dosyaları seçin veya SQL Server, MySQL, PostgreSQL sunucunuza bağlanın. Tablolar tanınır, aralarındaki bağlantılar bulunur, sorunuz gerçek sorgularla yanıtlanır.'),
    veriTaniCiz((f) => { tekli.open = true; tekli.scrollIntoView({ behavior: 'smooth' }); return ac(f); }), tekli);
  if (V.yol) ciz();
}

// ------------------------------------------------------------------ proje gereksinimleri
async function projeCiz() {
  const mesaj = el('div', { sinif: 'mesaj', role: 'status' }), liste = el('div');
  const yenile = async () => {
    mesaj.className = 'mesaj'; mesaj.textContent = 'Klasöre bakılıyor…';
    const r = await cagir('proje'); mesaj.textContent = '';
    const eksik = r.ogeler.filter((x) => !x.tamam);
    liste.replaceChildren(...[el('p', { sinif: 'bilgi' }, r.diller.length ? `Bulunan: ${r.diller.join(', ')}` : 'Bu klasörde tanınan bir kod dosyası yok. Sol alttan proje klasörünüzü açın.'),
      eksik.length > 0 && el('div', { sinif: 'sira', style: 'margin:0 0 14px' }, el('button', { sinif: 'dugme ana', onclick: () => ajanaYaz('Bu projenin çalışması için eksik olanları bul, her birinin neden gerektiğini söyle ve sırayla kur.', true) }, 'Eksikleri ajan kursun')),
      ...r.ogeler.map((x) => el('div', { sinif: 'gerek' }, simge(x.tamam ? 'check' : 'warning', x.tamam ? 'tamam' : 'kotu'), el('div', {}, el('b', {}, x.ad), el('p', {}, `${{ eklenti: 'Eklenti', program: 'Program', modul: 'Modül' }[x.tur]}, ${x.tamam ? 'kurulu' : 'eksik'}. ${x.neden}. ${x.tarif || ''}`), x.komut && el('code', {}, x.komut)),
        !x.tamam && x.tur === 'eklenti' && dug('Kur', async () => { await cagir('eklentiKur', { kimlik: x.kimlik }); await yenile(); }, { mesaj, surerken: 'Kuruluyor…' }), !x.tamam && x.adres && el('button', { sinif: 'dugme', onclick: () => baglan(x.adres) }, 'Resmi sayfa'), !x.tamam && x.komut && kopya('Komutu kopyala', () => x.komut)))].filter(Boolean));
  };
  sayfaKutusu.replaceChildren(el('h1', {}, 'Proje gereksinimleri'), el('p', {}, 'Klasördeki dosyalara bakarak hangi eklenti, program ve modüllerin gerektiğini söyler.'),
    el('div', { sinif: 'suzgec' }, dug('Yeniden bak', yenile, { mesaj }), mesaj), liste, eklentiArama(), paketGuvenlik());
  yenile().catch((e) => hataYaz(mesaj, e));
}

/** Eklenti kataloğunda arama; kurulum kullanıcının düğmeye basmasıyla olur. */
function eklentiArama() {
  const mesaj = el('div', { sinif: 'mesaj', role: 'status' }), liste = el('div');
  const ara = async () => {
    if (!giris.value.trim()) return;
    mesaj.className = 'mesaj'; mesaj.textContent = 'Aranıyor…';
    const l = await cagir('eklentiAra', { sorgu: giris.value }); mesaj.textContent = l.length ? '' : 'Eklenti bulunamadı.';
    liste.replaceChildren(...l.map((x) => el('div', { sinif: 'gerek' }, simge(x.kurulu ? 'check' : 'extensions', x.kurulu ? 'tamam' : ''), el('div', {}, el('b', {}, x.ad), el('p', {}, `${x.kimlik}. ${x.aciklama}`)),
      !x.kurulu && dug('Kur', async () => { await cagir('eklentiKur', { kimlik: x.kimlik }); await ara(); }, { mesaj, surerken: 'Kuruluyor…' }))));
  };
  const giris = el('input', { type: 'text', placeholder: 'Eklenti ara, ör. python', 'aria-label': 'Eklenti ara', onkeydown: (e) => { if (e.key === 'Enter') ara().catch((h) => hataYaz(mesaj, h)); } });
  return el('div', {}, el('h2', {}, 'Eklentiler'), el('div', { sinif: 'suzgec' }, giris, dug('Ara', ara, { mesaj })), mesaj, liste);
}

const ONEM = ['derecesi yok', 'düşük', 'orta', 'yüksek', 'kritik'], EKO = { pip: 'Python', npm: 'npm', nuget: 'NuGet' };
/** Paketlerin bilinen güvenlik açıkları ve güncel sürümleri; güncelleme her zaman onayla yapılır. */
function paketGuvenlik() {
  const mesaj = el('div', { sinif: 'mesaj', role: 'status' }), liste = el('div'), kutu = el('div'), secili = new Set();
  let proje = '.', r = null, eskiler = false;
  const anahtar = (p) => `${p.eko}:${p.ad}:${p.surum}`, enOnem = (p) => Math.max(...p.acik.map((a) => a.onem));
  const guncelle = dug('Seçilenleri güncelle', async () => {
    setTimeout(() => { mesaj.textContent ||= 'Onayınızdan sonra güncellenir, birkaç dakika sürebilir…'; }, 0);
    try { const y = await cagir('paketGuncelle', { proje, paketler: [...secili] }); mesaj.textContent = ''; if (y) { await tara(); mesaj.textContent = y; } } finally { setTimeout(sayac, 0); }
  }, { mesaj, ana: true });
  const sayac = () => { guncelle.textContent = secili.size ? `Seçilen ${secili.size} paketi güncelle` : 'Seçilenleri güncelle'; guncelle.disabled = !secili.size; };
  const satir = (p) => el('div', { sinif: 'gerek' }, el('input', { type: 'checkbox', disabled: !p.oneri, checked: secili.has(anahtar(p)), 'aria-label': `${p.ad} seç`, onchange: (e) => { secili[e.target.checked ? 'add' : 'delete'](anahtar(p)); sayac(); } }),
    el('div', {}, el('b', {}, `${p.ad} ${p.surum}`), el('p', {}, [EKO[p.eko] || p.eko, p.oneri ? `Önerilen sürüm ${p.oneri}${p.buyuk ? ' (ana sürüm değişiyor, kodda uyarlama gerekebilir)' : ''}` : p.acik.length ? 'Açığı kapatan bir sürüm bulunamadı' : `En yeni sürüm ${p.son}`, p.ara && `Ana sürümü değiştirmeyen seçenek ${p.ara.surum}, ${p.ara.kalan ? `${p.ara.kalan} açık kalır` : 'açıkları kapatır'}`].filter(Boolean).join('. ') + '.'),
      p.acik.map((a) => el('p', { sinif: 'acik' }, el('span', { sinif: 'onem o' + a.onem }, ONEM[a.onem] || ONEM[0]), ' ', a.url ? el('button', { sinif: 'baglanti', onclick: () => baglan(a.url) }, a.no) : a.no, ` ${a.ozet || ''}`))));
  const ciz = () => {
    const acikli = r.paketler.filter((p) => p.acik.length).sort((a, b) => enOnem(b) - enOnem(a)), eski = r.paketler.filter((p) => !p.acik.length && p.oneri), dn = Object.entries(r.denetlenemedi);
    liste.replaceChildren(...[
      el('p', { sinif: acikli.length ? 'kotu' : 'bilgi' }, acikli.length ? `${acikli.length} pakette bilinen güvenlik açığı var.` : dn.length ? 'Denetlenebilen paketlerde bilinen açık bulunmadı.' : `${r.paketler.length} pakette bilinen güvenlik açığı bulunmadı.`),
      ...acikli.map(satir),
      dn.length > 0 && el('details', {}, el('summary', { sinif: 'kotu' }, `${dn.length} paket denetlenemedi, güvenli sayılmaz`), dn.map(([ad, n]) => el('p', {}, `${ad}: ${n}`))),
      eski.length > 0 && el('details', { open: eskiler, ontoggle: (e) => { eskiler = e.target.open; } }, el('summary', {}, `${eski.length} paketin yeni sürümü var`), eski.map(satir)),
      ...r.notlar.map((n) => el('p', { sinif: 'bilgi' }, n)),
      el('div', { sinif: 'sira', style: 'margin-top:12px' }, r.paketler.some((p) => p.oneri) && guncelle, r.yedek && dug('Son güncellemeyi geri al', async () => { const y = await cagir('paketGeriAl', { proje }); if (y) { await tara(); mesaj.textContent = y; } }, { mesaj, surerken: 'Geri alınıyor…' })),
    ].filter(Boolean)); sayac();
  };
  const tara = async () => { r = await cagir('paketTara', { proje }); secili.clear(); for (const p of r.paketler) if (p.acik.length && p.oneri && !p.buyuk) secili.add(anahtar(p)); ciz(); };
  cagir('paketProjeleri').then((l) => {
    if (!l.length) return;
    proje = l[0];
    kutu.replaceChildren(el('h2', {}, 'Paket güvenliği'), el('p', { sinif: 'bilgi' }, 'Projedeki pip, npm ve NuGet paketlerinin bilinen açıklarına bakar. Yalnızca paket adları ve sürümleri açık veritabanlarına sorulur.'),
      el('div', { sinif: 'suzgec' }, l.length > 1 && el('select', { 'aria-label': 'Proje', onchange: (e) => { proje = e.target.value; liste.replaceChildren(); mesaj.textContent = ''; } }, l.map((x) => el('option', { value: x }, x === '.' ? 'Ana klasör' : x))), dug('Paketleri denetle', tara, { mesaj, surerken: 'Denetleniyor…' })), mesaj, liste);
  }).catch((e) => hataYaz(mesaj, e));
  return kutu;
}

addEventListener('message', ({ data: m }) => {
  if (m.t === 'yanit') { const b = beklenen.get(m.no); beklenen.delete(m.no); if (m.hata !== undefined) b?.at(new Error(m.hata)); else b?.coz(m.sonuc); } else if (m.t === 'onizle') dosyaGoster(m.yol);
});
yanCiz();
y('hazir');
