'use strict';
/* global vs, el, simge, markdown, gorselCiz, depoCiz, masaustuCiz, masaustuGeldi, antigravityCiz, antigravityGeldi, telefonCiz */
let D = null, bolum = 'model', acik = null, taslak = null, ekleme = false, sartlar = null, paketler = null, arama = '';
const bekleyen = new Map(); let no = 0;
const cagir = (ad, veri) => new Promise((coz, at) => { bekleyen.set(++no, { coz, at }); vs.postMessage({ t: 'cagir', no, ad, veri }); });
const dinle = {};
const kok = document.getElementById('kok'), nav = el('nav'), ana = el('main');
kok.append(nav, ana);

let yerGor = null;
const yazilar = {};
const BOLUM = { model: ['key', 'Model ve API'], modeller: ['add', 'Model ekle'], gorsel: ['device-camera', 'Görsel modeli'], telefon: ['device-mobile', 'Telefon (P2P)'], depo: ['github', 'GitHub ve depolar'], skiller: ['extensions', "Skill'ler"], antigravity: ['hubot', 'Antigravity (MCP)'], masaustu: ['plug', 'Claude Desktop'], belgeler: ['library', 'Belgeler (RAG)'], ajan: ['settings', 'Ajan ve görünüm'], kilavuz: ['book', 'Kılavuz'], guncelleme: ['history', 'Güncelleme notları'] };

/** Düğme: iş sürerken kapanır, hatayı yanındaki satıra yazar. */
function is(ad, fn, { sinif = '', sonuc, surerken } = {}) {
  const b = el('button', { sinif: 'dugme ' + sinif, onclick: async () => {
    b.disabled = true; if (surerken) b.textContent = surerken;
    if (sonuc) { sonuc.className = 'sonuc'; sonuc.textContent = ''; }
    try { const r = await fn(); if (sonuc && typeof r === 'string') { sonuc.classList.add('tamam'); sonuc.textContent = r; } } catch (e) { const s = sonuc?.isConnected ? sonuc : hata; s.className = 'sonuc kotu'; s.textContent = e.message; }
    b.disabled = false; b.textContent = ad;
  } }, ad);
  return b;
}
const hata = el('div', { sinif: 'sonuc', role: 'alert' });
const alan = (etiket, girdi, yardim) => { const g = girdi.matches('input, select, textarea') ? girdi : girdi.querySelector('input, select, textarea'); g.id ||= 'a' + ++no; return el('div', { sinif: 'alan' }, el('label', { htmlFor: g.id }, etiket), girdi, yardim && el('small', {}, yardim)); };
const secenek = (deger, l, fn, oz) => { const s = el('select', { ...oz, onchange: () => fn(s.value) }, l.map(([v, t]) => el('option', { value: v }, t))); s.value = deger; return s; };
const metin = (deger, fn, oz) => { const g = el('input', { type: 'text', value: deger ?? '', ...oz, onchange: () => fn(g.value) }); return g; };
const yaz = (ad, veri) => cagir(ad, veri).catch((e) => { hata.className = 'sonuc kotu'; hata.textContent = e.message; });

function ciz() {
  if (!D) return;
  nav.replaceChildren(el('button', { sinif: 'geri', onclick: () => cagir('geri') }, simge('arrow-left'), 'Ajan ekranı'), ...Object.entries(BOLUM).map(([k, [s, t]]) => el('button', { 'aria-current': k === bolum ? 'page' : null, onclick: () => { bolum = k; acik = taslak = sartlar = null; ekleme = false; ciz(); } }, simge(s), t)), el('small', {}, `NogAi Studio ${D.surum}`));
  hata.textContent = '';
  ana.replaceChildren(hata, ...{ model: modelCiz, modeller: modellerCiz, skiller: skillerCiz, belgeler: belgelerCiz, ajan: ajanCiz, kilavuz: () => yaziCiz('kilavuz'), guncelleme: () => yaziCiz('guncelleme'), gorsel: () => gorselCiz(), depo: () => depoCiz(), antigravity: () => antigravityCiz(), masaustu: () => masaustuCiz(), telefon: () => telefonCiz() }[bolum]().flat(2).filter(Boolean));
}

// ------------------------------------------------------------------ model ve API
/** OmniRoute uygulamayla gelmez; kurulum ve seçim uyarısı. */
function omniCiz() {
  return el('div', { sinif: 'kutucuk' }, el('b', {}, 'Birden çok API anahtarını tek adresten kullanın'),
    el('p', {}, 'OmniRoute ücretsiz ve açık kaynak bir geçit programıdır; birinin kotası dolunca öbürüne geçer. NogAi ile gelmez, kendiniz kurarsınız (yaklaşık 3 GB, Node.js 22.22 veya 24 gerekir):'),
    el('p', {}, el('code', {}, 'npm install -g omniroute'), ' ve sonra ', el('code', {}, 'omniroute')),
    el('p', {}, 'Açılan panelde (localhost:20128) sağlayıcılarınızı API anahtarıyla bağlayın, sonra aşağıdan Listeyi getir düğmesine basın. Anahtar alanını yalnızca panelde anahtar zorunluysa doldurun.'),
    el('p', {}, 'İstekleriniz bağladığınız sağlayıcıya gider. NogAi, OmniRoute’un anahtarsız ve resmî olmayan yollarını listeye almaz: bunlar yazdıklarınızı tanımadığınız sunuculara gönderebilir, sohbet aboneliğini veya çerezi kullananlar hesabınızı kapattırabilir.'));
}
function modelCiz() {
  const s = D.saglayicilar.find((x) => x.id === D.saglayici), sonuc = el('div', { sinif: 'sonuc' });
  const anahtar = el('input', { type: 'password', autocomplete: 'off', placeholder: s.anahtarVar ? 'Kayıtlı. Değiştirmek için yenisini yapıştırın' : 'API anahtarınızı yapıştırın' });
  const kaydet = async () => { if (!anahtar.value.trim()) throw new Error('Anahtar alanı boş.'); const d = anahtar.value; anahtar.value = ''; await cagir('saglayiciYaz', { id: s.id, anahtar: d }); };
  anahtar.addEventListener('keydown', (e) => e.key === 'Enter' && kaydet().catch(() => {}));
  const model = s.modeller.length ? secenek(s.model, [...new Set(['otomatik', s.model, ...D.eklenen.filter((x) => x.ozel && x.saglayici === s.id).map((x) => 'ozel/' + x.ozel), ...s.modeller])].filter(Boolean).map((m) => [m, m === 'otomatik' ? 'Otomatik (işe göre)' : m]), (v) => yaz('saglayiciYaz', { id: s.id, model: v })) : metin(s.model, (v) => yaz('saglayiciYaz', { id: s.id, model: v }), { placeholder: 'Model adı' });
  const secim = (l) => el('div', { sinif: 'secim' }, l.map((x) => el('button', { 'aria-pressed': String(x.id === s.id), onclick: () => { sartlar = null; yaz('saglayiciSec', { id: x.id }); } }, el('span', {}, x.ad), x.anahtarVar && simge('check', 'tamam'))));
  const yer = yerGor || D.yer, ust = [el('h1', {}, 'Model ve API'), el('p', { sinif: 'alt' }, 'Sohbet modeli internette veya bu bilgisayarda çalışabilir. İkisini de hazırlayıp istediğiniz an geçiş yapın. ', el('button', { sinif: 'gbag', onclick: () => { bolum = 'gorsel'; ciz(); } }, 'Görsel modelinin seçimi ayrıdır.')), yerSecimi(yer, sonuc)];
  if (yer === 'yerel') return [...ust, sonuc, ...yerelSayfa(s)];
  if (D.yer === 'yerel') return [...ust, sonuc];
  const bas = [...ust, el('p', { sinif: 'alt' }, 'Herkes kendi hesabını veya anahtarını kullanır; anahtar bu bilgisayarın kasasında şifreli durur.'),
    el('h3', {}, 'API anahtarıyla'), secim(D.saglayicilar.filter((x) => (!x.burada || x.id === s.id) && !x.yerel && x.id !== 'ozel' || x.id === 'ozel' && (x.baseUrl || x.id === s.id))), yeniAdresCiz(), el('h3', {}, 'Kendi aboneliğinizle (Codex, Antigravity, Copilot)'), el('p', { sinif: 'alt', style: 'margin-bottom:8px' }, 'Komut satırı programı bilgisayarınızda kuruludur, model internette çalışır. ChatGPT gibi sohbet pencereleri bunun yerine geçmez.'), secim(D.saglayicilar.filter((x) => x.yerel && !x.kaldirildi)), el('p', { sinif: 'alt' }, 'Claude aboneliğiniz varsa ', el('button', { sinif: 'gbag', onclick: () => { bolum = 'masaustu'; ciz(); } }, "NogAi skill'lerini Claude Desktop'a ekleyin."), ' NogAi Studio içinde Claude yalnızca API anahtarıyla çalışır.')];
  const son = [...ekIsCiz(), ...ekipCiz(), ...kullanimCiz()];
  if (s.kaldirildi) return [...ust, el('div', { sinif: 'kutucuk' }, el('b', {}, 'Claude Code bağlantısı kaldırıldı'), el('p', {}, "NogAi Studio içinde Claude artık yalnızca API anahtarıyla çalışır. Aşağıdan bir model seçin; Claude aboneliğiniz varsa NogAi skill'lerini Claude Desktop'a ekleyin. Sohbetleriniz duruyor.")), ...bas.slice(ust.length), ...son];
  if (s.yerel) return [...bas, ...yerelCiz(s, sonuc), sonuc, ...son];
  return [...bas, s.id === 'omniroute' && omniCiz(),
    !s.anahtarsiz && alan('API anahtarı', el('div', { sinif: 'sira' }, anahtar, is('Kaydet', kaydet, { sinif: 'ana', sonuc }), s.anahtarVar && is('Sil', () => cagir('saglayiciYaz', { id: s.id, anahtar: '' }), { sonuc }))),
    alan('API adresi', metin(s.baseUrl, (v) => yaz('saglayiciYaz', { id: s.id, baseUrl: v }), { placeholder: 'https://…/v1' }), 'OpenAI uyumlu her adres kullanılabilir.'),
    s.ek && el('div', { sinif: 'alan' }, is('Bu adresi sil', () => cagir('saglayiciSil', { id: s.id }), { sonuc })),
    alan('Model', el('div', { sinif: 'sira' }, model, is('Listeyi getir', async () => `${await cagir('modelleriGetir', { id: s.id })} model bulundu.`, { sonuc, surerken: 'Getiriliyor…' }))),
    el('div', { sinif: 'alan' }, el('label', { sinif: 'sira' }, el('input', { type: 'checkbox', checked: s.gorsel, onchange: (e) => yaz('saglayiciYaz', { id: s.id, gorsel: e.target.checked }) }), 'Bu model görsel okuyabiliyor'), el('small', {}, "Açıkken sohbete eklediğiniz resimler modele gönderilir ve SVG çizimleri kendi kendine düzeltilir.")),
    el('div', { sinif: 'sira' }, is('Bağlantıyı dene', () => cagir('baglantiDene', { id: s.id }), { sonuc, surerken: 'Deneniyor…' }),
      s.sartlar && is('Kullanım şartlarını oku', async () => { const r = await cagir('sartlariGetir', { id: s.id }); if (r.onayli) return 'Kullanım şartları bu hesapta zaten onaylı.'; sartlar = r; ciz(); }, { sonuc })),
    sonuc, sartlar && sartlarCiz(s), ...son];
}

/** API / bu bilgisayar geçişi. */
function yerSecimi(yer, sonuc) {
  const kart = (k, s, b, a) => el('button', { 'aria-pressed': String(yer === k), onclick: async () => { sonuc.className = 'sonuc'; sonuc.textContent = ''; yerGor = k; try { if (await cagir('yerSec', { yer: k })) yerGor = null; } catch (e) { M.son = {}; hata.className = 'sonuc kotu'; hata.textContent = e.message; return; } setTimeout(ciz, 0); } }, simge(s), el('b', {}, b), el('span', {}, a));
  return el('div', { sinif: 'ekle yersec', role: 'group', 'aria-label': 'Model nerede çalışsın' }, kart('api', 'cloud', 'API (internette)', 'Güçlü modeller, her bilgisayarda hızlı. Yazdıklarınız seçtiğiniz servise gider, kullanım hesabınızdan düşer.'), kart('yerel', 'vm', 'Yerel (bu bilgisayarda)', 'Ücretsiz; yazdıklarınız modele giderken bilgisayarınızdan çıkmaz. Hız ve kalite bilgisayarınıza bağlıdır.'));
}
/** Yerel çalışmanın sayfası: Ollama, model, deneme ve gizlilik. */
function yerelSayfa(s) {
  const sonuc = el('div', { sinif: 'sonuc' }), hazir = D.yer === 'yerel', boy = [[12288, '12 bin (az bellek)'], [16384, '16 bin (önerilen)'], [32768, '32 bin'], [65536, '64 bin (güçlü ekran kartı)']];
  const ad = metin('LM Studio (bu bilgisayar)', () => {}), adres = metin('http://localhost:1234/v1', () => {}), ek = D.saglayicilar.filter((x) => x.burada && x.id !== 'ollama');
  return [el('div', { sinif: 'kutucuk' }, el('div', { sinif: 'sira' }, simge(hazir ? 'pass-filled' : 'circle-large-outline', hazir ? 'tamam' : ''), hazir ? `Yerel çalışıyor: ${modelAd(s.model)} (${s.ad.replace(/ \(.*/, '')})` : 'Henüz yerel model seçilmedi. Aşağıdan bir model indirip “Ana model yap” deyin.', hazir && is('Dene', () => cagir('yerelDene'), { sonuc, surerken: 'Model yükleniyor, birkaç dakika sürebilir…' }), el('button', { sinif: 'dugme', onclick: () => { bolum = 'kilavuz'; ciz(); } }, 'Kılavuz')), sonuc),
    alan('Bağlam uzunluğu', secenek(String(D.yerelBaglam), boy.map(([n, t]) => [String(n), t]), (v) => yaz('yerelYaz', { baglam: v })), 'Modelin bir seferde görebildiği metin. Uzadıkça bellek kullanımı artar. Değiştirdikten sonra modelde yeniden “Ana model yap” deyin.'),
    ...yerelModelCiz(),
    el('details', { sinif: 'ekadres' }, el('summary', {}, 'LM Studio veya başka bir yerel program kullan'), el('p', { sinif: 'alt' }, 'Programda yerel sunucuyu başlatın ve modeli yükleyin, sonra bağlanın.'), alan('Ad', ad), alan('Adres', adres), isle('Bağlan', 'ys', () => cagir('yerelSunucu', { ad: ad.value, baseUrl: adres.value }), { sinif: 'ana', surerken: 'Bağlanıyor…' }), ek.length ? el('div', { sinif: 'liste' }, ek.map((x) => el('div', { sinif: 'satir' }, simge('vm'), el('div', { sinif: 'ana' }, el('b', {}, x.ad), el('span', {}, x.model)), x.id === s.id ? el('span', { sinif: 'kucuk' }, 'Ana model') : isle('Kullan', 'ys', () => cagir('saglayiciSec', { id: x.id })), isle('Sil', 'ys', () => cagir('saglayiciSil', { id: x.id }))))) : null), satirSonuc('ys'),
    el('h2', {}, 'Gizlilik'), el('div', { sinif: 'alan' }, el('label', { sinif: 'sira' }, el('input', { type: 'checkbox', checked: D.yerelDisari, onchange: (e) => yaz('yerelYaz', { disari: e.target.checked }) }), "Ek işler internetteki API'yi kullanabilsin"), el('small', {}, "Kapalıyken özet, çeviri, görsel okuma ve belge arama da yalnızca bilgisayarınızdaki modelle yapılır; ses tanıma, seslendirme ve OCR modeli yoksa çalışmaz. Açıkken bu işler Ek işler'de seçtiğiniz servise gider.")),
    el('p', { sinif: 'alt' }, 'Web araması, haber tarama, akademik veritabanı ve kendi anahtarını isteyen skill\'ler yerel kipte de internete bağlanır; bunları siz istediğinizde kullanır.'),
    ...(hazir && D.yerelDisari ? [...ekIsCiz(), ...ekipCiz()] : [])];
}
const modelAd = (m) => (m === 'otomatik' ? 'Otomatik' : String(m).replace(/^ozel\//, '').replace(/-evren(\d+)k(?=:|$)/, ''));
/** Uygulamayla gelen Markdown sayfası: kılavuz veya güncelleme notları. */
function yaziCiz(ad) {
  if (!yazilar[ad]) { yazilar[ad] = ' '; cagir(ad).then((t) => { yazilar[ad] = t; ciz(); }, (e) => { hata.className = 'sonuc kotu'; hata.textContent = e.message; }); }
  return [el('div', { sinif: 'md kilavuz', innerHTML: markdown(yazilar[ad]) })];
}

/** Listede olmayan servisler: OpenAI uyumlu bir adres ve ad. */
function yeniAdresCiz() {
  const ad = el('input', { type: 'text', placeholder: 'Ad, örneğin Üniversite sunucusu' }), adres = el('input', { type: 'text', placeholder: 'https://…/v1' }), sonuc = el('div', { sinif: 'sonuc' });
  return el('details', { sinif: 'ekadres' }, el('summary', {}, 'Başka bir API ekle'), el('p', { sinif: 'alt' }, "Servisin belgelerinde “OpenAI compatible base URL” olarak geçen adresi yazın. İstediğiniz kadar ekleyebilirsiniz."),
    alan('Ad', ad), alan('API adresi', adres), is('Ekle', () => cagir('saglayiciEkle', { ad: ad.value, baseUrl: adres.value }), { sinif: 'ana', sonuc }), sonuc);
}

/** Bilgisayardaki resmi program: kurulu mu, girişi açık mı. */
function yerelCiz(s, sonuc) {
  const kutu = el('div', { sinif: 'yerel' }, 'Denetleniyor…');
  const bak = async (tazele) => {
    const d = await cagir('yerelDurum', { id: s.id, tazele });
    const satir = (ok, t) => el('div', { sinif: 'sira' }, simge(ok ? 'pass-filled' : 'circle-large-outline', ok ? 'tamam' : ''), t);
    kutu.replaceChildren(...[
      satir(d.kurulu, d.kurulu ? `Kurulu: ${d.surum || d.program}` : d.hata || 'Program bu bilgisayarda bulunamadı.'),
      d.kurulu && satir(d.oturum && !d.belirsiz, d.belirsiz ? 'Giriş durumu ilk iletide anlaşılır' : d.oturum ? 'Giriş yapılmış' : 'Giriş yapılmamış'),
      d.ucretli && el('p', { sinif: 'kotu' }, 'Program API anahtarıyla giriş yapmış. Kullanım aboneliğinizden değil, API hesabınızdan ücretlendirilir.'),
      el('div', { sinif: 'sira' }, !d.kurulu && is('Resmi kurulum sayfası', () => cagir('adresAc', { adres: d.adres }), { sinif: 'ana', sonuc }), !d.kurulu && is('Programı elle seç', () => cagir('yerelSec', { id: s.id }), { sonuc }),
        d.kurulu && (!d.oturum || d.belirsiz) && is('Giriş yap', () => cagir('yerelGiris', { id: s.id }), { sinif: 'ana', sonuc }), is('Durumu yenile', () => bak(true), { sonuc })),
    ].filter(Boolean));
  };
  bak().catch((e) => { kutu.textContent = e.message; });
  const model = s.modeller.length ? secenek(s.model, [['', 'Programın varsayılanı'], ...s.modeller.map((m) => [m, m])], (v) => yaz('saglayiciYaz', { id: s.id, model: v })) : metin(s.model, (v) => yaz('saglayiciYaz', { id: s.id, model: v }), { placeholder: 'Boş: programın varsayılanı' });
  return [kutu, alan('Model', model),
    el('p', { sinif: 'alt' }, `NogAi Studio programı kendi girişinizle, sizin adınıza bu bilgisayarda çalıştırır; şifrenizi veya giriş belgenizi okumaz. Dosya değişiklikleri ve komutlar yine NogAi Studio'da onayınıza gelir. Kullanım, programın kendi hesabınızdaki sınırlarına ve koşullarına bağlıdır. Program çalışmazsa ücretli API'ye geçilmez.`)];
}

// ------------------------------------------------------------------ model ekle
const M = { hf: { sorgu: '', tur: 'sohbet', yol: '', l: null }, gg: { sorgu: '', l: null, acik: '' }, yerel: null, form: { sicaklik: '', baglam: 16384 }, son: {} };
const bin = (n) => (n >= 1e6 ? `${(n / 1e6).toFixed(1).replace('.', ',')} milyon` : n >= 1000 ? `${Math.round(n / 1000)} bin` : String(n)), gb = (n) => `${(n / 1e9).toFixed(1).replace('.', ',')} GB`;
const satirSonuc = (k) => el('div', { sinif: 'sonuc' + (M.son[k]?.kotu ? ' kotu' : M.son[k] ? ' tamam' : '') }, M.son[k]?.t || '');
/** Sonucu saklar; ayar değişince sayfa yeniden çizilse de ileti kaybolmaz. */
const isle = (ad, k, fn, oz = {}) => is(ad, async () => { M.son = {}; try { const r = await fn(); if (typeof r === 'string') M.son[k] = { t: r }; } catch (e) { M.son[k] = { t: e.message, kotu: true }; } setTimeout(ciz, 0); }, oz);
const hfBilgi = (x) => [`${bin(x.indirme)} indirme`, x.lisans && `Lisans: ${x.lisans}`, x.izinli && 'Sayfasında izin almanız gerekir'].filter(Boolean).join(' · ');

function modellerCiz() {
  const hf = D.saglayicilar.find((x) => x.id === 'huggingface');
  return [el('h1', {}, 'Model ekle'), el('p', { sinif: 'alt' }, "Hugging Face'ten model ekleyin, bilgisayarınıza model indirin veya bir modele kendi yönergenizi verip yeni bir adla kullanın."),
    ...eklenenCiz(), ...hfCiz(hf), el('h2', {}, 'Bilgisayarıma indir'), el('div', { sinif: 'sira' }, el('span', {}, 'Yerel modeller Model ve API > Yerel bölümünde.'), el('button', { sinif: 'dugme', onclick: () => { bolum = 'model'; yerGor = 'yerel'; ciz(); } }, 'Yerel modelleri aç')), ...ozelCiz()];
}
function eklenenCiz() {
  if (!D.eklenen.length) return [];
  const ana = D.saglayicilar.find((x) => x.id === D.saglayici), TUR = { sohbet: 'Sohbet', ses: 'Ses tanıma' };
  return [el('h2', {}, 'Eklediğim modeller'), el('div', { sinif: 'liste' }, D.eklenen.map((x) => { const secili = x.deger === `${ana.id}::${ana.model}`;
    return el('div', {}, el('div', { sinif: 'satir' }, simge(x.ozel ? 'person' : 'hubot'), el('div', { sinif: 'ana', title: x.yonerge || x.model }, el('b', {}, x.ozel || x.model), el('span', {}, [x.saglayiciAd, x.ozel && x.model, x.gorsel ? 'Görsel anlama' : TUR[x.tur], !x.hazir && 'Anahtar girilmemiş'].filter(Boolean).join(' · '))),
      x.tur === 'sohbet' && (secili ? el('span', { sinif: 'kucuk' }, 'Ana model') : isle('Ana model yap', x.deger, () => cagir('modelKullan', { deger: x.deger }))), x.tur === 'sohbet' && isle('Dene', x.deger, () => cagir('modelDene', { deger: x.deger }), { surerken: 'Deneniyor…' }), isle('Kaldır', x.deger, () => cagir('modelCikar', { deger: x.deger }))), satirSonuc(x.deger)); })),
    el('p', { sinif: 'kucuk' }, 'Bu modelleri Model ve API sayfasındaki Ek işler ve iş bölümü listelerinde de seçebilirsiniz.')];
}
function hfCiz(hf) {
  const q = el('input', { type: 'search', value: M.hf.sorgu, placeholder: 'Model adı veya konu', 'aria-label': "Hugging Face'te ara", oninput: () => { M.hf.sorgu = q.value; }, onkeydown: (e) => e.key === 'Enter' && ara.click() });
  const ara = isle('Ara', 'hf', async () => { M.hf.l = await cagir('hfAra', { sorgu: M.hf.sorgu, tur: M.hf.tur }); }, { sinif: 'ana', surerken: 'Aranıyor…' });
  const anahtar = el('input', { type: 'password', autocomplete: 'off', placeholder: 'hf_ ile başlayan anahtar', 'aria-label': 'Hugging Face anahtarı' }), var_ = new Set(D.eklenen.map((x) => x.model.replace(/:(fastest|cheapest)$/, '')));
  return [el('h2', {}, "Hugging Face'ten ekle"), el('p', { sinif: 'alt' }, "Model Hugging Face'in sunucu ortaklarında çalışır, bilgisayarınıza inmez. Kullanım kendi Hugging Face hesabınızdan ücretlendirilir."),
    !hf.anahtarVar && el('div', { sinif: 'alan' }, el('div', { sinif: 'sira' }, anahtar, isle('Kaydet', 'hf', async () => { if (!anahtar.value.trim()) throw new Error('Anahtar alanı boş.'); const d = anahtar.value; anahtar.value = ''; await cagir('saglayiciYaz', { id: 'huggingface', anahtar: d }); return 'Anahtar kaydedildi.'; }), is('Anahtar al', () => cagir('hfSayfasi', { id: 'anahtar' }))), el('small', {}, 'Açılan sayfada izin hazır seçilidir; anahtarı oluşturup buraya yapıştırın. Arama yapmak için anahtar gerekmez.')),
    el('div', { sinif: 'sira', style: 'margin-bottom:8px' }, q, secenek(M.hf.tur, [['sohbet', 'Sohbet ve yazı'], ['gorsel', 'Görsel anlama'], ['ses', 'Ses tanıma']], (v) => { M.hf.tur = v; M.hf.l = null; ciz(); }, { 'aria-label': 'Model türü' }), secenek(M.hf.yol, [['', 'Dengeli'], ['cheapest', 'En ucuz sunucu'], ['fastest', 'En hızlı sunucu']], (v) => { M.hf.yol = v; }, { 'aria-label': 'Sunucu seçimi' }), ara), satirSonuc('hf'), el('p', { sinif: 'kucuk' }, 'Görsel ve video üreten Hugging Face modelleri sohbetten seçilir: "Hugging Face görsel modellerini listele" yazın. Aynı anahtar kullanılır.'),
    M.hf.l && (M.hf.l.length ? el('div', { sinif: 'liste kisa' }, M.hf.l.map((x) => el('div', { sinif: 'satir' }, el('button', { sinif: 'ana', title: 'Hugging Face sayfasını aç', onclick: () => yaz('hfSayfasi', { id: x.id }) }, el('b', {}, x.id), el('span', {}, hfBilgi(x))),
      var_.has(x.id) ? el('span', { sinif: 'kucuk' }, 'Eklendi') : isle('Ekle', 'hf', async () => { await cagir('hfModelEkle', { id: x.id, tur: x.tur, yol: M.hf.yol }); return `${x.id} eklendi.`; })))) : el('p', { sinif: 'alt' }, 'Bu aramaya uyan, internetten çalıştırılabilen model yok.'))];
}
function yerelModelCiz() {
  const y = M.yerel, bas = [el('h2', {}, 'Bilgisayarıma indir'), el('p', { sinif: 'alt' }, 'Model sizin bilgisayarınızda, Ollama programıyla çalışır. Kredi harcamaz ve internete istek göndermez; hız bilgisayarınıza bağlıdır.')];
  const bak = async () => { M.yerel = await cagir('ollamaDurum'); setTimeout(ciz, 0); };
  if (!y) { M.yerel = { bekle: true }; bak().catch((e) => { M.yerel = { l: [], hata: e.message }; ciz(); }); }
  if (!y || y.bekle) return [...bas, el('p', { sinif: 'alt' }, 'Ollama denetleniyor…')];
  if (!y.calisiyor) return [...bas, el('div', { sinif: 'kutucuk' }, el('p', { style: 'margin-top:0' }, y.hata || 'Ollama kurulu değil veya çalışmıyor. Resmi sayfasından kurup açın, sonra yeniden denetleyin.'), el('div', { sinif: 'sira' }, is('Ollama sayfasını aç', () => cagir('ollamaSayfasi'), { sinif: 'ana' }), is('Yeniden denetle', bak)))];
  const g = M.gg, q = el('input', { type: 'search', value: g.sorgu, placeholder: 'Model adı', 'aria-label': 'İndirilecek model ara', oninput: () => { g.sorgu = q.value; }, onkeydown: (e) => e.key === 'Enter' && ara.click() });
  const ara = isle('Ara', 'gg', async () => { g.acik = ''; g.l = await cagir('hfAra', { sorgu: g.sorgu, gguf: true }); }, { sinif: 'ana', surerken: 'Aranıyor…' }), durum = el('div', { sinif: 'sonuc' });
  const yazdir = (t) => { durum.className = 'sonuc'; durum.textContent = t; }; dinle.model = yazdir;
  const inen = (ad, boyut) => is('İndir', async () => { const d = is('Durdur', () => cagir('durdur', { konu: 'model' })); d.hidden = true; dinle.model = (t) => { d.hidden = false; yazdir(t); }; durum.after(d); try { const r = await cagir('ollamaIndir', { ad, boyut }); if (r) { M.son = { gg: { t: r } }; M.yerel = await cagir('ollamaDurum'); setTimeout(ciz, 0); } } finally { d.remove(); } }, { sonuc: durum });
  const secili = (m) => D.yer === 'yerel' && D.saglayici === 'ollama' && (m.ad === y.secili || m.hazir.some((h) => h.ad === y.secili && h.baglam === D.yerelBaglam)), var_ = (ad) => y.l.some((m) => m.ad === ad), en = y.oneri.findLast((x) => x.uygun)?.ad;
  return [...bas, y.l.length > 0 && el('div', { sinif: 'liste' }, y.l.map((m) => el('div', { sinif: 'satir' }, simge(m.bulut ? 'cloud' : m.gomme ? 'library' : 'vm'), el('div', { sinif: 'ana' }, el('b', {}, m.ad), el('span', {}, [m.bulut ? 'İnternette çalışır' : gb(m.boyut), m.bilgi, m.gomme ? 'Belge arama için' : m.arac ? 'Araç kullanır' : 'Araç kullanamaz', m.gorsel && 'Görsel okur'].filter(Boolean).join(' · '))),
      secili(m) ? el('span', { sinif: 'kucuk' }, 'Ana model') : !m.gomme && isle('Ana model yap', 'gg', async () => { const r = await cagir('ollamaKullan', { ad: m.ad, baglam: D.yerelBaglam }); M.yerel = await cagir('ollamaDurum'); if (r) yerGor = null; return r; }, { surerken: 'Hazırlanıyor…' }), isle('Sil', 'gg', async () => { await cagir('ollamaSil', { ad: m.ad }); M.yerel = await cagir('ollamaDurum'); })))),
    satirSonuc('gg'), durum,
    el('h3', {}, 'Önerilen modeller'), el('p', { sinif: 'kucuk', style: 'margin:0 0 6px' }, `Bilgisayarınızda ${gb(y.bellek)} bellek var. Öneri belleğe göredir; ekran kartınızın yetip yetmediğini Dene düğmesi gösterir. Listedekilerin hepsi araç kullanabilir ve görsel okuyabilir.`),
    el('div', { sinif: 'liste' }, y.oneri.map((x) => el('div', { sinif: 'satir' }, simge(x.ad === en ? 'star-full' : 'vm'), el('div', { sinif: 'ana' }, el('b', {}, x.ad), el('span', { sinif: x.uygun ? '' : 'uyari' }, [`${gb(x.boyut)} indirme`, x.not, x.ad === en ? 'Bilgisayarınıza uygun' : !x.uygun && `En az ${x.bellek} GB bellek önerilir`].filter(Boolean).join(' · '))), var_(x.ad) ? el('span', { sinif: 'kucuk' }, 'İndirildi') : inen(x.ad, x.boyut)))),
    el('h3', {}, "Hugging Face'te başka model ara"), el('div', { sinif: 'sira', style: 'margin:0 0 8px' }, q, ara),
    g.l && (g.l.length ? el('div', { sinif: 'liste kisa' }, g.l.map((x) => el('div', {}, el('div', { sinif: 'satir' }, el('button', { sinif: 'ana', title: 'Hugging Face sayfasını aç', onclick: () => yaz('hfSayfasi', { id: x.id }) }, el('b', {}, x.id), el('span', {}, hfBilgi(x))), isle('Boyutları göster', 'gg', async () => { g.dosyalar = await cagir('hfDosyalar', { id: x.id }); g.acik = x.id; }, { surerken: 'Bakılıyor…' })),
      g.acik === x.id && el('div', { sinif: 'kutucuk' }, g.dosyalar.length ? [el('small', { sinif: 'kucuk', style: 'margin-top:0' }, `Bilgisayarınızda ${gb(y.bellek)} bellek var. Dosya büyüdükçe yanıt iyileşir, hız düşer.`), g.dosyalar.map((f) => el('div', { sinif: 'satir' }, el('div', { sinif: 'ana' }, el('b', {}, f.ad), el('span', { sinif: f.boyut > y.bellek * 0.75 ? 'uyari' : '' }, gb(f.boyut) + (f.boyut > y.bellek * 0.75 ? ' · Belleğinize göre büyük' : ''))), inen(`hf.co/${x.id}:${f.ad}`, f.boyut)))] : 'Bu depoda Ollama ile açılabilecek tek parça dosya yok.')))) : el('p', { sinif: 'alt' }, 'Aramaya uyan model yok.'))];
}
function ozelCiz() {
  const f = M.form, sag = D.saglayicilar.filter((s) => !s.yerel && s.modeller.length && (s.anahtarVar || s.anahtarsiz || s.anahtarIstege || s.ek));
  const l = sag.flatMap((s) => s.modeller.map((m) => [`${s.id}::${m}`, `${m} (${s.ad.replace(/ \(.*/, '')})`]));
  if (!l.length) return [];
  if (!l.some(([v]) => v === f.temel)) f.temel = l[0][0];
  const ollama = f.temel.startsWith('ollama::');
  return [el('h2', {}, 'Kendi modelimi oluştur'), el('p', { sinif: 'alt' }, 'Seçtiğiniz modele kalıcı bir yönerge ve ayar verin; yeni adıyla her yerde kullanın. Bu işlem modeli yeniden eğitmez.'),
    alan('Ad', metin(f.ad, (v) => { f.ad = v; }, { placeholder: 'ör. Tez danışmanı' })), alan('Temel model', secenek(f.temel, l, (v) => { f.temel = v; ciz(); })),
    alan('Yönerge', el('textarea', { rows: 5, value: f.yonerge || '', placeholder: 'ör. Eğitim bilimleri alanında deneyimli bir tez danışmanı gibi yanıt ver. APA 7 kullan.', onchange: (e) => { f.yonerge = e.target.value; } })),
    alan('Sıcaklık', el('input', { type: 'number', min: 0, max: 2, step: 0.1, value: f.sicaklik, placeholder: 'Boş: genel ayar', onchange: (e) => { f.sicaklik = e.target.value; } })),
    ollama && alan('Bağlam uzunluğu', el('input', { type: 'number', min: 2048, max: 262144, step: 1024, value: f.baglam, onchange: (e) => { f.baglam = e.target.value; } }), 'Ajan işlerinde en az 16384 önerilir. Arttıkça bellek kullanımı büyür.'),
    isle('Modeli oluştur', 'ozel', async () => { const n = f.temel.indexOf('::'), r = await cagir('ozelYaz', { ad: f.ad, saglayici: f.temel.slice(0, n), model: f.temel.slice(n + 2), yonerge: f.yonerge, sicaklik: f.sicaklik, baglam: ollama ? f.baglam : 0 }); M.form = { sicaklik: '', baglam: 16384, temel: f.temel }; return r; }, { sinif: 'ana', surerken: 'Oluşturuluyor…' }), satirSonuc('ozel')];
}

/** Ek işler: OCR, ses, özet gibi işlerin hangi modele gideceği. */
function ekIsCiz() {
  const y = D.yardimci, ana = D.saglayicilar.find((x) => x.id === D.saglayici), etkin = D.saglayicilar.find((x) => x.id === y.etkin);
  return [el('h2', {}, 'Ek işler'), el('p', { sinif: 'alt' }, 'Yazı okuma, ses tanıma, özet ve çeviri gibi işler ana modelin kredisini harcamadan uygun modele gider.'),
    !ana.yerel && el('div', { sinif: 'alan' }, el('label', { sinif: 'sira' }, el('input', { type: 'checkbox', checked: y.acik, onchange: (e) => yaz('yardimciYaz', { acik: e.target.checked }) }), 'Ek işleri ayrı sağlayıcıya ver')),
    (y.acik || ana.yerel) && alan('Sağlayıcı', secenek(y.saglayici, D.saglayicilar.filter((x) => !x.yerel).map((x) => [x.id, x.ad]), (v) => yaz('yardimciYaz', { saglayici: v }))),
    !y.etkin ? el('p', { sinif: 'kotu' }, 'Ek işler şu an çalışmaz: bu sağlayıcının API anahtarı girilmemiş. Yukarıdan sağlayıcıyı seçip anahtarınızı girin.')
      : y.etkin !== y.saglayici ? el('p', { sinif: 'alt' }, `Seçilen sağlayıcının anahtarı yok; ek işleri şimdilik ${etkin.ad} yapıyor.`) : null,
    y.etkin === y.saglayici && y.gorevler.map((g) => alan(g.ad, secenek(y.modeller[g.id] || '', [['', g.secilen && !y.modeller[g.id] ? `Otomatik: ${g.secilen}` : g.liste.length ? 'Otomatik' : 'Bu sağlayıcıda uygun model yok'], ...[...new Set([y.modeller[g.id], ...g.liste])].filter((m) => m && !m.includes('::')).map((m) => [m, m]), ...ekSecenek((x) => (g.id === 'gorsel' ? x.gorsel : x.tur === { metin: 'sohbet', ocr: 'ocr', ses: 'ses', konusma: 'konusma' }[g.id]))], (v) => yaz('yardimciYaz', { gorev: g.id, model: v }))))];
}

/** Eklenen modeller, seçim listelerinin sonuna. */
const ekAd = (x) => `${x.ozel || x.model} (${x.saglayiciAd})`;
const ekSecenek = (uygun) => D.eklenen.filter((x) => x.hazir && uygun(x)).map((x) => [x.deger, ekAd(x)]);

/** İş bölümü: hangi iş hangi modele gider. */
function ekipCiz() {
  const e = D.ekip, l = [...e.modellerListe.map((m) => [m.deger, m.ad]), ...ekSecenek((x) => x.tur === 'sohbet')].filter(([v], i, t) => t.findIndex((x) => x[0] === v) === i);
  return [el('h2', {}, 'Modeller iş bölümü yapsın'), el('p', { sinif: 'alt' }, 'Büyük işlerde ajan, birbirini beklemeyen parçaları aynı anda farklı modellere verir ve sonuçları birleştirir. Yardımcı modeller dosya değiştirmez.'),
    el('div', { sinif: 'alan' }, el('label', { sinif: 'sira' }, el('input', { type: 'checkbox', checked: e.acik, onchange: (x) => yaz('ekipYaz', { acik: x.target.checked }) }), 'İş bölümü açık')),
    e.acik && !e.kaynak && el('p', { sinif: 'kotu' }, 'Şu an çalışmaz: Ek işler için seçilen sağlayıcının anahtarı girilmemiş.'),
    ...(e.acik && e.kaynak ? [el('p', { sinif: 'alt' }, `Modeller ${e.kaynak} hesabınızdan alınır. Otomatik seçimde sırayla kullanılır: ${e.oto.join(', ') || 'uygun model yok'}.`),
      alan('Aynı anda çalışan model', secenek(String(e.ayni), ['1', '2', '3', '4'].map((n) => [n, n]), (v) => yaz('ekipYaz', { ayni: v }))),
      el('details', { sinif: 'ekadres' }, el('summary', {}, 'Hangi iş hangi modele gitsin?'), e.isler.map((i) => alan(i.ad, secenek(e.modeller[i.id] || '', [['', 'Otomatik'], ...l], (v) => yaz('ekipYaz', { is: i.id, model: v })))))] : [])];
}

function kullanimCiz() {
  const l = Object.entries(D.bugun), b = (n) => n.toLocaleString('tr-TR');
  return [el('h2', {}, 'Bugünkü kullanım'),
    l.length ? el('table', { sinif: 'kullanim' }, el('tr', {}, ['Model', 'Girdi', 'Önbellekten', 'Çıktı'].map((t) => el('th', {}, t))), l.map(([ad, x]) => el('tr', {}, el('td', {}, ad), el('td', {}, b(x.girdi)), el('td', {}, b(x.onbellek)), el('td', {}, b(x.cikti))))) : el('p', { sinif: 'alt' }, 'Bugün ölçülen kullanım yok. Bazı sunucular token sayısını bildirmez.'),
    alan('Ana modelde günlük token sınırı', el('input', { type: 'number', min: 0, step: 10000, value: D.gunlukSinir, onchange: (e) => yaz('ajanYaz', { gunlukSinir: e.target.value }) }), '0: sınır yok. Sınıra gelince ajan sormadan devam etmez.')];
}
function sartlarCiz(s) {
  const sonuc = el('div', { sinif: 'sonuc' });
  return el('section', {}, el('h2', {}, `${s.ad} kullanım şartları (sürüm ${sartlar.surum})`), el('div', { sinif: 'sartlar', tabIndex: 0 }, sartlar.metin),
    el('div', { sinif: 'sira' }, is('Okudum, kabul ediyorum', async () => { await cagir('sartlariOnayla', { id: s.id, surum: sartlar.surum }); sartlar = null; ciz(); }, { sinif: 'ana', sonuc }), is('Vazgeç', () => { sartlar = null; ciz(); })), sonuc);
}

// ------------------------------------------------------------------ skill'ler
/** İsteğe bağlı skill: işaretsiz gelir, işaretlenince iner. İndirme durumu sayfa yeniden çizilince kaybolmasın diye burada durur. */
const hazirlanan = {};
const istegeBagli = (s) => s?.hazir && s.istegeBagli && s.kurulum;
function kutuCiz(s, detayda) {
  const k = s.kurulum, h = hazirlanan[s.id], ad = 'kutu-' + s.id, sonuc = el('div', { sinif: 'sonuc' + (h?.hata ? ' kotu' : ''), role: 'status' }, h?.hata || h?.metin || '');
  const bitir = (x) => { if (x) hazirlanan[s.id] = x; else delete hazirlanan[s.id]; if (bolum === 'skiller' && !taslak && !ekleme) { if (acik?.id === s.id) ac(s.id); else if (!acik) ciz(); } };
  const isaretle = async () => {
    hazirlanan[s.id] = { metin: 'Hazırlanıyor…' };
    dinle['hazirla:' + s.id] = (m) => { if (!hazirlanan[s.id]?.metin) return; hazirlanan[s.id].metin = m; const y = document.getElementById(ad)?.closest('.kutusec')?.querySelector('.sonuc'); if (y) y.textContent = m; };
    ciz();
    try { await cagir('skillHazirla', { id: s.id }); bitir(); } catch (e) { bitir({ hata: e.message === 'Kütüphane kurulamadı: durduruldu' ? 'Durduruldu.' : e.message }); }
  };
  return el('div', { sinif: 'kutusec' }, el('input', { type: 'checkbox', id: ad, checked: s.etkin || !!h?.metin, disabled: !!s.hata || !!h?.metin, 'aria-describedby': ad + '-a', onchange: async (e) => { if (e.target.checked) return isaretle(); await yaz('skillEtkin', { id: s.id, etkin: false }); bitir(); } }),
    el('div', {}, el('label', { htmlFor: ad }, el('b', {}, detayda ? 'Kullan' : s.baslik)), el('div', { id: ad + '-a' }, [k.ne, k.nasil, k.boyut, k.gizlilik].filter(Boolean).map((x) => el('p', {}, x))),
      sonuc, el('div', { sinif: 'sira' }, h?.metin && el('button', { sinif: 'dugme', onclick: () => cagir('durdur', { konu: 'hazirla:' + s.id }) }, 'Durdur'),
        !detayda && el('button', { sinif: 'gbag', onclick: () => ac(s.id) }, 'Ayrıntılar'), detayda && !h?.metin && is('İndirilenleri sil', async () => { const y = await cagir('skillIndirileniSil', { id: s.id }); if (y) ac(s.id); }, { sonuc, surerken: 'Siliniyor…' }))));
}
function skillerCiz() {
  if (taslak) return taslakCiz();
  if (acik) return acik.id ? detayCiz(acik) : [el('p', { sinif: 'alt' }, 'Yükleniyor…')];
  const secmeli = D.skiller.filter(istegeBagli), l = (h) => D.skiller.filter((s) => s.hazir === h && !istegeBagli(s)).map((s) => el('div', { sinif: 'satir' }, simge(s.hata ? 'warning' : s.simge), el('button', { sinif: 'ana', onclick: () => ac(s.id) }, el('b', {}, s.baslik), el('span', {}, s.hata || s.aciklama)),
    el('input', { type: 'checkbox', sinif: 'anahtar', role: 'switch', checked: s.etkin, disabled: !!s.hata, 'aria-label': `${s.baslik} açık`, onchange: (e) => (e.target.checked && !s.hazir ? (e.target.checked = false, ac(s.id)) : yaz('skillEtkin', { id: s.id, etkin: e.target.checked })) })));
  const benim = l(false);
  return [el('h1', {}, "Skill'ler"), el('p', { sinif: 'alt' }, "Skill, ajana yeni bir yetenek ekler: bir yönerge ve isteğe bağlı Python araçları. Açık olanları ajan gerektiğinde kendisi kullanır."),
    ekleme ? ekleCiz() : el('div', { sinif: 'sira', style: 'margin-bottom:18px' }, el('button', { sinif: 'dugme ana', onclick: () => { ekleme = true; ciz(); } }, 'Skill ekle'), is(D.yenilik.guncelle + D.yenilik.yeni ? `GitHub'daki skill'ler (${D.yenilik.guncelle + D.yenilik.yeni} yeni)` : "GitHub'daki skill'ler", async () => { paketler = { bekle: true }; paketGetir(); ciz(); }), is('Yenile', () => cagir('skillYenile'))),
    paketler ? paketCiz() : null,
    secmeli.length ? el('h2', {}, "İsteğe bağlı skill'ler") : null, secmeli.map((s) => kutuCiz(s)),
    benim.length ? el('h2', {}, "Eklediğim skill'ler") : null, benim.length ? el('div', { sinif: 'liste' }, benim) : null, el('h2', {}, "Hazır skill'ler"), el('div', { sinif: 'liste' }, l(true))];
}
async function paketGetir() { try { paketler = (await cagir('paketListe')) || { kaynakYok: true }; } catch (e) { paketler = { hata: e.message }; } ciz(); }
/** Yönetici onayından geçmiş paketler; kaynak "Ajan ve görünüm" bölümündeki güncelleme kaynağıdır. */
function paketCiz() {
  const p = paketler, sonuc = el('div', { sinif: 'sonuc' }), kapat = el('button', { sinif: 'dugme', onclick: () => { paketler = null; ciz(); } }, 'Kapat');
  if (p.bekle) return el('div', { sinif: 'kutucuk' }, 'Paket listesi alınıyor…');
  if (p.kaynakYok) { const g = metin(D.site, () => {}, { placeholder: 'kullanici/depo' }); return el('div', { sinif: 'kutucuk' }, alan('Paket kaynağı', el('div', { sinif: 'sira' }, g, is('Bağlan', async () => { await cagir('ajanYaz', { site: g.value }); await paketGetir(); }, { sonuc })), 'Paketlerin yayımlandığı GitHub deposu. Uygulama güncellemesi de buradan denetlenir.'), sonuc, kapat); }
  if (p.hata) return el('div', { sinif: 'kutucuk' }, el('p', { sinif: 'kotu', style: 'margin-top:0' }, p.hata), el('div', { sinif: 'sira' }, is('Yeniden dene', paketGetir), el('button', { sinif: 'dugme', onclick: () => { paketler = { kaynakYok: true }; ciz(); } }, 'Kaynağı değiştir'), kapat));
  const liste = el('div', { sinif: 'liste' }), kucuk = (s) => s.toLocaleLowerCase('tr');
  const sira = { guncelle: 0, yeni: 1, kurulu: 2, hazir: 2 }; p.paketler.sort((a, b) => sira[a.durum] - sira[b.durum] || a.baslik.localeCompare(b.baslik, 'tr'));
  const guncel = p.paketler.filter((x) => x.durum === 'guncelle').length;
  dinle.paket = (m) => { sonuc.className = 'sonuc'; sonuc.textContent = `Güncelleniyor: ${m}`; };
  const goster = () => { const l = p.paketler.filter((x) => kucuk(`${x.baslik} ${x.aciklama} ${x.id} ${x.yazar}`).includes(kucuk(arama.trim())));
    liste.replaceChildren(...(l.length ? l.map((x) => el('div', { sinif: 'satir' }, simge(x.simge), el('div', { sinif: 'ana', title: x.aciklama }, el('b', {}, x.baslik), el('span', {}, x.aciklama), el('span', {}, [x.yazar, `Sürüm ${x.surum}`, x.durum === 'guncelle' && `kurulu: ${x.kurulu || '?'}`, x.durum === 'guncelle' && x.yenilik].filter(Boolean).join(' · '))),
      x.durum === 'hazir' ? el('span', { sinif: 'kucuk' }, 'Güncel') : x.durum === 'kurulu' ? el('button', { sinif: 'dugme', onclick: () => ac(x.id) }, 'Kurulu') : is(x.durum === 'guncelle' ? 'Güncelle' : 'Kur', async () => { await cagir('paketKur', { id: x.id }); paketGetir(); ac(x.id); }, { sinif: 'ana', sonuc, surerken: 'İndiriliyor…' })))
      : [el('p', { sinif: 'alt' }, p.paketler.length ? 'Aramanıza uyan paket yok.' : 'Bu kaynakta henüz paket yok.')])); };
  const g = el('input', { type: 'search', value: arama, placeholder: 'Paketlerde ara', 'aria-label': 'Paketlerde ara', oninput: () => { arama = g.value; goster(); } }); goster();
  return el('div', { sinif: 'kutucuk' }, el('div', { sinif: 'sira' }, g, guncel ? is(`Hepsini güncelle (${guncel})`, async () => { try { return await cagir('paketHepsi'); } finally { await paketGetir(); } }, { sinif: 'ana', sonuc, surerken: 'Güncelleniyor…' }) : null, p.onerme ? is('Paketimi gönder', () => cagir('paketOner')) : null, kapat), liste, sonuc,
    el('small', { sinif: 'kucuk' }, `Kaynak: ${D.site || D.siteVarsayilan}. Dosyalar doğrulanarak indirilir. Yeni skill'ler kapalı gelir; inceleyip siz açarsınız.`, p.onerme ? ' Kendi paketinizi göndermek için önce skill sayfasında "Paketle ve paylaş" deyin, sonra dosyayı açılan GitHub sayfasına bırakın. Depo sahibi onaylayınca listede görünür.' : ''));
}
function ekleCiz() {
  const sonuc = el('div', { sinif: 'sonuc' }), adres = metin('', () => {}, { placeholder: 'https://github.com/kullanici/depo veya .zip adresi' }), ad = metin('', () => {}, { placeholder: 'ör. fatura-oku' });
  const kart = (s, b, a, fn) => { const x = el('button', { onclick: async () => { x.disabled = true; sonuc.className = 'sonuc'; sonuc.textContent = 'Bekleyin…'; try { await fn(); sonuc.textContent = ''; } catch (e) { sonuc.className = 'sonuc kotu'; sonuc.textContent = e.message; } x.disabled = false; } }, simge(s), el('b', {}, b), el('span', {}, a)); return x; };
  return el('div', { sinif: 'kutucuk' }, el('div', { sinif: 'ekle' },
    kart('python', 'Python kodumu dönüştür', 'Bir veya birkaç .py seçin; fonksiyonları araca çevrilir.', async () => { const t = await cagir('pySec'); if (t) { taslak = t; ciz(); } }),
    kart('package', 'Paketten ekle', 'Size gönderilen .evrenskill veya .zip dosyası.', () => cagir('paketSec')),
    kart('folder', 'Klasörden ekle', 'İçinde SKILL.md bulunan bir klasör.', () => cagir('klasorIceAktar'))),
    alan('İnternetten ekle', el('div', { sinif: 'sira' }, adres, is('Getir', () => cagir('adresIceAktar', { adres: adres.value }), { sonuc, surerken: 'İndiriliyor…' })), "GitHub deposu, depo içindeki bir klasör veya paket adresi. SKILL.md kullanan başka skill'ler de çalışır."),
    alan('Boş skill başlat', el('div', { sinif: 'sira' }, ad, is('Oluştur', async () => { const b = ad.value.trim(); const id = b.toLocaleLowerCase('tr').replace(/[çğıöşü]/g, (c) => ({ ç: 'c', ğ: 'g', ı: 'i', ö: 'o', ş: 's', ü: 'u' })[c]).replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''); await cagir('bosSkill', { id, baslik: b }); ekleme = false; ac(id); }, { sonuc })), 'Örnek dosyalarla açılır, düzenleyicide yazarsınız.'),
    sonuc, el('button', { sinif: 'dugme', onclick: () => { ekleme = false; ciz(); } }, 'Kapat'));
}
async function ac(id) { taslak = null; ekleme = false; bolum = 'skiller'; acik = {}; ciz(); try { acik = await cagir('skillDetay', { id }); } catch (e) { acik = null; ciz(); hata.className = 'sonuc kotu'; hata.textContent = e.message; return; } ciz(); }
const geri = () => el('button', { sinif: 'dugme geri', onclick: () => { acik = taslak = null; ciz(); } }, '← Bütün skill\'ler');
const boyut = (b) => (b < 1024 ? `${b} B` : `${Math.round(b / 1024)} KB`);

function detayCiz(s) {
  const sonuc = el('div', { sinif: 'sonuc' }), cikti = el('pre', { sinif: 'cikti' });
  dinle.kutuphane = (m) => { cikti.textContent = (cikti.textContent + m).slice(-4000); cikti.scrollTop = 1e9; };
  const etkin = D.skiller.find((x) => x.id === s.id)?.etkin;
  const yenile = () => ac(s.id);
  return [geri(), el('h1', {}, s.baslik), el('p', { sinif: 'alt' }, s.aciklama, el('br'), [s.hazir ? 'Hazır skill' : s.yazar && `Yazan: ${s.yazar}`, s.surum && `Sürüm ${s.surum}`, s.asil && `GitHub'dan güncellendi, uygulamayla gelen: ${s.asil}`, s.kaynak].filter(Boolean).join(' · ')),
    !s.incelendi && el('div', { sinif: 'kutucuk' }, el('b', {}, "Bu skill dışarıdan geldi. Açmadan önce inceleyin."), el('p', { style: 'margin:4px 0' }, "Açtığınızda içindeki kod bu bilgisayarda sizin yetkinizle çalışır. Yalnızca güvendiğiniz kaynaktan geleni açın."),
      s.riskler.length || s.gizli.length ? el('ul', {}, s.riskler.map((r) => el('li', {}, r))) : el('span', { sinif: 'kucuk' }, 'Kodda komut çalıştırma, silme veya ağ erişimi izi bulunmadı. Bu tarama kesin güvence değildir.')),
    istegeBagli(s) && kutuCiz({ ...s, etkin }, true),
    el('div', { sinif: 'sira' }, !istegeBagli(s) && is(etkin ? 'Kapat' : s.incelendi ? 'Aç' : 'İnceledim, aç', async () => { await cagir('skillEtkin', { id: s.id, etkin: !etkin }); yenile(); }, { sinif: etkin ? '' : 'ana', sonuc }),
      is('Paketle ve paylaş', async () => { const y = await cagir('skillPaketle', { id: s.id }); return y ? `Paket hazır: ${y}` : undefined; }, { sonuc }), is('Klasörü göster', () => cagir('skillKlasor', { id: s.id }), { sonuc }),
      s.asil && is(`${s.asil} sürümüne dön`, async () => { await cagir('skillAsil', { id: s.id }); yenile(); }, { sonuc }),
      !s.hazir && is('Sil', async () => { if (await cagir('skillSil', { id: s.id })) { acik = null; ciz(); } }, { sonuc })), sonuc,
    !s.hazir && el('label', { sinif: 'sira', style: 'margin-top:12px' }, el('input', { type: 'checkbox', checked: s.sor, onchange: (e) => yaz('skillSor', { id: s.id, sor: e.target.checked }) }), 'Çalıştırmadan önce bana sor'),
    s.eksik.length > 0 && el('section', {}, el('h2', {}, 'Eksik kütüphaneler'), el('div', { sinif: 'sira' }, el('span', {}, s.eksik.join(', ')), is('Kur', async () => { await cagir('skillKutuphane', { id: s.id }); yenile(); }, { sonuc, surerken: 'Kuruluyor…' })), cikti),
    s.ayarlar.length > 0 && el('section', {}, el('h2', {}, 'Ayarlar'), s.ayarlar.map((a) => alan(a.etiket || a.ad, a.gizli ? (() => { const g = el('input', { type: 'password', autocomplete: 'off', placeholder: a.dolu ? 'Kayıtlı. Değiştirmek için yenisini yapıştırın' : 'Boş' }); return Object.assign(el('div', { sinif: 'sira' }, g, is('Kaydet', async () => { await cagir('skillAyarYaz', { id: s.id, ad: a.ad, deger: g.value }); yenile(); }, { sonuc }))); })() : metin(a.deger, (v) => yaz('skillAyarYaz', { id: s.id, ad: a.ad, deger: v })), a.yardim))),
    s.araclar.length > 0 && el('section', {}, el('h2', {}, 'Araçlar'), s.araclar.map((a) => el('details', { sinif: 'kutucuk' }, el('summary', {}, el('code', {}, a.ad), ' ', a.aciklama), deneCiz(s, a)))),
    el('section', {}, el('h2', {}, 'Dosyalar'), el('div', { sinif: 'dosyalist' }, s.dosyalar.map((d) => el('button', { title: d.yol, onclick: () => yaz('skillDosyaAc', { id: s.id, dosya: d.yol }) }, `${d.yol} (${boyut(d.boyut)})`)))),
    el('section', {}, el('h2', {}, 'Yönerge'), el('div', { sinif: 'kutucuk md', innerHTML: markdown(s.govde) }))];
}
function deneCiz(s, a) {
  const ornek = {};
  for (const [k, v] of Object.entries(a.parametreler?.properties || {})) if ((a.parametreler.required || []).includes(k) || v.default !== undefined) ornek[k] = v.default ?? (v.enum ? v.enum[0] : { integer: 0, number: 0, boolean: false, array: [], object: {} }[v.type] ?? '');
  const g = el('textarea', { rows: 5, value: JSON.stringify(ornek, null, 2), 'aria-label': 'Girdi' }), c = el('pre', { sinif: 'cikti' }), sonuc = el('div', { sinif: 'sonuc' }), d = el('div', { sinif: 'sira' });
  return el('div', { style: 'margin-top:10px' }, el('span', { sinif: 'etiket' }, 'Denemek için girdi (JSON)'), g, el('div', { sinif: 'sira', style: 'margin-top:8px' }, is('Çalıştır', async () => {
    c.textContent = ''; d.replaceChildren(); dinle.dene = (m) => { c.textContent = (c.textContent + m).slice(-6000); };
    const y = await cagir('skillDene', { id: s.id, arac: a.ad, girdi: g.value });
    d.replaceChildren(...(y.dosyalar || []).map((f) => el('button', { sinif: 'dugme', title: f, onclick: () => yaz('dosyaAc', { yol: f }) }, f.split(/[\\/]/).pop())));
    if (!y.ok) throw new Error(y.hata);
    c.textContent = [y.sonuc, y.cikti].filter(Boolean).join('\n\n'); return 'Çalıştı.';
  }, { sonuc, surerken: 'Çalışıyor…' })), sonuc, d, c);
}

function taslakCiz() {
  const t = taslak, sonuc = el('div', { sinif: 'sonuc' });
  t.id ??= t.ad; t.baslik ??= t.ad.replace(/-/g, ' ').replace(/^./, (c) => c.toLocaleUpperCase('tr')); t.surum ??= '1.0.0';
  t.aciklama ??= t.araclar.length === 1 && !t.araclar[0].zayif ? t.araclar[0].aciklama : '';
  const liste = (x) => x.split(',').map((k) => k.trim()).filter(Boolean);
  return [geri(), el('h1', {}, 'Python kodunu skill yap'), el('p', { sinif: 'alt' }, 'Kod çalıştırılmadan okundu. Bilgileri gözden geçirip ekleyin; asıl dosyanız değişmez.'),
    t.uyarilar.length > 0 && el('div', { sinif: 'kutucuk' }, el('b', {}, 'Dikkat'), el('ul', {}, t.uyarilar.map((u) => el('li', {}, u)))),
    el('div', { sinif: 'sira', style: 'margin-bottom:16px' }, is('Açıklamaları yapay zekâ yazsın', async () => {
      const y = await cagir('taslakYaz', { taslak: t });
      for (const k of ['baslik', 'aciklama', 'talimat']) if (typeof y[k] === 'string') t[k] = y[k]; else if (Array.isArray(y[k])) t[k] = y[k].join('\n');
      for (const a of t.araclar) { const b = y.araclar?.[a.ad]; if (!b) continue; if (b.aciklama) { a.aciklama = String(b.aciklama); delete a.zayif; } for (const [k, v] of Object.entries(b.parametreler || {})) if (a.parametreler.properties[k]) a.parametreler.properties[k].description = String(v); }
      ciz();
    }, { sonuc, surerken: 'Yazılıyor…' }), el('span', { sinif: 'kucuk', style: 'margin:0' }, 'Kodunuz seçili modele gönderilir.')), sonuc,
    alan('Ad', metin(t.baslik, (v) => (t.baslik = v))), alan('Kimlik', metin(t.id, (v) => (t.id = v)), 'Küçük harf, rakam ve tire. Sonradan değişmez.'),
    alan('Ne zaman kullanılsın?', metin(t.aciklama, (v) => (t.aciklama = v), { placeholder: "ör. Fatura PDF'lerinden tutar ve tarih çıkarmak için" }), "Ajan skill'i bu cümleye bakarak seçer."),
    el('h2', {}, 'Araçlar'), t.araclar.map((a) => el('div', { sinif: 'aracsec' }, el('input', { type: 'checkbox', checked: a.secili, 'aria-label': a.ad, onchange: (e) => (a.secili = e.target.checked) }), el('code', {}, `${a.ad}(${Object.keys(a.parametreler.properties).join(', ')})`), el('label', {}, el('input', { type: 'checkbox', checked: !!a.onay, onchange: (e) => (a.onay = e.target.checked) }), 'Her seferinde sor'), metin(a.aciklama, (v) => { a.aciklama = v; }, { 'aria-label': `${a.ad} açıklaması` }))),
    el('h2', {}, 'Ayrıntılar'), alan('Python kütüphaneleri', metin(t.gereksinimler.join(', '), (v) => (t.gereksinimler = liste(v))), 'Virgülle ayırın. Eksik olanlar ilk kullanımda sorularak kurulur.'),
    t.ayarlar.length > 0 && el('p', {}, `Kullanıcının dolduracağı ayarlar: ${t.ayarlar.map((x) => x.ad).join(', ')}`),
    alan('Modele notlar', el('textarea', { rows: 4, value: t.talimat || '', onchange: (e) => (t.talimat = e.target.value) }), 'İsteğe bağlı. Markdown yazabilirsiniz.'), alan('Yazan', metin(t.yazar, (v) => (t.yazar = v)), 'Paketi alan kişiler görür.'),
    t.riskler.length > 0 && el('p', { sinif: 'kucuk' }, `Kodda görülenler: ${t.riskler.join(', ')}.`),
    is("Skill'i ekle", async () => { document.activeElement?.blur(); const id = await cagir('taslakKaydet', { taslak: t }); taslak = null; ac(id); }, { sinif: 'ana', sonuc: hata })];
}

// ------------------------------------------------------------------ belgeler
function koleksiyonCiz() {
  const liste = el('div'), sonuc = el('div', { sinif: 'sonuc' });
  const yenile = async () => {
    const l = await cagir('koleksiyonlar');
    liste.replaceChildren(...(l.length ? l.map((k) => el('details', { sinif: 'kol' }, el('summary', {}, el('b', {}, k.ad), ` ${k.dosyalar.length} dosya`), el('ul', {}, k.dosyalar.map((d) => el('li', {}, d))), is('Koleksiyonu sil', async () => { await cagir('koleksiyonSil', { ad: k.ad }); await yenile(); }, { sonuc }))) : [el('p', { sinif: 'kucuk' }, 'Henüz belge eklenmedi.')]));
  };
  yenile().catch((e) => { sonuc.textContent = e.message; });
  return el('section', {}, el('h2', {}, 'Koleksiyonlarım'), liste, el('div', { sinif: 'sira' }, is('Belge ekle', async () => { await cagir('belgeEkle'); await yenile(); }, { sonuc, surerken: 'Ekleniyor…' })), sonuc);
}
function belgelerCiz() {
  const r = D.rag, sonuc = el('div', { sinif: 'sonuc' }), cikti = el('pre', { sinif: 'cikti' }), gomme = el('div', { sinif: 'sonuc' }), surum = el('span', { sinif: 'kucuk', style: 'margin:0' }, 'Sürüm denetleniyor…');
  const m = (k, b, a) => el('label', { sinif: 'sira', style: 'flex-wrap:nowrap;align-items:flex-start;margin-bottom:10px' }, el('input', { type: 'radio', name: 'motor', style: 'margin-top:3px', checked: r.motor === k, onchange: () => yaz('ragYaz', { motor: k }) }), el('span', {}, el('b', {}, b), el('small', { sinif: 'kucuk', style: 'margin:0' }, a)));
  const kur = is('Kur', async () => { const d = is('Durdur', () => cagir('durdur', { konu: 'rag' })); kur.after(d); dinle.rag = (x) => { cikti.textContent = (cikti.textContent + x).slice(-5000); cikti.scrollTop = 1e9; }; try { return `RAG-Anything ${await cagir('ragKur')} hazır.`; } finally { d.remove(); surumYaz(); } }, { sinif: 'ana', sonuc, surerken: 'Kuruluyor…' });
  const surumYaz = () => cagir('ragSurum').then(({ kurulu, son, yeni }) => { surum.textContent = kurulu ? `Kurulu sürüm ${kurulu}${yeni ? `, yeni sürüm ${son}. Güncelleme yaklaşık 350 MB indirir.` : son ? ', güncel' : ''}` : `Kurulu değil${son ? ` (son sürüm ${son})` : ''}`; kur.textContent = kurulu ? 'Güncelle' : 'Kur'; kur.hidden = !!kurulu && !yeni; });
  if (r.motor === 'raganything') surumYaz();
  const gs = D.saglayicilar.find((x) => x.id === (r.gommeSaglayici || D.saglayici));
  const oneri = el('datalist', { id: 'gomme' }, gs.modeller.map((x) => el('option', { value: x })));
  return [el('h1', {}, 'Belgeler (RAG)'), el('p', { sinif: 'alt' }, 'Belgelerinizi koleksiyonlara ekleyin; ajan sorularınızı onlara bakarak yanıtlasın.'),
    m('basit', 'Basit arama', 'Kurulum istemez, bilgisayarınızda çalışır. Metin içeren PDF, Word, PowerPoint, Excel ve kod dosyaları.'),
    m('raganything', 'RAG-Anything', 'Anlam ve ilişkiye göre arar; tablo, görsel ve taranmış belgeleri de işler. NogAi Studio ile kurulu gelir; bir gömme modeli ister. Belge eklerken modelinizi çok kez çağırır.'),
    m('kapali', 'Kapalı', 'Ajan belge araçlarını görmez.'),
    r.motor !== 'kapali' && koleksiyonCiz(),
    r.motor === 'raganything' && el('section', {}, el('h2', {}, 'RAG-Anything'), el('div', { sinif: 'sira' }, kur, surum), sonuc, cikti,
      el('h2', {}, 'Gömme (embedding) modeli'), alan('Sağlayıcı', secenek(r.gommeSaglayici, [['', 'Sohbetle aynı'], ...D.saglayicilar.filter((x) => !x.yerel).map((x) => [x.id, x.ad])], (v) => yaz('ragYaz', { gommeSaglayici: v })), 'Başka bir sağlayıcı seçerseniz anahtarını Model ve API bölümünden girin.'),
      oneri, alan('Model', el('div', { sinif: 'sira' }, metin(r.gommeModel, (v) => yaz('ragYaz', { gommeModel: v }), { list: 'gomme', placeholder: 'ör. text-embedding-3-small' }), is('Dene', async () => `Çalışıyor, vektör boyutu ${await cagir('gommeDene')}.`, { sonuc: gomme, surerken: 'Deneniyor…' })), r.gommeBoyut ? `Hazır (boyut ${r.gommeBoyut}).` : 'Kullanmadan önce Dene düğmesine basın.'), gomme,
      alan('Belge ayrıştırıcı', secenek(r.ayristirici, [['mineru', 'MinerU (varsayılan)'], ['docling', 'Docling'], ['paddleocr', 'PaddleOCR']], (v) => yaz('ragYaz', { ayristirici: v })), 'MinerU ilk belgede kendi modellerini internetten indirir (birkaç GB olabilir). Docling ve PaddleOCR ayrıca kurulum ister.'))];
}

// ------------------------------------------------------------------ ajan
function ajanCiz() {
  const py = el('small', {}, 'Denetleniyor…');
  cagir('pythonDurumu').then((p) => { py.textContent = p.surum ? `Kullanılan: Python ${p.surum} (${p.yol})` : `Python bulunamadı: ${p.yol}`; if (!p.surum) py.className = 'kotu'; });
  const cikti = metin(D.ciktiKlasoru, (v) => yaz('ajanYaz', { ciktiKlasoru: v }));
  return [el('h1', { style: 'margin-bottom:18px' }, 'Ajan ve görünüm'),
    alan('Tema', el('div', { sinif: 'sira' }, secenek(D.tema, [['koyu', 'Koyu'], ['acik', 'Açık'], ['sistem', 'Sistemin ayarını izle'], ...(D.tema === 'baska' ? [['baska', 'Listeden seçilen']] : [])], (v) => v !== 'baska' && yaz('temaYaz', { deger: v })), is('Diğer temalar', () => cagir('tema')))),
    alan('Dosya değişiklikleri', secenek(D.onayKipi, [['sor', 'Her değişiklikten önce sor'], ['duzenlemeler', 'Sormadan uygula, geri alabileyim']], (v) => yaz('ajanYaz', { onayKipi: v })), 'Terminal komutları bu ayardan bağımsız olarak sorulur. Turbo açıkken ikisi de sorulmaz.'),
    alan('Çıktı klasörü', el('div', { sinif: 'sira' }, cikti, is('Seç', async () => { const k = await cagir('klasorSec'); if (k) await cagir('ajanYaz', { ciktiKlasoru: k }); })), 'PDF, slayt ve görseller buraya kaydedilir. Göreli yol, açık klasörün içindedir.'),
    el('div', { sinif: 'alan' }, el('div', { sinif: 'sira' }, is('Proje hafızasını aç (NOGAI.md)', () => cagir('hafizaAc'))), el('small', {}, 'Ajanın bu klasörde her zaman uyacağı istekler ve notlar. "Bunu hatırla" dediğinizde ajan da buraya yazar.')),
    alan('Bir istekte en çok adım', el('input', { type: 'number', min: 1, max: 500, value: D.enCokAdim, onchange: (e) => yaz('ajanYaz', { enCokAdim: e.target.value }) })),
    alan('Sıcaklık', el('input', { type: 'number', min: 0, max: 2, step: 0.1, value: D.sicaklik, onchange: (e) => yaz('ajanYaz', { sicaklik: e.target.value }) }), 'Düşük değer tutarlı, yüksek değer değişken yanıt verir.'),
    (() => { const a = alan('Python yolu', metin(D.python, (v) => cagir('ajanYaz', { python: v }), { placeholder: 'Boş: NogAi ile gelen Python' })); a.append(py); return a; })(),
    el('h2', {}, 'Güncelleme'), (() => { const s = el('div', { sinif: 'sonuc' }); return el('div', {}, el('div', { sinif: 'sira', style: 'margin-bottom:12px' }, is('Güncellemeyi denetle', () => cagir('guncellemeDenetle'), { sonuc: s, surerken: 'Denetleniyor…' }), `Kurulu sürüm: ${D.surum}`), s, alan('Güncelleme kaynağı', metin(D.site, (v) => yaz('ajanYaz', { site: v }), { placeholder: D.siteVarsayilan || 'kullanici/depo' }), 'GitHub deposu (kullanici/depo). Uygulama deponun Releases sayfasındaki en yeni sürümü bulur ve bilgisayarınıza uygun dosyayı kurar. https:// ile başlayan site adresi de yazılabilir.')); })(),
    (() => { const s = el('div', { sinif: 'sonuc' }); return [el('h2', {}, 'Çalışma raporu (debug.md)'),
      el('div', { sinif: 'alan' }, el('label', { sinif: 'sira' }, el('input', { type: 'checkbox', checked: D.debug, onchange: (e) => yaz('ajanYaz', { debug: e.target.checked }) }), 'Her çalışmada rapor tut'), el('small', {}, 'Yapılan ve yapılamayan işler, hatalar ve her adımın süresi yazılır. Rapor yalnızca bu bilgisayarda durur; isteğinizin metni, belge içerikleri ve anahtarlar yazılmaz.')),
      el('div', { sinif: 'sira' }, is('Son 20 çalışmayı indir', () => cagir('debugIndir'), { sonuc: s }), is('Raporları sil', () => cagir('debugSil'), { sonuc: s })), s]; })()];
}

addEventListener('message', ({ data: m }) => {
  if (m.t === 'yanit') { const b = bekleyen.get(m.no); bekleyen.delete(m.no); if (m.hata !== undefined) b?.at(new Error(m.hata)); else b?.coz(m.sonuc); }
  else if (m.t === 'ilerleme') dinle[m.konu]?.(m.metin);
  else if (m.t === 'durum') {
    D = m.durum;
    // Yazarken veya iş sürerken ekranı sıfırlama.
    const o = document.activeElement;
    if (taslak || acik || ekleme || ana.querySelector('.dugme:disabled') || (o?.tagName === 'INPUT' && o.type === 'password' && o.value)) return;
    const y = scrollY, once = [...ana.querySelectorAll('.sonuc')].map((s) => [s.className, s.textContent]);
    ciz();
    const simdi = ana.querySelectorAll('.sonuc');
    if (simdi.length === once.length) simdi.forEach((s, i) => { [s.className, s.textContent] = once[i]; });
    scrollTo(0, y);
  } else if (m.t === 'masaustu') masaustuGeldi(m.d);
  else if (m.t === 'antigravity') antigravityGeldi(m.d);
  else if (m.t === 'git') { bolum = m.bolum; yerGor = m.yer || null; acik = null; M.yerel = null; taslak = m.taslak || null; ekleme = !!m.ekle; sartlar = null; if (m.paketler) { paketler = { bekle: true }; paketGetir(); } if (m.skill) ac(m.skill); else ciz(); }
});
cagir('basla').then((d) => { D = d; ciz(); });
