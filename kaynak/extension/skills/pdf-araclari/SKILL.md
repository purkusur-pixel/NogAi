---
name: pdf-araclari
description: "Hazır PDF'ler üzerinde işlem: birleştir, böl, sayfa çıkar/sil/sırala/döndür, Word/PowerPoint/metin/görsele çevir, Word/Excel/görselden PDF, filigran, sayfa no, imza, karartma, küçültme, parola."
---

# PDF araçları

Var olan PDF'i değiştirmek veya çevirmek için kullan. Sıfırdan rapor yazmak `pdf-olustur`, taranmış yazıyı okumak (OCR) ve seslendirmek `kitap-tara` işidir.

- Her araç yeni dosya üretir, özgün dosya değişmez. Art arda işlemde önceki aracın verdiği yolu kullan ve sonda yalnızca son dosyayı bildir.
- Dosyayı tanımıyorsan önce `pdf_bilgi` çağır. Sayfa numaraları PDF'teki sıradır, kâğıtta yazan numara değil.
- "Şu sayfalardan yeni PDF" için `islem=cikar`, "şu sayfaları kaldır" için `islem=sil`.
- Birleştirirken yalnızca bazı sayfalar istenirse `sayfalar` alanını `pdf_sayfa_birlestir` içinde ver; önce bölmene gerek yok.
- Word'e çevirmede `akan` ile başla. Kullanıcı görünümün aynı kalmasını isterse `duzen`.
- Aracın DİKKAT ve UYARI satırlarını kullanıcıya aynen aktar.

## Karartma

- Kişisel veri isteniyorsa `kaliplar` kullan, adları `metinler` ile ver. Adın farklı yazılışlarını (yalnız soyadı, kısaltma) ayrıca ekle.
- Ne silineceği kesin değilse veya alan veriyorsan önce `onizle=true` ile göster, kullanıcı onaylayınca karart.
- Taranmış sayfada ve görselin içindeki yazıda arama çalışmaz; `alanlar` gerekir. "Hepsi karartıldı" deme, denetlenmeyen sayfaları söyle.

## Parola

- Parolayı yalnızca kullanıcı verir. Tahmin etme, kırmayı önerme. Sahip parolası isteyen belgede kısıtı aşmaya çalışma.
- Kullanıcı parolayı sohbete yazmak istemezse skill ayarındaki "PDF parolası" alanını öner; `parola` boş bırakılınca o kullanılır.

## İmza

- `yakin_metin` ile imza sahibinin adını ver. İmza görselini kullanıcı sağlar; imza çizme veya başka belgeden imza kopyalama. Bunun e-imza olmadığını söyle.
