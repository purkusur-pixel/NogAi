---
name: web-design-guidelines
description: "Site veya uygulama arayüzünü erişilebilirlik, form, odak, telefon ve performans kurallarına göre denetler, dosya:satır listesi verir. Arayüz inceleme isteklerinde kullan."
---

# Arayüz denetimi

1. `arayuz_denetle` ile taramayı yap. Model harcamaz.
2. İncelenecek sayfaların kodunu oku ve `kurallar.md` (`skill_oku`, dosya=kurallar.md) içindeki, taramanın göremediği kurallara bak.
3. Çalışan sitede `webapp-testing` açıksa `site_dene` ile telefon görünümünü ve etiketleri de denetle.
4. Bulguları dosyaya göre grupla, `dosya:satır sorun` biçiminde yaz. Kullanımı engelleyenler (klavyeyle ulaşılamayan düğme, etiketsiz alan, telefonda taşma) önce gelsin.
5. İstenmeden düzeltme yapma. Düzeltme istenirse küçük değişikliklerle ilerle, sonra taramayı yeniden çalıştır.

Taramanın her bulgusu hata değildir: kodu okuyup doğrula, uymayanı çıkar. Bileşen dosyalarında (.jsx, .vue) tarama daha az şey görür.
