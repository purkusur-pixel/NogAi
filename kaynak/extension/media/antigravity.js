'use strict';
/* global el, simge, alan, secenek, cagir, is, yaz, bolum, ciz */
// Ayarlar > Antigravity (MCP)
let AG = null, agKutu = null;

function antigravityGeldi(d) {
  AG = d;
  if (agKutu?.isConnected) agKutu.replaceChildren(...antigravityDurumu());
}

function antigravityDurumu() {
  const satir = (ok, t) => el('div', { sinif: 'sira' }, simge(ok ? 'pass-filled' : 'circle-large-outline', ok ? 'tamam' : ''), t);
  const saat = (z) => new Date(z).toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
  const DURUM = { suruyor: 'sürüyor', bitti: 'tamamlandı', hata: 'hata' };
  if (!AG) return ['Denetleniyor…'];
  return [
    satir(AG.acik, AG.acik ? `Canlı MCP köprüsü açık (127.0.0.1:${AG.port} · ${AG.aracSayisi} tam kontrol aracı)` : 'Canlı MCP köprüsü kapalı'),
    AG.acik && satir(!!AG.son, AG.son ? `Antigravity son olarak ${saat(AG.son)} komut gönderdi` : 'Bu açılışta henüz MCP çağrısı gelmedi (hazır bekliyor)'),
    el('p', { sinif: 'alt' }, `Açık klasör: ${AG.klasor}`),
    AG.gunluk?.length > 0 && el('div', { sinif: 'liste' }, AG.gunluk.map((g) => el('div', { sinif: 'satir' },
      simge(g.durum === 'bitti' ? 'check' : g.durum === 'hata' ? 'error' : 'sync'),
      el('div', { sinif: 'ana' }, el('b', {}, g.ad), el('span', {}, [saat(g.zaman), DURUM[g.durum] || g.durum, g.ozet].filter(Boolean).join(' · ')))))),
  ].filter(Boolean);
}

function antigravityCiz() {
  const sonuc = el('div', { sinif: 'sonuc' });
  agKutu = el('div', { sinif: 'yerel agKart' }, antigravityDurumu());
  cagir('antigravityDurum').then((d) => {
    const ilk = !AG;
    antigravityGeldi(d);
    if (ilk && bolum === 'antigravity') ciz();
  }, () => {});
  const ayar = AG?.ayar || { acik: true, onayKipi: 'otomatik', kodCalistir: true };
  return [
    el('h1', {}, 'Antigravity (Tam Kontrol MCP)'),
    el('p', { sinif: 'alt' }, "NogAi Studio'yu Google Antigravity, Python/Node betikleri veya herhangi bir MCP istemcisi üzerinden kodla tamamen yönetin: sohbet başlatma ve okuma, onaylar, Turbo, 55+ skill, model/API seçimi, proje geçişi, güncelleme ve canlı JS/VS Code API çalıştırma."),
    agKutu,
    el('div', { sinif: 'sira' },
      is("Antigravity'ye ekle / Güncelle", async () => { const r = await cagir('antigravityEkle'); antigravityGeldi(await cagir('antigravityDurum')); return r; }, { sinif: 'ana', sonuc, surerken: 'Kuruluyor…' }),
      AG && is(AG.acik ? 'Köprüyü kapat' : 'Köprüyü aç', async () => { AG = await cagir('antigravityYaz', { acik: !AG.acik }); setTimeout(ciz, 0); }, { sonuc }),
      is('MCP JSON kopyala', () => cagir('antigravityKopyala'), { sonuc })
    ),
    sonuc,
    el('h2', {}, 'Kontrol ve Yetki Ayarları'),
    alan(
      'İzin kipi',
      secenek(ayar.onayKipi || 'otomatik', [
        ['otomatik', 'Tam otonom kontrol — Antigravity sormadan çalıştırsın (Turbo yedekli)'],
        ['sor', 'Onaylı kontrol — Dosya değiştirme ve komutları NogAi penceresinde bana sor'],
      ], async (v) => { AG = await cagir('antigravityYaz', { onayKipi: v }); }),
      'Tam otonom kipte Antigravity ajan veya araç çalıştırırken diyalog penceresinde takılmaz; değişiklikten önce otomatik yedek alınır.'
    ),
    el('div', { sinif: 'alan' },
      el('label', { sinif: 'sira' },
        el('input', { type: 'checkbox', checked: ayar.kodCalistir !== false, onchange: async (e) => { AG = await cagir('antigravityYaz', { kodCalistir: e.target.checked }); } }),
        'Canlı JavaScript ve VS Code API kontrolü (nogai_kod_calistir)'),
      el('small', {}, "Açıkken Antigravity, NogAi Studio'nun iç nesnelerine (sohbet, ayarlar, skiller, rag, gorsel, vscode) doğrudan kodla erişip özel otomasyonlar çalıştırabilir.")),
    AG?.mcpJson && el('details', { sinif: 'ekadres' },
      el('summary', {}, 'Elle MCP yapılandırması (mcp_config.json)'),
      el('p', { sinif: 'alt' }, 'Başka bir MCP istemcisinden (Cursor, VS Code, Codex, Windsurf) bağlanmak için aşağıdaki yapılandırmayı kullanın. NogAi Studio kapalıyken bile sunucu yanıt verir ve uygulamayı başlatabilir:'),
      el('pre', { sinif: 'cikti agKod' }, AG.mcpJson)),
    el('div', { sinif: 'kutucuk' },
      el('b', {}, 'Güvenlik Mimarisi'),
      el('p', {}, '• Yalnızca bu bilgisayardan (127.0.0.1) erişilir; dış ağa ve tarayıcı Origin isteklerine kapalıdır.'),
      el('p', {}, '• Her açılışta 256-bit tek kullanımlık kriptografik Bearer belirteci üretilir ve 0600 izinli yerel dosyada tutulur.'),
      el('p', {}, '• API anahtarlarınız ve kasa sırlarınız MCP durum çıktılarında asla düz metin olarak döndürülmez.')),
  ];
}
