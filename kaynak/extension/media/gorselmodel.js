'use strict';
/* global D, vs, el, simge, cagir, is, alan, secenek, gb, dinle, yaz, ciz, bolum */
// Ayarlar > Görsel modeli: üretme, eğitme, kurulum. Alanlar G'de tutulur; sayfa yeniden çizilse de yazılanlar kalır.
const G = {
  d: null, sekme: 'uret', surer: '', ilerleme: null, hata: null, sonuc: [], gonderilen: '',
  u: { model: '', istem: '', olumsuz: null, oran: '1:1', en: 1024, boy: 1024, bicimAd: '', adet: 1, cesit: 1, cesitler: '', dosyadan: false, sablon: false, saydam: false, otur: true, adim: '', cfg: '', tohum: '', lora: '', guc: 1, girdiler: [], degisim: 0.6 },
  a: { model: '', istem: '', oran: '1:1', en: '', boy: '', tam: false, bicimAd: '', cozunurluk: '', kalite: 'orta', adet: 1, cesit: 1, cesitler: '', dosyadan: false, girdi: null, hfModel: '' }, uyari: '',
  e: { model: '', ad: '', tetik: '', resimler: [], boyut: 768, adim: 1500, rank: 8, hiz: 0.0001, dusukBellek: null, oto: true },
};
const ORAN = { '1:1': ['Kare', 1024, 1024], '4:3': ['Yatay 4:3', 1152, 896], '16:9': ['Geniş 16:9', 1344, 768], '3:4': ['Dikey 3:4', 896, 1152], '9:16': ['Uzun 9:16', 768, 1344] };

const gorselTazele = async (tazele) => { G.d = await cagir('gorselDurum', { tazele }); if (G.d.son) G.ilerleme = G.d.son; if (bolum === 'gorsel') ciz(); };
const say = (deger, fn, oz) => el('input', { type: 'number', value: deger ?? '', oninput: (e) => fn(e.target.value), ...oz });

dinle.gorsel = (x) => {
  if (x.gorsel) { G.sonuc.push(x.gorsel); const k = document.getElementById('gsonuc'); if (k) k.append(gorselKarti(x.gorsel)); return; }
  G.ilerleme = x; istemGoster();
  const k = document.getElementById('gilerleme');
  if (k) k.replaceChildren(...ilerlemeCiz());
};
function ilerlemeCiz() {
  const x = G.ilerleme;
  if (!x) return [];
  return [el('div', { sinif: 'gsatir' }, el('span', {}, x.asama), x.oran !== undefined && el('span', { sinif: 'kucuk' }, `%${Math.floor(x.oran * 100)}`)),
    el('progress', x.oran === undefined ? { 'aria-label': x.asama } : { max: 1, value: x.oran, 'aria-label': x.asama }), x.ayrinti && el('small', { sinif: 'kucuk gayrinti' }, x.ayrinti)].filter(Boolean);
}

/** Uzun işi başlatır: ilerleme ve durdurma görünür, hata altında kalır. */
async function gorselIs(tur, fn) {
  if (G.surer) return;
  G.surer = tur; G.basla = Date.now(); G.hata = null; G.ilerleme = { asama: 'Başlıyor' }; ciz();
  try { await fn(); } catch (e) { G.hata = { tur, metin: e.message, dur: /^(Durduruldu|İndirme durduruldu|Kurulum durduruldu)/.test(e.message) }; }
  G.surer = ''; G.ilerleme = null;
  await gorselTazele().catch(() => ciz());
}
const gecen = () => { const s = Math.floor((Date.now() - G.basla) / 1000); return `Geçen süre ${s < 60 ? `${s} sn` : `${Math.floor(s / 60)} dk ${s % 60} sn`}`; };
setInterval(() => { const k = document.getElementById('ggecen'); if (k && G.basla) k.textContent = gecen(); }, 1000);
const surenKutu = () => { const suren = G.surer || G.d.is; return suren && el('div', { sinif: 'kutucuk' }, el('div', { id: 'gilerleme', role: 'status' }, ilerlemeCiz()), el('div', { sinif: 'sira', style: 'margin-top:10px' }, el('button', { sinif: 'dugme', onclick: (e) => { e.target.disabled = true; e.target.textContent = 'Durduruluyor…'; cagir('gorselDurdur'); } }, 'Durdur'), G.surer && el('small', { id: 'ggecen', sinif: 'kucuk', style: 'margin:0' }, gecen()),
  suren === 'egit' && el('small', { sinif: 'kucuk', style: 'margin:0' }, 'Bilgisayarı kapatmayın, uyku moduna almayın. NogAi Studio kapanırsa eğitim durur.'))); };
const hataKutu = (tur) => G.hata?.tur === tur && el('div', { sinif: 'sonuc' + (G.hata.dur ? '' : ' kotu'), role: 'alert' }, el('div', {}, G.hata.metin), !G.hata.dur && G.d.yer === 'yerel' && tur !== 'kur' && el('button', { sinif: 'gbag', onclick: () => cagir('gorselGunluk').catch((e) => { G.hata.metin = e.message; ciz(); }) }, 'Motor günlüğünü göster (motor.log)'));

function gorselCiz() {
  const bas = [el('h1', {}, 'Görsel modeli'), el('p', { sinif: 'alt' }, 'Görseller internetteki bir serviste veya bu bilgisayarda üretilebilir. İkisi de isteğe bağlıdır; istediğiniz an geçiş yapın. Sohbette istediğiniz görseller de bu seçime uyar.')];
  if (!G.d) { gorselTazele().catch((e) => { G.d = { hata: e.message }; ciz(); }); return [...bas, el('p', { sinif: 'alt' }, 'Bilgisayarınız denetleniyor…')]; }
  // Ek işlerin sağlayıcısı değiştiyse çeviri ve açıklama yazma durumu yeniden sorulur.
  if (G.etkin !== D.yardimci.etkin) { if (G.etkin !== undefined) setTimeout(gorselTazele, 0); G.etkin = D.yardimci.etkin; }
  if (G.d.hata) return [...bas, el('p', { sinif: 'kotu' }, G.d.hata), is('Yeniden denetle', () => gorselTazele(true))];
  // Başka bir pencereden veya sayfa kapanmadan önce başlatılmış iş sürüyorsa bitişi izlenir.
  if (G.d.is && !G.surer && !G.izle) { G.izle = setInterval(async () => { const d = await cagir('gorselDurum').catch(() => null); if (d && !d.is) { clearInterval(G.izle); G.izle = null; G.ilerleme = null; G.d = d; if (bolum === 'gorsel') ciz(); } }, 5000); }
  bas.push(yerKartlari());
  if (G.d.yer === 'api') return [...bas, ...apiCiz()];
  const hazir = G.d.kurulu && G.d.modeller.some((m) => m.var);
  if (!hazir) return [...bas, ...kurulumCiz(true)];
  return [...bas, el('div', { sinif: 'gsekme', role: 'tablist' }, Object.entries({ uret: 'Üret', egit: 'Eğit', kur: 'Modeller ve kurulum' }).map(([k, t]) => el('button', { role: 'tab', 'aria-selected': String(G.sekme === k), onclick: () => { G.sekme = k; ciz(); } }, t))),
    ...{ uret: uretCiz, egit: egitCiz, kur: () => kurulumCiz(false) }[G.sekme]()];
}

/** API / bu bilgisayar seçimi. Sohbet modelinin seçiminden bağımsızdır. */
function yerKartlari() {
  const kart = (k, s, b, a) => el('button', { 'aria-pressed': String(G.d.yer === k), disabled: !!(G.surer || G.d.is), onclick: async () => { await cagir('gorselYer', { yer: k }); G.sonuc = []; G.gonderilen = G.uyari = ''; G.hata = null; await gorselTazele(); } }, simge(s), el('b', {}, b), el('span', {}, a));
  return el('div', { sinif: 'ekle yersec', role: 'group', 'aria-label': 'Görsel nerede üretilsin' }, kart('api', 'cloud', 'API (internette)', 'Ekran kartı gerekmez, kurulum yoktur. İstem ve eklediğiniz görsel seçtiğiniz servise gider, ücretini hesabınızdan servis alır.'), kart('yerel', 'vm', 'Yerel (bu bilgisayarda)', 'Ücretsizdir, görseller bilgisayarınızdan çıkmaz. Uygun ekran kartı ve 15-20 GB disk ister. Kendi modelinizi de eğitebilirsiniz.'));
}

// ------------------------------------------------------------------ internetteki servisler
function apiCiz() {
  const { d, a } = G, sonuc = el('div', { sinif: 'sonuc' });
  if (d.servisHata) return [el('p', { sinif: 'kotu' }, d.servisHata)];
  const hepsi = d.servisler.flatMap((s) => s.modeller.map((m) => ({ ...m, servis: s })));
  if (!hepsi.some((m) => m.id === a.model)) a.model = (hepsi.find((m) => m.servis.hazir) || hepsi[0]).id;
  const m = hepsi.find((x) => x.id === a.model), s = m.servis, hf = m.id === 'hf-gorsel';
  if (!serbest(a.oran) && !(m.oranlar.length ? m.oranlar.includes(a.oran) : a.oran === '')) a.oran = m.oranlar[0] || '';
  if (!m.boylar.includes(a.cozunurluk)) a.cozunurluk = m.boylar[0] || '';
  if (!m.girdi) a.girdi = null;
  const degerler = {}, anahtarlar = s.ayarlar.map((x) => alan(x.etiket, el('input', { type: x.gizli ? 'password' : 'text', autocomplete: 'off', placeholder: x.dolu ? 'Kayıtlı' : '', oninput: (e) => { degerler[x.ad] = e.target.value; } })));
  const anahtarKutu = el('details', { sinif: 'ekadres', open: !s.hazir }, el('summary', {}, s.hazir ? `${s.ad} anahtarı kayıtlı` : `${s.ad} anahtarını girin`), el('p', { sinif: 'alt' }, 'Kendi hesabınızın anahtarıdır, bu bilgisayarın kasasında şifreli durur. ', el('button', { sinif: 'gbag', onclick: () => vs.postMessage({ t: 'baglanti', adres: s.adres }) }, 'Anahtar alma sayfası')), anahtarlar,
    el('div', { sinif: 'sira' }, is('Kaydet', async () => { if (!Object.values(degerler).some((x) => x.trim())) throw new Error('Anahtar alanı boş.'); await cagir('gorselAnahtar', { servis: s.id, degerler }); setTimeout(gorselTazele, 0); }, { sinif: s.hazir ? '' : 'ana', sonuc }), s.ayarlar.some((x) => x.dolu) && is('Sil', async () => { await cagir('gorselAnahtarSil', { servis: s.id }); setTimeout(gorselTazele, 0); }, { sonuc })), sonuc);
  const baslat = () => gorselIs('uret', async () => {
    const l = serbest(a.oran) ? olcu(a, a.girdi ? [a.girdi] : []) : null; if (l && !olcuUygun(l)) throw new Error(OLCU_HATA);
    G.sonuc = []; G.gonderilen = G.uyari = ''; ciz();
    const r = await cagir('gorselApiUret', { model: a.model, istem: a.istem, oran: l ? '' : a.oran, olcu: l && { en: l[0], boy: l[1], tam: a.tam }, boy: a.cozunurluk, kalite: m.kaliteler.length ? a.kalite : '', adet: a.adet, girdi: a.girdi?.yol || '', hfModel: a.hfModel, cesit: a.cesit, cesitler: Number(a.cesit) > 1 ? a.cesitler.split('\n') : [], dosyadan: a.dosyadan });
    if (r) { G.sonuc = r.gorseller; G.gonderilen = r.istem; G.uyari = r.uyari; }
  });
  const AD = { dusuk: 'Düşük', orta: 'Orta', yuksek: 'Yüksek' };
  return [
    alan('Servis ve model', secenek(a.model, hepsi.map((x) => [x.id, `${x.ad} (${x.servis.hazir ? x.fiyat : 'anahtar yok'})`]), (v) => { a.model = v; ciz(); }), `${m.ucretYazisi ? m.ucretYazisi + '.' : hf ? 'Ücret seçtiğiniz modele göre değişir.' : `Kare görsel ${m.fiyat}, ${s.fiyatTarihi.split('-').reverse().join('.')} fiyatı.`} ${m.not && !m.ucretYazisi ? m.not + '.' : ''}`),
    anahtarKutu,
    hf && alan('Hugging Face modeli', el('input', { type: 'text', value: a.hfModel, placeholder: 'sahip/model', oninput: (e) => { a.hfModel = e.target.value; } })),
    istemKutusu(a, { placeholder: a.girdi ? 'ör. Arka planı karlı bir dağ yap, gerisi aynı kalsın' : 'ör. Sisli bir sabahta Uzungöl, ahşap evler, yumuşak ışık' }, d.ceviri && d.ceviriHazir ? 'Türkçe yazabilirsiniz; İngilizceye çevrilip gönderilir. Tırnak içindeki yazılar aynen kalır.' : 'Yazdığınız gibi gönderilir.'),
    el('div', { sinif: 'gikili' }, bicimCiz(a, m.oranlar.length ? m.oranlar.map((k) => [k, ORAN[k]?.[0] || k]) : [['', 'Modelin kendi boyutu']], a.girdi ? [a.girdi] : [], m), sayiSec(cesitVar(a) ? 'Her birinden kaç görsel' : 'Kaç görsel', 'adet', [1, 2, 3, 4], 40, '', a), !a.dosyadan && sayiSec('Çeşit', 'cesit', [1, 2, 3, 4, 6, 8], 20, 'Her çeşit ayrı görsel olur ve ayrı ücretlenir.', a),
      m.boylar.length > 1 && alan('Boyut', secenek(a.cozunurluk, m.boylar.map((k) => [k, k]), (v) => { a.cozunurluk = v; })), m.kaliteler.length > 0 && alan('Kalite', secenek(a.kalite, m.kaliteler.map((k) => [k, AD[k] || k]), (v) => { a.kalite = v; }))),
    ...cesitCiz(a),
    m.girdi > 0 && el('div', { sinif: 'alan' }, el('span', { sinif: 'etiket' }, 'Düzenlenecek görsel'), el('div', { sinif: 'sira' }, a.girdi && el('img', { src: a.girdi.resim, alt: a.girdi.ad, sinif: 'gkucuk' }), is(a.girdi ? 'Değiştir' : 'Görsel seç', async () => { const r = await cagir('gorselGirdiSec'); if (r) { a.girdi = r; setTimeout(ciz, 0); } }), a.girdi && el('button', { sinif: 'dugme', onclick: () => { a.girdi = null; ciz(); } }, 'Kaldır')), el('small', {}, 'İsteğe bağlı. Görsel seçtiğiniz servise gönderilir. Gerçek kişi içeren görsel kabul edilmez.')),
    !(G.surer || d.is) && el('button', { sinif: 'dugme ana', disabled: !s.hazir, title: s.hazir ? '' : 'Önce anahtarı girin', onclick: baslat }, 'Ücreti göster ve üret'), surenKutu(), hataKutu('uret'),
    G.uyari && el('p', { sinif: 'uyari' }, G.uyari), G.gonderilen && G.gonderilen !== a.istem.trim() && el('p', { sinif: 'kucuk' }, `Modele giden istem: ${G.gonderilen}`),
    el('div', { id: 'gsonuc', sinif: 'gsonuc' }, G.sonuc.map(gorselKarti)),
    el('p', { sinif: 'kucuk', style: 'margin-top:18px' }, "Üretmeden önce servis, ücret ve gidecek içerik onayınıza gelir. Tek işte en çok harcama sınırı: Ayarlar > Skill'ler > Görsel bul, değiştir, görsel ve video üret.")];
}

// ------------------------------------------------------------------ kurulum
function kartCiz() {
  const { kart, bellek, bos } = G.d;
  return el('div', { sinif: 'yerel' }, el('div', { sinif: 'sira' }, simge(kart.kur === 'cpu' ? 'warning' : 'pass-filled', kart.kur === 'cpu' ? 'uyari' : 'tamam'), kart.ad ? `Ekran kartı: ${kart.ad}${kart.vram ? `, ${kart.vram} GB` : ''}` : 'Ekran kartı bulunamadı'),
    el('small', { sinif: 'kucuk', style: 'margin:0' }, `Bellek ${bellek} GB${bos ? `, diskte ${Math.floor(bos / 1e9)} GB boş` : ''}`),
    kart.kur === 'cpu' && el('p', { sinif: 'uyari' }, kart.win10 ? 'AMD kartlar için Windows 11 gerekir. Bu haliyle üretim işlemcide çok yavaş çalışır, eğitim yapılamaz.' : 'Desteklenen bir ekran kartı yok. Üretim işlemcide çok yavaş çalışır, eğitim yapılamaz. Hızlı sonuç için yukarıdan API seçin.'),
    kart.surucuEski && el('p', { sinif: 'kotu' }, 'NVIDIA sürücünüz eski. Kurulumdan önce nvidia.com/drivers adresinden güncelleyin.'));
}
function kurulumCiz(ilk) {
  const { d } = G, sonuc = el('div', { sinif: 'sonuc' }), mesgul = !!(G.surer || d.is);
  const uygun = (m) => d.kart.kur !== 'cpu' && d.kart.vram && d.kart.vram < m.vram && el('span', { sinif: 'uyari' }, `Önerilen ekran kartı belleği ${m.vram} GB; sizde ${d.kart.vram} GB. Yavaş çalışabilir.`);
  const satir = (m) => el('div', { sinif: 'satir gmodel' }, el('div', { sinif: 'ana' }, el('b', {}, m.ad), el('p', {}, m.aciklama), el('p', { sinif: 'kucuk' }, `${m.var ? 'Bilgisayarınızda' : `${gb(m.eksik)} indirilecek`} · Lisans: ${m.lisans}. ${m.sart} `, el('button', { sinif: 'gbag', onclick: () => cagir('gorselSayfasi', { id: m.id }) }, 'Model sayfası')), uygun(m)),
    m.var ? el('span', { sinif: 'kucuk' }, 'Hazır') : el('button', { sinif: 'dugme' + (ilk && m.id === 'flux' ? ' ana' : ''), disabled: mesgul, onclick: () => gorselIs('kur', () => cagir('gorselKur', { model: m.id })) }, ilk ? 'Kur ve indir' : 'İndir'));
  return [kartCiz(), surenKutu(), hataKutu('kur'),
    el('h2', {}, ilk ? 'Başlamak için bir model seçin' : 'Modeller'), ilk && el('p', { sinif: 'alt' }, 'Tek düğme ComfyUI kurulumunu, modeli ve ayarları hazırlar. Büyük bir indirmedir; durdurursanız model kaldığı yerden sürer.'),
    el('div', { sinif: 'liste' }, d.modeller.filter((m) => !ilk || m.id !== 'flux-base').sort((a, b) => (ilk ? (b.id === 'flux') - (a.id === 'flux') : 0)).map(satir)),
    !ilk && d.loralar.length > 0 && el('h2', {}, 'Eğittiğim modeller'), !ilk && d.loralar.length > 0 && el('div', { sinif: 'liste' }, d.loralar.map((l) => el('div', { sinif: 'satir' }, simge('sparkle'), el('div', { sinif: 'ana' }, el('b', {}, l.baslik), el('span', {}, `Tetik: ${l.tetik} · ${l.aile === 'sdxl' ? 'SDXL' : 'FLUX'} · ${l.gorsel} görsel, ${l.adim} adım`)), is('Klasörde göster', () => cagir('loraGoster', { ad: l.ad })), is('Sil', async () => { await cagir('loraSil', { ad: l.ad }); await gorselTazele(); }, { sonuc })))),
    el('h2', {}, 'Model klasörü'), el('p', { sinif: 'alt' }, 'ComfyUI zaten kuruluysa içindeki models klasörünü seçin; oradaki aynı modeller yeniden indirilmez. C: diski doluysa başka diskte bir klasör seçebilirsiniz.'),
    el('div', { sinif: 'sira' }, el('code', { sinif: 'gyol' }, d.modelKlasoru), is('Değiştir', async () => { const r = await cagir('gorselKlasorSec'); if (r) setTimeout(gorselTazele, 0); return r || undefined; }, { sonuc }), is('Yeniden denetle', () => gorselTazele(true), { sonuc })), sonuc,
    d.kurulu && el('p', { sinif: 'kucuk', style: 'margin-top:18px' }, `ComfyUI ${d.surum}`), d.guncelle && is('ComfyUI sürümünü yenile', () => gorselIs('kur', () => cagir('gorselKur', {})))];
}

// ------------------------------------------------------------------ üret
const kaydet = async (g) => { const y = await cagir('gorselKaydet', { yol: g.yol }).catch((e) => { bildir(e.message, true); }); if (y) bildir(`Kaydedildi: ${y}`); };
function bildir(metin, kotu) { document.querySelector('.gbildir')?.remove(); const k = el('div', { sinif: 'gbildir' + (kotu ? ' kotu' : ''), role: 'status' }, metin); document.body.append(k); setTimeout(() => k.remove(), 5000); }
const kapatTam = () => document.querySelector('.gtam')?.click();
async function referans(g, tek) {
  const r = await cagir('gorselReferans', { yol: g.yol }).catch((e) => { bildir(e.message, true); }); if (!r) return null;
  const { u } = G; kapatTam(); G.sekme = 'uret';
  if (tek || u.sablon) { u.girdiler = []; u.sablon = false; if (u.oran.startsWith('foto:')) u.oran = '1:1'; }
  if (!u.girdiler.some((x) => x.yol === r.yol)) u.girdiler.push(r);
  ciz(); if (!tek) bildir('Görsel şablonlara eklendi. Değişikliği yukarıya yazıp Üret deyin.'); return r;
}
/** Formu, görseli aynı oranla daha büyük yeniden çizecek biçimde doldurur; üretimi kullanıcı başlatır. */
async function buyut(g) {
  const r = await referans(g, true); if (!r) return;
  const { u } = G, k = Math.min(4, Math.sqrt(2.05e6 / (r.en * r.boy)));
  if (k < 1.1) { bildir('Bu görsel zaten modelin doğrudan çizebildiği en büyük ölçüde.'); return; }
  Object.assign(u, { istem: 'Redraw this exact same illustration in high resolution with clean sharp lines. Keep the subject, pose, expression, colors and background unchanged.', oran: 'elle', en: Math.round(r.en * k), boy: Math.round(r.boy * k), adet: 1, cesit: 1, cesitler: '', dosyadan: false, degisim: 0.3 });
  ciz(); scrollTo(0, 0); bildir(`Ölçü ${u.en}×${u.boy} olarak hazırlandı. Üret deyin.`);
}
function ayarlariAl(g) {
  kapatTam(); const { u, d } = G; Object.assign(u, { istem: g.istem, tohum: g.tohum ?? '', oran: 'elle', en: g.en, boy: g.boy, adet: 1, cesit: 1, cesitler: '', dosyadan: false });
  if (d.modeller.some((m) => m.id === g.model && m.var)) u.model = g.model;
  G.sekme = 'uret'; ciz(); scrollTo(0, 0); bildir('İstem, ölçü ve tohum yerleştirildi. Şablon kullanılmışsa yeniden ekleyin.');
}
async function gecmisGetir(bas) {
  const r = await cagir('gorselGecmis', { bas }).catch((e) => { bildir(e.message, true); }); if (!r) return;
  G.gecmis = { toplam: r.toplam, sonraki: bas + 24, liste: [...(bas ? G.gecmis.liste : []), ...r.liste] }; ciz();
}
/** Görselin sağ tık menüsü. */
function sagMenu(e, g) {
  e.preventDefault(); e.stopPropagation(); document.querySelector('.gmenu')?.remove();
  const kapat = () => { m.remove(); removeEventListener('pointerdown', dis, true); removeEventListener('keydown', tus, true); }, dis = (x) => { if (!m.contains(x.target)) kapat(); }, tus = (x) => { if (x.key === 'Escape') { x.stopPropagation(); kapat(); } };
  const oge = (ad, fn) => el('button', { role: 'menuitem', onclick: () => { kapat(); fn(); } }, ad);
  const m = el('div', { sinif: 'gmenu', role: 'menu' }, oge('Kaydet…', () => kaydet(g)), !document.querySelector('.gtam') && oge('Tam ekran', () => tamEkran(g)), G.d.yer === 'yerel' && !G.surer && oge('Referans olarak kullan', () => referans(g)), G.d.yer === 'yerel' && !G.surer && oge('Yeniden çizerek büyüt', () => buyut(g)), G.d.yer === 'yerel' && g.istem && oge('Ayarlarını kullan', () => ayarlariAl(g)), oge('Klasörde göster', () => cagir('gorselGoster', { yol: g.yol })));
  document.body.append(m); m.style.left = `${Math.min(e.clientX, innerWidth - m.offsetWidth - 6)}px`; m.style.top = `${Math.min(e.clientY, innerHeight - m.offsetHeight - 6)}px`; m.firstChild.focus();
  addEventListener('pointerdown', dis, true); addEventListener('keydown', tus, true);
}
/** Üretilen görseli bütün ekranı kaplayarak gösterir; ok tuşlarıyla diğerlerine geçilir. */
function tamEkran(g) {
  const l = [G.sonuc, G.gecmis?.liste || []].find((x) => x.includes(g)) || [g]; let i = l.indexOf(g); const resim = el('img', { alt: '' }), yazi = el('span', {});
  const goster = async (n) => { i = (n + l.length) % l.length; const x = l[i]; resim.src = x.resim; resim.alt = x.ad || 'Üretilen görsel'; yazi.textContent = [l.length > 1 && `${i + 1}/${l.length}`, x.ad, x.en && `${x.en}×${x.boy}`].filter(Boolean).join(' · '); const tam = await cagir('gorselTam', { yol: x.yol }).catch((e) => { bildir(e.message, true); }); if (tam && l[i] === x) resim.src = tam; };
  const kapat = () => { k.remove(); removeEventListener('keydown', tus); cagir('gorselTamEkran', { acik: false }).catch(() => {}); };
  const tus = (e) => { if (e.key === 'Escape') kapat(); else if (e.key === 'ArrowRight' && l.length > 1) goster(i + 1); else if (e.key === 'ArrowLeft' && l.length > 1) goster(i - 1); };
  const dugme = (s, ad, fn) => el('button', { sinif: 'simge', title: ad, 'aria-label': ad, onclick: (e) => { e.stopPropagation(); fn(); } }, simge(s));
  const k = el('div', { sinif: 'gtam', role: 'dialog', 'aria-modal': 'true', 'aria-label': 'Görsel, tam ekran', onclick: kapat, oncontextmenu: (e) => sagMenu(e, l[i]) }, resim, el('div', { sinif: 'gtamust' }, yazi, l.length > 1 && dugme('chevron-left', 'Önceki', () => goster(i - 1)), l.length > 1 && dugme('chevron-right', 'Sonraki', () => goster(i + 1)), dugme('save', 'Kaydet', () => kaydet(l[i])), dugme('close', 'Kapat', kapat)));
  document.body.append(k); addEventListener('keydown', tus); goster(i); k.querySelector('button:last-child').focus();
  cagir('gorselTamEkran', { acik: true }).catch(() => { /* olmazsa sayfanın tamamını kaplar */ });
}
const gorselKarti = (g) => el('figure', {}, el('img', { src: g.resim, title: 'Tam ekran için tıklayın, kaydetmek için sağ tıklayın', tabIndex: 0, role: 'button', onclick: () => tamEkran(g), onkeydown: (e) => { if (e.key === 'Enter') tamEkran(g); }, oncontextmenu: (e) => sagMenu(e, g), alt: g.tohum === undefined ? 'Üretilen görsel' : `Üretilen görsel, tohum ${g.tohum}` }), el('figcaption', {}, g.ad && el('b', { sinif: 'gad' }, g.ad), el('button', { sinif: 'dugme', onclick: () => cagir('gorselGoster', { yol: g.yol }) }, 'Klasörde göster'), g.tohum !== undefined && el('button', { sinif: 'dugme', title: 'Aynı kompozisyonu koruyup istemi değiştirmek için', onclick: () => { G.u.tohum = g.tohum; ciz(); } }, 'Tohumu kullan'), g.tohum !== undefined && el('small', { sinif: 'kucuk' }, `Tohum ${g.tohum}`), g.en && el('small', { sinif: 'kucuk' }, `${g.en}×${g.boy}`)));

/** Çeşitler: sayı ve elle liste ya da şablon dosyası. o: G.u (yerel) veya G.a (API). */
const cesitVar = (o) => o.dosyadan || Number(o.cesit) > 1;
function cesitCiz(o) {
  const { d } = G, sonuc = el('div', { sinif: 'sonuc' }), yazan = d.ceviri && d.ceviriHazir;
  const secili = (ad) => { if (ad) { d.istemSablonu = ad; G.onizle = null; setTimeout(ciz, 0); } };
  const kutu = el('div', { sinif: 'alan' }, el('label', { sinif: 'sira' }, el('input', { type: 'checkbox', checked: o.dosyadan, onchange: (e) => { o.dosyadan = e.target.checked; G.onizle = null; ciz(); } }), 'Çeşitleri şablon dosyasından al'), el('small', {}, 'İstemi bir kez yazarsınız; renk, duruş gibi listeler dosyadan gelir ve her birleşim ayrı görsel olur. İstemleri Python hazırlar.'));
  if (!o.dosyadan) return [Number(o.cesit) > 1 && alan('Çeşitler', el('textarea', { rows: Math.min(8, Number(o.cesit) + 1), value: o.cesitler, placeholder: 'sarı kedi\nsiyah kedi\nbenekli siyah kedi', oninput: (e) => { o.cesitler = e.target.value; } }), yazan ? 'Her satıra bir çeşit. Boş bırakırsanız yukarıdaki yazıdan alınır, eksik kalanları model yazar.' : 'Her satıra bir çeşit yazın; çeviri kapalı olduğu için model kendisi tamamlayamaz.'), kutu];
  return [kutu, el('div', { sinif: 'kutucuk' }, el('div', { sinif: 'gsatir' }, el('b', {}, d.istemSablonu || 'Şablon dosyası seçilmedi')),
    el('div', { sinif: 'sira', style: 'margin-top:8px' }, is('Dosya seç', async () => { secili(await cagir('istemSablonuSec')); }, { sonuc }), is('Örnek: çeşitler', async () => { secili(await cagir('istemSablonuOrnek', { ornek: 'cesit' })); }, { sonuc }), is('Örnek: duygular', async () => { secili(await cagir('istemSablonuOrnek', { ornek: 'duygu' })); }, { sonuc }),
      d.istemSablonu && is('Düzenle', () => cagir('istemSablonuAc'), { sonuc }), d.istemSablonu && is('İstemleri göster', async () => { G.onizle = null; G.onizle = await cagir('istemSablonuGoster', { konu: o.istem }); setTimeout(ciz, 0); }, { sonuc })), sonuc,
    G.onizle && el('ol', { sinif: 'gistemler' }, G.onizle.map((x) => el('li', {}, el('b', {}, x.ad), ` ${x.istem}`))),
    el('small', { sinif: 'kucuk' }, 'Örnek düğmesi dosyayı istediğiniz yere kaydedip açar. Değiştirip kaydettiğinizde yeni hali kullanılır.'))];
}
/** Üretim sürerken metin kutusu o an çizilen çeşidi gösterir; kullanıcının yazdığı istem G'de durur. */
function istemKutusu(o, oz, yardim) {
  const k = alan('Ne çizilsin?', el('textarea', { id: 'gistem', rows: 4, value: o.istem, ...oz, oninput: (e) => { o.istem = e.target.value; } }), yardim);
  k.id = 'gistemalan'; istemGoster(k); return k;
}
function istemGoster(k = document.getElementById('gistemalan')) {
  const c = (G.surer || G.d?.is) && G.ilerleme?.cesit; if (!k || !c) return;
  const t = k.querySelector('textarea');
  k.classList.add('gsuren'); t.readOnly = true; t.value = c.istem;
  k.querySelector('label').textContent = `Şu an çizilen (${c.no}/${c.toplam}): ${c.ad}`;
  k.querySelector('small').textContent = 'Sıradaki çeşide kendiliğinden geçilir. Başka sayfada çalışabilirsiniz. Bitince kendi yazdığınız istem geri gelir.';
}

/** Kullanıcının kendi belirlediği ölçü mü (elle, fotoğraf veya kayıtlı biçim)? */
const serbest = (oran) => oran === 'elle' || /^(foto|b):/.test(oran);
/** Seçili biçimin ölçüsü. o: G.u (yerel) veya G.a (API). */
function olcu(o = G.u, girdiler = o.girdiler) {
  const foto = o.oran.startsWith('foto:') && girdiler[Number(o.oran.slice(5))];
  if (foto) return [foto.en, foto.boy];
  if (o.oran === 'elle') return [Number(o.en), Number(o.boy)];
  const k = o.oran.startsWith('b:') && G.d.bicimler.find((b) => 'b:' + b.ad === o.oran);
  return k ? [k.en, k.boy] : (ORAN[o.oran] || ORAN['1:1']).slice(1);
}
const olcuUygun = (l) => l.every((v) => Number.isFinite(v) && v >= 16 && v <= 8192);
const OLCU_HATA = 'En ve boy 16 ile 8192 piksel arasında olmalı.';
const toplamGorsel = () => { const { u } = G; return Math.max(1, Number(u.adet) || 1) * (u.dosyadan ? G.onizle?.length || 1 : Math.max(1, Number(u.cesit) || 1)) * (u.sablon ? u.girdiler.reduce((t, g) => t + (g.bolge?.liste.length || 0), 0) : 1); };
const toplamYaz = () => { const k = document.getElementById('gtoplam'); if (k) k.textContent = toplamGorsel() > 1 ? `Toplam ${toplamGorsel()} görsel üretilecek.` : ''; };
/** Listeden seçilen veya elle yazılan sayı. */
function sayiSec(etiket, ad, hazir, enCok, yardim, u = G.u) {
  const yer = (u === G.a ? 'api-' : '') + ad, elle = G.elle?.[yer] || !hazir.includes(Number(u[ad]));
  return alan(etiket, el('div', { sinif: 'gelle' }, secenek(elle ? 'elle' : String(u[ad]), [...hazir.map((n) => [String(n), String(n)]), ['elle', 'Elle gir']], (v) => { G.elle = { ...G.elle, [yer]: v === 'elle' }; if (v !== 'elle') u[ad] = Number(v); ciz(); }),
    elle && say(u[ad], (v) => { u[ad] = Math.min(enCok, Math.max(1, Math.round(Number(v)) || 1)); toplamYaz(); }, { min: 1, max: enCok, 'aria-label': `${etiket}, elle` })), yardim);
}
/** Biçim listesi ve her zaman yazılabilen en × boy kutuları. m: API modeli; yerelde boştur. */
function bicimCiz(o = G.u, hazir = Object.entries(ORAN).map(([k, [ad, w, h]]) => [k, `${ad} (${w}×${h})`]), girdiler = o.girdiler, m = null) {
  const { d } = G;
  if ((o.oran.startsWith('foto:') && !girdiler[Number(o.oran.slice(5))]) || (o.oran.startsWith('b:') && !d.bicimler.some((b) => 'b:' + b.ad === o.oran))) o.oran = hazir[0][0];
  const sonuc = el('div', { sinif: 'sonuc' }), kendi = d.bicimler.find((b) => 'b:' + b.ad === o.oran), yazdir = async (liste) => { await cagir('gorselBicimler', { liste }); d.bicimler = liste; };
  // API'de hazır oran seçiliyken pikseli servis belirler; kutular boş durur.
  const [en, boy] = m && !serbest(o.oran) ? ['', ''] : olcu(o, girdiler), bilgi = el('small', {}), ek = el('div', { hidden: o.oran !== 'elle' }), sigdir = m && el('div', { hidden: !serbest(o.oran), style: 'margin-top:6px' });
  const liste = secenek(o.oran, [...hazir, ...girdiler.map((g, i) => ['foto:' + i, `${girdiler.length > 1 ? `${i + 1}. fotoğrafla` : 'Fotoğrafla'} aynı (${g.en}×${g.boy})`]), ...d.bicimler.map((b) => ['b:' + b.ad, `${b.ad} (${b.en}×${b.boy})`]), ['elle', 'Kendi ölçüm']], (v) => { if (v === 'elle') [o.en, o.boy] = [en || 1024, boy || 1024]; o.oran = v; ciz(); });
  const acikla = async () => {
    const l = olcu(o, girdiler);
    if (!serbest(o.oran)) { bilgi.textContent = m ? 'Kendi ölçünüz için en ve boyu yazın, örneğin 230 × 500.' : 'İstediğiniz ölçüyü yazabilirsiniz, örneğin 230 × 500.'; return; }
    if (!olcuUygun(l)) { bilgi.textContent = OLCU_HATA; return; }
    if (!m) { bilgi.textContent = `Dosya tam ${l[0]}×${l[1]} kaydedilir. Çok büyük ölçüler küçük çizilip büyütülür.`; return; }
    const y = await cagir('gorselOlcuBilgi', { model: m.id, en: l[0], boy: l[1], tam: o.tam }).catch((e) => ({ yazi: e.message }));
    if (olcu(o, girdiler).join() === l.join()) bilgi.textContent = y.yazi;
  };
  let bekle; const kutu = (ad, deger, etiket) => say(deger, () => {
    // Sayfa yeniden çizilmez; yazarken odak ve düğme tıklaması kaybolmaz.
    [o.en, o.boy] = [kenar[0].value, kenar[1].value]; o.oran = liste.value = 'elle'; ek.hidden = false; if (sigdir) sigdir.hidden = false; clearTimeout(bekle); bekle = setTimeout(acikla, 250);
  }, { min: 16, max: 8192, placeholder: ad, 'aria-label': etiket });
  const kenar = [kutu('en', en, 'En, piksel'), kutu('boy', boy, 'Boy, piksel')];
  ek.append(el('div', { sinif: 'sira', style: 'margin-top:6px' }, el('input', { type: 'text', value: o.bicimAd, placeholder: 'Biçime ad verin', 'aria-label': 'Biçimin adı', oninput: (e) => { o.bicimAd = e.target.value; } }), is('Listeye ekle', async () => {
    if (!olcuUygun(olcu(o, girdiler))) throw new Error(OLCU_HATA);
    const ad = o.bicimAd.trim() || `${o.en}×${o.boy}`; await yazdir([...d.bicimler.filter((b) => b.ad !== ad), { ad, en: Number(o.en), boy: Number(o.boy) }]); o.oran = 'b:' + ad; o.bicimAd = ''; setTimeout(ciz, 0); }, { sonuc })), sonuc);
  if (sigdir) sigdir.append(secenek(o.tam ? 'tam' : 'kirp', [['kirp', 'Alanı doldur, taşanı kes'], ['tam', 'Tamamı görünsün, boşluğu doldur']], (v) => { o.tam = v === 'tam'; acikla(); }, { 'aria-label': 'Oran tutmazsa' }));
  acikla();
  return [alan('Biçim', liste, o.sablon ? 'Bölgeler kendi ölçüsünde üretilir; bu seçim kullanılmaz.' : ''),
    !o.sablon && el('div', { sinif: 'alan' }, el('span', { sinif: 'etiket' }, 'En × boy (piksel)'), el('div', { sinif: 'gelle' }, kenar[0], '×', kenar[1]), sigdir, ek, bilgi),
    kendi && el('div', { sinif: 'alan' }, el('button', { sinif: 'gbag', onclick: async () => { await yazdir(d.bicimler.filter((b) => b !== kendi)); o.oran = hazir[0][0]; ciz(); } }, `"${kendi.ad}" biçimini listeden sil`))];
}

/** Şablon ve referans görselleri: çoklu ekleme, bölme, eğitime aktarma. */
function girdiCiz(m) {
  const { u, d } = G, l = u.girdiler, sonuc = el('div', { sinif: 'sonuc' }), parcaSonuc = el('div', { sinif: 'sonuc' }), flux = m.aile === 'flux';
  const bol = async () => { for (const g of l) g.bolge ||= { ...(await cagir('gorselBolgeBul', { yol: g.yol })), satir: 2, sutun: 2 }; u.sablon = true; };
  const ekle = async () => { const r = await cagir('gorselGirdilerSec'); if (!r) return; const iyi = r.filter((x) => !x.hata && !l.some((y) => y.yol === x.yol)); l.push(...iyi); if (u.sablon) await bol(); setTimeout(ciz, 0); return r.some((x) => x.hata) ? 'Bazı dosyalar açılamadığı için eklenmedi.' : undefined; };
  const egitim = d.modeller.find((x) => x.egitimde && x.aile === m.aile), egitOlur = l.length >= 5 && egitim && d.kart.kur !== 'cpu' && !d.islemci;
  return [el('div', { sinif: 'alan' }, el('span', { sinif: 'etiket' }, flux ? 'Şablon veya düzenlenecek görseller' : 'Başlangıç görseli'),
    l.length > 0 && el('div', { sinif: 'gkucukler' }, l.map((g, i) => el('div', {}, el('img', { src: g.resim, alt: g.ad, title: `${g.ad} (${g.en}×${g.boy})`, sinif: 'gkucuk' }), l.length > 1 && el('span', {}, String(i + 1)), el('button', { sinif: 'simge', title: 'Çıkar', 'aria-label': `${g.ad} görselini çıkar`, onclick: () => { l.splice(i, 1); if (!l.length) u.sablon = false; if (u.oran.startsWith('foto:')) u.oran = '1:1'; ciz(); } }, simge('close'))))),
    el('div', { sinif: 'sira' }, is('Görsel ekle', ekle, { sonuc, surerken: 'Ekleniyor…' }), l.length > 0 && !u.sablon && is('Asset şablonu olarak böl', async () => { await bol(); setTimeout(ciz, 0); }, { sonuc, surerken: 'Bölgeler aranıyor…' }), u.sablon && el('button', { sinif: 'dugme', onclick: () => { u.sablon = false; for (const g of l) g.bolge = null; ciz(); } }, 'Bölmekten vazgeç')), sonuc,
    el('small', {}, !l.length ? 'İsteğe bağlı, birden çok seçilebilir. Değişikliği yukarıya yazın.' : u.sablon ? 'Her bölge için aynı en, boy ve büyüklükte yeni görsel üretilir.' : !flux ? (l.length > 1 ? 'SDXL yalnızca ilk görselin üzerinden çizer.' : 'Yeni görsel bunun üzerinden çizilir.')
      : l.length <= 4 ? 'Model bu görsellere bakarak çizer; bu sayı için eğitim gerekmez. "Böl" derseniz içindeki her nesne ayrı üretilir.' : `FLUX.2 klein aynı anda en çok 4 görsele bakar; ilk 4 görsel kullanılır. Hepsini öğretmek için model eğitebilirsiniz.`)),
    !u.sablon && egitOlur && el('div', { sinif: 'alan' }, el('button', { sinif: 'dugme', onclick: () => { G.e.resimler = [...G.e.resimler, ...l.filter((g) => !G.e.resimler.some((y) => y.yol === g.yol)).map((g) => ({ ...g, bolge: undefined }))]; G.e.model = egitim.id; G.e.oto = true; G.sekme = 'egit'; ciz(); } }, `Bu ${l.length} görselle model eğit`), el('small', {}, 'Eğitim hemen başlamaz; ayarlar görsel sayısına göre hazırlanır.')),
    ...(u.sablon ? l.map((g, i) => g.bolge && sablonCiz(g.bolge, l.length > 1 ? `Şablon ${i + 1}: ` : '')) : []),
    u.sablon && el('div', { sinif: 'alan' }, el('label', { sinif: 'sira' }, el('input', { type: 'checkbox', checked: u.otur, onchange: (e) => { u.otur = e.target.checked; } }), 'Yeni nesneyi eskisinin yerine ve büyüklüğüne oturt'), el('div', { sinif: 'sira', style: 'margin-top:8px' }, is('Bölgeleri olduğu gibi ayrı PNG kaydet', async () => {
      const r = await cagir('gorselBolgeKaydet', { girdiler: l.map((g) => ({ yol: g.yol, bolgeler: g.bolge?.liste || [] })), saydam: u.saydam }); G.sonuc = r.gorseller; G.gonderilen = ''; G.uyari = r.uyari; setTimeout(() => { ciz(); document.getElementById('gsonuc').scrollIntoView({ block: 'nearest' }); }, 0); }, { sonuc: parcaSonuc, surerken: 'Kaydediliyor…' })), parcaSonuc, el('small', {}, 'Yeniden üretmez; şablondaki çizimleri keser.'))];
}
/** Bölgeler görselin üzerinde numaralı kutulardır; sürükleyerek yeni kutu çizilir. */
function sablonCiz(t, on) {
  const yuz = (v, b) => `${(100 * v) / b}%`, kutuStil = (b) => `left:${yuz(b.x, t.en)};top:${yuz(b.y, t.boy)};width:${yuz(b.en, t.en)};height:${yuz(b.boy, t.boy)}`;
  const tuval = el('div', { sinif: 'gtuval' }, el('img', { src: t.resim, alt: 'Şablon', draggable: false }), t.liste.map((b, i) => el('div', { sinif: 'gkutu', style: kutuStil(b) }, el('span', {}, String(i + 1)))));
  tuval.onpointerdown = (e) => {
    if (e.button) return;
    e.preventDefault(); tuval.setPointerCapture(e.pointerId);
    const r = tuval.getBoundingClientRect(), nokta = (o) => [Math.min(1, Math.max(0, (o.clientX - r.left) / r.width)) * t.en, Math.min(1, Math.max(0, (o.clientY - r.top) / r.height)) * t.boy], [x0, y0] = nokta(e), yeni = el('div', { sinif: 'gkutu yeni' });
    let b = null; tuval.append(yeni);
    tuval.onpointermove = (o) => { const [x, y] = nokta(o); b = { x: Math.round(Math.min(x, x0)), y: Math.round(Math.min(y, y0)), en: Math.round(Math.abs(x - x0)), boy: Math.round(Math.abs(y - y0)) }; yeni.style.cssText = kutuStil(b); };
    tuval.onpointerup = tuval.onpointercancel = () => { tuval.onpointermove = null; if (b && b.en >= 8 && b.boy >= 8 && t.liste.length < 60) t.liste.push(b); ciz(); };
  };
  const izgara = () => { const s = Math.min(12, Math.max(1, Math.round(t.satir) || 1)), k = Math.min(12, Math.max(1, Math.round(t.sutun) || 1)), en = Math.floor(t.en / k), boy = Math.floor(t.boy / s); t.liste = Array.from({ length: Math.min(60, s * k) }, (_, i) => ({ x: (i % k) * en, y: Math.floor(i / k) * boy, en, boy })); ciz(); };
  return el('div', { sinif: 'kutucuk gsablon' }, el('div', { sinif: 'gsatir' }, el('b', {}, on + (t.liste.length ? `${t.liste.length} bölge` : 'bölge yok'))),
    !t.liste.length && el('p', { sinif: 'uyari' }, t.duz ? 'Nesne bulunamadı. Aşağıdan ızgaraya bölün veya görselin üzerinde sürükleyerek kutu çizin.' : 'Arka plan tek renk olmadığı için nesneler kendiliğinden ayrılamadı. Izgaraya bölün veya görselin üzerinde sürükleyerek kutu çizin.'),
    tuval, el('small', { sinif: 'kucuk' }, 'Yeni bölge için görselin üzerinde sürükleyin.'),
    el('div', { sinif: 'gelle' }, 'Izgara', say(t.satir, (v) => { t.satir = v; }, { min: 1, max: 12, 'aria-label': 'Satır' }), '×', say(t.sutun, (v) => { t.sutun = v; }, { min: 1, max: 12, 'aria-label': 'Sütun' }), el('button', { sinif: 'dugme', onclick: izgara }, 'Izgaraya böl'), t.liste.length > 0 && el('button', { sinif: 'dugme', onclick: () => { t.liste = []; ciz(); } }, 'Hepsini sil')),
    t.liste.map((b, i) => el('div', { sinif: 'gbolge' }, el('span', { sinif: 'kucuk' }, `${i + 1}. ${b.en}×${b.boy}`), el('input', { type: 'text', value: b.metin || '', 'aria-label': `${i + 1}. bölgede ne olsun`, placeholder: 'Bu bölgeye özel istek (boşsa yukarıdaki yazı geçerli)', oninput: (e) => { b.metin = e.target.value; } }), el('button', { sinif: 'simge', title: 'Bölgeyi çıkar', 'aria-label': `${i + 1}. bölgeyi çıkar`, onclick: () => { t.liste.splice(i, 1); ciz(); } }, simge('close')))));
}
function uretCiz() {
  const { d, u } = G, l = d.modeller.filter((m) => m.var);
  if (!l.some((m) => m.id === u.model)) { u.model = (l.find((m) => m.id === 'flux') || l[0]).id; u.olumsuz = null; }
  const m = l.find((x) => x.id === u.model), loralar = d.loralar.filter((x) => x.aile === m.aile), lora = loralar.find((x) => x.ad === u.lora);
  if (!lora) u.lora = '';
  const baslat = () => gorselIs('uret', async () => {
    const [en, boy] = olcu(); if (!olcuUygun([en, boy])) throw new Error(OLCU_HATA);
    if (u.sablon && !u.girdiler.some((g) => g.bolge?.liste.length)) throw new Error('Şablonda bölge yok. Bölge ekleyin veya bölmekten vazgeçin.');
    G.sonuc = []; G.gonderilen = G.uyari = ''; ciz();
    const r = await cagir('gorselUret', { model: m.id, istem: u.istem, olumsuz: u.olumsuz ?? m.olumsuz ?? '', en, boy, adet: u.adet, cesit: u.cesit, cesitler: Number(u.cesit) > 1 ? u.cesitler.split('\n') : [], dosyadan: u.dosyadan, girdiler: u.girdiler.map((g) => ({ yol: g.yol, bolgeler: (u.sablon && g.bolge?.liste) || [] })), otur: u.otur, saydam: u.saydam, adim: u.adim, cfg: u.cfg, tohum: u.tohum, lora: lora ? [{ ad: lora.ad, guc: u.guc }] : [], degisim: u.degisim });
    G.sonuc = r.gorseller; G.gonderilen = r.istem; G.uyari = r.uyari; if (G.gecmis) setTimeout(() => gecmisGetir(0), 0);
  });
  const ceviriNot = !d.ceviri ? 'Çeviri kapalı: istem yazdığınız gibi gider. SDXL Türkçeyi iyi anlamaz.' : d.ceviriHazir ? 'Türkçe yazabilirsiniz; İngilizceye çevrilip modele gönderilir. Tırnak içindeki yazılar aynen kalır.' : 'Çeviri çalışmıyor: Model ve API bölümünde ek işler için anahtar yok. İngilizce yazın.';
  return [
    alan('Model', secenek(u.model, l.map((x) => [x.id, x.ad]), (v) => { u.model = v; u.olumsuz = null; u.adim = u.cfg = ''; ciz(); }), m.aciklama),
    istemKutusu(u, { placeholder: m.aile === 'flux' && u.girdiler.length ? 'ör. Arka planı karlı bir dağ yap, kişiyi değiştirme' : 'ör. Sisli bir sabahta Uzungöl, ahşap evler, yumuşak ışık' }, ceviriNot),
    el('div', { sinif: 'alan' }, el('label', { sinif: 'sira' }, el('input', { type: 'checkbox', checked: d.ceviri, onchange: async (e) => { await cagir('gorselCeviri', { acik: e.target.checked }); gorselTazele(); } }), 'İstemi İngilizceye çevir')),
    loralar.length > 0 && alan('Eğitilmiş modelim', secenek(u.lora, [['', 'Kullanma'], ...loralar.map((x) => [x.ad, x.baslik])], (v) => { u.lora = v; ciz(); }), lora ? `"${lora.tetik}" sözcüğü isteme kendiliğinden eklenir.` : ''),
    lora && alan(`Etkisi: ${u.guc}`, el('input', { type: 'range', min: 0.2, max: 1.4, step: 0.1, value: u.guc, oninput: (e) => { u.guc = Number(e.target.value); e.target.closest('.alan').querySelector('label').textContent = `Etkisi: ${u.guc}`; } }), 'Sonuç eğitim görsellerine fazla benziyorsa düşürün.'),
    el('div', { sinif: 'gikili' }, bicimCiz(), sayiSec(cesitVar(u) || u.sablon ? 'Her birinden kaç görsel' : 'Kaç görsel', 'adet', [1, 2, 4, 8], 100), !u.dosyadan && sayiSec('Çeşit', 'cesit', [1, 2, 3, 4, 6, 8], 50, 'Aynı konunun farklı çeşitleri; her biri ayrı görsel olur.')),
    ...cesitCiz(u),
    ...girdiCiz(m),
    u.girdiler.length > 0 && m.aile === 'sdxl' && alan('Ne kadar değişsin (0,05 - 1)', say(u.degisim, (v) => { u.degisim = v; }, { min: 0.05, max: 1, step: 0.05 })),
    el('details', { sinif: 'ekadres', open: G.gelismis, ontoggle: (e) => { G.gelismis = e.target.open; } }, el('summary', {}, 'Gelişmiş ayarlar'),
      m.cfg !== 1 && alan('Olmasın istenenler', el('input', { type: 'text', value: u.olumsuz ?? m.olumsuz ?? '', oninput: (e) => { u.olumsuz = e.target.value; } })),
      el('div', { sinif: 'gikili' }, alan('Adım', say(u.adim, (v) => { u.adim = v; }, { min: 1, max: 100, placeholder: m.adim }), `Boş bırakın: modelin önerdiği ${m.adim} adım kullanılır. Daha azı bulanık sonuç verir.`), m.cfg !== 1 && alan('İsteme bağlılık (CFG)', say(u.cfg, (v) => { u.cfg = v; }, { min: 1, max: 20, step: 0.5, placeholder: m.cfg }))),
      alan('Tohum', say(u.tohum, (v) => { u.tohum = v; }, { min: 0, placeholder: 'Boş: her seferinde farklı' }), 'Aynı tohum ve ayarlar aynı görseli verir.')),
    el('div', { sinif: 'alan' }, el('label', { sinif: 'sira' }, el('input', { type: 'checkbox', checked: u.saydam, onchange: (e) => { u.saydam = e.target.checked; } }), 'Arka planı saydam yap (PNG)'), el('small', {}, 'Tek renk arka plan silinir. Oyun ve sunum görselleri için uygundur.')),
    el('p', { id: 'gtoplam', sinif: 'kucuk' }, toplamGorsel() > 1 ? `Toplam ${toplamGorsel()} görsel üretilecek.` : ''),
    !(G.surer || d.is) && el('button', { sinif: 'dugme ana', onclick: baslat }, 'Üret'), surenKutu(), hataKutu('uret'),
    G.gonderilen && G.gonderilen !== u.istem.trim() && el('p', { sinif: 'kucuk', style: 'white-space:pre-wrap' }, `Modele giden istem: ${G.gonderilen}`),
    G.uyari && el('p', { sinif: 'uyari' }, G.uyari),
    el('div', { id: 'gsonuc', sinif: 'gsonuc' }, G.sonuc.map(gorselKarti)),
    el('div', { sinif: 'sira', style: 'margin-top:22px' }, el('h2', { style: 'margin:0' }, 'Önceki görseller'), el('button', { sinif: 'dugme', onclick: () => { if (G.gecmis) { G.gecmis = null; ciz(); } else gecmisGetir(0); } }, G.gecmis ? 'Gizle' : 'Göster')),
    G.gecmis && (G.gecmis.liste.length ? el('div', { sinif: 'gsonuc ggecmis' }, G.gecmis.liste.map(gorselKarti)) : el('p', { sinif: 'kucuk' }, '1.9.0 ve sonrasında ürettiğiniz görseller burada listelenir.')),
    G.gecmis && G.gecmis.sonraki < G.gecmis.toplam && el('button', { sinif: 'dugme', style: 'margin-top:10px', onclick: () => gecmisGetir(G.gecmis.sonraki) }, 'Daha fazla')];
}

// ------------------------------------------------------------------ eğit
/** Görsel sayısına ve ekran kartına göre başlangıç ayarları. FLUX.2 klein için BFL'nin eğitim kılavuzundaki aralık: 1500-3000 adım, öğrenme hızı en çok 1e-4, önce 512 boyut. */
function egitimOner(sayi, vram) {
  return { adim: sayi < 10 ? 1000 : Math.min(3000, Math.max(1500, Math.round(sayi) * 100)), rank: sayi < 15 || (vram && vram < 12) ? 8 : sayi < 40 ? 16 : 32, hiz: 0.0001, boyut: vram >= 24 ? 1024 : vram >= 16 ? 768 : 512 };
}
function egitCiz() {
  const { d, e } = G, l = d.modeller.filter((m) => m.egitimde), islemci = d.islemci || d.kart.kur === 'cpu';
  const bas = [el('p', { sinif: 'alt' }, 'Bir kişiyi, ürünü veya çizim tarzını kendi görsellerinizle modele öğretin. Temel model değişmez; yanına küçük bir ek model (LoRA) eğitilir ve Üret bölümünde seçilir.')];
  if (islemci) return [...bas, el('p', { sinif: 'uyari' }, 'Eğitim için desteklenen bir ekran kartı gerekir. Bu bilgisayarda bulunamadı.')];
  if (!l.some((m) => m.id === e.model)) e.model = (l.find((m) => m.var) || l[0]).id;
  const m = l.find((x) => x.id === e.model), az = d.kart.vram > 0 && d.kart.vram < m.egitimVram, dusuk = e.dusukBellek ?? az, mesgul = !!(G.surer || d.is), sonuc = el('div', { sinif: 'sonuc' });
  const temel = alan('Temel model', secenek(e.model, l.map((x) => [x.id, x.ad + (x.var ? '' : ` (${gb(x.eksik)} indirilecek)`)]), (v) => { e.model = v; ciz(); }), m.id === 'flux-base' ? 'Eğitilen model, hızlı FLUX.2 klein ile de kullanılabilir.' : 'Eğitilen model yalnızca SDXL ile çalışır.');
  const uyari = az && el('p', { sinif: 'uyari' }, `Bu eğitim için ${m.egitimVram} GB ekran kartı belleği önerilir; sizde ${d.kart.vram} GB var. Bellek yetmeyebilir. 512 boyutuyla deneyin.`);
  const ram = d.bellek < 24 && el('p', { sinif: 'uyari' }, `Eğitimde modelin bir kopyası bilgisayar belleğinde durur; 32 GB önerilir, sizde ${d.bellek} GB var. Başlamadan önce diğer programları kapatın.`);
  if (!m.var) return [...bas, temel, uyari, ram, !mesgul && el('button', { sinif: 'dugme ana', onclick: () => gorselIs('kur', () => cagir('gorselKur', { model: m.id })) }, `${m.ad} modelini indir`), surenKutu(), hataKutu('kur')];
  const izgara = el('div', { sinif: 'gizgara' }, e.resimler.map((r) => el('div', {}, r.hata ? el('div', { sinif: 'gbozuk kotu' }, 'Açılamadı') : el('img', { src: r.resim, alt: r.ad }), !r.hata && el('textarea', { rows: 3, value: r.aciklama || '', 'aria-label': `${r.ad} açıklaması`, placeholder: 'Açıklama (isteğe bağlı)', oninput: (x) => { r.aciklama = x.target.value; } }),
    el('div', { sinif: 'gsatir' }, el('small', { sinif: 'kucuk' + (r.en * r.boy < e.boyut * e.boyut * 0.5 ? ' uyari' : '') }, r.hata ? r.ad : `${r.en}×${r.boy}${r.en * r.boy < e.boyut * e.boyut * 0.5 ? ', küçük' : ''}`), el('button', { sinif: 'simge', title: 'Çıkar', 'aria-label': `${r.ad} görselini çıkar`, onclick: () => { e.resimler = e.resimler.filter((x) => x !== r); ciz(); } }, simge('close'))))));
  const iyi = e.resimler.filter((r) => !r.hata), oneri = egitimOner(iyi.length, d.kart.vram), elle = () => { e.oto = false; };
  if (e.oto && iyi.length) Object.assign(e, oneri);
  return [...bas, temel, uyari, ram,
    el('div', { sinif: 'gikili' }, alan('Modelin adı', el('input', { type: 'text', value: e.ad, placeholder: 'ör. Köy evi tarzı', oninput: (x) => { e.ad = x.target.value; } })), alan('Tetik sözcüğü', el('input', { type: 'text', value: e.tetik, placeholder: 'ör. koyevix', oninput: (x) => { e.tetik = x.target.value; } }), 'Başka anlamı olmayan, Türkçe harf içermeyen bir sözcük.')),
    el('h2', {}, `Görseller${iyi.length ? ` (${iyi.length})` : ''}`), el('p', { sinif: 'alt' }, '15-30 net görsel ekleyin; açı, ışık ve arka plan değişsin. Başkasının fotoğrafını veya eserini kullanacaksanız iznini alın.'),
    el('div', { sinif: 'sira', style: 'margin-bottom:10px' }, is('Görsel ekle', async () => { const r = await cagir('egitimResimSec'); if (r) { e.resimler = [...e.resimler, ...r.filter((x) => !e.resimler.some((y) => y.yol === x.yol))]; setTimeout(ciz, 0); } }, { sonuc, surerken: 'Ekleniyor…' }),
      iyi.length > 0 && !mesgul && el('button', { sinif: 'dugme', disabled: !d.gozHazir, title: d.gozHazir ? 'Görseller, ek işler için seçtiğiniz modele gönderilir' : 'Model ve API > Ek işler bölümünde görsel anlama modeli yok', onclick: () => gorselIs('egit', async () => { const r = await cagir('egitimAcikla', { yollar: iyi.map((x) => x.yol), tetik: e.tetik }); if (r) for (const x of e.resimler) if (r[x.yol]) x.aciklama = r[x.yol]; }) }, 'Açıklamaları yapay zekâ yazsın'),
      e.resimler.length > 0 && el('button', { sinif: 'dugme', onclick: () => { e.resimler = []; ciz(); } }, 'Hepsini çıkar')), sonuc, izgara,
    el('h2', {}, 'Eğitim ayarları'),
    iyi.length > 0 && (e.oto ? el('p', { sinif: 'alt' }, `Ayarlar ${iyi.length} görsele ve ekran kartınıza göre seçildi: ${e.adim} adım, ${e.boyut} boyut, rank ${e.rank}. Görsel ekleyip çıkardıkça yenilenir.${iyi.length < 5 ? ' Eğitim için en az 5 görsel gerekir; daha azını Üret bölümünde doğrudan ekleyin.' : iyi.length < 15 ? ' 15 ve üzeri görsel daha güvenilir sonuç verir.' : ''}`)
      : el('p', { sinif: 'alt' }, 'Ayarları elle değiştirdiniz. ', el('button', { sinif: 'gbag', onclick: () => { e.oto = true; ciz(); } }, `${iyi.length} görsele göre yeniden ayarla`))),
    el('div', { sinif: 'gikili' }, alan('Boyut', secenek(String(e.boyut), [['512', '512 (hızlı, az bellek)'], ['768', '768 (dengeli)'], ['1024', '1024 (ayrıntılı)']], (v) => { elle(); e.boyut = Number(v); ciz(); })), alan('Süre', secenek([600, 1500, 2500].includes(Number(e.adim)) ? String(e.adim) : 'ozel', [['600', 'Deneme (600 adım)'], ['1500', 'Normal (1500 adım)'], ['2500', 'Uzun (2500 adım)'], ['ozel', 'Elle']], (v) => { elle(); e.adim = v === 'ozel' ? 1200 : Number(v); if (v === 'ozel') G.egitGelismis = true; ciz(); }), 'Kalan süre, eğitim başlayınca bilgisayarınızın hızına göre yazılır.')),
    el('div', { sinif: 'alan' }, el('label', { sinif: 'sira' }, el('input', { type: 'checkbox', checked: dusuk, onchange: (x) => { e.dusukBellek = x.target.checked; } }), 'Düşük bellek (yavaş, daha az ekran kartı belleği kullanır)')),
    el('details', { sinif: 'ekadres', open: G.egitGelismis, ontoggle: (x) => { G.egitGelismis = x.target.open; } }, el('summary', {}, 'Gelişmiş ayarlar'), el('div', { sinif: 'gikili' }, alan('Adım', say(e.adim, (v) => { elle(); e.adim = v; }, { min: 50, max: 10000, step: 50 })), alan('Rank', say(e.rank, (v) => { elle(); e.rank = v; }, { min: 1, max: 128 }), 'Yüksek değer daha çok ayrıntı, daha büyük dosya.')), alan('Öğrenme hızı', say(e.hiz, (v) => { elle(); e.hiz = v; }, { min: 0.0000001, max: 0.01, step: 0.0001 }), 'Sonuç bozuksa düşürün, benzemiyorsa adımı artırın.')),
    !mesgul && el('button', { sinif: 'dugme ana', onclick: () => gorselIs('egit', async () => {
      const r = await cagir('egitimBaslat', { model: m.id, ad: e.ad, tetik: e.tetik, boyut: e.boyut, adim: e.adim, rank: e.rank, hiz: e.hiz, dusukBellek: dusuk, resimler: iyi.map((x) => ({ yol: x.yol, aciklama: x.aciklama || '' })) });
      const hizli = G.d.modeller.find((x) => x.aile === r.aile && x.var && x.id === 'flux') || m;
      Object.assign(G.u, { model: hizli.id, lora: r.ad, guc: 1, adim: '', cfg: '', olumsuz: null }); Object.assign(e, { ad: '', tetik: '', resimler: [], oto: true }); G.sekme = 'uret';
    }) }, 'Eğitimi başlat'), surenKutu(), hataKutu('egit')];
}
