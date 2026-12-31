---
name: dosya-duzenle
description: "Dağınık klasörü düzenler: türe, tarihe veya içeriğe göre klasörlere ayırır, dosyalara anlaşılır ad verir, aynı dosyaları bulur, faturaları adlandırıp listeler. Önce plan gösterir, onayla taşır, geri alabilir; hiçbir şeyi silmez."
---

# Dosya düzenle

1. `dosya_tara` ile klasöre bak. Yazılım projelerine ve gizli dosyalara dokunulmaz.
2. Düzeni seç:
   - Basit ayırma: `dosya_plan` ile `kural: "tur"`, `"ay"` veya `"yil"`.
   - Konuya göre ya da yeniden adlandırarak: `tasimalar` listesini kendin yaz. Ad belirsizse dosyayı açıp içeriğine bak; emin olmadığını taşıma.
3. Planı kullanıcıya özetle: hangi klasöre kaç dosya, birkaç örnek. Klasör sayısı az olsun (5-9), ad derinliği 2'yi geçmesin.
4. Kullanıcı uygun bulursa `dosya_uygula`. Plan numarasını yanıtına yaz; `dosya_geri_al` aynı numarayla geri alır.

## Aynı dosyalar

`dosya_tara` içeriği birebir aynı olanları gösterir. Silme aracı yoktur: fazlaları `Aynı dosyalar/` klasörüne taşımayı öner, silmeyi kullanıcıya bırak. En eski tarihli olan özgün olmayabilir; hangisinin kalacağını kullanıcı seçsin.

## Fatura ve fişler

Her faturayı oku; tarih, satıcı, fatura numarası, tutar ve para birimini çıkar. Ad biçimi: `2026-03-15 Satıcı - Fatura 1234.pdf`. Yıl ve satıcıya göre klasörle, Excel veya CSV listesi hazırla. Okunamayan alanı boş bırakıp listede işaretle; tutarı tahmin etme. Vergi yorumu yapma.

## Kurallar

- Uzantı değiştirme, var olan dosyanın üzerine yazma; araç zaten izin vermez.
- Eşitlenen klasörlerde (OneDrive, Google Drive, Dropbox) taşımanın diğer cihazlara da yansıyacağını söyle.
- Bir belgenin veya programın bağlandığı dosyalar taşınınca bağlantı kopabilir; `.tex`, video projesi, Access gibi dosyaların yanındakileri birlikte tut.
