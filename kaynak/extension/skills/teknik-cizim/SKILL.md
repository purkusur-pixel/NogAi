---
name: teknik-cizim
description: "Tarif edilen parça veya makineyi FreeCAD'de parametrik 3B model ve ölçülü teknik resim (FCStd, STEP, PDF, SVG, DXF) olarak çizer; çizimleri Word/PDF çizim dosyasında toplar."
---

# Teknik çizim

Şema, akış ve genel şekil için değil, ölçülü parça ve montaj çizimi için kullan.

## Akış

1. `freecad_durumu` ile başla. FreeCAD yoksa dönen kurulum adımlarını kullanıcıya aktar; kod yine de hazırlanabilir.
2. Tariften ölçüleri çıkar. **Verilmeyen ölçüyü uydurma.** Biçimi belirleyen ölçü eksikse (dış boyut, delik çapı, et kalınlığı) tek mesajda sor. Kullanıcı "sen belirle" derse veya ayrıntı küçükse `varsayim` olarak yaz. Çizilemeyen bilgiyi `EKSIKLER` listesine yaz.
3. Kodu yaz, `cizim_hazirla(kod=...)` çağır. Araç kodu çalıştırmaz. Dönen varsayımları kullanıcıya göster.
4. `cizim_calistir(dosya, onay_kodu)` çağır. Uygulama kullanıcıya onay sorar.
5. Hata dönerse kodu düzelt, 3. adımdan yinele. En çok 4 deneme; sonra hatayı kullanıcıya anlat. Ölçüyü tutturmak için parametre değerini veya beklenen değeri değiştirme, geometriyi düzelt.
6. Sonucu kısaca bildir: dosyalar, varsayılan ölçüler, eksik bilgiler, uyarılar. **Üretimden önce mühendis kontrolü gerektiğini her seferinde söyle.** Denetim hatalıysa çizimi bitmiş gösterme.

Ölçü değişince kodu yeniden yazma: `cizim_hazirla(dosya="…/TFU-01.py", parametreler={"genislik": 70})`, ardından `cizim_calistir`.

## Kod biçimi

```python
BILGI = {"ad": "Flans-01", "baslik": "Bağlantı flanşı", "resim_no": "FL-01"}   # isteğe bağlı: kagit "A3", olcek 0.5, tolerans "ISO 2768-m"
PARAMETRELER = {   # ad: (değer, birim, kaynak, açıklama)
    "dis_cap": (120, "mm", "verildi", "Dış çap"),
    "kalinlik": (12, "mm", "verildi", "Kalınlık"),
    "mil": (30, "mm", "verildi", "Mil deliği"),
    "delik": (9, "mm", "verildi", "Bağlantı deliği"),
    "adet": (6, "adet", "verildi", "Delik sayısı"),
    "bolum": (90, "mm", "varsayim", "Bölüm dairesi çapı"),
}
EKSIKLER = ["Malzeme"]

def modelle(m):
    govde = m.silindir("Gövde", "dis_cap", "kalinlik", eksen="y")
    mil = m.silindir("Mil", "mil", "kalinlik", eksen="y")
    d = m.silindir("Delik", "delik", "kalinlik", ("bolum/2", 0, 0), eksen="y")
    flans = m.cikar("Flanş", govde, mil, m.dizi_dairesel("Delikler", d, "adet", eksen="y"))
    m.parca("Flanş", flans)
    m.gorunusler("on", "izo")
    m.kesit("A", "x", 0)
    m.cap("on", (0, 0, 0), "dis_cap")
    m.cap("on", (0, 0, 0), "mil")
    m.cap("on", ("bolum/2", 0, 0), "delik", adet="adet")
    m.bolum_dairesi("on", (0, 0, 0), "bolum")
    m.olcu("kesit_A", (0, 0, "-dis_cap/2"), (0, "kalinlik", "-dis_cap/2"), "kalinlik")
    m.kontrol_silindir(flans, "delik", "adet")
```

- `kaynak`: `verildi` (kullanıcı söyledi), `varsayim` (sen seçtin veya yorumladın; resimde `*` alır), `hesap` (değer yerine `"dis_cap - 2*kaplama"` gibi formül).
- Ölçü ve konumlar parametre ifadesidir: `"genislik/2 + pay"`. Doğrudan sayı yazarsan araç "kaynağı belirsiz ölçü" diye uyarır; 0 serbesttir. İfadede `+ - * / **`, `sin cos tan` (derece), `sqrt`, `abs` olur.
- Parametre adlarında Türkçe harf kullanma. Kullanılabilen modüller: `math`, `FreeCAD`, `Part`. Dosya kaydetme kodu yazma.
- Eksenler: x sağa, y arkaya, z yukarı. Ön görünüş -y yönünden bakar. Tekerlek, flanş, kasnak gibi döner parçada ekseni y yap; daire önden, kesit yandan görünsün.

## Komutlar

Katı (`konum` ve `eksen` isteğe bağlı): 
`kutu(ad, x, y, z, konum, merkez="xy")`, `silindir(ad, cap, boy, konum, eksen)`, `koni(ad, cap1, cap2, boy, …)`, `kure(ad, cap, konum)`, `cokgen(ad, kenar, boy, konum, eksen, anahtar= veya dis_cap=)`,
`profil(ad, [(a, b), …], boy, eksen, konum)` düz kenarlı kesiti uzatır (eksen z: x,y; y: x,z; x: y,z),
`dondur(ad, [(yaricap, eksen_boyunca), …], eksen, konum)` mil ve kasnak gibi dönel parça.

İşlem: `birlestir(ad, a, b, …)`, `cikar(ad, taban, alet, …)`, `kesistir(ad, a, b)`, `dizi_dairesel(ad, nesne, adet, eksen, merkez)`, `dizi_dogrusal(ad, nesne, adet, (dx, dy, dz))`, `yuvarla(ad, nesne, yaricap, kenar)`, `pah(ad, nesne, uzunluk, kenar)`.
`kenar`: `"hepsi"`, `"x"/"y"/"z"` (o yöne paralel), `"ust"`, `"alt"`, `"cap:mil"`, `lambda e: …` veya hepsine uyması gereken liste.
Yetmezse `m.doc.addObject("Part::…", ad)` ile FreeCAD nesnesi eklenebilir; ölçü değeri için `m.v("ifade")`.

Parça: `parca(ad, nesne, malzeme="", adet=1)`. Montajda her parçayı ayrı ver. Malzeme söylenmediyse boş bırak.

Resim: `gorunusler("on", "ust", "sol", "izo")` (`sag`, `alt`, `arka` da var), `kesit("A", "x", konum)` ölçüde adı `kesit_A`.
`olcu(gorunus, p1, p2, deger, yon, taraf, on_ek)`: noktalar modelin köşe veya kenarında olmalı. `yon`: yatay, dikey, hizali.
`merkez_olcu(gorunus, p1, p2, deger, yon, taraf)`: uçlarından biri delik merkezi.
`cap`, `yaricap`, `bolum_dairesi(gorunus, merkez, deger)`: daire o görünüşte tam yuvarlak görünmeli.
`not_ekle(metin)`, `eksik(metin)`. Eksik dış boyut ölçüsünü araç kendisi ekler.

`deger` beklenen parametre ifadesidir. Araç modeli ölçüp bununla karşılaştırır; her ölçüde yaz.
Delik ve mil sayısı için `kontrol_silindir(nesne, cap, adet)`, başka denetim için `kontrol(ad, olculen, beklenen)` ekle.

## Çizim dosyası

Kullanıcı çizimleri tek belgede isterse `cizim_dosyasi_olustur` kullan. Elindeki eski çizim ve görseller için `kaynak_klasor` ver; alt klasör adları (ör. `eski`, `yeni`, `video_kareleri`) bölüm başlığı olur. Videodan kare seçmez, seçilmiş kareleri ekler. Açıklama metnine kullanıcının vermediği bilgiyi yazma.

## Sınırlar

Sac açınımı, diş profili, dişli profili, kaynak simgesi, geometrik tolerans ve dayanım hesabı üretmez. Bunlar istenirse açıkça söyle; dişi ve kaynağı `not_ekle` ile yazı olarak belirt.
