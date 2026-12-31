# Arayüz kuralları

Kaynak: Vercel Web Interface Guidelines (MIT), Türkçeye uyarlandı.

## Erişilebilirlik
- İşlem için `button`, gitmek için `a`. Tıklanan `div` olmaz.
- Yalnızca simge olan düğmede `aria-label`; süs simgede `aria-hidden="true"`.
- Her form alanının etiketi var. Görselde `alt`, süs görselde `alt=""`.
- Sonradan gelen bildirim ve hata için `aria-live="polite"`.
- Başlık sırası atlanmaz; "içeriğe geç" bağlantısı var. Videoda altyazı.

## Odak ve klavye
- Her etkileşimli öğede görünür `:focus-visible`. `outline: none` yazıldıysa yerine başka biçim konmuş olmalı.
- Yapışkan üst bölüm odaklanan öğeyi örtmez.
- Sürükleme ve kaydırma hareketinin tıklama ve klavye karşılığı var.

## Form
- Doğru `type`, `inputmode`, `autocomplete`, anlamlı `name`. E-posta ve kodda `spellcheck="false"`.
- Yapıştırma engellenmez. Etikete basınca alan seçilir.
- Gönder düğmesi istek başlayana kadar açık, istek sürerken dönen gösterge.
- Hata alanın yanında; göndermede ilk hatalı alana odaklanılır. Hata metni nasıl düzeltileceğini söyler.
- Kaydedilmemiş değişiklik varken çıkışta uyarı.

## Hareket
- `prefers-reduced-motion` durumunda azaltılır. Yalnızca `transform` ve `opacity` canlandırılır, `transition: all` yazılmaz.
- 5 saniyeden uzun kendiliğinden hareket durdurulabilir.

## Yazı ve içerik
- Üç nokta `…`, tırnak “ ”. Sayı sütununda `font-variant-numeric: tabular-nums`. Başlıkta `text-wrap: balance`.
- Uzun metin taşmaz: kısalt veya böl; esnek kutuda `min-width: 0`. Boş liste için ayrı görünüm.
- Düğme adı ne olacağını söyler: "Devam" yerine "Anahtarı kaydet".
- Tarih ve sayı `Intl.DateTimeFormat('tr-TR')`, `Intl.NumberFormat('tr-TR')`. Büyük harfe çevirmede `toLocaleUpperCase('tr-TR')`; CSS `text-transform: uppercase` için sayfada `lang="tr"` gerekir, yoksa i harfi I olur.

## Görsel ve hız
- `img` için `width` ve `height`. Ekranın altındakilere `loading="lazy"`, en üstteki ana görsele `fetchpriority="high"`.
- 50'den uzun liste: `content-visibility: auto` veya sanal liste. GIF yerine video.
- Ana yazı tipi `preload`, `font-display: swap`.

## Gezinme
- Süzgeç, sekme ve sayfa numarası adreste durur; sayfa yenilenince kaybolmaz.
- Silme gibi işlem onay ister veya geri alınabilir.

## Dokunma ve yerleşim
- `touch-action: manipulation`; açılan pencerede `overscroll-behavior: contain`.
- Yakınlaştırma engellenmez. Çentikli telefon için `env(safe-area-inset-*)`. Telefonda yana kaydırma olmaz.
- `autofocus` yalnızca masaüstünde ve tek ana alan varsa.

## Koyu görünüm
- `html` üstünde `color-scheme: dark`, `theme-color` zeminle aynı. `select` için zemin ve yazı rengi açıkça verilir.

## React ve benzerleri
- `value` verilen alanda `onChange`. Tarih ve saat sunucu ile tarayıcıda farklı basılmamalı.
