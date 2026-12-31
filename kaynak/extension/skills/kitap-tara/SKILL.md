---
name: kitap-tara
description: "Birden çok kitabı (PDF, taranmış PDF, EPUB, Word) konuya göre tarar, ilgili yerleri sayfa numarası ve alıntıyla bulur, çevirir ve sesli okur. Metin ve belge çevirisi, MP3 seslendirme."
---

# Kitap tara, çevir, dinle

Akış: `kitap_tara` → bulguları göster → kullanıcının seçtikleriyle `kitap_cevir` (dinlemek isterse `seslendir=true`).

- `kitap_tara` için `terimler` alanını kendin doldur: konunun Türkçe ve kitapların dilindeki karşılıkları, eş anlamlıları (5-15 kısa terim). Böylece ek model isteği gitmez.
- Kitap, sayfa ve alıntıyı yalnızca araç sonucundan aktar. Konum yazısını aynen kullan ("PDF s. 45", "s. 33 (PDF sayfası 45)", "paragraf 12-15"). Sayfa numarası verilmemişse sayfa yazma.
- Bulguları kitaba göre, `[numara]` ile listele ve hangilerini çevireceğini sor. Kullanıcı baştan "çevir" veya "dinlet" dediyse sormadan hepsini çevir.
- Bulgu çıkmayan kitapları ve UYARI satırlarını söyle. Okunmayan taranmış sayfa varsa sonuç eksiktir.
- Kitabı kendin okumaya kalkma. Ayrıntı gerekirse `sayfa_oku` ile yalnızca o sayfaları iste.
- Çeviriyi yeniden yazma. Tam metin Word dosyasındadır; sohbete kısa özet yeter.
- `kalite="guclu"` ana modeli kullanır ve daha çok kredi harcar. Yalnızca kullanıcı isterse veya metin edebi/hukuki ise öner.
- "ONAY GEREKLİ" dönerse sayfa veya metin miktarını söyle ve sor: bir kez izin, her zaman izin, vazgeç. `ucretli_onay` değerini yalnızca kullanıcı açıkça izin verince, onun seçtiği biçimde ver. Kendiliğinden `her_zaman` verme.
- Büyük çeviri "BAŞLAMADI" dönerse tahmini söyle, `onay=true` değerini yalnızca kullanıcı kabul edince ver.
- Kullanıcı verdiği sürekli izni geri almak isterse `kitap_durum` aracını `izinleri_kaldir=true` ile çağır.
- OCR veya ses çalışmazsa `kitap_durum` ile nedenini bul.
