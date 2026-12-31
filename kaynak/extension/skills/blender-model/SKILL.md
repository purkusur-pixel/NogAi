---
name: blender-model
description: "Tariften Blender'da çizgi film, dikey Shorts animasyonu, hayvan masalı ve 3B model üretir: konuşan karakterler, kelime kelime altyazı, giyimli ve yürüyen insanlar, köy kahvesi gibi çok kişili sahneler, istenen başka nesneler. Var olan .blend dosyasını değiştirir; .blend, GLB, resim ve video verir."
---

# Blender modeli

Ölçülü makine parçası ve teknik resim için `teknik-cizim` skill'ini kullan.

## Hangi araç

| İstek | Araç |
|---|---|
| "Yürüyen birini modelle", insan karakteri | `insan_modelle` |
| Aynı insanda boy, giysi, renk, saç, hız değişikliği | `insan_modelle(dosya="…/İnsan.blend", ust_renk="#b5473c")` |
| Birden çok kişi, oturma, zıplama, alkış, el sallama, köy kahvesi | `sahne_kur` |
| Çizgi film, Shorts/Reels, masal, konuşan hayvan, altyazılı anlatım videosu | `cizgi_film` |
| Eşya, bina, ağaç, hayvan, sahne | `model_hazirla`, sonra `model_calistir` |
| Kullanıcının Blender'da elle değiştirdiği dosya | `sahne_bilgisi`, sonra `model_hazirla(dosya=…)`, `model_calistir` |

Blender bulunamadı hatası gelirse kurulum adımlarını kullanıcıya aktar.

## İnsan

- Söylenenleri parametreye çevir, söylenmeyenleri boş bırak. Soru sormadan üret, sonra varsayılanları söyle.
- `insan_modelle(dosya=…)` insanı ayarlarından **yeniden kurar**. Kullanıcı o dosyayı Blender'da elle değiştirdiyse değişiklikleri yeni dosyada olmaz; bu durumda `model_hazirla(dosya=…)` kullan.
- Yalnızca giyimli insan üretir. Gerçek bir kişiye benzetemez; yüz geneldir.
- Ten, saç ve göz rengi yalnızca kullanıcı söylerse değişir.
- Hareket: `yuru`, `kos`, `dur`. Oturma, zıplama, alkış ve el sallama için tek kişide de `sahne_kur` kullan. Listede olmayan duruş için önce `dur` ile üret, sonra kemikleri kodla döndür.

## Çok kişili sahne

"Köy kahvesinde oturan 4 adamdan biri bir anda zıplamaya başlasın":

```json
{"mekan": "koy_kahvesi", "sure": 6, "kisiler": [
  {"ad": "Ali", "hareketler": [{"saniye": 0, "hareket": "otur"}, {"saniye": 2, "hareket": "zipla"}]},
  {"ad": "Hasan"}, {"ad": "Veli"}, {"ad": "Osman"}]}
```

- Asıl hareketi yapan kişiyi **ilk sıraya** yaz; kameradan en iyi o yer görünür. Oturanlar dörderli masalara dizilir.
- `alkisla` ve `el_salla` oturuşu veya ayakta duruşu bozmaz. `yuru` ve `kos` baştan sona sürer, başka hareketle birleşmez.
- Değişiklik: `sahne_kur(dosya="…/Köy kahvesi.blend", kisiler=[{"ad": "Ali", "ust_renk": "#2e7d32"}])`. Sahne ayarlardan yeniden kurulur, elle yapılan değişiklikler yeni dosyada olmaz.
- Başka mekân için `mekan="bos"` ile üret, eşyaları `model_hazirla(dosya=…)` ile ekle.
- Video uzun sürer; süreyi 5-8 saniye tut. Uzun videoda kullanıcıya önce `video=false` ile resim göster.

## Çizgi film ve masal

"Köyde dede şapkasını arasın, şapka eşeğin başından çıksın":

```json
{"tarz": "cizgi", "ad": "Kayıp şapka", "kadro": [
  {"ad": "Dede", "tur": "insan", "yas": "yasli", "sac": "kel", "biyik": true, "kiyafet": "gomlek", "ust_renk": "#4f8f5a"},
  {"ad": "Eşek", "tur": "esek", "sapka": "hasir"}],
 "sahneler": [
  {"mekan": "koy", "hava": "yaprak", "kamera": "yaklas", "karakterler": [
     {"ad": "Dede", "x": 0, "hareketler": [{"ne": "sasir", "saniye": 0.3}, {"ne": "uzul", "saniye": 2}]}],
   "metin": [{"soz": "Dede o sabah şapkasını bulamadı."}]},
  {"mekan": "bahce", "karakterler": [
     {"ad": "Dede", "x": -1.5, "duygu": "kizgin", "hareketler": [{"ne": "yuru", "saniye": 0, "sure": 1.3, "x": -0.45}, {"ne": "isaret", "saniye": 1.5}]},
     {"ad": "Eşek", "x": 0.45, "duygu": "saskin"}],
   "metin": [{"kim": "Dede", "soz": "Eşek, şapkamı gördün mü?", "saniye": 1.1}, {"kim": "Eşek", "soz": "Hangi şapka?"}]}]}
```

| Tarz | Ne zaman | Karakter | Mekân |
|---|---|---|---|
| `cizgi` | Olağan seçim: kalın siyah konturlu, canlı renkli hikâye | insan ve hayvan | düz mekânlar |
| `koyu` | Psikoloji, bilim, düşünce anlatımı; parlayan simge ve kartlar | insan ve hayvan | `gece_oda`, `koyu`, `masa_ustu` |
| `parsomen` | Öğüt, tarih, felsefe; çizim gözün önünde mürekkeple belirir | insan ve hayvan | `parsomen` |
| `masal` | Kürklü, tüylü 3B hayvan masalı | yalnız hayvan | 3B mekânlar |

- Kısa isteği kendin 3-6 sahnelik hikâyeye çevir: giriş, sorun, dönüm, sonuç. Her sahnede 1-2 kısa söz olsun. Soru sorma; üret, sonra değişiklik iste.
- Bir kanalın veya filmin tarzı istenirse yakın `tarz` değerini kullan, hikâyeyi ve karakterleri özgün kur. Bilinen bir karakteri veya gerçek kişiyi kopyalama.
- Söz sahnenin süresini belirler; konuşanın ağzı kendiliğinden oynar. `kim` boşsa anlatıcıdır. Süreyi elle verme.
- Olağan ölçü: 1-2 karakter, `x` -0.45 ve 0.45, `boyut` 1. Üç ve daha çok karakterde `boyut` 0.7.
- Masa veya tezgâh arkasındaki kişi: nesneye `"katman": 1` ve kişiden 1 birim aşağı `y` ver (kişi `y` -5.8, masa `y` -7).
- Videosu istenmeden önce uzun filmde `video=false` ile sahne resimlerini göster. Masal tarzı ekran kartı olmayan bilgisayarda yavaştır; 10-15 saniyede tut.
- Değişiklik: `cizgi_film(dosya="…/Kayıp şapka.json", degisiklik=[{"sahne": 2, "zaman": "gece"}])`. Görünüş değişikliği için yalnız değişen kişiyi `kadro` ile ver. `karakterler`, `nesneler`, `metin` listesi verilirse o sahnedeki liste bütünüyle yenilenir.
- `seslendir=true` yalnız kullanıcı ses isterse; Evren'de konuşma modeli tanımlı değilse video sessiz olur. Hazır ses için söze `"ses_dosyasi": "….wav"` ekle.

Adlar:

- 2B karakter: `insan`, `kedi`, `kopek`, `tilki`, `ayi`, `tavsan`, `koyun`, `inek`, `esek`, `porsuk`, `fare`, `aslan`, `domuz`, `kurt`, `muhabbet`, `karga`, `serce`, `tavuk`, `baykus`, `papagan`, `guvercin`, `civciv`. Hayvan insan gibi ayakta durur; `kiyafet` verilirse giyinir.
- 3B karakter: `porsuk`, `tilki`, `ayi`, `tavsan`, `kurt`, `sincap`, `kedi`, `kopek`, `fare`, `kirpi`, `aslan`, `kuzu`, `karga`, `serce`, `baykus`, `guvercin`, `kartal`, `papagan`, `tavuk`, `bulbul`
- 2B mekân: `koy`, `bahce`, `kir`, `orman`, `sokak`, `oda`, `mutfak`, `dukkan_ici`, `sinif`, `gece_oda`, `koyu`, `masa_ustu`, `duvar`, `parsomen`, `bos`. `duvar` boy çizgili sorgu duvarıdır; `bos`, `duvar` ve odalarda `renk` verilebilir.
- 3B mekân: `orman`, `orman_kar`, `orman_sonbahar`, `yuva`, `inler`, `cayir`. `inler` yuvarlak kapılı in, `yuva` ağaç dalıdır.
- 2B nesne: `agac`, `cam`, `bulut`, `gunes`, `ay`, `yildiz`, `ot`, `cali`, `cicek`, `tas`, `yaprak`, `mantar`, `dal`, `ates`, `ev`, `pencere`, `dukkan`, `firin`, `doner`, `cit`, `kuyu`, `masa`, `tezgah`, `sandalye`, `laptop`, `defter`, `kitap`, `mektup`, `tabela`, `tahta`, `lamba`, `ampul`, `kart`, `terazi`, `kup`, `kalp`, `unlem`, `soru`, `yazi`, `parsomen`, `tuy_kalem`, `saat`, `para`, `cay`, `ekmek`, `durum`, `el`, `inek_yan`, `koyun_yan`, `kopek_yan`, `at_yan`, `ciz`
- 3B nesne: `tas`, `mucevher`, `yuva`, `kutuk`, `mantar`, `fener`, `peynir`, `elma`, `cam`, `cicek`, `altin`
- `yazi` büyük yazı, `tabela` ve `tahta` yazılı levha, `kart` içinde `simge` ve `metin` olan parlayan karttır. `tabela` ve `parsomen` metni `\n` ile bölünür.

Listede olmayan nesneyi `ciz` ile SVG parçalarından çiz. Tuval 100 x 100, y aşağı; `en` ekrandaki genişliktir (ekran 9 birim). Kontur ve gölge kendiliğinden eklenir, sonraki parça öndedir:

```json
{"tur": "ciz", "ad": "Gemi", "x": 0, "y": -4, "en": 5, "hareket": "sallan", "parcalar": [
  {"yol": "M10 65 L90 65 L78 90 L22 90 Z", "renk": "#8a5a34"},
  {"dik": [48, 10, 4, 55], "renk": "#5a3a24"},
  {"yol": "M54 14 Q88 38 54 60 Z", "renk": "#fdf6e3"},
  {"daire": [30, 76, 5], "renk": "#ffd84a"}]}
```

Parça alanları: `yol` veya `daire` [x, y, r] veya `dik` [x, y, en, boy, köşe] veya `metin` + `yer`; `renk`, `kalinlik` (çizgi), `kontur: false`, `cizgi: true`, `isik: true`.

## Serbest kod

```python
ahsap = arac.malzeme("Ahşap", arac.renk("#8a5a34"), 0.6)      # ad, renk, pürüz
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.74))
tabla = bpy.context.object
tabla.name = "Tabla"
tabla.scale = (1.4, 0.8, 0.04)
bpy.ops.object.transform_apply(scale=True)
tabla.data.materials.append(ahsap)
b = tabla.modifiers.new("Pah", "BEVEL")
b.width, b.segments = 0.008, 3
```

- Birim metre, z yukarı, ön yüz -Y. Model zemine otursun (en alt nokta z = 0). Her parçaya Türkçe ad ver.
- Kullanılabilen: `bpy`, `bmesh`, `mathutils`, `math`, `random`, `arac`. Dosya açma, kaydetme, kamera, ışık, zemin, çizim ve dışa aktarma kodu yazma; skill ekler.
- Kenarlara küçük BEVEL, yuvarlak yüzeylere `bpy.ops.object.shade_smooth()` koy. Tekrarlayan parçayı döngüyle üret.
- Var olan dosyada nesneleri `bpy.data.objects["Üst giysi"]` ile al, sahneyi silme.
- Hata dönerse kodu düzelt, en çok 4 kez dene.
- Animasyon varsa `model_calistir(video=true)`.

Üretilen insanda sık işler:

```python
# Renk
m = bpy.data.materials["Üst kumaş"].node_tree.nodes
next(n for n in m if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = arac.renk("#b5473c")

# Yerinde yürüsün: ilerlemeyi kaldır
isk = next(o for o in bpy.data.objects if o.type == "ARMATURE")
for e in arac.egriler(isk):
    if '"Yol"' in e.data_path:
        e.mute = True
```

Kemikler: `Yol` (ilerleme), `Hips`, `Spine`, `Spine1`, `Spine2`, `Neck`, `Head`, `LeftArm`, `LeftForeArm`, `LeftHand`, `LeftUpLeg`, `LeftLeg` (sağda `Right…`). Bacakları `LeftFootIK` ve `LeftKneeHedef` yönetir; bacağı oynatmak için bunları taşı.

## Bitince

Kısa yaz: klasör, ne üretildiği, varsayılan alınanlar, uyarılar. Elle düzenleme sorulursa `ELLE-DUZENLEME.md` dosyasındaki adımları aktar.
