---
name: veri-analizi
description: "Bir veya birden çok CSV, Excel, SPSS, SQLite ve Word tablosunu birlikte inceler, tablolar arası bağlantıları bulur, SQL Server, MySQL ve PostgreSQL sunucularına bağlanır, SQL ile sorgular; istatistik testleri, grafik ve temel makine öğrenmesi yapar. Veri, tablo veya veritabanı analizi istendiğinde kullan."
---

# Veri analizi

Veriye bir veri analisti gibi yaklaş: önce tanı, sonra sor, sonra hesapla, sonra denetle.

## Sıra
1. **Tanı.** `veri_tani` çağır. Bütün dosyaları okur; tabloları, sütunları, örnek satırları ve tablolar arası bağlantıları verir. Dosyaları kendin tek tek açma, bunun için betik yazma. Veri bir sunucudaysa aşağıdaki "Veritabanı sunucusu" bölümüne uy.
2. **Konuyu öğren.** Çıktıda konu yazılıysa sorma. Yazılı değilse `kullaniciya_sor` ile tek soru sor: `aciklama` alanına tablolardan ne anladığını yaz, verinin ne ile ilgili olduğunu, neyi öğrenmek istediğini ve anlamı belirsiz sütunları sor. Yanıtı `veri_tani` aracına `konu` ve `soru` olarak ver, saklanır. Turbo açıksa sorma; varsayımını yaz ve sürdür.
3. **Bağlantıları değerlendir.** "Tanımlı" ve "yüksek" olanları kullan. "Orta" olanı konuya göre tart, birkaç satırla sına. Konuya uymayanı `cikar` ile çıkar. Aracın bulamadığı ama konudan anlaşılan bağı kendin sorguyla dene ve eşleşme oranını say.
4. **Sorgula.** `veri_sorgula` ile soruyu küçük adımlarla yanıtla. Önce kaba sayılar, sonra kırılımlar.
5. **Denetle.** Her sonuçtaki "Denetim" notlarını oku ve gerekirse sorguyu düzelt. Ana sonucu ikinci bir yoldan doğrula: toplamı birleştirmesiz tablodaki toplamla, satır sayısını beklenenle karşılaştır.
6. **Anlat.** Önce sorunun yanıtını yaz, sonra dayandığı sayıları. Dışarıda kalan satırları, eksik veriyi, yaptığın varsayımı ve verinin yanıtlayamadığını söyle. Uygunsa bir grafik ekle.

## SQL kuralları
- Dosyalarda SQLite, sunucuda çıktının başında yazan söz dizimi. Yalnızca SELECT ve WITH. Tablo adını çıktıdaki gibi, sütun adını her zaman çift tırnakla yaz: n."Ders Adı".
- Birleştirme koşulunu çıktıdaki ON satırından al. `__anahtar` ile biten sütunlar yazımı farklı değerleri (007 ile 7, BİL ile bil) eşleştirmek içindir.
- Karşılıksız satır varsa LEFT JOIN kullan ve kaç satırın eşleşmediğini yaz.
- Aynı ana tabloya bağlı iki ayrıntı tablosunu doğrudan birleştirme; her birini önce ayrı alt sorguda grupla. Yoksa toplamlar şişer.
- Oranlarda 1.0 * ile çarp. Ek işlevler: medyan(x), std_sapma(x), kucuk(x) (Türkçe küçük harf), anahtar(x).
- Aynı yapıdaki dosyaları UNION ALL ile ekle, hangi dosyadan geldiğini sütun olarak yaz.

## Veritabanı sunucusu
- Kullanıcı SQL Server, MySQL, MariaDB, PostgreSQL, sunucu veya "projedeki veritabanı" derse önce `veri_sunuculari` çağır. Kayıtlı bağlantıyı `kaynaklar` alanına tek başına yaz: ["sunucu:Ad"]. Dosyayla karıştırma.
- Bağlantı yoksa kullanıcıyı Veri analizi sayfasındaki "Sunucuya bağlan" düğmesine yönlendir. Parola isteme, sohbete yazdırma, ayar dosyalarından okuma; kendin betikle bağlanma.
- `veri_tani` en çok bağlantılı 50 tablonun ilk satırlarını inceler, sorgular sunucuda canlı ve bütün veride çalışır. Gereken tablo "İncelenmeyen" listesindeyse `tablolar` alanına yaz. Özetlerdeki en küçük, en büyük ve ortalama ilk satırlardansa asıl değeri sorguyla hesapla.
- Sunucu yalnızca okunur. Büyük tabloyu olduğu gibi çekme; sunucuda süz ve grupla. İstatistik, grafik veya makine öğrenmesi için gereken satır ve sütunları `veri_sorgula` ile `kaydet` seçeneğini kullanarak dosyaya al, sonra o dosyayı kullan.
- medyan, std_sapma, kucuk, anahtar ve `__anahtar` sütunları sunucuda yoktur; çıktıdaki ON koşulunu olduğu gibi kullan.

## Test, grafik, model
- Bu araçlar tek tablo ister. Birden çok tablodan veri gerekiyorsa önce `veri_birlestir` veya `kaydet` seçeneğiyle dosya üret, o dosyayı kullan.
- Araştırma sorusuna uygun testi seç; varsayımı `normallik` ile denetle. Ölçümü bağımlı veriye (aynı öğrencinin birden çok notu) bağımsız örneklem testi uygulama; önce kişi başına özetle.
- Sonucu yazarken yalnızca araç çıktısındaki sayıları kullan: test değeri, serbestlik derecesi, p, etki büyüklüğü ve n. Anlamlı bulunmayan sonucu da yaz. Çok sayıda test yaptıysan belirt.
- Grafik için `grafik_ciz` kullan. Çubuk veya bant neyi gösteriyorsa (SS, SH, GA) şekil altı yazısında belirt.
- Makine öğrenmesinde taban çizgisiyle karşılaştır. Özellik önemi ve ilişki nedensellik göstermez. Hedefin kendisinden türetilmiş sütunu özelliklerden çıkar.
