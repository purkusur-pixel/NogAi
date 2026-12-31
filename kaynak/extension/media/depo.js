'use strict';
/* global D, el, simge, cagir, is, alan, secenek, metin, isle, satirSonuc, ciz */
// Ayarlar > GitHub ve depolar. Yazılanlar R'de tutulur; sayfa yeniden çizilse de kalır.
const R = { tur: 'github', adres: '', kullanici: '', kok: '', depo: '', dal: '', dogrudan: false, liste: null };

function depoCiz() {
  const v = D.depo, t = v.turler.find((x) => x.id === R.tur);
  return [el('h1', {}, 'GitHub ve depolar'), el('p', { sinif: 'alt' }, 'Hesabınızı bir kez bağlayın. Sonra sohbete "bu klasörü kullanici/depo deposuna gönder" veya "kullanici/depo deposunu indir" yazmanız yeter.'),
    ...hesapCiz(v), ...baglaCiz(t, v), ...eslesmeCiz(v)];
}

function hesapCiz(v) {
  if (!v.hesaplar.length) return [];
  return [el('h2', {}, 'Bağlı hesaplar'), el('div', { sinif: 'liste' }, v.hesaplar.map((h) => el('div', { sinif: 'satir' }, simge(h.tur === 'github' ? 'github' : 'repo'), el('div', { sinif: 'ana' }, el('b', {}, h.kullanici), el('span', {}, `${h.turAd} · ${h.adres.replace('https://', '')}`)), isle('Kaldır', 'dh', () => cagir('depoHesapSil', { id: h.id }))))), satirSonuc('dh')];
}

function baglaCiz(t, v) {
  const anahtar = el('input', { type: 'password', autocomplete: 'off', placeholder: 'Erişim anahtarı' }), api = t.id !== 'git';
  const sayfa = (tur, ad) => is(ad, () => cagir('depoAnahtarSayfasi', { tur, adres: R.adres }));
  const kutu = [
    alan('Servis', secenek(R.tur, v.turler.map((x) => [x.id, x.ad]), (d) => { R.tur = d; R.adres = ''; ciz(); })),
    t.id !== 'github' && alan('Sunucu adresi', metin(R.adres, (d) => { R.adres = d; }, { placeholder: t.adres || 'https://git.ornek.edu.tr' }), api ? 'Boş bırakırsanız yukarıdaki adres kullanılır. Kurumunuzun sunucusunu da yazabilirsiniz.' : 'Bitbucket veya kurumunuzun Git sunucusu.'),
    !api && alan('Kullanıcı adı', metin(R.kullanici, (d) => { R.kullanici = d; })),
    alan('Erişim anahtarı', el('div', { sinif: 'sira' }, anahtar, isle('Bağlan', 'db', async () => { const d = anahtar.value; anahtar.value = ''; return cagir('depoHesapEkle', { tur: R.tur, adres: R.adres, kullanici: R.kullanici, anahtar: d }); }, { sinif: 'ana', surerken: 'Bağlanıyor…' }), api && sayfa(R.tur, 'Anahtar al')),
      t.id === 'github' ? 'Anahtar al düğmesi GitHub sayfasını izinler seçili açar. En altta "Generate token" deyin, çıkan anahtarı buraya yapıştırın. Bu anahtar bütün depolarınıza erişir.' : t.id === 'gitea' ? 'Açılan sayfada repository ve user için "Read and write" izni seçin.' : 'Anahtar bu bilgisayarın kasasında şifreli durur, modele gönderilmez.'),
    t.id === 'github' && el('div', { sinif: 'alan' }, sayfa('githubDar', 'Yalnızca seçtiğim depolar için anahtar al'), el('small', {}, 'Daha dar izinli anahtar. Açılan sayfada depoları siz seçersiniz; NogAi bu anahtarla yeni depo açamaz. Anahtar 90 gün sonra yenilenir.')),
    t.id === 'github' && el('p', { sinif: 'kucuk' }, 'Anahtar bu bilgisayarın kasasında şifreli durur, modele gönderilmez.'), satirSonuc('db')];
  return v.hesaplar.length ? [el('details', { sinif: 'ekadres' }, el('summary', {}, 'Başka hesap bağla veya anahtarı yenile'), kutu)] : [el('h2', {}, 'Hesap bağla'), ...kutu];
}

function eslesmeCiz(v) {
  const kok = metin(R.kok || v.acik, (d) => { R.kok = d; }), depo = metin(R.depo, (d) => { R.depo = d; }, { placeholder: 'kullanici/depo', list: undefined });
  depo.setAttribute('list', 'depolistesi');
  const liste = el('datalist', { id: 'depolistesi' }, (R.liste || []).map((x) => el('option', { value: x })));
  depo.addEventListener('focus', () => { if (R.liste || !v.hesaplar.length) return; R.liste = []; cagir('depoListesi').then((l) => { R.liste = l; liste.replaceChildren(...l.map((x) => el('option', { value: x }))); }, () => { R.liste = null; }); });
  return [el('h2', {}, 'Klasör ve deposu'), el('p', { sinif: 'alt' }, 'Eşleştirdiğiniz klasör için sohbete yalnızca "gönder" yazmanız yeter. Sohbetten gönderdiğiniz klasörler de buraya eklenir.'),
    v.klasorler.length > 0 && el('div', { sinif: 'liste' }, v.klasorler.map((k) => el('div', { sinif: 'satir' }, simge('folder'), el('div', { sinif: 'ana', title: k.kok }, el('b', {}, k.kok.split(/[\\/]/).pop() || k.kok), el('span', { sinif: 'yol' }, `${k.depo.replace('https://', '')}${k.dal ? ` · ${k.dal}` : ''}`)),
      el('label', { sinif: 'sira kucuk' }, el('input', { type: 'checkbox', checked: k.dogrudan, onchange: (e) => cagir('depoEslesmeYaz', { ...k, dogrudan: e.target.checked }).catch(() => {}).finally(ciz) }), 'Sormadan gönder'), isle('Kaldır', 'de', () => cagir('depoEslesmeSil', { kok: k.kok }))))),
    alan('Klasör', el('div', { sinif: 'sira' }, kok, is('Seç', async () => { const k = await cagir('depoKlasorSec'); if (k) { R.kok = k; kok.value = k; } }))), alan('Depo', depo, 'Yeni bir ad yazarsanız ilk gönderimde onayınızla özel depo açılır.'), liste,
    alan('Dal', metin(R.dal, (d) => { R.dal = d; }, { placeholder: 'Boş: deponun ana dalı' })),
    el('div', { sinif: 'alan' }, el('label', { sinif: 'sira' }, el('input', { type: 'checkbox', checked: R.dogrudan, onchange: (e) => { R.dogrudan = e.target.checked; } }), 'Sormadan gönder'), el('small', {}, 'Kapalıyken gönderilecek dosyalar her seferinde bir kartta gösterilir ve onayınız istenir.')),
    isle('Eşleştir', 'de', async () => { const r = await cagir('depoEslesmeYaz', { kok: kok.value, depo: depo.value, dal: R.dal, dogrudan: R.dogrudan }); R.depo = R.dal = R.kok = ''; R.dogrudan = false; return r; }, { sinif: 'ana' }), satirSonuc('de')];
}
