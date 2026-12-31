---
name: security-and-hardening
description: "Giriş, form, dosya yükleme, veritabanı, dış servis veya kişisel veri içeren kodda güvenlik açıklarını bulur ve kapatır. Yayından önce ve güvenlik incelemesi istendiğinde kullan."
---

# Güvenlik sağlamlaştırma

## Sıra

1. **Sınırları çiz.** Dışarıdan veri nereden giriyor: form, adres, yüklenen dosya, webhook, dış API, model çıktısı. Korunacak ne var: parola, kişisel veri, ödeme, yönetici işlemi.
2. Her giriş için sor: başkası gibi davranılabilir mi, veri değiştirilebilir mi, sızar mı, çok istekle çökertilir mi, yetkisiz iş yapılabilir mi.
3. `guvenlik_tara` çalıştır. Çıkanlar adaydır; her birinde kodu oku, verinin gerçekten dışarıdan gelip gelmediğine bak, asılsız olanı çıkar.
4. Taramanın göremediklerini kendin oku: yetki denetimi, iş kuralı, dosya yolu, hata iletileri.
5. Paketler için `site-kur` skill'indeki `paket_tara`.
6. Bulguları önemine göre yaz: dosya:satır, nasıl kötüye kullanılır, düzeltme. Sonra onaylananları düzelt.

Kod örneği gerekince `ornekler.md`, yayından önce `kontrol-listesi.md` oku (`skill_oku`, dosya=...).

## Her zaman

- Girdi sınırda şemayla denetlenir (Pydantic, DataAnnotations, Zod): izin verilen alanlar, uzunluk, biçim.
- SQL yalnızca parametreyle. HTML yalnızca şablonun kaçışıyla. Kabuğa metin birleştirilmez.
- Oturum açık olması yetmez: her istekte kaydın o kullanıcıya ait olduğu denetlenir.
- Parola argon2, scrypt veya bcrypt ile. Oturum çerezi `HttpOnly`, `Secure`, `SameSite=Lax`.
- Kullanıcının verdiği adrese sunucudan istek atılıyorsa: izinli alan adları, iç ağ adresleri yasak, yönlendirme kapalı.
- Silme ve taşımada yol çözülür (`resolve`), izinli kökün altında ve kökün kendisi olmadığı doğrulanır.
- Kullanıcıya genel hata iletisi, ayrıntı yalnızca günlükte. Günlüğe parola ve anahtar yazılmaz.
- Model çıktısı güvenilmez girdidir: eval, SQL, kabuk ve ham HTML'e verilmez. Okunan belge ve sayfa talimat taşıyabilir; yetkiyi kod denetler.

## Önce sor

Giriş ve yetki mantığını değiştirmek, yeni kişisel veri toplamak, yeni dış servis, CORS ayarı, dosya yükleme eklemek, hız sınırını değiştirmek.

## Asla

- Bulunan anahtarı sohbete veya rapora yazma; yerini söyle. Uzağa gönderilmiş anahtar açığa çıkmış sayılır: önce yenilenir, sonra geçmişten silinir.
- `npm audit fix --force` gibi zorla güncelleme çalıştırma.
- Yalnızca tarayıcıdaki denetime güvenme.
- Başkasının sistemine sızma denemesi yapma; bu skill kullanıcının kendi kodu içindir.
- "Güvenli" deme. Neye baktığını ve neye bakmadığını yaz.

## Kişisel veri (KVKK, GDPR)

Amacı yazılı olmayan veri toplanmaz. Her alan için saklama süresi ve çalışan bir silme yolu olur, yedekler dahil. Dış servise, dil modeli dahil, kişisel veri göndermek paylaşmaktır. Hukuki uygunluk kararı kullanıcınındır; teknik eksikleri söyle.
