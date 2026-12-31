"""PNG, JPG, WebP, TIFF ve PDF çıktısı. PDF, desteklenen öğelerde vektördür."""
from __future__ import annotations

import base64
import io
import re

import svg_geo as geo
import svg_yazi as yz
from svg_temizle import SVG, XLINK, boyut, metne, sayi

BICIMLER = ("png", "jpg", "webp", "tiff", "pdf", "svg")
EN_COK_PIKSEL = 120_000_000


class Olmaz(Exception):
    """Vektör PDF'e çevrilemeyen öğe."""


def resim(kok, dpi=300, mm=0.0, arka=""):
    """Pillow görüntüsü. mm verilirse basılı genişlik, verilmezse SVG'nin kendi boyutu esas alınır."""
    from PIL import Image

    from evren_sdk import svg_png

    _, _, w, h = boyut(kok)
    en = mm / 25.4 * dpi if mm else sayi(kok.get("width"), w) / 96 * dpi
    en = max(16, round(en))
    if en * en * h / w > EN_COK_PIKSEL or en > 30000:
        raise ValueError(f"Görüntü çok büyük olur ({en} piksel genişlik). dpi veya genişliği azaltın.")
    im = Image.open(io.BytesIO(svg_png(metne(kok), en))).convert("RGBA")
    if arka:
        z = Image.new("RGBA", im.size, arka)
        z.alpha_composite(im)
        im = z
    return im


def _pdf_vektor(kok, hedef, w_pt, h_pt, arka):
    from reportlab.lib.colors import Color
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas

    if any(e.tag in (f"{{{SVG}}}style", f"{{{SVG}}}use", f"{{{SVG}}}textPath", f"{{{SVG}}}switch") for e in kok.iter()):
        raise Olmaz("stil sayfası veya tekrar kullanım")
    x0, y0, vw, vh = boyut(kok)
    tampon = io.BytesIO()
    c = canvas.Canvas(tampon, pagesize=(w_pt, h_pt), pageCompression=1)
    baslik = kok.find(f"{{{SVG}}}title")
    c.setTitle((baslik.text if baslik is not None else "") or "Şekil")
    k = min(w_pt / vw, h_pt / vh)
    if arka:
        r = geo.renk_coz(arka) or (255, 255, 255)
        c.setFillColorRGB(*(v / 255 for v in r))
        c.rect(0, 0, w_pt, h_pt, stroke=0, fill=1)
    c.transform(k, 0, 0, -k, -x0 * k, h_pt + y0 * k)

    def renk(r, op):
        if not r or r in ("none", "transparent"):
            return None
        z = geo.renk_coz(r)
        if z is None:
            raise Olmaz(f"dolgu {r[:30]}")
        return Color(*(v / 255 for v in z), alpha=op)

    def font(o):
        a = yz.tur(o.get("font-family", ""))
        kalin, egik = str(o.get("font-weight", "")) in ("bold", "bolder", "600", "700", "800", "900"), o.get("font-style") in ("italic", "oblique")
        yol = yz.dosya(a, kalin, egik)
        if not yol:
            raise Olmaz("yazı tipi bulunamadı")
        ad = "F" + re.sub(r"\W", "", yol.replace("\\", "/").split("/")[-1])
        if ad not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(ad, yol))
        return ad

    for e, ad, o, m, ust in geo.gez(kok):
        for u in [e, *ust]:
            q = geo.nitelik(u, {})
            if any(q.get(z, "none") != "none" for z in ("filter", "mask", "clip-path", "marker-end", "marker-start", "marker-mid", "mix-blend-mode")):
                raise Olmaz("süzgeç, maske, kırpma veya işaretçi")
        op = 1.0
        for u in [e, *ust]:
            op *= sayi(geo.nitelik(u, {}).get("opacity"), 1)
        c.saveState()
        c.transform(*m)
        if ad == "text":
            for metin, x, y, b, n, w in geo.yazi_parcalari(e, o):
                f = font(n)
                if any(ord(h) not in pdfmetrics.getFont(f).face.charToGlyph for h in metin if h not in "\u00a0 "):
                    raise Olmaz("yazı tipinde olmayan karakter")
                r = renk(n.get("fill"), op * sayi(n.get("fill-opacity"), 1))
                if r is None:
                    continue
                c.saveState()
                c.translate(x, y)
                c.scale(1, -1)
                c.setFillColor(r)
                c.setFont(f, b)
                c.drawString(0, 0, metin)
                c.restoreState()
        elif ad == "image":
            h = o.get("href") or e.get(f"{{{XLINK}}}href") or ""
            x, y, w, yk = (sayi(o.get(z)) for z in ("x", "y", "width", "height"))
            c.translate(x, y + yk)
            c.scale(1, -1)
            c.drawImage(ImageReader(io.BytesIO(base64.b64decode(h.split(",", 1)[1]))), 0, 0, w, yk, mask="auto", preserveAspectRatio=True)
        else:
            yol = geo.sekil_yolu(ad, o)
            if yol is None:
                raise Olmaz(ad)
            d, s = renk(o.get("fill"), op * sayi(o.get("fill-opacity"), 1)), renk(o.get("stroke"), op * sayi(o.get("stroke-opacity"), 1))
            kalem = sayi(o.get("stroke-width"), 1)
            if yol and (d or (s and kalem > 0)):
                p = c.beginPath()
                for z in yol:
                    {"M": p.moveTo, "L": p.lineTo, "C": p.curveTo, "Z": p.close}[z[0]](*z[1:])
                if d:
                    c.setFillColor(d)
                if s and kalem > 0:
                    c.setStrokeColor(s)
                    c.setLineWidth(kalem)
                    c.setLineCap({"round": 1, "square": 2}.get(o.get("stroke-linecap", ""), 0))
                    c.setLineJoin({"round": 1, "bevel": 2}.get(o.get("stroke-linejoin", ""), 0))
                    t = [float(v) for v in geo.SAYI.findall(o.get("stroke-dasharray") or "")]
                    if t and sum(t) > 0:
                        c.setDash(t * 2 if len(t) % 2 else t)
                c.drawPath(p, stroke=int(bool(s and kalem > 0)), fill=int(bool(d)), fillMode=0 if o.get("fill-rule") == "evenodd" else 1)
        c.restoreState()
    c.save()
    hedef.write_bytes(tampon.getvalue())


def kaydet(kok, hedef, bicim, dpi=300, mm=0.0, arka="") -> str:
    """hedef yoluna yazar, kısa açıklama döndürür."""
    if not 36 <= dpi <= 2400:
        raise ValueError("dpi 36 ile 2400 arasında olmalı.")
    if mm and not 5 <= mm <= 2000:
        raise ValueError("Genişlik 5 ile 2000 mm arasında olmalı.")
    if arka and not geo.renk_coz(arka):
        raise ValueError("Arka plan rengi #ffffff gibi yazılmalı.")
    if bicim == "svg":
        hedef.write_text(metne(kok), encoding="utf-8")
        return "vektör"
    _, _, vw, vh = boyut(kok)
    if bicim == "pdf":
        w = mm / 25.4 * 72 if mm else sayi(kok.get("width"), vw) * 0.75
        try:
            _pdf_vektor(kok, hedef, w, w * vh / vw, arka)
            return "vektör"
        except (Olmaz, ImportError) as e:
            im = resim(kok, dpi, mm, arka or "#ffffff").convert("RGB")
            im.save(hedef, "PDF", resolution=dpi, quality=95)
            return f"{dpi} dpi görüntü; vektör çevrilemedi ({e})"
    im = resim(kok, dpi, mm, arka or ("#ffffff" if bicim in ("jpg", "tiff") else ""))
    d = (dpi, dpi)
    if bicim == "jpg":
        im.convert("RGB").save(hedef, "JPEG", quality=95, subsampling=0, dpi=d)
    elif bicim == "webp":
        im.save(hedef, "WEBP", quality=95, method=6)
    elif bicim == "tiff":
        im.convert("RGB").save(hedef, "TIFF", compression="tiff_lzw", dpi=d)
    else:
        im.save(hedef, "PNG", dpi=d)
    return f"{im.width}x{im.height} piksel, {dpi} dpi"
