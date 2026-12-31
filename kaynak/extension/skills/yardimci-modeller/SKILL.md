---
name: yardimci-modeller
description: "Taranmış sayfadan yazı okuma (OCR), ses tanıma, görsel sorma, uzun belge özetleme, çeviri ve sınıflama işlerini Evren'in uygun modellerine yaptırır; ana modelin kredisini korur."
---

# Yardımcı modeller

- Uzun belgeyi kendin okumak yerine `metin_isle` ile soru sor; sana yalnızca yanıt gelir.
- Çeviri, dil düzeltme gibi bütün metnin yeniden yazıldığı işlerde `tur: donustur` kullan; sonuç dosyaya yazılır.
- `yazi_oku` PDF'te metin katmanı olan sayfaları OCR'sız okur. "Elle bakılması gereken sayfalar" uyarısını kullanıcıya ilet.
- Yardımcı modelin yanıtı da yanılabilir: rakam, ad ve alıntıları kullanmadan önce kaynak satırından doğrula.
