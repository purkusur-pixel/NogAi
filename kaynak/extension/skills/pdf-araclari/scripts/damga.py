"""Filigran, sayfa numarası ve imza görseli. Sayfanın kendi içeriği (metni dahil) değişmez."""
from __future__ import annotations

import io
import re

import pikepdf

from ortak import MM, Sayfa, ad_sec, cikti_yolu, girdi_yolu, kaydet, kisa, pdf_ac, pdfium, sayfa_sec, yatay, yazi_tipi
from sayfa import _notlar


def _renk(h, yedek):
    from reportlab.lib.colors import HexColor
    return HexColor(h if re.fullmatch(r"#[0-9a-fA-F]{6}", h or "") else yedek)


def _bas(p: pikepdf.Pdf, secim, ciz, alta=False) -> None:
    """ciz(tuval, en, boy, sıra, sayfa dizini) çizimini seçilen sayfaların görünen düzenine bindirir."""
    from reportlab.pdfgen.canvas import Canvas

    olcu = []
    for i in secim:
        s = p.pages[i]
        x0, y0, x1, y1 = (float(v) for v in s.cropbox)
        en, boy = abs(x1 - x0), abs(y1 - y0)
        olcu.append((boy, en) if int(s.rotation or 0) % 180 else (en, boy))
    b = io.BytesIO()
    c = Canvas(b, pagesize=olcu[0])
    for sira, (i, (en, boy)) in enumerate(zip(secim, olcu)):
        c.setPageSize((en, boy))
        ciz(c, en, boy, sira, i)
        c.showPage()
    c.save()
    kat = pikepdf.open(io.BytesIO(b.getvalue()))
    for sira, i in enumerate(secim):
        s = p.pages[i]
        x0, y0, x1, y1 = (float(v) for v in s.cropbox)
        kutu = pikepdf.Rectangle(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
        (s.add_underlay if alta else s.add_overlay)(kat.pages[sira], kutu)


def pdf_filigran(dosya: str, metin: str = "", gorsel: str = "", sayfalar: str = "", renk: str = "#B42318", saydamlik: float = 0.18,
                 aci: float = 45, buyukluk: float = 0.7, dose: bool = False, alta: bool = False, dosya_adi: str = "", parola: str = "") -> str:
    """Sayfalara yazı veya görsel filigranı basar."""
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfbase.pdfmetrics import stringWidth

    if not metin.strip() and not gorsel:
        raise ValueError("Filigran metni veya görseli verin.")
    p = pdf_ac(dosya, parola)
    secim = sayfa_sec(sayfalar, len(p.pages))
    yt, saydamlik, buyukluk = yazi_tipi() + "-B", min(1, max(0.03, float(saydamlik))), min(1, max(0.1, float(buyukluk)))
    resim = ImageReader(_png(gorsel)) if gorsel else None

    def ciz(c, en, boy, *_):
        import math
        c.setFillAlpha(saydamlik)
        c.setFillColor(_renk(renk, "#B42318"), alpha=saydamlik)
        r = math.radians(aci)
        # Döndürülmüş kutunun sayfaya sığacağı genişlik
        if resim:
            ge, gb = resim.getSize()
            oran = gb / ge
        else:
            oran = 0.72 / max(0.72, stringWidth(metin, yt, 1))
        G = min(en / (abs(math.cos(r)) + oran * abs(math.sin(r))), boy / (abs(math.sin(r)) + oran * abs(math.cos(r)))) * buyukluk
        if dose:
            G *= 0.38
        G = min(G, 260 * max(1, len(metin)) if not resim else G)

        def tek(x, y):
            c.saveState()
            c.translate(x, y)
            c.rotate(aci)
            if resim:
                c.drawImage(resim, -G / 2, -G * oran / 2, G, G * oran, mask="auto")
            else:
                pt = G / stringWidth(metin, yt, 1)
                c.setFont(yt, pt)
                c.drawCentredString(0, -pt * 0.36, metin)
            c.restoreState()

        if not dose:
            tek(en / 2, boy / 2)
        else:
            ax, ay = G * (abs(math.cos(r)) + 0.35), G * (abs(math.sin(r)) + oran + 0.3)
            y, k = ay / 2, 0
            while y < boy + ay / 2:
                x = ax / 2 if k % 2 else 0
                while x < en + ax / 2:
                    tek(x, y)
                    x += ax
                y, k = y + ay, k + 1

    _bas(p, secim, ciz, alta)
    return f"Filigran basıldı (s. {kisa(secim)}): {kaydet(p, ad_sec(dosya_adi, dosya, 'filigranli'))}{_notlar(p)}"


def pdf_sayfa_no(dosya: str, konum: str = "alt-orta", bicim: str = "{no}", ilk_numara: int = 1, ilk_sayfa: int = 1, punto: float = 10,
                 renk: str = "#333333", kenar_mm: float = 10, dosya_adi: str = "", parola: str = "") -> str:
    """Sayfa numarası ekler."""
    m = re.fullmatch(r"(alt|ust|üst)-(sol|orta|sag|sağ)", konum)
    if not m:
        raise ValueError("konum: alt-orta, alt-sag, alt-sol, ust-orta, ust-sag veya ust-sol olmalı.")
    if "{no}" not in bicim:
        raise ValueError("bicim içinde {no} bulunmalı. Örnek: Sayfa {no} / {toplam}")
    p = pdf_ac(dosya, parola)
    n = len(p.pages)
    if not 1 <= ilk_sayfa <= n:
        raise ValueError(f"ilk_sayfa 1 ile {n} arasında olmalı.")
    secim, yt = list(range(ilk_sayfa - 1, n)), yazi_tipi()
    son = ilk_numara + len(secim) - 1

    def ciz(c, en, boy, sira, _):
        c.setFont(yt, punto)
        c.setFillColor(_renk(renk, "#333333"))
        t, k = bicim.replace("{no}", str(ilk_numara + sira)).replace("{toplam}", str(son)), kenar_mm * MM
        y = k if m[1] == "alt" else boy - k - punto * 0.7
        if m[2] == "orta":
            c.drawCentredString(en / 2, y, t)
        elif m[2] == "sol":
            c.drawString(k, y, t)
        else:
            c.drawRightString(en - k, y, t)

    _bas(p, secim, ciz)
    return f"Sayfa numarası eklendi (s. {kisa(secim)}, {ilk_numara}-{son}): {kaydet(p, ad_sec(dosya_adi, dosya, 'numarali'))}{_notlar(p)}"


def _png(yol) -> io.BytesIO:
    from PIL import Image, ImageOps

    y = girdi_yolu(yol)
    if y.suffix.lower() == ".svg":
        from evren_sdk import svg_png
        return io.BytesIO(svg_png(y, 1600))
    im = ImageOps.exif_transpose(Image.open(y))
    im.thumbnail((2000, 2000))
    b = io.BytesIO()
    im.convert("RGBA").save(b, "PNG")
    b.seek(0)
    return b


def _imza_temizle(yol, beyazi_sil: bool):
    """Kâğıdın beyazını saydamlaştırır ve boş kenarları keser (pdf-sunucu, MIT)."""
    from PIL import Image, ImageChops

    im = Image.open(_png(yol)).convert("RGBA")
    im.thumbnail((1200, 1200))
    if beyazi_sil:
        # Parlaklık 170'in altı mürekkep, 225'in üstü kâğıt; arası yumuşak geçiş
        maske = im.convert("L").point([255 if v <= 170 else 0 if v >= 225 else round(255 * (225 - v) / 55) for v in range(256)])
        im.putalpha(ImageChops.multiply(im.getchannel("A"), maske))
    kutu = im.getchannel("A").point(lambda v: 255 if v > 10 else 0).getbbox()
    if not kutu:
        raise ValueError("Görselde imza bulunamadı; tamamı beyaz veya saydam.")
    return im.crop((max(0, kutu[0] - 4), max(0, kutu[1] - 4), min(im.width, kutu[2] + 4), min(im.height, kutu[3] + 4)))


def pdf_imza_ekle(dosya: str, imza_gorseli: str, sayfalar: str = "son", yakin_metin: str = "", konum: str = "sag-alt", x: float = -1, y: float = -1,
                  genislik_mm: float = 45, beyazi_sil: bool = True, dosya_adi: str = "", parola: str = "") -> str:
    """İmza veya kaşe görselini PDF'e yerleştirir."""
    from reportlab.lib.utils import ImageReader

    from karart import ara

    p = pdf_ac(dosya, parola)
    secim = sayfa_sec(sayfalar or "son", len(p.pages))
    im = _imza_temizle(imza_gorseli, beyazi_sil)
    b = io.BytesIO()
    im.save(b, "PNG")
    resim, G = ImageReader(io.BytesIO(b.getvalue())), max(5, float(genislik_mm)) * MM
    B = G * im.height / im.width
    belge, yerler, bulunmayan = pdfium(p), {}, []
    for i in secim:
        s = Sayfa(belge, i)
        if yakin_metin:
            bulunan = ara([h for h in s.harfler() if yatay(h)], yakin_metin, kelime_ici=True)
            if not bulunan:
                bulunmayan.append(i)
                continue
            k = bulunan[-1][0]      # sayfadaki son geçtiği yer
            px, py = (k[0] + k[2]) / 2 - G / 2, k[3] + 3
            if py + B > s.boy - 10:
                py = k[1] - B - 3
        elif x >= 0 and y >= 0:
            px, py = s.en * x / 100, s.boy * y / 100
        else:
            m = re.fullmatch(r"(sol|orta|sag|sağ)-(ust|üst|orta|alt)", konum)
            if not m:
                raise ValueError("konum: sag-alt, orta-alt, sol-alt, sag-ust, orta-ust, sol-ust veya orta-orta olmalı.")
            k = 20 * MM
            px = {"sol": k, "orta": (s.en - G) / 2}.get(m[1], s.en - G - k)
            py = {"alt": s.boy - B - k, "orta": (s.boy - B) / 2}.get(m[2], k)
        yerler[i] = (min(max(px, 4), max(4, s.en - G - 4)), min(max(py, 4), max(4, s.boy - B - 4)))
    if not yerler:
        raise ValueError(f"\"{yakin_metin}\" seçilen sayfalarda bulunamadı (s. {kisa(secim)}). Sayfayı veya konumu belirtin.")

    def ciz(c, en, boy, _, i):
        px, py = yerler[i]
        c.drawImage(resim, px, boy - py - B, G, B, mask="auto")

    _bas(p, list(yerler), ciz)
    hedef = kaydet(p, ad_sec(dosya_adi, dosya, "imzali"))
    ilk = next(iter(yerler))
    on = cikti_yolu(hedef.stem + "-onizleme", "png")
    Sayfa(pdfium(p), ilk).goruntu(90).save(on)
    return (f"İmza görseli eklendi (s. {kisa(yerler)}): {hedef}\n{ilk + 1}. sayfanın önizlemesi: {on}"
            + (f"\n\"{yakin_metin}\" bulunamadığı için atlanan sayfalar: {kisa(bulunmayan)}" if bulunmayan else "")
            + "\nBu yalnızca imza görüntüsüdür; e-imza veya nitelikli elektronik sertifika yerine geçmez." + _notlar(p))
