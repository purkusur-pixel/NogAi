---
name: makine-ogrenmesi
description: "Sohbette tarif edilen makine öğrenmesi ve derin öğrenme işini hazır, denenmiş Python betikleriyle yapar: veriyi veya veritabanını inceler, uygun betiği seçip çalıştırır, sonucu açıklar. Tahmin, sınıflandırma, regresyon, satış veya talep tahmini, kümeleme, aykırı kayıt, metin ve resim sınıflandırma, sinir ağı, model eğitme istenince kullan."
---

# Makine öğrenmesi

Model kodu yazma. Betikler hazırdır; senin işin isteği anlamak, veriye bakıp doğru betiği ve ayarı seçmek, sonucu dürüstçe açıklamaktır.

## Sıra

1. **Veriyi bul.** Kullanıcı dosya adı vermediyse klasöre bak. Tek tablo yetiyorsa `ml_incele` çağır. Veri birden çok tabloda veya dosyadaysa önce veri-analizi skill'iyle (`veri_tani`, sonra `veri_sorgula` ve `kaydet: "csv"`, ya da `veri_birlestir`) tek dosya üret. Veri SQL Server, MySQL veya PostgreSQL sunucusundaysa aynı yolu izle: `veri_sunuculari` ile kayıtlı bağlantıyı bul, `veri_tani` ve `veri_sorgula` araçlarına `kaynaklar: ["sunucu:Ad"]` ver, `kaydet: "csv"` ile çıkan dosyayı kullan. Parola isteme. Her satır tahmin edilecek bir örnek olmalı: müşteri kaybı için satır başına bir müşteri. Sonuçtan sonra oluşan bilgiyi o tabloya koyma.
2. **Hedefi belirle.** Kullanıcının cümlesinden çıkar ve `ml_incele` aracını `hedef` ile yeniden çağır. Hedef gerçekten belirsizse tek soru sor; Turbo açıksa en olası hedefi seç ve bunu yaz.
3. **Çalıştır.** `ml_incele` sonundaki öneriyi `ml_calistir` ile çalıştır. Uyarıları (sızıntı, tekrarlanan varlık, tarih) isteğe göre tart.
4. **Açıkla.** Aşağıdaki kurallarla anlat. Yeni bir kaydın tahmini istenirse `ml_tahmin` kullan.

## Hangi betik

| Kullanıcı ne diyor | betik | Gerekenler |
|---|---|---|
| "kim ayrılır", "geçer mi kalır mı", "fiyatını tahmin et" | `tablo` | hedef |
| Aynısı, ama derin öğrenme veya sinir ağı istiyor | `derin_tablo` | hedef |
| "önümüzdeki ay ne kadar satarız", "yarınki değer" | `zaman_serisi` | hedef, zaman, isteğe bağlı grup, ufuk, siklik |
| "yorum olumlu mu", "dilekçe hangi birime gider" | `metin` | hedef, metin |
| "bu fotoğraflar hangi sınıf" | `resim` | klasor (her sınıf ayrı alt klasör) |
| "müşterileri grupla" | `kumeleme` | yok |
| "şüpheli, hatalı, olağan dışı kayıtlar" | `anomali` | yok |

## Doğrulama seçimi

- `rastgele`: satırlar birbirinden bağımsızsa.
- `grup`: aynı kişi, istasyon veya cihaz birden çok satırdaysa ve model yenileri için kullanılacaksa. İstasyon dışarıda bırakma (LOSO) budur: `dogrulama: "grup"`, `grup: "istasyon"`.
- `zaman`: geçmişten geleceğe tahmin yapılacaksa.
- Daha yüksek sonuç verdiği için `rastgele` seçme. Farklı doğrulamayla ölçülen sonuçları yan yana kıyaslama.

## Sonucu anlatırken

- Önce sorunun yanıtını düz cümleyle yaz, sonra test sonucunu tabanla birlikte ver. Yalnızca araç çıktısındaki sayıları kullan.
- "Taban" hep aynı şeyi söyleyen tahmindir. Model onu geçemediyse işe yaramadığını açıkça söyle; başka ayarla güzel sonuç çıkana kadar deneme yapma. Kaç deneme yaptığını yaz.
- Dengesiz sınıfta doğruluğa değil az görülen sınıfın duyarlılığına ve kesinliğine bak.
- Sütun etkisi neden-sonuç değildir.
- Çıkan uyarıları ve notları atlama. Kişiler hakkında karar verilecekse (öğrenci, personel, hasta) sonucun tek başına karar gerekçesi olmaması gerektiğini söyle.

## Derin öğrenme ve ekler

`derin_tablo`, `resim` ve `modeller: ["gru"]` PyTorch ister, `xgboost` kendi paketini. Kurulu değilse araç söyler; `ml_kur` ile kur, sonra aynı çağrıyı yinele. `resim` ilk kullanımda hazır ResNet18 ağırlığını indirir; internet yoksa `modeller: ["cnn"]`. `ince_ayar: true` en iyi modelin ayarlarını arar, birkaç kat uzun sürer; kullanıcı daha iyi sonuç isterse kullan.

Betiklerin karşılamadığı bir iş (öneri sistemi, nesne tanıma, SHAP, dil modeli eğitimi) istenirse python-araclari skill'inde `arac_ara` ile bak. Betiği değiştirmek gerekiyorsa çalışma klasöründeki `kod/` içindeki kopyayı düzenleyip çalıştır; `ortak.py` veri okuma, bölme ve rapor işlevlerini içerir.
