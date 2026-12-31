'use strict';
/* global vs, el, simge, markdown */
const G = { ogeler: [], plan: [], oturumlar: [], modeller: [], skiller: [] };
let ekler = [], gecmisAcik = false, planTam;
const genis = document.body.classList.contains('genis');
const y = (t, ek) => vs.postMessage({ t, ...ek });
const kok = document.getElementById('kok');

const ARAC_ADI = { depo_bilgi: 'Depoya baktı', depo_gonder: 'Depoya gönderme', depo_indir: 'Depodan indirme', dosya_listele: 'Klasöre baktı', dosya_oku: 'Okudu', metin_ara: 'Aradı', dosya_duzenle: 'Düzenledi', dosya_yaz: 'Yazdı', komut_calistir: 'Komut', zaman: 'Saate baktı', skill_oku: 'Yönergeyi okudu', plan_onayla: 'Plan', kullaniciya_sor: 'Soru', skill_betik: 'Betik çalıştırdı', skill_yaz: 'Skill taslağı', belge_ara: 'Belgelerde aradı', belge_ekle: 'Belge ekledi', belge_koleksiyonlari: 'Koleksiyonlara baktı', proje_gereksinim: 'Gereksinimlere baktı', eklenti_ara: 'Eklenti aradı', eklenti_kur: 'Eklenti kurdu', is_bolustur: 'İş bölümü' };
const ARAC_SIMGE = { depo_bilgi: 'repo', depo_gonder: 'repo-push', depo_indir: 'repo-pull', is_bolustur: 'organization', plan_onayla: 'list-ordered', kullaniciya_sor: 'comment-discussion', dosya_oku: 'file', dosya_duzenle: 'edit', dosya_yaz: 'new-file', komut_calistir: 'terminal', metin_ara: 'search', dosya_listele: 'folder', belge_ara: 'library', belge_ekle: 'library', belge_koleksiyonlari: 'library' };

const baslik = el('b');
const gecmis = el('div', { sinif: 'gecmis', hidden: true });
const yol = el('span', { sinif: 'yol' });      // ajan ekranında: proje / sohbet
const ust = el('header', { sinif: 'ust' }, genis && dugme('layout-sidebar-left', 'Kenarı aç', () => kenar(true)), yol, baslik,
  !genis && dugme('add', 'Yeni sohbet', () => y('yeni')),
  !genis && dugme('history', 'Sohbet geçmişi', () => { gecmisAcik = !gecmisAcik; oturumCiz(); }),
  !genis && dugme('layout-centered', 'Ajan ekranı', () => y('yonetici')),
  !genis && dugme('settings-gear', 'Ayarlar', () => y('ayarlar')));
const oturumlar = el('div', { sinif: 'oturumlar' });
const yan = el('aside', { sinif: 'yan' });      // ajan ekranında ekran.js doldurur
const akis = el('main', { sinif: 'akis', 'aria-live': 'polite' });
const plan = el('div'), kuyruk = el('div', { sinif: 'kuyruk', hidden: true }), ekKutu = el('div', { sinif: 'ekler' });
const yazi = el('textarea', { rows: 1, placeholder: 'Bir şey sorun veya yapılacak işi yazın', 'aria-label': 'Mesaj' });
const kip = el('select', { title: 'Çalışma kipi', 'aria-label': 'Çalışma kipi', onchange: () => y('kip', { deger: kip.value }) }, el('option', { value: 'planlama' }, 'Planlama'), el('option', { value: 'onayli' }, 'Önce planı onayla'), el('option', { value: 'hizli' }, 'Hızlı'));
const tur = el('select', { title: 'Akademik: literatür, makale, veri. Kod: yazılım ve site.', 'aria-label': 'Çalışma türü', onchange: () => y('calisma', { deger: tur.value }) }, el('option', { value: 'akademik' }, 'Akademik'), el('option', { value: 'kod' }, 'Kod'));
const model = el('select', { title: 'Model', 'aria-label': 'Model', onchange: () => (model.value === '\u0000' ? y('ayarlar') : y('model', { deger: model.value })) });
const yer = el('select', { sinif: 'yer', title: 'Model nerede çalışsın? API: internette. Yerel: bu bilgisayarda.', 'aria-label': 'Model nerede çalışsın', onchange: () => y('yer', { deger: yer.value }) }, el('option', { value: 'api' }, 'API'), el('option', { value: 'yerel' }, 'Yerel'));
const yolla = el('button', { sinif: 'yolla', onclick: () => (G.mesgul && !yazi.value.trim() ? y('durdur') : gonder()) });
const turbo = el('button', { sinif: 'turbo', title: 'Turbo: proje klasöründe tek tek sormadan çalışır', onclick: () => y('turbo', { acik: !G.turbo }) }, simge('zap'), 'Turbo');
const turboSerit = el('div', { sinif: 'turboSerit', role: 'status', hidden: true });
const alt = el('footer', { sinif: 'alt' }, plan, kuyruk, turboSerit, el('div', { sinif: 'kutu' }, ekKutu, yazi,
  el('div', { sinif: 'sira' }, dugme('add', 'Dosya ekle', () => y('dosyaSec')), genis ? [yer, model, el('span', { sinif: 'bosluk' }), tur, turbo] : [tur, kip, turbo, yer, model, el('span', { sinif: 'bosluk' })], yolla)));
const oneriler = el('div', { sinif: 'oneriler' });
const calisanSerit = el('div', { sinif: 'turboSerit calisanSerit', role: 'status', hidden: true }); alt.prepend(calisanSerit);
/** Arka planda iş sürerken okunan sohbet: yazı kutusu kapanır, çalışan sohbete dönüş görünür. */
function calisanCiz() {
  const c = G.calisan; calisanSerit.hidden = !c; document.body.classList.toggle('okunur', !!c);
  if (c) calisanSerit.replaceChildren(noktalar(), el('span', {}, c.bekler ? `"${c.baslik}" sohbeti yanıtınızı bekliyor.` : `Ajan "${c.baslik}" sohbetinde çalışıyor. Bu sohbeti okuyabilirsiniz, iş bitince yazabilirsiniz.`), el('button', { onclick: () => y('ac', { id: c.id }) }, 'Çalışan sohbete dön'));
}
const noktalar = () => el('i', { sinif: 'noktalar', 'aria-hidden': 'true' }, [0, 1, 2, 3].map(() => el('b')));
const isYazi = el('span', { sinif: 'isYazi' }), isSure = el('span', { sinif: 'isSure' }), isCizgi = el('div', { sinif: 'isCizgi', role: 'status', hidden: true }, noktalar(), isYazi, isSure);
alt.prepend(isCizgi);
const sure = (ms) => { const s = Math.max(0, Math.floor(ms / 1000)), d = Math.floor(s / 60); return d >= 60 ? `${Math.floor(d / 60)} sa ${d % 60} dk` : d ? `${d} dk ${s % 60} sn` : `${s} sn`; };
/** O an ne yapıldığı ve isteğin başından beri geçen süre. */
function isCiz() {
  isCizgi.hidden = !G.mesgul;
  if (!G.mesgul) return;
  const o = G.ogeler.findLast((x) => x.durum === 'suruyor' || x.durum === 'onay') || G.ogeler.at(-1) || {}, bekler = o.durum === 'onay';
  const ad = o.tip === 'arac' ? (o.skill && !ARAC_ADI[o.ad] ? o.skill : { komut_calistir: 'Komut çalışıyor', depo_gonder: 'Depoya gönderiliyor', depo_indir: 'Depodan indiriliyor', dosya_yaz: 'Dosya yazılıyor', dosya_duzenle: 'Dosya düzenleniyor', dosya_oku: 'Dosya okunuyor', metin_ara: 'Dosyalarda aranıyor', is_bolustur: 'İş modellere bölünüyor' }[o.ad] || ARAC_ADI[o.ad] || o.ad) : '';
  const metin = bekler ? 'Yanıtınızı bekliyor' : o.tip === 'arac' && o.durum === 'suruyor' ? [ad, String((o.skill && String(o.cikti || '').trim().split('\n').pop()) || o.ozet || '').split('\n')[0].slice(0, 110)].filter(Boolean).join(': ') : o.tip === 'ajan' ? 'Yanıt yazılıyor' : 'Düşünüyor';
  isCizgi.classList.toggle('bekler', bekler);
  if (isYazi.textContent !== metin) isYazi.textContent = metin;
  isSure.textContent = G.basladi ? sure(Date.now() - G.basladi) : '';
}
setInterval(isCiz, 1000);
kok.append(yan, ust, akis, alt, gecmis, oneriler);

function dugme(ad, ipucu, tik) { return el('button', { sinif: 'simge', title: ipucu, 'aria-label': ipucu, onclick: tik }, simge(ad)); }

function gonder() {
  const metin = yazi.value;
  if (!metin.trim() && !ekler.length) return;
  y('gonder', { metin, ekler });
  yazi.value = ''; ekler = []; ekCiz(); boyla();
}
function boyla() { yazi.style.height = 'auto'; yazi.style.height = Math.min(240, yazi.scrollHeight) + 'px'; yollaCiz(); }
function yollaCiz() {
  const dur = G.mesgul && !yazi.value.trim();
  yolla.replaceChildren(simge(dur ? 'debug-stop' : 'arrow-up'));
  yolla.title = dur ? 'Durdur' : G.mesgul ? 'Sıraya ekle' : 'Gönder'; yolla.setAttribute('aria-label', yolla.title);
  yolla.disabled = !dur && !yazi.value.trim() && !ekler.length;
}
let taslakZaman = null;
yazi.addEventListener('input', () => {
  boyla();
  clearTimeout(taslakZaman);
  taslakZaman = setTimeout(() => y('taslak', { metin: yazi.value }), 120);
});
yazi.addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); gonder(); } });
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && gecmisAcik) { gecmisAcik = false; oturumCiz(); } });

function turboCiz() {
  turbo.setAttribute('aria-pressed', String(!!G.turbo)); turboSerit.hidden = !G.turbo; kip.value = G.turbo && G.kip === 'onayli' ? 'planlama' : G.kip;
  turboSerit.replaceChildren(simge('zap'), el('span', {}, G.mesgul ? 'Turbo açık, ajan sormadan çalışıyor' : 'Turbo açık, işlemler sorulmadan yapılacak'), G.mesgul ? el('button', { onclick: () => y('durdur') }, 'Durdur') : '', el('button', { onclick: () => y('turbo', { acik: false }) }, "Turbo'yu kapat"));
}
const TURBO_DURUM = { yeni: ['add', 'yeni'], degisti: ['edit', 'değişti'], silindi: ['trash', 'silindi'] };
function turboOzet(o) {
  return el('div', { sinif: 'arac' }, el('details', { open: o.l.length > 0 && o.l.length <= 12 }, el('summary', { sinif: 'bas' }, simge('zap'), el('span', {}, 'Turbo özeti'), el('span', { sinif: 'oz' }, `${o.islem} işlem sorulmadan yapıldı, ${o.toplam} dosya değişti`)),
    el('div', { sinif: 'turboListe' }, o.l.map((x) => el('div', {}, simge(TURBO_DURUM[x.durum][0]), x.durum === 'silindi' ? el('span', {}, x.yol) : el('button', { onclick: () => y('dosyaAc', { yol: x.yol }) }, x.yol), el('small', {}, TURBO_DURUM[x.durum][1] + (x.geri ? '' : ', yedeği yok')))), o.toplam > o.l.length && el('small', {}, `ve ${o.toplam - o.l.length} dosya daha`))),
    o.toplam > 0 && el('div', { sinif: 'dosyalar', style: 'padding-top:10px' }, o.geriAlindi ? el('span', { sinif: 'bilgi' }, o.kalan?.length ? `Geri alındı. Sonradan değişen veya yedeği olmayan ${o.kalan.length} dosyaya dokunulmadı.` : 'Hepsi geri alındı') : el('button', { sinif: 'cip', onclick: () => y('turboGeriAl', { id: o.id }) }, simge('discard'), 'Hepsini geri al')));
}

function ekCiz() {
  ekKutu.replaceChildren(...ekler.map((x, i) => el('span', { sinif: 'cip', title: x.yol }, simge('file'), el('span', {}, x.ad), el('button', { title: 'Kaldır', 'aria-label': 'Kaldır', onclick: () => { ekler.splice(i, 1); ekCiz(); } }, simge('close')))));
  yollaCiz();
}

function zaman(t) { const d = new Date(t), b = new Date(); return d.toDateString() === b.toDateString() ? d.toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit' }) : d.toLocaleDateString('tr-TR', { day: 'numeric', month: 'short' }); }
function kisaZaman(t) { const d = (Date.now() - t) / 60000; return d < 1 ? 'şimdi' : d < 60 ? `${Math.floor(d)} dk` : d < 1440 ? `${Math.floor(d / 60)} sa` : d < 43200 ? `${Math.floor(d / 1440)} g` : `${Math.floor(d / 43200)} ay`; }
function oturumCiz() {
  if (genis) return window.projeCiz?.();
  const liste = G.bulunan ? G.oturumlar.filter((o) => G.bulunan.includes(o.id)) : G.oturumlar;
  const l = () => (liste.length ? liste.map((o) => el('div', { sinif: 'oturum' + (o.id === G.id ? ' secili' : '') },
    el('button', { onclick: () => { gecmisAcik = false; y('ac', { id: o.id }); oturumCiz(); } }, el('span', {}, o.baslik), el('small', {}, `${zaman(o.zaman)}${o.kok ? ' · ' + o.kok.split(/[\\/]/).pop() : ''}`)),
    dugme('ellipsis', 'Adlandır, kaydet veya sil', () => y('sohbetMenu', { id: o.id })))) : [el('div', { sinif: 'bilgi', style: 'padding:8px' }, G.bulunan ? 'Eşleşen sohbet yok.' : 'Henüz sohbet yok.')]);
  if (genis) oturumlar.replaceChildren(...l());
  gecmis.hidden = !gecmisAcik;
  if (gecmisAcik) gecmis.replaceChildren(...l());
}

function planCiz() {
  if (!G.plan.length) return plan.replaceChildren();
  const b = G.plan.filter((x) => x.durum === 'bitti').length, tam = b === G.plan.length, acik = tam !== planTam ? !tam : plan.firstChild?.open ?? !tam;
  planTam = tam;
  plan.replaceChildren(el('details', { sinif: 'plan', open: acik }, el('summary', {}, 'Plan', el('small', {}, `${b}/${G.plan.length}`)),
    el('ol', {}, G.plan.map((x) => el('li', { sinif: x.durum }, x.durum === 'suruyor' && G.mesgul ? noktalar() : simge(x.durum === 'bitti' ? 'pass-filled' : 'circle-large-outline', x.durum === 'bitti' ? 'tamam' : ''), el('span', {}, x.metin))))));
}

const ONERI = {
  akademik: [['search', 'Literatür tara', 'Son beş yılda şu konuda yapılmış çalışmaları tara ve özetle: '], ['broadcast', 'Bugün dünyada ne oldu?', 'Bugün dünyada ne oldu? Türkiye, Arap dünyası, Asya, Çin ve Avrupa basınını tara ve kaynaklarıyla özetle.'], ['unmute', 'Belgemi podcast yap', 'Ekteki belgeden iki kişinin konuştuğu 5 dakikalık bir podcast hazırla.'], ['preview', 'Sunu hazırla', 'Şu konuda 6 slaytlık bir sunu hazırla: ']],
  kod: [['browser', 'Site kur', 'Şunu yapan bir web sitesi kur ve çalıştır (Blazor, Django, FastAPI veya başka bir dil): '], ['folder-opened', 'Bu projeyi anlat', 'Bu klasördeki projeyi incele ve ne yaptığını anlat.'], ['bug', 'Hata bul', 'Şu hatanın nedenini bul ve düzelt: '], ['checklist', 'Ne kurmam gerek?', 'Bu projenin çalışması için hangi eklenti, program ve modüller gerekiyor? Eksikleri söyle ve nasıl kurulacağını anlat.']],
};
/** Kurulumu bitmemiş kullanıcı için iki yol. */
const baslaDugme = () => (G.yerel ? el('button', { sinif: 'dugme ana', onclick: () => y('ayarlar') }, 'Bağlantıyı aç') : el('div', { sinif: 'sira', style: 'justify-content:center' },
  el('button', { sinif: 'dugme ana', onclick: () => y('ayarlar', { yer: 'api' }) }, 'API anahtarı gir'), el('button', { sinif: 'dugme', onclick: () => y('ayarlar', { yer: 'yerel' }) }, 'Bu bilgisayarda çalıştır'), el('button', { sinif: 'dugme', onclick: () => y('ayarlar', { bolum: 'kilavuz' }) }, 'Hangisini seçmeliyim?')));
/** İstemi yazı kutusuna koyar, göndermez. Doldurulacak ilk [köşeli parantez] seçili gelir; Ctrl+Z eski yazıyı geri getirir. */
function istemKoy(m) {
  yazi.focus(); yazi.select();
  if (!document.execCommand('insertText', false, m)) yazi.value = m;
  boyla();
  const p = /\[[^\]\n]+\]/.exec(m);
  if (p) yazi.setSelectionRange(p.index, p.index + p[0].length);
}
let ornekAcik = false, ornekKat = '';
/** Etkin skill'lerin örnek istemleri, kategorilere ayrılmış. */
function ornekPanel() {
  const katlar = [...new Set(G.ornekler.map((x) => x.kategori))], kat = katlar.includes(ornekKat) ? ornekKat : katlar[0];
  return el('div', { sinif: 'ornekler' },
    katlar.length > 1 && el('div', { sinif: 'katlar', role: 'group', 'aria-label': 'Örnek türü' }, katlar.map((k) => el('button', { 'aria-pressed': String(k === kat), onclick: () => { ornekKat = k; bosCiz(); } }, k))),
    el('div', { sinif: 'ornekListe' }, G.ornekler.filter((x) => x.kategori === kat).map((x) => el('button', { title: x.istek, onclick: () => istemKoy(x.istek) }, el('b', {}, x.baslik), el('span', {}, x.istek)))));
}
const bosCiz = () => akis.replaceChildren(bosEkran());
function bosEkran() {
  const l = ONERI[G.calisma] || ONERI.akademik;
  const oneri = G.hazir ? l.map(([s, t, m]) => el('button', { onclick: () => istemKoy(m) }, simge(s), t)) : [];
  if (G.hazir && G.ornekler?.length) {
    oneri.push(el('button', { 'aria-expanded': String(ornekAcik), onclick: () => { ornekAcik = !ornekAcik; bosCiz(); } }, simge('lightbulb'), 'Örnekler', simge(ornekAcik ? 'chevron-up' : 'chevron-down')));
    if (ornekAcik) oneri.push(ornekPanel());
  }
  if (genis) {
    oneriler.replaceChildren(...oneri);
    return el('div', { sinif: 'karsila' }, el('h1', {}, G.hazir ? 'Ne üzerinde çalışalım?' : G.yerel ? `${G.saglayici.replace(/ \(.*/, '')} için giriş gerekli` : 'Nasıl çalışmak istersiniz?'), !G.hazir && baslaDugme());
  }
  return el('div', { sinif: 'bos' }, el('img', { src: document.body.dataset.logo, alt: '' }), el('h1', {}, 'NogAi'),
    G.hazir ? el('p', {}, `${G.klasor} klasöründe çalışıyor.`) : el('p', {}, 'Başlamak için API anahtarınızı girin veya bu bilgisayarda bir model çalıştırın.'),
    G.hazir ? el('div', { sinif: 'oneri' }, oneri) : baslaDugme());
}

function ogeCiz(o, i) {
  if (o.tip === 'kullanici') return el('div', { sinif: 'kul' }, o.metin, o.ekler?.length ? el('div', {}, o.ekler.map((a) => el('span', { sinif: 'cip' }, simge('file'), el('span', {}, a)))) : null);
  if (o.tip === 'ajan') return el('div', { sinif: 'ajan md', innerHTML: markdown(o.metin) });
  if (o.tip === 'dusunce') return el('details', { sinif: 'dusunce' }, el('summary', {}, G.mesgul && i === G.ogeler.length - 1 ? 'Düşünüyor…' : 'Düşünce'), el('div', {}, o.metin));
  if (o.tip === 'hata') return el('div', { sinif: 'hata' }, o.metin, o.ayar ? el('div', {}, el('button', { sinif: 'dugme', onclick: () => y('ayarlar') }, 'Ayarları aç')) : null);
  if (o.tip === 'kullanim') return el('div', { sinif: 'kulan', title: 'Girdi ve çıktı token sayısı; parantez içi önbellekten okunan' }, o.l.map((x) => el('span', {}, `${x.ad}: ${sayi(x.girdi)} girdi${x.onbellek ? ` (+${sayi(x.onbellek)})` : ''}, ${sayi(x.cikti)} çıktı`)));
  if (o.tip === 'debug') return el('div', { sinif: 'kulan' }, el('span', {}, `${Math.round(o.sure / 1000)} sn sürdü${o.hata ? `, ${o.hata} adım hata verdi` : ''}`), el('button', { sinif: 'bag', title: 'Yapılan işler, hatalar ve süreler', onclick: () => y('debug', { id: o.id }) }, 'debug.md indir'));
  if (o.tip === 'turbo') return turboOzet(o);
  if (o.tip === 'bilgi') return el('div', { sinif: 'bilgi' }, o.metin);
  return aracCiz(o);
}

const taslak = new Map();      // ekran yeniden çizilince yazılan yanıt kaybolmasın
function soruCiz(q) {
  const yanit = el('textarea', { rows: 3, sinif: 'not', placeholder: 'Yanıtınızı yazın', 'aria-label': q.baslik, value: taslak.get(q.id) || '', oninput: () => taslak.set(q.id, yanit.value), onkeydown: (e) => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); ver(); } } });
  const ver = (metin = yanit.value.trim()) => { if (!metin) return yanit.focus(); taslak.delete(q.id); y('onay', { id: q.id, izin: true, not: metin }); };
  return el('div', { sinif: 'onay soru' }, el('p', {}, q.baslik), q.ayrinti && el('p', { sinif: 'bilgi' }, q.ayrinti),
    q.secenekler?.length ? el('div', { sinif: 'dosyalar' }, q.secenekler.map((x) => el('button', { sinif: 'cip', onclick: () => ver(x) }, x))) : null, yanit,
    el('div', { sinif: 'sira' }, el('button', { sinif: 'dugme ana', onclick: () => ver() }, 'Yanıtla'), el('button', { sinif: 'dugme', onclick: () => { taslak.delete(q.id); y('onay', { id: q.id, izin: false }); } }, 'Sen karar ver')));
}

function aracCiz(o) {
  const yarim = ['suruyor', 'onay'].includes(o.durum) && !G.mesgul;
  const [ds, dc] = yarim ? ['circle-slash', ''] : { suruyor: ['loading', 'donen'], onay: ['question', ''], bitti: ['check', 'tamam'], hata: ['error', 'kotu'], red: ['circle-slash', 'kotu'] }[o.durum] || ['check', ''];
  const ad = (o.kimin ? `${o.kimin}: ` : '') + (o.skill && !ARAC_ADI[o.ad] ? o.skill : ARAC_ADI[o.ad] || o.ad);
  const bas = [simge(ARAC_SIMGE[o.ad] || (o.skill ? 'extensions' : 'tools')), el('span', {}, ad), el('span', { sinif: 'oz', title: o.ozet || '' }, o.ozet || ''),
    o.fark && el('span', { sinif: 'ek' }, `+${o.fark.ek}`), o.fark && el('span', { sinif: 'sl' }, `-${o.fark.sil}`), dc === 'donen' ? noktalar() : simge(ds, dc)];
  const cikti = (o.cikti || '').trim(), girdi = o.ad === 'komut_calistir' || o.fark ? '' : o.girdi && o.girdi !== '{}' ? o.girdi : '';
  const alt = [];
  if (o.onay?.tur === 'soru' && !yarim) alt.push(soruCiz(o.onay));
  else if (o.onay && !yarim) {
    const not = el('input', { type: 'text', placeholder: 'İsterseniz ne yapması gerektiğini yazın', sinif: 'not', 'aria-label': 'Not', onkeydown: (e) => e.key === 'Enter' && ver(false) });
    const ver = (izin, hep) => y('onay', { id: o.onay.id, izin, hep, not: not.value });
    const [evet, hayir] = { komut: ['Çalıştır', 'Çalıştırma'], dosya: ['Uygula', 'Uygulama'], kurulum: ['Kur', 'Kurma'], gonder: ['Gönder', 'Gönderme'], indir: ['İndir', 'İndirme'], plan: ['Planı onayla', 'Reddet'] }[o.onay.tur] || ['İzin ver', 'İzin verme'];
    alt.push(el('div', { sinif: 'onay' }, el('p', {}, o.onay.baslik), o.onay.ayrinti && el('pre', {}, o.onay.ayrinti),
      el('div', { sinif: 'sira' }, el('button', { sinif: 'dugme ana', onclick: () => ver(true) }, evet), o.onay.hep && el('button', { sinif: 'dugme', onclick: () => ver(true, true) }, o.onay.hepAd ? `Bu sohbette ${o.onay.hepAd} hep izin ver` : 'Bu sohbette hep izin ver'),
        o.farkId && el('button', { sinif: 'dugme', onclick: () => y('fark', { id: o.farkId }) }, 'Farkı gör'), el('button', { sinif: 'dugme', onclick: () => ver(false) }, hayir)), not));
  }
  if (o.dosyalar?.length) alt.push(el('div', { sinif: 'dosyalar', style: 'padding-top:10px' }, o.dosyalar.map((d) => el('button', { sinif: 'cip', title: d, onclick: () => y('dosyaAc', { yol: d }) }, simge(dosyaSimge(d)), el('span', {}, d.split(/[\\/]/).pop()))), o.fazlaDosya > 0 && el('span', { sinif: 'bilgi' }, `ve ${o.fazlaDosya} dosya daha`)));
  if (o.uygulandi || o.geriAlindi) alt.push(el('div', { sinif: 'dosyalar', style: 'padding-top:10px' }, o.geriAlindi ? el('span', { sinif: 'bilgi' }, 'Geri alındı') : [el('button', { sinif: 'cip', onclick: () => y('dosyaAc', { yol: o.fark.yol }) }, simge('go-to-file'), 'Dosyayı aç'), el('button', { sinif: 'cip', onclick: () => y('fark', { id: o.farkId }) }, simge('diff'), 'Farkı gör'), el('button', { sinif: 'cip', onclick: () => y('geriAl', { id: o.farkId }) }, simge('discard'), 'Geri al')]));
  const govde = [girdi, cikti].filter(Boolean);
  const ust = govde.length && !o.onay
    ? el('details', { open: o.durum === 'suruyor' && !!cikti && !yarim }, el('summary', { sinif: 'bas' }, bas), govde.map((g) => el('pre', { sinif: 'cikti' }, g)))
    : el('div', { sinif: 'bas' }, bas);
  return el('div', { sinif: 'arac' }, ust, alt);
}
const sayi = (n) => (n < 1000 ? String(n) : `${(n / 1000).toLocaleString('tr-TR', { maximumFractionDigits: 1 })} bin`);
const dosyaSimge = (d) => ({ pdf: 'file-pdf', png: 'file-media', jpg: 'file-media', webp: 'file-media', svg: 'symbol-color', pptx: 'preview' })[d.split('.').pop().toLowerCase()] || 'file';

const dipte = () => akis.scrollHeight - akis.scrollTop - akis.clientHeight < 80;
function hepsi() {
  if (!genis) baslik.textContent = G.baslik || 'Ajan';
  document.body.classList.toggle('bosta', !G.ogeler.length);
  akis.replaceChildren(...(G.ogeler.length ? G.ogeler.map(ogeCiz) : [bosEkran()]));
  yer.value = G.yer || 'api'; yer.disabled = !!G.mesgul; kip.value = G.kip; tur.value = G.calisma === 'kod' ? 'kod' : 'akademik';
  const l = G.yerel ? ['', ...new Set([G.model, ...G.modeller].filter(Boolean))] : [...new Set([G.model, ...G.modeller].filter(Boolean))];
  model.replaceChildren(...l.map((m) => el('option', { value: m }, m === 'otomatik' ? 'Otomatik' : m.startsWith('ozel/') ? m.slice(5) : G.yer === 'yerel' ? m.replace(/-evren(\d+)k(?=:|$)/, '') : G.yerel ? [G.saglayici.replace(/ \(.*/, ''), m].filter(Boolean).join(' · ') : m)), el('option', { value: '\u0000' }, 'Başka sağlayıcı…')); model.value = G.model || (G.yerel ? '' : '\u0000');
  kuyrukCiz(); planCiz(); oturumCiz(); yollaCiz(); turboCiz(); isCiz(); calisanCiz();
  akis.scrollTop = akis.scrollHeight;
}
function kuyrukCiz() { kuyruk.hidden = !G.kuyruk?.length; kuyruk.textContent = G.kuyruk?.length ? `Sırada: ${G.kuyruk.join(' · ')}` : ''; }

addEventListener('message', ({ data: m }) => {
  if (m.t === 'durum') { Object.assign(G, m, m.s); hepsi(); window.ekranDurum?.(); }
  else if (m.t === 'oge') {
    const d = dipte();
    if (!G.ogeler.length) { akis.replaceChildren(); document.body.classList.remove('bosta'); }
    G.ogeler[m.i] = m.oge;
    while (akis.children.length <= m.i) akis.append(el('div'));
    const eski = akis.children[m.i], yeni = ogeCiz(m.oge, m.i);
    if (eski.tagName === 'DETAILS' && yeni.tagName === 'DETAILS' && m.oge.tip === 'dusunce') yeni.open = eski.open;
    eski.replaceWith(yeni);
    isCiz();
    if (d || m.oge.onay) akis.scrollTop = akis.scrollHeight;
  } else if (m.t === 'plan') { G.plan = m.plan; planCiz(); }
  else if (m.t === 'bulunan') { if (m.q === document.querySelector('.sohbetAra')?.value) { G.bulunan = m.l; oturumCiz(); } }
  else if (m.t === 'calisan') { if (JSON.stringify(G.calisan) !== JSON.stringify(m.calisan)) { G.calisan = m.calisan; calisanCiz(); } }
  else if (m.t === 'turbo') { G.turbo = m.acik; turboCiz(); }
  else if (m.t === 'kuyruk') { G.kuyruk = m.kuyruk; kuyrukCiz(); }
  else if (m.t === 'ekler') { for (const e of m.ekler) if (!ekler.some((x) => x.yol === e.yol)) ekler.push(e); ekCiz(); yazi.focus(); }
  else if (m.t === 'alinti') { yazi.value += (yazi.value && !yazi.value.endsWith('\n') ? '\n' : '') + m.metin; boyla(); yazi.focus(); }
  else if (m.t === 'taslak') { if (yazi.value !== String(m.metin || '')) { yazi.value = String(m.metin || ''); boyla(); } }
  else if (m.t === 'telefonDurum') { G.telefon = m.telefon; window.ustCiz?.(); }
  else if (m.t === 'odak') yazi.focus();
});
if (!genis) y('hazir');        // ajan ekranında ekran.js yüklendikten sonra istenir
