'use strict';
/* global vs, el, simge, cagir, is, yaz, bolum, ciz */
// Ayarlar > Claude Desktop
let MD = null, mdKutu = null, mdDugme = null;
function masaustuGeldi(d) { MD = d; if (mdKutu?.isConnected) mdKutu.replaceChildren(...masaustuDurumu()); if (mdDugme?.isConnected && !mdDugme.disabled) mdDugme.textContent = mdYazi(); }
const mdYazi = () => (MD.acik ? 'Bağlantıyı kapat' : 'Bağlantıyı aç');
function masaustuDurumu() {
  const satir = (ok, t) => el('div', { sinif: 'sira' }, simge(ok ? 'pass-filled' : 'circle-large-outline', ok ? 'tamam' : ''), t), saat = (z) => new Date(z).toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit' });
  const DURUM = { onay: 'onayınızı bekliyor', suruyor: 'sürüyor', bitti: 'bitti', hata: 'hata', red: 'izin vermediniz' };
  if (!MD) return ['Denetleniyor…'];
  return [satir(MD.acik, MD.acik ? 'Bağlantı açık' : 'Bağlantı kapalı'),
    MD.acik && satir(!!MD.son, MD.son ? `Claude Desktop son olarak ${saat(MD.son)} bağlandı` : 'Claude Desktop bu açılışta henüz bağlanmadı'),
    el('p', { sinif: 'alt' }, `Çalışma klasörü: ${MD.klasor}`),
    MD.gunluk.length && el('div', { sinif: 'liste' }, MD.gunluk.map((g) => el('div', { sinif: 'satir' }, simge(g.durum === 'bitti' ? 'check' : g.durum === 'hata' || g.durum === 'red' ? 'error' : 'sync'), el('div', { sinif: 'ana' }, el('b', {}, g.ad), el('span', {}, [saat(g.zaman), DURUM[g.durum] || g.durum, g.ozet].filter(Boolean).join(' · '))))))].filter(Boolean);
}
function masaustuCiz() {
  const sonuc = el('div', { sinif: 'sonuc' });
  mdKutu = el('div', { sinif: 'yerel' }, masaustuDurumu());
  cagir('masaustuDurum').then((d) => { const once = MD?.acik; masaustuGeldi(d); if (once !== d.acik && bolum === 'masaustu') ciz(); }, () => {});
  return [el('h1', {}, 'Claude Desktop'), el('p', { sinif: 'alt' }, "NogAi skill'lerini Claude Desktop'a araç olarak ekleyin. Claude Desktop'ta yazarsınız, işi bu bilgisayardaki NogAi Studio yapar. Claude hesabınız ve aboneliğiniz Claude Desktop'ta kalır; NogAi Studio girişinizi görmez."),
    mdKutu,
    el('div', { sinif: 'sira' }, is("Claude Desktop'a ekle", async () => { const r = await cagir('masaustuEkle'); masaustuGeldi(await cagir('masaustuDurum')); return r; }, { sinif: 'ana', sonuc, surerken: 'Hazırlanıyor…' }),
      MD && (mdDugme = is(mdYazi(), async () => { await cagir('masaustuYaz', { acik: !MD.acik }); MD = await cagir('masaustuDurum'); setTimeout(ciz, 0); }, { sonuc }))), sonuc,
    el('h2', {}, 'Nasıl çalışır'), el('ul', {},
      el('li', {}, "Claude Desktop'u kendi sayfasından kurup giriş yapın, sonra yukarıdaki düğmeye basın ve açılan pencerede yüklemeyi onaylayın."),
      el('li', {}, "Claude Desktop'ta örneğin “NogAi skill'lerimi listele” veya “NogAi ile bu klasördeki makaleden slayt hazırla” yazın."),
      el('li', {}, 'NogAi Studio açık olmalı. Dosyalar yukarıda yazan çalışma klasöründen okunur ve oraya yazılır.'),
      el('li', {}, 'Dosya değiştirme, komut ve internete gönderme bu pencerede onayınıza gelir. Turbo bu bağlantıda geçerli değildir.')),
    el('h2', {}, 'Gizlilik'), el('p', { sinif: 'alt' }, "Araçların döndürdüğü metin, okunan dosyalar ve belge koleksiyonlarınızda bulunan bölümler de içinde, Claude Desktop'taki sohbete gider. Bir skill çalışma klasörünün dışındaki dosyayı kullanacaksa önce size sorulur. Dışarı çıkmaması gereken bir klasör açıkken bağlantıyı kapatın. API anahtarlarınız Claude Desktop'a verilmez. Özet, OCR, ses gibi ek işler NogAi Studio'da seçtiğiniz API'yi kullanır."),
    el('details', { sinif: 'ekadres' }, el('summary', {}, 'Elle ekleme ve kaldırma'), el('ol', {},
      el('li', {}, "Claude Desktop'ta Settings > Desktop app bölümünü açıp Extensions yanındaki Manage düğmesine basın. Menüde Extensions satırı varsa doğrudan onu seçin."), el('li', {}, 'İndirilenler klasöründeki NogAi-Studio-Claude-Desktop.mcpb dosyasını bu sayfanın üzerine sürükleyin ve Install deyin.'), el('li', {}, 'Extensions hiç görünmüyorsa kurumunuz eklentileri kapatmış olabilir; hesabın yöneticisine sorun.'), el('li', {}, "Kaldırmak için aynı Extensions sayfasında NogAi Studio'yu kaldırın.")),
      is('Dosyayı klasörde göster', () => cagir('masaustuKlasor'), { sonuc }))];
}
