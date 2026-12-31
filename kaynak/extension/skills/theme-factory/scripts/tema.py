"""Hazır renk ve yazı temaları: önizleme, uygulama, yeni tema. Okunurluk hesapla denetlenir."""
from __future__ import annotations

import colorsys
import json
import re
from pathlib import Path

from evren_sdk import cikti_yolu, girdi_yolu

KOK = Path(__file__).resolve().parent.parent
YAZI = {"sans": '"Segoe UI", system-ui, -apple-system, "Helvetica Neue", Arial, sans-serif',
        "serif": 'Georgia, Cambria, "Times New Roman", serif'}


def _rgb(h: str) -> tuple:
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        raise ValueError(f"Renk #RRGGBB biçiminde olmalı: {h}")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _hex(r) -> str:
    return "#" + "".join(f"{round(max(0, min(255, x))):02x}" for x in r)


def _parlak(r) -> float:
    k = [x / 255 / 12.92 if x / 255 <= 0.04045 else ((x / 255 + 0.055) / 1.055) ** 2.4 for x in r]
    return 0.2126 * k[0] + 0.7152 * k[1] + 0.0722 * k[2]


def karsitlik(a, b) -> float:
    x, y = sorted((_parlak(_rgb(a)), _parlak(_rgb(b))), reverse=True)
    return (x + 0.05) / (y + 0.05)


def _karistir(a, b, t):
    return _hex([x + (y - x) * t for x, y in zip(_rgb(a), _rgb(b))])


def _oku(renk, zemin, oran=4.5) -> str:
    """Rengi, zemin üstünde okunana kadar koyulaştırır veya açar."""
    hedef = "#000000" if _parlak(_rgb(zemin)) > 0.18 else "#ffffff"
    for i in range(21):
        y = _karistir(renk, hedef, i / 20)
        if karsitlik(y, zemin) >= oran:
            return y
    return hedef


def _roller(t: dict, koyu: bool = False) -> dict:
    l = sorted(t["renkler"], key=lambda c: _parlak(_rgb(c)))
    doygun = sorted(t["renkler"], key=lambda c: -(max(_rgb(c)) - min(_rgb(c))))
    en_koyu, en_acik = l[0], l[-1]
    if koyu:
        zemin, metin = en_koyu, _oku(en_acik, en_koyu, 7)
    else:
        zemin = en_acik if _parlak(_rgb(en_acik)) > 0.8 else _karistir(en_acik, "#ffffff", 0.85)
        metin = _oku(en_koyu, zemin, 7)
    ana = next((c for c in t["renkler"][1:] if c in doygun[:3]), doygun[0])
    ana = _oku(ana, zemin)
    vurgu = next((c for c in doygun if c not in (en_koyu, t["renkler"][1], zemin)), doygun[0])
    return {"zemin": zemin, "yuzey": _karistir(zemin, metin, 0.05), "cizgi": _karistir(zemin, metin, 0.18), "metin": metin,
            "soluk": _oku(_karistir(metin, zemin, 0.35), zemin), "ana": ana, "ana_ustu": max(("#ffffff", "#111111"), key=lambda c: karsitlik(c, ana)), "vurgu": vurgu}


def _hepsi() -> dict:
    return json.loads((KOK / "temalar.json").read_text(encoding="utf-8"))


def _bul(tema: str) -> tuple:
    h = _hepsi()
    if tema in h:
        return tema, h[tema]
    for k, t in h.items():
        if tema.casefold() in (t["ad"].casefold(), t["ozgun"].casefold()):
            return k, t
    if tema.lower().endswith(".json"):
        t = json.loads(girdi_yolu(tema).read_text(encoding="utf-8"))
        return Path(tema).stem.removeprefix("tema-"), t
    raise ValueError(f"'{tema}' teması yok. Hazır temalar: {', '.join(h)}")


def _yazi_tipi(boy, serif=False, kalin=False):
    from PIL import ImageFont
    adlar = (["georgiab.ttf", "DejaVuSerif-Bold.ttf"] if kalin else ["georgia.ttf", "DejaVuSerif.ttf"]) if serif else (
        ["segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"] if kalin else ["segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"])
    for a in adlar:
        try:
            return ImageFont.truetype(a, boy)
        except OSError:
            pass
    return ImageFont.load_default(boy)


def _kart(d, x, y, kimlik, t):
    r = _roller(t)
    s = t["baslik"] == "serif"
    d.rounded_rectangle((x, y, x + 560, y + 330), 14, fill=r["zemin"], outline=r["cizgi"], width=2)
    d.text((x + 28, y + 22), t["ad"], font=_yazi_tipi(34, s, True), fill=r["metin"])
    d.text((x + 28, y + 70), kimlik, font=_yazi_tipi(18), fill=r["soluk"])
    d.text((x + 28, y + 108), "Gövde yazısı böyle görünür: ğüşıöç", font=_yazi_tipi(21), fill=r["metin"])
    d.rounded_rectangle((x + 28, y + 152, x + 178, y + 196), 8, fill=r["ana"])
    d.text((x + 103, y + 174), "Düğme", font=_yazi_tipi(20, False, True), fill=r["ana_ustu"], anchor="mm")
    for i, b in enumerate((26, 40, 18, 34)):
        d.rectangle((x + 330 + i * 50, y + 196 - b, x + 366 + i * 50, y + 196), fill=r["ana"] if i != 1 else r["vurgu"])
    g = 504 / len(t["renkler"])
    for i, c in enumerate(t["renkler"]):
        d.rectangle((x + 28 + i * g, y + 222, x + 28 + (i + 1) * g - 6, y + 272), fill=c, outline=r["cizgi"])
        d.text((x + 28 + i * g, y + 280), c, font=_yazi_tipi(16), fill=r["soluk"])


def tema_onizle(temalar: list[str] | None = None) -> str:
    """Temaları gerçek renk ve yazıyla tek görselde gösterir."""
    from PIL import Image, ImageDraw
    l = [_bul(x) for x in temalar] if temalar else list(_hepsi().items())
    satir = (len(l) + 1) // 2
    im = Image.new("RGB", (1200 if len(l) > 1 else 620, 30 + satir * 360), "#ffffff")
    d = ImageDraw.Draw(im)
    for i, (k, t) in enumerate(l):
        _kart(d, 30 + (i % 2) * 580, 30 + (i // 2) * 360, k, t)
    y = cikti_yolu("temalar", "png")
    im.save(y)
    return f"Önizleme: {y.name}\n" + "\n".join(f"- {k}: {t['ad']}; {t.get('uygun', '')}" for k, t in l)


def tema_uygula(tema: str, koyu: bool = False) -> str:
    """Temanın hazır CSS dosyasını yazar ve sunu, PDF, grafik araçlarına verilecek renkleri döndürür."""
    k, t = _bul(tema)
    r = _roller(t, koyu)
    css = f"""/* {t['ad']} teması */
:root {{
  color-scheme: {'dark' if koyu else 'light'};
""" + "".join(f"  --{a.replace('_', '-')}: {c};\n" for a, c in r.items()) + f"""  --yazi-baslik: {YAZI[t['baslik']]};
  --yazi-govde: {YAZI[t['govde']]};
}}
body {{ background: var(--zemin); color: var(--metin); font-family: var(--yazi-govde); line-height: 1.6; }}
h1, h2, h3 {{ font-family: var(--yazi-baslik); line-height: 1.2; text-wrap: balance; }}
a {{ color: var(--ana); }}
button, .dugme {{ background: var(--ana); color: var(--ana-ustu); border: 0; border-radius: 8px; padding: .6em 1.1em; font: inherit; }}
:focus-visible {{ outline: 3px solid var(--ana); outline-offset: 2px; }}
table {{ border-collapse: collapse; }}
th, td {{ border-bottom: 1px solid var(--cizgi); padding: .5em .8em; text-align: left; }}
.kutu {{ background: var(--yuzey); border: 1px solid var(--cizgi); border-radius: 10px; padding: 1.2em; }}
"""
    y = cikti_yolu(f"tema-{k}" + ("-koyu" if koyu else ""), "css")
    y.write_text(css, encoding="utf-8")
    acik = _roller(t)
    return "\n".join([
        f"{t['ad']}: {y.name} yazıldı",
        "Roller: " + ", ".join(f"{a} {c}" for a, c in r.items()),
        f"Karşıtlık: metin {karsitlik(r['metin'], r['zemin']):.1f}, bağlantı {karsitlik(r['ana'], r['zemin']):.1f}, düğme yazısı {karsitlik(r['ana_ustu'], r['ana']):.1f} (en az 4.5)",
        f"slayt_olustur için tema={acik['ana']} | pdf_olustur için renk={acik['ana']}",
        "Grafik renkleri: " + ", ".join(dict.fromkeys(_oku(c, r["zemin"], 3) for c in [r["ana"], r["vurgu"], *t["renkler"]] if c != r["zemin"]))])


def tema_olustur(ad: str, ana_renk: str, vurgu_renk: str = "", baslik_yazi: str = "sans", uygun: str = "") -> str:
    """Kurum renginden yeni tema üretir ve dosyaya kaydeder."""
    a = _hex(_rgb(ana_renk))
    h, l, s = colorsys.rgb_to_hls(*(x / 255 for x in _rgb(a)))
    ton = lambda ho, lo, so: _hex([x * 255 for x in colorsys.hls_to_rgb(ho % 1, lo, so)])  # noqa: E731
    t = {"ad": ad, "ozgun": ad, "renkler": [ton(h, 0.15, min(s, 0.4)), a, _hex(_rgb(vurgu_renk)) if vurgu_renk else ton(h + 0.42, 0.5, min(max(s, 0.35), 0.45)), ton(h, 0.97, min(s, 0.35))],
         "baslik": baslik_yazi if baslik_yazi in YAZI else "sans", "govde": "sans", "uygun": uygun}
    y = cikti_yolu("tema-" + (re.sub(r"[^\w-]+", "-", ad.lower()).strip("-") or "yeni"), "json")
    y.write_text(json.dumps(t, ensure_ascii=False, indent=1), encoding="utf-8")
    return f"Kaydedildi: {y.name}. Kullanmak için tema adı yerine '{y.name}' yazın.\n" + tema_onizle([str(y)])
