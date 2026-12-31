---
name: handoff
description: "Sohbetteki işi, yeni bir sohbetin veya başka bir ajanın kaldığı yerden sürdürebileceği kısa bir devir dosyasına yazar. 'Devret', 'yeni sohbete geçelim', 'handoff' denince kullan."
---

# İşi devret

`dosya_yaz` ile proje klasörüne `DEVIR.md` yaz. Aynı ad varsa önce oku; eski iş bittiyse üstüne yaz, sürüyorsa `DEVIR-<konu>.md` kullan. En çok bir sayfa.

Yazmadan önce durumu denetle: `git status --short`, son testin sonucu, değişen dosyalar. Hatırladığını değil gördüğünü yaz.

```
# Devir: <iş>
Yazıldı: <tarih, saat>. Durum o ana aittir; başlamadan önce denetle.

## Amaç
Kullanıcının istediği, kendi sözlerine yakın.
## Durum
Biten (nasıl doğrulandı), yarım kalan (hangi dosya), denenmeyen.
## Kararlar
Karar ve nedeni. Denenip bırakılan yollar ve neden bırakıldığı.
## Sıradaki adım
Tek somut adım: dosya, komut, beklenen sonuç. Sonra gelenler.
## Dosyalar
Yol ve bir cümle.
## Skill'ler
Sıradaki iş için gerekenler.
## Kullanıcıdan beklenen
Yanıtlanmamış sorular.
```

- Dosyalarda, planda veya git geçmişinde yazılı olanı kopyalama, yolunu ver.
- Parola, anahtar ve gereksiz kişisel bilgi yazma.
- Kullanıcı sonraki sohbette ne yapılacağını söylediyse dosyayı ona göre yaz.
- Kalıcı kurallar buraya değil `NOGAI.md` dosyasına aittir; eklemeyi öner.

Bitince kullanıcıya yeni sohbette yazacağı cümleyi ver: "DEVIR.md dosyasını oku ve sürdür."
