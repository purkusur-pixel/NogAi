"""Şablon görseller: kaydetme, bölge koruyarak değiştirme ve karşılaştırma tablosu."""
from __future__ import annotations

import io
import json
import re
import shutil
from pathlib import Path

from evren_sdk import calisma_klasoru, girdi_yolu

ALAN = re.compile(r"\{([^{}]{1,40})\}")


# --- Görsel işlemleri ---------------------------------------------------------

def ac(veri: bytes):
    from PIL import Image, ImageOps
    g = ImageOps.exif_transpose(Image.open(io.BytesIO(veri)))
    return g.convert("RGBA" if "A" in g.getbands() or "transparency" in g.info else "RGB")


def png(g) -> bytes:
    b = io.BytesIO()
    g.save(b, "PNG")
    return b.getvalue()


def _sayi(oran: str) -> float:
    a, b = re.split("[:x]", oran)
    return int(a) / int(b)


def en_yakin_oran(veri: bytes, oranlar: list) -> str:
    en, boy = ac(veri).size
    return min(oranlar, key=lambda o: max(_sayi(o) / (en / boy), (en / boy) / _sayi(o)))


def bolge_oku(b: str) -> list[float]:
    try:
        x, y, en, boy = (float(s) for s in re.split(r"[,;\s]+", b.strip().replace("%", "")))
    except ValueError:
        raise ValueError("bolge: sol,üst,genişlik,yükseklik (görselin yüzdesi), ör. 10,20,40,30") from None
    if not (0 <= x < 100 and 0 <= y < 100 and en > 0 and boy > 0 and x + en <= 100.01 and y + boy <= 100.01):
        raise ValueError("bolge görselin dışına taşıyor. Değerler yüzdedir: sol,üst,genişlik,yükseklik")
    return [x, y, en, boy]


def _yer(en: int, boy: int, oran: str | None) -> tuple:
    """Görselin, istenen orana kenar eklenerek tamamlanmış tuvaldeki yeri."""
    ten, tboy = en, boy
    if oran:
        r = _sayi(oran)
        ten, tboy = (max(en, round(boy * r)), boy) if en / boy < r else (en, max(boy, round(en / r)))
    return ten, tboy, (ten - en) // 2, (tboy - boy) // 2


def tuvale_koy(veri: bytes, oran: str | None) -> bytes:
    """Servisin oranı görselinkinden farklıysa kenar ekler; böylece dönen görsel kaymadan yerine oturur."""
    from PIL import Image
    g = ac(veri)
    ten, tboy, x, y = _yer(*g.size, oran)
    t = Image.new("RGB", (ten, tboy), g.convert("RGB").resize((1, 1)).getpixel((0, 0)))
    t.paste(g, (x, y), g if g.mode == "RGBA" else None)
    t.thumbnail((2048, 2048))
    return png(t)


def bolge_birlestir(ozgun: bytes, sonuc: bytes, oran: str | None, bolge: list) -> bytes:
    """Sonucun yalnızca seçilen bölgesini özgün görsele, yumuşak kenarla yerleştirir. Bölge dışı piksel piksel aynı kalır."""
    from PIL import Image, ImageDraw, ImageFilter
    a = ac(ozgun)
    en, boy = a.size
    ten, tboy, x, y = _yer(en, boy, oran)
    s = ac(sonuc).convert(a.mode).resize((ten, tboy), Image.LANCZOS).crop((x, y, x + en, y + boy))
    k = [round(bolge[0] * en / 100), round(bolge[1] * boy / 100), round((bolge[0] + bolge[2]) * en / 100), round((bolge[1] + bolge[3]) * boy / 100)]
    yumusak = max(1, min(k[2] - k[0], k[3] - k[1]) // 25)
    # Görselin kenarına dayanan bölgede o kenar yumuşatılmaz; öbür kenarlarda geçiş bölgenin içinde kalır.
    ic = [k[0] if k[0] <= 0 else k[0] + 2 * yumusak, k[1] if k[1] <= 0 else k[1] + 2 * yumusak,
          k[2] if k[2] >= en else k[2] - 2 * yumusak, k[3] if k[3] >= boy else k[3] - 2 * yumusak]
    pay = 4 * yumusak
    m = Image.new("L", (en + 2 * pay, boy + 2 * pay), 0)
    ImageDraw.Draw(m).rectangle([ic[0] + pay - (pay if ic[0] <= 0 else 0), ic[1] + pay - (pay if ic[1] <= 0 else 0),
                                 ic[2] + pay - 1 + (pay if ic[2] >= en else 0), ic[3] + pay - 1 + (pay if ic[3] >= boy else 0)], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(yumusak)).crop((pay, pay, pay + en, pay + boy))
    kesin = Image.new("L", (en, boy), 0)
    kesin.paste(m.crop(k), k[:2])
    a.paste(s, (0, 0), kesin)
    return png(a)


def tablo(ogeler: list) -> bytes:
    """[(etiket, dosya yolu)] listesinden yan yana karşılaştırma görseli."""
    from PIL import Image, ImageDraw, ImageFont
    H, B, P = 420, 34, 14
    kareler = []
    for ad, yol in ogeler:
        g = ac(Path(yol).read_bytes()).convert("RGB")
        kareler.append((ad, g.resize((max(1, round(g.width * H / g.height)), H))))
    sutun = min(3, len(kareler))
    satirlar = [kareler[i:i + sutun] for i in range(0, len(kareler), sutun)]
    t = Image.new("RGB", (max(sum(g.width + P for _, g in s) for s in satirlar) + P, len(satirlar) * (H + B + P) + P), "white")
    c, f = ImageDraw.Draw(t), None
    for ad in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            f = ImageFont.truetype(ad, 18)
            break
        except OSError:
            pass
    if not f:                                # Pillow'un kendi yazı tipinde Türkçe harf yok
        f, duz = ImageFont.load_default(18), str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
        satirlar = [[(ad.translate(duz), g) for ad, g in s] for s in satirlar]
    for n, s in enumerate(satirlar):
        x, y = P, P + n * (H + B + P)
        for ad, g in s:
            while ad and c.textlength(ad, font=f) > g.width:
                ad = ad[:-1]
            c.text((x, y + 6), ad, fill="black", font=f)
            t.paste(g, (x, y + B))
            x += g.width + P
    return png(t)


# --- Şablonlar ----------------------------------------------------------------

def _kok() -> Path:
    return calisma_klasoru() / "gorsel-sablonlari"


def _ad(ad: str) -> str:
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", ad).strip(" .")[:60]
    if not s:
        raise ValueError("Şablona bir ad verin.")
    return s


def doldur(istek: str, alanlar: dict) -> str:
    eksik = [a for a in dict.fromkeys(ALAN.findall(istek)) if not str(alanlar.get(a, "")).strip()]
    if eksik:
        raise ValueError(f"Şablonda doldurulmamış alan var: {', '.join(eksik)}")
    fazla = [a for a in alanlar if "{" + a + "}" not in istek]
    if fazla:
        raise ValueError(f"Şablonda böyle alan yok: {', '.join(fazla)}. Alanlar: {', '.join(dict.fromkeys(ALAN.findall(istek))) or 'yok'}")
    return ALAN.sub(lambda m: str(alanlar[m[1]]).strip(), istek)


def sablon_oku(ad: str) -> dict:
    k = _kok() / _ad(ad)
    if not (k / "sablon.json").exists():
        raise ValueError(f"'{ad}' adlı şablon yok. Önce sablon_kaydet ile oluşturun.")
    s = json.loads((k / "sablon.json").read_text(encoding="utf-8"))
    return {**s, "yol": str(k / Path(s["dosya"]).name)}


def sablon_kaydet(ad: str, gorsel: str, istek: str, bolge: str = "") -> str:
    """Bir görseli ve değişiklik tarifini yeniden kullanılacak şablon olarak saklar. Ücretsizdir."""
    yol = girdi_yolu(gorsel)
    en, boy = ac(yol.read_bytes()).size
    if bolge:
        bolge_oku(bolge)
    if not istek.strip():
        raise ValueError("Tarif boş.")
    k = _kok() / _ad(ad)
    if k.exists():
        raise ValueError(f"'{k.name}' adlı şablon zaten var. Başka ad verin.")
    k.mkdir(parents=True)
    dosya = "gorsel" + yol.suffix.lower()
    shutil.copyfile(yol, k / dosya)
    (k / "sablon.json").write_text(json.dumps({"dosya": dosya, "istek": istek.strip(), "bolge": bolge}, ensure_ascii=False, indent=1), encoding="utf-8")
    alan = list(dict.fromkeys(ALAN.findall(istek)))
    return f"Şablon kaydedildi: {k} ({en}x{boy})" + (f"\nHer kullanımda doldurulacak alanlar: {', '.join(alan)}" if alan else "")


def sablonlar() -> str:
    """Çalışma klasöründeki şablonları listeler."""
    out = []
    for k in sorted(_kok().glob("*/sablon.json")):
        s = json.loads(k.read_text(encoding="utf-8"))
        out.append(f"{k.parent.name}: {s['istek']}" + (f" (yalnızca {s['bolge']} bölgesi)" if s.get("bolge") else ""))
    return "\n".join(out) or "Bu klasörde şablon yok."
