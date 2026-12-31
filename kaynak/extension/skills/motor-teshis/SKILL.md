---
name: motor-teshis
description: "Yerel görsel modeli açılmadığında, 'Görsel motoru açılıyor' yazısında takıldığında, çok yavaş kaldığında veya bellek hatası verdiğinde nedeni bulur."
---

# Görsel motoru teşhisi

1. Önce kullanıcıya görsel üretimini durdurmasını söyle. Aynı anda iki motor ekran kartı belleğine sığmayabilir.
2. `motor_teshis` aracını çağır. Birkaç dakika sürer. Kullanıcı yalnızca açılışı merak ediyorsa `uret=false` ver.
3. Raporun SONUÇ bölümünü sade Türkçe ile özetle ve tek bir sonraki adım öner. Raporda yazmayan bir nedeni kesinmiş gibi söyleme.

Raporun okunuşu:

- "Kilitlendi": motor, eski kapanma bekçisi yüzünden açılmıyor. NogAi Studio 1.7.2 veya sonrası gerekir.
- "PyTorch ekran kartını kullanamıyor": NVIDIA sürücüsü güncellenir.
- "OutOfMemoryError" veya "motor kendiliğinden kapandı": bellek yetmemiştir. Diğer programlar kapatılır, 768x768 denenir.
- "Eksik indirilmiş": Görsel modeli sayfasındaki indirme sürdürülür.

Uygulamadaki motorun son günlüğü `%LOCALAPPDATA%\EvrenStudio\gorsel\motor.log` dosyasındadır (Linux ve Mac'te ayar klasöründeki `gorsel/motor.log`).
Uygulama hiç açılmıyorsa aynı betik tek başına da çalışır: `python scripts/evren_teshis.py`.
