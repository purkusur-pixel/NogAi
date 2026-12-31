"""Afiş ve kapak: kısa JSON tarifinden PDF ve PNG üretir. Yerleşim hatalarını ölçüp bildirir."""
from __future__ import annotations

import math
import random
import re
from pathlib import Path

from evren_sdk import cikti_yolu, girdi_yolu

YAZILAR = Path(__file__).resolve().parent.parent / "yazi-tipleri"
BOYUT = {"a4": (210, 297), "a4-yatay": (297, 210), "a3": (297, 420), "a3-yatay": (420, 297), "a5": (148, 210),
         "kare": (200, 200), "hikaye": (112.5, 200), "genis": (320, 180), "kitap": (135, 210)}
TURLER = ("metin", "dikdortgen", "daire", "cizgi", "cokgen", "gorsel", "desen")
DESENLER = ("nokta", "cizgi", "halka", "dalga", "ucgen", "isin")


def _boyut(b: str) -> tuple:
    b = str(b).lower().strip()
    if b in BOYUT:
        return BOYUT[b]
    m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*[x×]\s*(\d+(?:\.\d+)?)", b)
    if not m or not all(20 <= float(x) <= 2000 for x in m.groups()):
        raise ValueError(f"Boyut: {', '.join(BOYUT)} veya milimetre olarak 200x300 (20-2000).")
    return float(m[1]), float(m[2])


def yazi_listesi() -> list:
    return sorted(p.stem for p in YAZILAR.glob("*.ttf"))


def _yazi(ad: str) -> str:
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    l = {k.lower(): k for k in yazi_listesi()}
    k = l.get(str(ad).lower()) or l.get(f"{ad}-regular".lower())
    if not k:
        raise ValueError(f"'{ad}' yazı tipi yok. Seçenekler: {', '.join(l.values())}")
    if k not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont(k, str(YAZILAR / f"{k}.ttf")))
    return k


def _buyuk(s: str) -> str:
    return s.replace("i", "İ").replace("ı", "I").upper()


class _Tuval:
    def __init__(self, dosya, en, boy):
        from reportlab.lib.units import mm
        from reportlab.pdfgen.canvas import Canvas
        self.G, self.Y = en * mm, boy * mm
        self.c = Canvas(dosya, pagesize=(self.G, self.Y))
        self.metinler = []

    def x(self, v): return float(v) / 100 * self.G
    def y(self, v): return self.Y - float(v) / 100 * self.Y
    def renk(self, h, dolgu=True, a=1.0):
        from reportlab.lib.colors import HexColor
        r = HexColor(h)
        (self.c.setFillColor if dolgu else self.c.setStrokeColor)(r)
        (self.c.setFillAlpha if dolgu else self.c.setStrokeAlpha)(float(a))

    def ciz(self, o: dict, no: int, metinli: bool):
        tur = o.get("tur")
        if tur not in TURLER:
            raise ValueError(f"{no}. öğe: tur '{tur}' yok. Seçenekler: {', '.join(TURLER)}")
        if tur == "metin" and not metinli:
            return
        self.c.saveState()
        try:
            getattr(self, "_" + tur)(o, no)
        except (KeyError, TypeError) as e:
            raise ValueError(f"{no}. öğe ({tur}): eksik veya hatalı alan {e}") from None
        finally:
            self.c.restoreState()

    def _bicim(self, o):
        a = o.get("saydamlik", 1)
        d, k = bool(o.get("renk")), bool(o.get("cizgi"))
        if d:
            self.renk(o["renk"], True, a)
        if k:
            self.renk(o["cizgi"], False, a)
            self.c.setLineWidth(float(o.get("kalinlik", 1)))
        if not d and not k:
            raise KeyError("renk")
        return {"fill": int(d), "stroke": int(k)}

    def _dikdortgen(self, o, no):
        g, y = self.x(o["genislik"]), float(o["yukseklik"]) / 100 * self.Y
        b = self._bicim(o)
        self.c.translate(self.x(o["x"]) + g / 2, self.y(o["y"]) - y / 2)
        self.c.rotate(-float(o.get("aci", 0)))
        r = float(o.get("yuvarlak", 0)) / 100 * self.G
        (self.c.roundRect(-g / 2, -y / 2, g, y, min(r, g / 2, y / 2), **b) if r else self.c.rect(-g / 2, -y / 2, g, y, **b))

    def _daire(self, o, no):
        self.c.circle(self.x(o["x"]), self.y(o["y"]), self.x(o["yaricap"]), **self._bicim(o))

    def _cizgi(self, o, no):
        self.renk(o["renk"], False, o.get("saydamlik", 1))
        self.c.setLineWidth(float(o.get("kalinlik", 1)))
        self.c.setLineCap(1)
        self.c.line(self.x(o["x"]), self.y(o["y"]), self.x(o["x2"]), self.y(o["y2"]))

    def _cokgen(self, o, no):
        n = o["noktalar"]
        if len(n) < 3:
            raise ValueError(f"{no}. öğe: çokgen en az üç nokta ister.")
        b = self._bicim(o)
        p = self.c.beginPath()
        p.moveTo(self.x(n[0][0]), self.y(n[0][1]))
        for a in n[1:]:
            p.lineTo(self.x(a[0]), self.y(a[1]))
        p.close()
        self.c.drawPath(p, **b)

    def _gorsel(self, o, no):
        """Görseli oranını bozmadan, alanı dolduracak biçimde kırparak yerleştirir."""
        from PIL import Image, ImageOps
        from reportlab.lib.utils import ImageReader
        g, y = self.x(o["genislik"]), float(o["yukseklik"]) / 100 * self.Y
        im = ImageOps.exif_transpose(Image.open(girdi_yolu(o["dosya"]))).convert("RGB")
        im = ImageOps.fit(im, (max(1, min(2400, im.width, round(g * 4))), max(1, round(min(2400, im.width, round(g * 4)) * y / g))))
        self.c.setFillAlpha(float(o.get("saydamlik", 1)))
        self.c.drawImage(ImageReader(im), self.x(o["x"]), self.y(o["y"]) - y, g, y)

    def _desen(self, o, no):
        ces, n = o.get("cesit", "nokta"), max(2, min(int(o.get("adet", 16)), 80))
        if ces not in DESENLER:
            raise ValueError(f"{no}. öğe: desen '{ces}' yok. Seçenekler: {', '.join(DESENLER)}")
        g, y = self.x(o["genislik"]), float(o["yukseklik"]) / 100 * self.Y
        sol, alt = self.x(o["x"]), self.y(o["y"]) - y
        rast, a, k = random.Random(int(o.get("tohum", 1))), float(o.get("saydamlik", 1)), float(o.get("kalinlik", 1))
        c = self.c
        yol = c.beginPath()
        yol.rect(sol, alt, g, y)
        c.clipPath(yol, stroke=0, fill=0)
        self.renk(o["renk"], True, a)
        self.renk(o["renk"], False, a)
        c.setLineWidth(k)
        d = g / n
        if ces == "nokta":
            for i in range(n):
                for j in range(math.ceil(y / d)):
                    t = (math.sin(i / n * math.pi * 2 + rast.random() * 0.3) + math.cos(j * d / y * math.pi * 2)) / 4 + 0.5
                    c.circle(sol + (i + .5) * d, alt + (j + .5) * d, d * (0.06 + 0.34 * t), stroke=0, fill=1)
        elif ces == "cizgi":
            for i in range(math.ceil((g + y) / d) + 1):
                c.line(sol + i * d - y, alt, sol + i * d, alt + y)
        elif ces == "halka":
            for i in range(1, n + 1):
                c.circle(sol + g / 2, alt + y / 2, i / n * math.hypot(g, y) / 2, stroke=1, fill=0)
        elif ces == "dalga":
            f1, f2 = rast.uniform(1.2, 2.4), rast.uniform(0, 6)
            for i in range(n + 1):
                p = c.beginPath()
                for s in range(121):
                    u = s / 120
                    v = alt + y * i / n + math.sin(u * math.pi * 2 * f1 + i * 0.22 + f2) * y / n * 2.2 * math.sin(u * math.pi)
                    (p.lineTo if s else p.moveTo)(sol + g * u, v)
                c.drawPath(p, stroke=1, fill=0)
        elif ces == "ucgen":
            h = d * math.sqrt(3) / 2
            for j in range(math.ceil(y / h)):
                for i in range(-1, n + 1):
                    if rast.random() < 0.55:
                        x0, y0 = sol + i * d + (j % 2) * d / 2, alt + j * h
                        p = c.beginPath()
                        p.moveTo(x0, y0); p.lineTo(x0 + d, y0); p.lineTo(x0 + d / 2, y0 + h); p.close()
                        c.setFillAlpha(a * rast.uniform(0.35, 1))
                        c.drawPath(p, stroke=0, fill=1)
        else:
            for i in range(n):
                t = 2 * math.pi * i / n
                r = math.hypot(g, y) / 2
                c.line(sol + g / 2 + r * .12 * math.cos(t), alt + y / 2 + r * .12 * math.sin(t), sol + g / 2 + r * math.cos(t), alt + y / 2 + r * math.sin(t))

    def _metin(self, o, no):
        from reportlab.pdfbase import pdfmetrics
        yazi, boy = _yazi(o.get("yazi", "WorkSans")), float(o["boy"]) / 100 * self.Y
        m = str(o["metin"])
        if o.get("buyuk"):
            m = _buyuk(m)
        ara, hiza = float(o.get("harf_araligi", 0)) * boy, o.get("hiza", "sol")
        eksik = {ch for ch in m if ch not in "\n" and ord(ch) not in pdfmetrics.getFont(yazi).face.charToGlyph}
        if eksik:
            raise ValueError(f"{no}. öğe: {yazi} yazı tipinde şu harfler yok: {''.join(sorted(eksik))}")
        en = lambda s: pdfmetrics.stringWidth(s, yazi, boy) + ara * max(0, len(s) - 1)  # noqa: E731
        sinir = self.x(o["genislik"]) if o.get("genislik") else None
        satirlar = []
        for par in m.split("\n"):
            s = ""
            for k in par.split():
                if s and sinir and en(s + " " + k) > sinir:
                    satirlar.append(s)
                    s = k
                else:
                    s = (s + " " + k).strip()
            satirlar.append(s)
        genis, adim = max(map(en, satirlar)), boy * float(o.get("satir_araligi", 1.25))
        kutu_g = sinir or genis
        x0 = self.x(o["x"]) - (0 if sinir else {"sol": 0, "orta": genis / 2, "sag": genis}.get(hiza, 0))
        ust = self.y(o["y"])
        self.renk(o.get("renk", "#111111"), True, o.get("saydamlik", 1))
        aci = float(o.get("aci", 0))
        self.c.translate(x0, ust)
        self.c.rotate(-aci)
        self.c.setFont(yazi, boy)
        inis = pdfmetrics.getDescent(yazi, boy)
        cikis = min(pdfmetrics.getAscent(yazi, boy), boy)
        for i, s in enumerate(satirlar):
            kay = {"orta": (kutu_g - en(s)) / 2, "sag": kutu_g - en(s)}.get(hiza, 0)
            self.c.drawString(kay, -cikis - i * adim, s, charSpace=ara) if ara else self.c.drawString(kay, -cikis - i * adim, s)
        kay = {"orta": (kutu_g - genis) / 2, "sag": kutu_g - genis}.get(hiza, 0)
        h = cikis - inis + (len(satirlar) - 1) * adim
        t = math.radians(-aci)
        kose = [(x0 + a * math.cos(t) - b * math.sin(t), ust + a * math.sin(t) + b * math.cos(t)) for a in (kay, kay + genis) for b in (0, -h)]
        xs, ys = [p[0] / self.G * 100 for p in kose], [(self.Y - p[1]) / self.Y * 100 for p in kose]
        self.metinler.append({"no": no, "metin": m.replace("\n", " ")[:30], "kutu": (min(xs), min(ys), max(xs), max(ys)), "renk": o.get("renk", "#111111"),
                              "mm": boy / 2.8346, "satir": len(satirlar), "genis": genis > kutu_g * 1.005})


def _parlak(r):
    k = [x / 255 / 12.92 if x / 255 <= 0.04045 else ((x / 255 + 0.055) / 1.055) ** 2.4 for x in r[:3]]
    return 0.2126 * k[0] + 0.7152 * k[1] + 0.0722 * k[2]


def _denetle(metinler, zemin) -> list:
    """Taşan, çakışan ve zeminde kaybolan yazıları bulur; zemin yazısız çizimdir."""
    from PIL import ImageColor, ImageStat
    out = []
    for i, m in enumerate(metinler):
        x0, y0, x1, y1 = m["kutu"]
        ad = f"{m['no']}. öğe '{m['metin']}'"
        if x0 < 0 or y0 < 0 or x1 > 100 or y1 > 100:
            out.append(f"{ad} sayfadan taşıyor (x {x0:.0f}-{x1:.0f}, y {y0:.0f}-{y1:.0f})")
        elif min(x0, y0, 100 - x1, 100 - y1) < 3:
            out.append(f"{ad} kenara çok yakın; en az 3 birim boşluk bırakın")
        if m["genis"]:
            out.append(f"{ad} tek sözcük bile verilen genişliğe sığmıyor; boy değerini küçültün")
        if m["mm"] < 2.1:
            out.append(f"{ad} çok küçük ({m['mm']:.1f} mm)")
        for b in metinler[i + 1:]:
            a0, b0, a1, b1 = b["kutu"]
            if min(x1, a1) - max(x0, a0) > .3 and min(y1, b1) - max(y0, b0) > .3:
                out.append(f"{ad} ile {b['no']}. öğe '{b['metin']}' üst üste biniyor")
        k = [max(0, min(zemin.size[j % 2], round(v / 100 * zemin.size[j % 2]))) for j, v in enumerate(m["kutu"])]
        if k[2] - k[0] > 1 and k[3] - k[1] > 1:
            st = ImageStat.Stat(zemin.crop(k))
            p, q = sorted((_parlak(st.mean), _parlak(ImageColor.getrgb(m["renk"]))), reverse=True)
            oran, esik = (p + .05) / (q + .05), 3 if m["mm"] >= 6 else 4.5
            if oran < esik:
                out.append(f"{ad} zeminde zor okunuyor (karşıtlık {oran:.1f}, en az {esik})")
            elif sum(st.stddev) / 3 > 55:
                out.append(f"{ad} karışık bir zeminin üstünde; arkasına düz alan koyun")
    return out


def afis_ciz(ogeler: list[dict], boyut: str = "a4", zemin: str = "#ffffff", dosya_adi: str = "afis") -> str:
    """Öğeleri sırayla çizer (ilk öğe en altta); PDF ve PNG kaydeder, yerleşim denetimini döndürür."""
    import io

    import pypdfium2 as pdfium
    if not ogeler:
        raise ValueError("ogeler boş.")
    en, boy = _boyut(boyut)
    olcek = 2400 / max(en, boy) * 25.4 / 72
    alt_kat = {"tur": "dikdortgen", "x": 0, "y": 0, "genislik": 100, "yukseklik": 100, "renk": zemin}

    def uret(hedef, metinli):
        t = _Tuval(hedef, en, boy)
        t.ciz(alt_kat, 0, True)
        for i, o in enumerate(ogeler, 1):
            t.ciz(o, i, metinli)
        t.c.save()
        return t

    tampon = io.BytesIO()
    uret(tampon, False)
    son = io.BytesIO()
    t = uret(son, True)
    b = pdfium.PdfDocument(tampon.getvalue())
    alt = b[0].render(scale=olcek / 4).to_pil().convert("RGB")
    b.close()
    pdf, png = cikti_yolu(dosya_adi, "pdf"), cikti_yolu(dosya_adi, "png")
    pdf.write_bytes(son.getvalue())
    b = pdfium.PdfDocument(son.getvalue())
    b[0].render(scale=olcek).to_pil().convert("RGB").save(png)
    b.close()
    sorun = _denetle(t.metinler, alt)
    yer = "\n".join(f"- {m['no']}. '{m['metin']}' x {m['kutu'][0]:.0f}-{m['kutu'][2]:.0f}, y {m['kutu'][1]:.0f}-{m['kutu'][3]:.0f}, {m['satir']} satır" for m in t.metinler)
    return (f"Kaydedildi: {pdf.name}, {png.name} ({en:g}x{boy:g} mm)\nYazıların yeri (yüzde):\n{yer}\n"
            + ("Düzeltilecek:\n" + "\n".join("- " + s for s in sorun) if sorun else "Yerleşim denetimi: sorun yok"))
