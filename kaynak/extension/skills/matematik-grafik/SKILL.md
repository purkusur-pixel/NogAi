---
name: matematik-grafik
description: "Matematik sorusu çözer (denklem, türev, integral, limit, matris, diferansiyel denklem, olasılık, birim dönüşümü; adım adım), fonksiyon grafiği ve etkileşimli D3, Three.js, ağ görseli çizer, Python ve JavaScript kodunu adım adım gösterir."
---

# Matematik ve etkileşimli grafik

**Sayıyı kendin hesaplama.** Sonucu yalnızca araç çıktısından yaz. `Doğrulama: TUTMADI` satırı varsa sonucu verme; `yapılamadı` ise bunu söyle. "Okunan" satırı kullanıcının sorusuyla aynı değilse ifadeyi düzeltip yeniden çağır.

## Hangi araç

| İş | Araç |
|---|---|
| Denklem, türev, integral, limit, seri, matris, diferansiyel denklem, fonksiyon incelemesi | `hesapla` |
| Elle yazılmış kısa sayı listesi, olasılık dağılımı | `istatistik_hesapla` |
| Birim | `birim_cevir` |
| Fonksiyon, yüzey, vektör alanı, eğri; elle verilen az veri | `grafik_olustur` |
| Grafik türü hazır araçta yoksa (alt şekiller, özel gösterim) | `python_ciz` (kullanıcı her seferinde onaylar) |
| Durum makinesi, bağımlılık, ağaç, çok düğümlü ağ | `ag_ciz` |
| Hazır türlerin dışında etkileşimli görsel, canlandırma, 3B sahne | `ozel_gorsel` |
| Kodun nasıl çalıştığını göstermek (yığın, döngü, Promise, olay döngüsü) | `kod_adimla` (onaylanır) |
| Güncel veya ansiklopedik bilgi, ikinci görüş | `wolfram_sor` (kullanıcının AppID'si varsa) |

CSV, Excel, SPSS dosyasından istatistik ve grafik `veri-analizi` skill'inin işidir. Akış şeması, araştırma modeli, PRISMA, zaman çizelgesi `svg-cizici` skill'inin işidir.

## En az kredi harcayan yol

1. Hazır tür varsa `grafik_olustur` kullan; kod yazma. `cikti` boş kalsın: araç durağan grafiği Matplotlib ile, kaydırıcı veya 3B varsa etkileşimli sayfayla çizer.
2. Hazır tür yoksa durağan şekil için `python_ciz`. SVG kodunu elle yazma.
3. `ozel_gorsel` en pahalı yoldur; yalnızca etkileşim gerçekten gerekiyorsa.

Makale için `bicim: "pdf"` veya `"svg"`, İngilizce makalede `dil: "en"`.

## İfade yazımı

`x^2`, `2x`, `3sin(x)`, `sin^2(x)`, `sqrt(x)`, `cbrt(x)`, `|x|`, `n!`, `e^x`, `pi`, `oo` (sonsuz), `parcali(x^2, x<0, x)`.
- Ondalık ayırıcı **nokta**: `0.5`. Virgül ayraç içinde değerleri ayırır.
- `ln` doğal logaritma, `log` 10 tabanı, `log(x, 2)` 2 tabanı.
- `1/2x` ifadesi `(1/2)·x` okunur; `1/(2x)` için ayraç yaz.
- Kullanıcıya yazarken Türkçe ondalık virgül kullan.

## `hesapla` örnekleri

- `{"islem": "coz", "ifade": "x^2 - 5x + 6 = 0", "adimlar": true}`; sistem: `["2x+3y=7", "x-y=1"]`; eşitsizlik: `"(x-1)/(x+2) >= 0"`
- `{"islem": "integral", "ifade": "x e^x", "adimlar": true}`; belirli: `"aralik": ["0", "pi"]`; çift katlı: `"degisken": "x,y", "aralik": [["0","1"],["0","2"]]` (ilk değişken içte)
- `{"islem": "turev", "ifade": "x^3 ln x", "mertebe": 2}`; teğet için `nokta`; `x^2+y^2=25` kapalı türevdir
- `{"islem": "limit", "ifade": "sin(x)/x", "nokta": "0"}`, `{"islem": "toplam", "ifade": "1/n^2", "aralik": ["1", "oo"]}`, `{"islem": "seri", "ifade": "cos x", "mertebe": 6}`
- `{"islem": "matris", "ifade": "[[2,1],[1,3]]"}`; `matris_islemi`: determinant, ters, rank, indirge, ozdeger; `ikinci` ile carp, topla, coz
- `{"islem": "diferansiyel", "ifade": "y'' + 3y' + 2y = 0", "kosullar": ["y(0)=1", "y'(0)=0"]}`
- `{"islem": "degerlendir", "ifade": "a^2+b", "degerler": {"a": "3", "b": "1/3"}}`
- `{"islem": "incele", "ifade": "x^3-3x"}`: tanım kümesi, kökler, uç noktalar, asimptotlar

Kullanıcı "adım adım", "nasıl" veya "göster" derse `adimlar: true` ver ve adımları kendi cümlenle, sayıları değiştirmeden anlat. Araç "adım üretilemedi" derse adım uydurma.

## `grafik_olustur` türleri

| tur | ifadeler |
|---|---|
| fonksiyon | `["sin(x)", "x^2/10"]`; `alan: [0, 3]` ilk eğrinin altını boyar, `noktalar: [[0, 0, "O"]]` |
| parametrik | `["cos(3t); sin(2t)"]`, `aralik_t` |
| kutupsal | `["1 + cos(theta)"]` |
| kapali | `["x^2 + y^2 = 9"]` |
| kontur, yuzey | `["sin(x)*cos(y)"]`, `aralik_x`, `aralik_y` |
| vektor | `["-y; x"]` |
| egri3b | `["cos(t); sin(t); t/5"]` |
| cizgi, sacilim, cubuk, nokta3b | `veri: [{"ad": "A", "x": [...], "y": [...]}]` |

Kaydırıcı: `"ifadeler": ["a*sin(b*x)"], "kaydiricilar": {"a": [0, 3, 1], "b": [0.5, 5, 2]}` (en az, en çok, başlangıç).

## `ozel_gorsel` kodu

Yalnızca gövdeyi yaz; `import` ve `<script>` yazma. Hazır değişkenler: `KOK` (boş div), `veri`, `d3` veya `THREE` ile `EKLENTI` (OrbitControls, TrackballControls, DragControls, TransformControls, CSS2DRenderer, CSS2DObject, ParametricGeometry, ConvexGeometry, Line2, LineGeometry, LineMaterial, GLTFExporter, STLExporter, EffectComposer, RenderPass, UnrealBloomPass, RoomEnvironment, BufferGeometryUtils). Yardımcılar: `renk('s1')`…`renk('s8')`, `renk('metin')`, `renk('kart')`, `bicimle(sayi)`, `ipucuGoster(olay, baslik, [[renk, metin]])`, `ipucuGizle()`. Sayfa internete çıkamaz; dış resim ve yazı tipi yükleme. Veriyi uydurma.

## `kod_adimla`

- JavaScript'te `fetch`, `document`, `require` yoktur; ağ isteğini `setTimeout` ve Promise ile benzet.
- Python'da yalnızca `math`, `random`, `collections`, `itertools`, `json`, `datetime`, `dataclasses`, `asyncio` gibi standart modüller açıktır; `input()` için `girdiler` ver.
- Kısa örnek ver; 600 adımdan sonra durur. Dönen konsol çıktısını olduğu gibi aktar.

## Sınırlar

Kanıt yazmaz. Sayısal kök taraması [-100, 100] aralığındadır; araç bunu yazarsa kullanıcıya söyle. HTML çıktılar tarayıcıda açılır, uygulama içinde önizlenmez.
