---
name: surum-notlari
description: "Git geçmişinden kullanıcıların anlayacağı sürüm notu veya değişiklik listesi yazar. 'Sürüm notu', 'changelog', 'bu hafta ne değişti' isteklerinde kullan."
---

# Sürüm notu yaz

1. `git_gecmisi` çağır. Aralık verilmediyse son etiketten bugüne okur; tarih istendiyse `tarihten` kullan.
2. Projede eski notlar varsa (`CHANGELOG.md`, `GUNCELLEME.md`) oku ve biçimine uy. Yeni bölümü başa ekle, eskileri değiştirme.
3. Değişiklikleri kullanıcı gözüyle yeniden yaz:
   - "refactor", test, derleme ve bakım kayıtlarını, kullanıcı bir fark görmüyorsa atla.
   - Aynı işin birkaç kaydını tek maddede topla. Sonradan geri alınanı yazma.
   - Her madde ne değiştiğini ve kullanıcıya ne sağladığını tek cümleyle anlatsın. Dosya ve işlev adı yazma.
   - "UYUMU BOZUYOR" işaretlileri en başa al, kullanıcının ne yapması gerektiğini yaz.
4. Kayıttan ne olduğu anlaşılmıyorsa değişen dosyaya bak. Yine belirsizse maddeyi uydurma, sonda kullanıcıya sor.

Biçim örnek verilmediyse:

```
## 2.4.0 (15 Mart 2026)

### Yeni
### Değişen
### Düzeltilen
### Kaldırılan
```

Boş başlığı yazma. Güvenlik düzeltmesinde açığın nasıl kullanılacağını anlatma. Kayıtlardaki kişi adı ve e-postaları istenmedikçe yazma.
