# Birlikte gelen kütüphaneler

Bu dosyalar değiştirilmeden, sürümleri sabitlenerek pakete konmuştur. Üretilen HTML sayfalarına ilgili kütüphane gömülür.

| Dosya | Kütüphane | Lisans | Lisans metni |
|---|---|---|---|
| kutuphane/d3.min.js | D3 7.9.2 ve d3-* modülleri | ISC (robust-predicates: Unlicense) | kutuphane/lisanslar/d3.txt |
| kutuphane/three.min.js | three.js 0.188.0; seçilmiş eklentileriyle tek dosyada birleştirilmiş ve küçültülmüştür | MIT | kutuphane/lisanslar/three.txt |
| kutuphane/viz-global.js | Viz.js (@viz-js/viz) 3.32.0 | MIT | kutuphane/lisanslar/viz-js.txt |
| (viz-global.js içinde) | Graphviz 16.1.3 | EPL 2.0 | kutuphane/lisanslar/graphviz-EPL-2.0.txt |
| (viz-global.js içinde) | Expat 2.11.0 | MIT | kutuphane/lisanslar/expat.txt |
| kutuphane/acorn.js | Acorn 8.19.2 | MIT | kutuphane/lisanslar/acorn.txt |

Graphviz, WebAssembly'ye derlenmiş olarak dağıtılır. Kaynak kodu: <https://gitlab.com/graphviz/graphviz/-/tree/16.1.3>. Viz.js kaynağı ve derleme dosyaları: <https://github.com/mdaines/viz-js>.

# İlk kullanımda kurulan Python kütüphaneleri

SymPy, NumPy, SciPy, Pint, mpmath: BSD. Matplotlib: kendi (PSF tabanlı) lisansı. Bunlar pakette değildir, PyPI'dan kurulur; lisansları kurulduğu klasördeki `*.dist-info` içindedir.

# Skill'in kendi kodu

Kod adımlayıcıdaki JavaScript yorumlayıcısı bu skill için yazılmıştır. visualizejs.com, fireship.dev ve wolframalpha.com sitelerinden kod, metin veya tasarım alınmamıştır.
