# Örnekler

## SQL
```python
# Yanlış: f"SELECT * FROM kisi WHERE eposta = '{eposta}'"
db.execute("SELECT * FROM kisi WHERE eposta = ?", (eposta,))        # sqlite3
db.execute(text("SELECT * FROM kisi WHERE eposta = :e"), {"e": eposta})  # SQLAlchemy
```
```csharp
db.Kisiler.FromSql($"SELECT * FROM Kisi WHERE Eposta = {eposta}");  // EF Core 7+: parametreye çevrilir
// FromSqlRaw içine $"..." koymayın
```
Sıralama sütunu parametre olamaz; izinli adlar listesinden seçin.

## Sahiplik
```python
@app.patch("/not/{kimlik}")
def degistir(kimlik: int, veri: NotDegisiklik, ben: Kisi = Depends(oturum)):
    n = db.get(Not, kimlik)
    if n is None or n.sahip_id != ben.id:
        raise HTTPException(404)            # varlığını da söyleme
    for k, v in veri.model_dump(exclude_unset=True).items():
        setattr(n, k, v)                    # NotDegisiklik'te sahip_id alanı yok
```

## Parola (yalnızca standart kütüphane)
```python
tuz = secrets.token_bytes(16)
ozet = hashlib.scrypt(parola.encode(), salt=tuz, n=2**17, r=8, p=1, maxmem=2**28)
hmac.compare_digest(ozet, kayitli)
```
Django ve ASP.NET Identity kendi özetini kullanır; elle yazmayın.

## Dosya yolu ve yükleme
```python
kok = Path("yuklenen").resolve()
hedef = (kok / f"{uuid4().hex}{uzanti}").resolve()     # kullanıcının adı kullanılmaz
if kok not in hedef.parents:
    raise ValueError("Geçersiz yol")
```
Uzantıyı izinli listeden seçin, boyutu okurken sınırlayın, görseli Pillow ile açıp yeniden kaydedin.

## Kullanıcının verdiği adrese istek (SSRF)
```python
u = urlsplit(adres)
if u.scheme != "https" or u.hostname not in IZINLI:
    raise ValueError("Adrese izin yok")
for *_, (ip, *_) in socket.getaddrinfo(u.hostname, 443):
    if not ipaddress.ip_address(ip).is_global:
        raise ValueError("İç ağ adresi")
httpx.get(adres, follow_redirects=False, timeout=10)
```
Eksik kalan: alan adı, denetimle bağlantı arasında başka IP'ye dönebilir. Her adrese açık bir servis yapılıyorsa çıkışı ayrı bir vekil sunucudan süzün.

## Kabuk
```python
subprocess.run(["ffmpeg", "-i", str(girdi), str(cikti)], check=True)   # liste, shell=True yok
```

## HTML
```javascript
kutu.textContent = metin;                       // innerHTML yerine
kutu.innerHTML = DOMPurify.sanitize(html);      // ham HTML şartsa
```

## Model çıktısı
```python
istek = Komut.model_validate_json(yanit)        # şema dışı ise hata
IZINLI_ISLEM[istek.islem](istek.deger)          # eval, exec veya kabuk değil
```
