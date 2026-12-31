---
name: akademik-kanit
description: "Kaynakların gerçek olduğunu, geri çekilip çekilmediğini ve yazılan iddiayı destekleyip desteklemediğini denetler; yayınlardan alıntılı kanıt tablosu çıkarır."
---

# Kaynak denetimi ve kanıt

- Kaynakçası olan bir metni teslim etmeden önce `makale_denetle` çalıştır. Yalnızca künyeler verildiyse `kaynak_denetle`, tek cümle ve tek kaynak için `iddia_denetle` kullan.
- Sonuçları olduğu gibi aktar. “Bulunamadı”, “denetlenemedi” ve “doğrulanamadı” durumlarını gizleme, “muhtemelen doğru” diye yumuşatma. Bunları metinde açıkça işaretle veya kullanıcıya sor.
- “Bulunamadı” uydurma demek değildir. “DOI geçersiz” ve “DOI başka bir yayına ait” güçlü uydurma belirtisidir.
- Geri çekilmiş kaynağı dayanak yapma. Kullanıcı onu geri çekilme örneği olarak anıyorsa metinde geri çekildiği yazmalı.
- Kaynağı uyuşmuyor çıkan bir atfı kendiliğinden başka yayınla değiştirme; önerilen kaydı göster, kararı kullanıcıya bırak.
- Dayanak “öz” ise bunu söyle. Tam metin gerekiyorsa `makale_indir` veya `tarayicida_oku` kullan, sonra yeniden denetle.
- Bellekten alıntı yazma; yalnızca araçların verdiği alıntıları kullan.
- `gorus_dagilimi` bir oy sayımıdır, meta-analiz değildir. `yayin_ele` ön elemedir; son karar araştırmacınındır.
- Kimlik verilmezse araçlar projenin kaynakçasındaki bütün yayınları kullanır.
