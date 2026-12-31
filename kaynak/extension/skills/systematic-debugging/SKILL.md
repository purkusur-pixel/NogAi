---
name: systematic-debugging
description: "Hata, başarısız test veya beklenmeyen davranışta düzeltme önermeden önce kök nedeni kanıtla bulur. Bir düzeltme işe yaramadıysa mutlaka kullan."
---

# Sistemli hata ayıklama

**Kök neden bulunmadan düzeltme yapılmaz.** Basit görünen hatada da, acelede de geçerlidir.

## 1. Kök neden

1. Hata iletisini ve izlemenin tamamını oku. Dosya, satır, kod.
2. Hatayı yeniden üret (`komut_calistir`). Üretilemiyorsa tahmin etme, veri topla: hangi girdi, hangi ortam, her seferinde mi.
3. Son değişikliklere bak: `git log -5 --stat`, `git diff`, yeni paket, ayar.
4. Birden çok parça varsa (tarayıcı, API, veritabanı) her sınırda gireni ve çıkanı geçici olarak yazdır, bir kez çalıştır, nerede bozulduğunu gör. Anahtar ve parola yazdırma.
5. Hatalı değeri geriye doğru izle: kim üretti, ona kim verdi. İlk bozulduğu yere kadar git. Zor durumda `kok-neden.md` oku.

## 2. Karşılaştır

Aynı projede çalışan benzer kodu bul. Aradaki bütün farkları yaz; "bu önemli olamaz" deme. Kütüphane kullanımını belgesinden doğrula.

## 3. Tek varsayım

"Neden X, çünkü Y" diye tek cümle yaz. Onu sınayan en küçük değişikliği yap. Tutmadıysa değişikliği geri al, yeni varsayım kur. Üst üste düzeltme yığma. Bilmiyorsan bilmediğini söyle.

## 4. Düzelt

1. Hatayı yakalayan en küçük testi yaz, başarısız olduğunu gör.
2. Belirtiyi değil nedeni düzelt. Tek değişiklik; yanına başka iyileştirme ekleme.
3. Testi ve projenin bütün testlerini çalıştır. Geçici çıktıları kaldır.
4. Üç düzeltme denendi ve olmadıysa dur. Sorun büyük olasılıkla tasarımda: bulduklarını kullanıcıya anlat, dördüncüyü denemeden önce konuş.

## Dur ve 1'e dön

- "Şimdilik şunu değiştireyim, bakalım."
- "Büyük olasılıkla budur."
- Birkaç şeyi aynı anda değiştirmek.
- `try/except` ile hatayı susturmak, bekleme süresi ekleyip geçmek, testi silmek.
- Her düzeltmenin başka yerde yeni hata çıkarması.

## Bildirirken

Kök neden, kanıtı (hangi çıktı gösterdi), yapılan değişiklik, çalıştırılan test. Doğrulanmayanı doğrulanmış gibi yazma. Neden dışarıdaysa (ağ, servis) baktıklarını yaz, zaman aşımı ve açık hata iletisi ekle.
