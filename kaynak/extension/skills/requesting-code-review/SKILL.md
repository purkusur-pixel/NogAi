---
name: requesting-code-review
description: "Biten kodu, istenenle karşılaştırarak ikinci bir gözle inceler; hataları önem sırasıyla dosya:satır olarak yazar. İş bitince, birleştirmeden önce veya kullanıcı inceleme isteyince kullan."
---

# Kod inceleme

İnceleme salt okunurdur: dosya, dal ve git durumu değişmez. Kodu bu sohbette sen yazdıysan bunu raporda belirt; kendi kodunu inceleyen daha az hata görür. Yeni bir sohbette veya başka bir modelle yapılan inceleme daha güvenilirdir.

## Sıra

1. **İstenen neydi?** Kullanıcının isteğini, planı veya `NOGAI.md` dosyasını oku. Tek cümleyle yaz.
2. **Ne değişti?** `git status --short`, `git diff --stat`, `git diff`; işlenmiş değişiklik için `git diff <başlangıç>..HEAD`. Git yoksa hangi dosyalar olduğunu sor.
3. Değişen dosyaların yalnızca farkını değil çevresini de oku. Değişen işlevi kim çağırıyor, `metin_ara` ile bak.
4. Testleri çalıştır.
5. Değişiklik büyükse parça parça incele ve bunu söyle.

## Bak

- **İstekle uyum:** eksik kalan, fazladan eklenen, sessizce değişen davranış. İstekte yazmayan durumda makul bir kullanıcının beklentisi ölçüdür.
- **Doğruluk:** boş, sıfır, çok büyük, Türkçe harfli girdi; hata yolu; eşzamanlılık; kapatılmayan dosya ve bağlantı.
- **Veri ve güvenlik:** denetlenmeyen girdi, yetki, açık anahtar, geri alınamayan işlem, eski veriyle uyum.
- **Test:** gerçek davranışı mı sınıyor, taklidi mi.
- **Yapı:** tekrar, gereksiz soyutlama, projedeki düzene uymayan bölüm.

Her bulguyu yazmadan önce kodda doğrula. Hangi girdiyle ne olduğunu söyleyemiyorsan bulgu değil sorudur.

## Rapor

```
Karar: Hazır | Düzeltmeyle hazır | Hazır değil. Bir cümle neden.

Mutlaka düzeltilmeli
- dosya.py:42 Ne yanlış. Ne zaman olur, sonucu ne. Öneri.
Düzeltilmeli
- ...
İsteğe bağlı
- ...
Bakılmadı: ...
```

"Mutlaka" yalnızca hata, veri kaybı, güvenlik açığı ve çalışmayan özellik içindir. Biçim önerisini büyütme. Sorun yoksa sorun yok de, liste doldurma. Düzeltmeye kullanıcı isteyince geç.
