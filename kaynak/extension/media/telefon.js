'use strict';
/* global D, el, simge, alan, metin, is, yaz, cagir */
// Ayarlar > Telefon (P2P): 256-bit sıfır-sızıntılı karekod eşleştirme ve CGNAT yedeği.
function telefonCiz() {
  const t = D.telefon || { esli: false, bagli: false, sunucu: 'https://nogai.com.tr', kopru: false };
  const sonuc = el('div', { sinif: 'sonuc' });
  const durumMetin = t.bagli
    ? `Bağlı (${t.kip === 'p2p' ? '256-bit Saf P2P — sunucu devreden çıktı' : '256-bit Şifreli Köprü'})${t.cihaz ? ` · ${t.cihaz}` : ''}`
    : t.esli
      ? 'Eşli · Telefon bekleniyor (üst çubukta güvenlik bildirimi görünür)'
      : 'Eşli telefon yok';
  const rozetSinif = t.bagli ? 'bagli' : t.esli ? 'esli' : 'yok';

  const qrBolum = t.esli && t.qr
    ? el('div', { sinif: 'telKart' },
        el('div', { sinif: 'telQr' },
          el('img', { src: t.qr, alt: 'NogAi telefon eşleştirme karekodu' }),
          el('small', {}, 'Kamerayla veya nogai.com.tr PWA ile okutun')),
        el('div', {},
          el('div', { sinif: 'telRozet ' + rozetSinif }, simge(t.bagli ? 'pass-filled' : 'device-mobile'), durumMetin),
          el('p', { sinif: 'alt' }, '256-bit anahtar yalnızca bu bilgisayarın işletim sistemi kasasında ve telefonunuzda durur; sunucuya asla gönderilmez. Karekoddaki anahtar URL parçasında (#) taşınır ve tarayıcıdan sunucuya gitmez.'),
          el('div', { sinif: 'sira' },
            is('Yeni Karekod Üret', () => cagir('telefonYeni'), { sonuc }),
            is('.key Yedeği İndir', () => cagir('telefonAnahtarIndir'), { sonuc }),
            is('Eşleşmeyi Kopar', () => cagir('telefonKopar'), { sinif: 'telTehlike', sonuc }))))
    : el('div', { sinif: 'kutucuk' },
        el('div', { sinif: 'telRozet yok' }, simge('device-mobile'), durumMetin),
        el('p', {}, 'Telefonunuzu 256-bit sıfır-sızıntılı P2P ile bu bilgisayara bağlayın. Sohbetler, taslaklar, kod farkları, onay kartları ve canlı PowerShell terminali telefonunuzla anlık senkronlanır.'),
        el('div', { sinif: 'sira' },
          is('Karekod Oluştur ve Eşleştir', () => cagir('telefonYeni'), { sinif: 'ana', sonuc }),
          is('.key Dosyası Yükle', () => cagir('telefonAnahtarYukle'), { sonuc })));

  return [
    el('h1', {}, 'Telefon (256-Bit P2P)'),
    el('p', { sinif: 'alt' }, 'Bilgisayarınızı nogai.com.tr PWA ekranından karekod okutarak telefonunuzla yönetin. P2P açıldığı saniye tanıştırma sunucusu devreden çıkar.'),
    qrBolum,
    sonuc,
    el('h2', {}, 'Bağlantı Ayarları'),
    alan(
      'Tanıştırma ve PWA Sunucusu',
      metin(t.sunucu || 'https://nogai.com.tr', (v) => yaz('telefonAyar', { sunucu: v }), { placeholder: 'https://nogai.com.tr' }),
      'Varsayılan: https://nogai.com.tr (SSL / WSS zorunludur).'
    ),
    el('div', { sinif: 'alan' },
      el('label', { sinif: 'sira' },
        el('input', { type: 'checkbox', checked: !!t.kopru, onchange: (e) => yaz('telefonAyar', { kopru: e.target.checked }) }),
        'CGNAT 256-bit şifreli köprü yedeği'),
      el('small', {}, 'Varsayılan %100 Saf P2P\'dir. Hem ev interneti hem mobil operatör katı Simetrik CGNAT uygularsa bu kutuyu işaretleyin; sunucu içeriği yine hiç çözemeden yalnızca 256-bit şifreli baytları taşır.')),
    el('div', { sinif: 'kutucuk' },
      el('b', {}, 'Güvenlik Özeti'),
      el('p', {}, '• 5 dakikada bir değişen anonim HMAC-SHA256 buluşma odası'),
      el('p', {}, '• Tanışma paketleri (SDP/ICE) HKDF + AES-256-GCM şifreli (MITM koruması)'),
      el('p', {}, '• Geçici ECDH P-256 + 256-bit anahtar ile İleri Gizlilik (PFS) ve Replay koruması'),
      el('p', {}, '• Eşli telefon varken NogAi üst çubuğunda her zaman kırmızı güvenlik bildirimi görünür; kendi eşliğiniz değilse tek tıkla koparabilirsiniz.')),
  ];
}
