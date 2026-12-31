---
name: makale-duzenle
description: "Word makalesini izlenen değişikliklerle düzeltir, yorum ekler, tutarlılığını denetler; hakem revizyonunu yürütür ve yanıt mektubu hazırlar."
---

# Makale düzenle

- Önce `makale_oku`. Düzeltmeleri tek `makale_duzelt` çağrısında topla; her çağrı yeni bir dosya üretir ve sonraki düzeltme için o yeni dosya kullanılmalıdır.
- `eski` alanı paragrafta tam bir kez geçen, birebir bir bölüm olsun. Yalnızca gereken yeri değiştir; yazarın üslubunu ve anlamı koru. Bulguları, sayıları ve atıfları kullanıcı istemeden değiştirme.
- Hakem revizyonunda: hakem yorumlarını tek tek numaralandır, her biri için gereken değişikliği planla ve kullanıcıya göster; metinde `makale_duzelt` ile uygula (`neden`: "Hakem 1, yorum 3"); sonra `hakem_yaniti` ile mektubu hazırla.
- Yanıt mektubunda yalnızca gerçekten yapılan değişikliği yaz. Yeni veri, analiz veya deney isteyen yorumu yapılmış gibi yanıtlama; yanıtı boş bırakıp kullanıcıya sor.
- Hakeme katılmamak mümkündür; o zaman gerekçeyi kaynakla destekle.
