"""PowerPoint sunusu üretir. Düzenler ilk NogAi sunum motorundan taşındı; grafikler
artık resim değil, PowerPoint içinde düzenlenebilen gerçek grafiklerdir."""
from __future__ import annotations

import io
import json

from evren_sdk import cikti_yolu, girdi_yolu, svg_png
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

YAZI = "Calibri"
BEYAZ, KOYU = RGBColor(255, 255, 255), RGBColor(15, 23, 42)
GOVDE, SOLUK = RGBColor(51, 65, 85), RGBColor(100, 116, 139)
CIZGI, ZEMIN = RGBColor(226, 232, 240), RGBColor(241, 245, 249)
TEMALAR = {
    "lacivert": ("#0F2A4A", "#2563EB", "#7DB4FF"), "yesil": ("#0F3D2E", "#16875A", "#86D9B0"),
    "bordo": ("#4A1020", "#C0304E", "#F2A5B5"), "mor": ("#2E1A57", "#6D45D9", "#C1ACF7"),
    "turuncu": ("#3B2411", "#D9691A", "#F5BE8E"), "gri": ("#1F2937", "#4B5563", "#C3C9D4"),
}
DUZENLER = ("kartlar", "maddeler", "kpi", "zaman_cizelgesi", "grafik", "tablo", "karsilastirma", "alinti", "gorsel", "kapanis")


def _renk(h, yedek="#2563EB") -> RGBColor:
    s = str(h or yedek).lstrip("#")
    try:
        return RGBColor.from_string(s.upper() if len(s) == 6 else yedek.lstrip("#"))
    except ValueError:
        return RGBColor.from_string(yedek.lstrip("#"))


def _sigdir(metin: str, en: float, boy: float, punto: float, en_az: float = 9.0, aralik: float = 1.25) -> float:
    """Metin kutuya sığana kadar puntoyu küçültür (yaklaşık ölçü)."""
    while punto > en_az:
        satir_kr = max(1, int((en - 0.1) * 72 / (punto * 0.51)))
        satir = sum(max(1, -(-len(p) // satir_kr)) for p in str(metin).split("\n"))
        if satir * punto * aralik / 72 <= boy:
            break
        punto -= 0.5
    return punto


def _kutu(s, x, y, w, h, dolgu, cizgi=None, yuvarlak=False):
    k = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if yuvarlak else MSO_SHAPE.RECTANGLE,
                           Inches(x), Inches(y), Inches(w), Inches(h))
    if yuvarlak:
        k.adjustments[0] = min(0.5, 0.09 / max(0.09, min(w, h)))
    k.fill.solid()
    k.fill.fore_color.rgb = dolgu
    k.shadow.inherit = False
    if cizgi is None:
        k.line.fill.background()
    else:
        k.line.color.rgb = cizgi
        k.line.width = Pt(1)
    return k


def _yazi(s, x, y, w, h, metin, punto=14, kalin=False, italik=False, renk=KOYU, hiza=PP_ALIGN.LEFT,
          dikey=MSO_ANCHOR.TOP, sigdir=True):
    metin = str(metin or "")
    if sigdir:
        punto = _sigdir(metin, w, h, punto)
    tf = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)).text_frame
    tf.word_wrap = True
    tf.vertical_anchor = dikey
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    for k, satir in enumerate(metin.split("\n")):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        p.alignment = hiza
        p.line_spacing = 1.1
        r = p.add_run()
        r.text = satir
        f = r.font
        f.name, f.size, f.bold, f.italic, f.color.rgb = YAZI, Pt(punto), kalin, italik, renk


def _maddeler(s, x, y, w, h, maddeler, punto=13, renk=GOVDE, vurgu=None, koyu=KOYU):
    maddeler = [str(m) for m in maddeler]
    punto = _sigdir("\n".join("xx" + m for m in maddeler), w, h, punto, aralik=1.55)
    tf = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)).text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    for k, m in enumerate(maddeler):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        p.space_after, p.line_spacing = Pt(punto * 0.45), 1.1
        p._p.get_or_add_pPr().set("marL", str(int(Pt(punto * 1.1))))
        p._p.get_or_add_pPr().set("indent", str(-int(Pt(punto * 1.1))))
        bu = p._p.get_or_add_pPr()
        for etiket, oz in (("a:buClr", None), ("a:buChar", "•")):
            from pptx.oxml.ns import qn
            e = bu.makeelement(qn(etiket), {"char": oz} if oz else {})
            if not oz:
                c = e.makeelement(qn("a:srgbClr"), {"val": str(vurgu or renk)})
                e.append(c)
            bu.append(e)
        on, _, kalan = m.partition(":")
        parcalar = [(on + ":", True, koyu), (kalan, False, renk)] if kalan and len(on) < 40 and "//" not in m[:len(on) + 3] \
            else [(m, False, renk)]
        for t, b, c in parcalar:
            r = p.add_run()
            r.text = t
            r.font.name, r.font.size, r.font.bold, r.font.color.rgb = YAZI, Pt(punto), b, c


def _kart_boyu(ogeler, w, punto, en_cok) -> float:
    """İçeriğe göre kart yüksekliği; boş yer bırakan uzun kartları önler."""
    satir_kr = max(1, int((w - 0.5) * 72 / (punto * 0.5)))
    en_uzun = 1.0
    for o in ogeler:
        parca = o.get("maddeler") or str(o.get("metin", "")).split("\n")
        ek = 1.6 if o.get("maddeler") else 1.3
        en_uzun = max(en_uzun, sum(max(1, -(-(len(str(p)) + 2) // satir_kr)) * ek for p in parca))
    return min(en_cok, max(1.9, 1.25 + en_uzun * punto / 72))


def _kart(s, x, y, w, h, oge, renk, punto=12.5):
    _kutu(s, x, y, w, h, BEYAZ, CIZGI, True)
    _yazi(s, x + 0.2, y + 0.2, w - 0.4, 0.55, oge.get("baslik", ""), 15, True, dikey=MSO_ANCHOR.MIDDLE)
    ust = y + 0.82
    if oge.get("maddeler"):
        _maddeler(s, x + 0.2, ust, w - 0.4, h - 1.0, oge["maddeler"], punto, vurgu=renk)
    else:
        _yazi(s, x + 0.2, ust, w - 0.4, h - 1.0, oge.get("metin", ""), punto, renk=GOVDE)


def _grafik(s, x, y, w, h, g, renkler):
    tur = str(g.get("tur", "sutun")).lower()
    turler = {"sutun": XL_CHART_TYPE.COLUMN_CLUSTERED, "cubuk": XL_CHART_TYPE.BAR_CLUSTERED,
              "cizgi": XL_CHART_TYPE.LINE_MARKERS, "halka": XL_CHART_TYPE.DOUGHNUT, "pasta": XL_CHART_TYPE.PIE}
    if tur not in turler:
        raise ValueError(f"Grafik türü '{tur}' yok. Seçenekler: {', '.join(turler)}")
    seriler = g.get("seriler") or [{"ad": g.get("baslik") or "Değer", "degerler": g.get("degerler") or []}]
    v = CategoryChartData()
    if not g.get("etiketler"):
        raise ValueError("Grafik için 'etiketler' listesi boş olamaz.")
    v.categories = [str(e) for e in g["etiketler"]]
    for sr in seriler:
        v.add_series(str(sr.get("ad", "")), [float(d) if d is not None else None for d in sr["degerler"]])
    c = s.shapes.add_chart(turler[tur], Inches(x), Inches(y), Inches(w), Inches(h), v).chart
    c.font.size, c.font.name, c.font.color.rgb = Pt(12), YAZI, GOVDE
    c.has_title = bool(g.get("baslik"))
    if c.has_title:
        c.chart_title.text_frame.text = str(g["baslik"])
        r = c.chart_title.text_frame.paragraphs[0].runs[0].font
        r.size, r.bold, r.name, r.color.rgb = Pt(14), True, YAZI, KOYU
    dilim = tur in ("halka", "pasta")
    c.has_legend = dilim or len(seriler) > 1
    if c.has_legend:
        c.legend.position, c.legend.include_in_layout = XL_LEGEND_POSITION.BOTTOM, False
    p = c.plots[0]
    p.has_data_labels = len(seriler) == 1
    if p.has_data_labels:
        dl = p.data_labels
        dl.show_value = True
        dl.font.size, dl.font.bold = Pt(12), True
        birim = str(g.get("birim") or "").replace('"', "")
        dl.number_format, dl.number_format_is_linked = (f'General"{birim}"' if birim else "General"), False
        if dilim:
            dl.font.color.rgb = BEYAZ
        elif tur == "cizgi":
            dl.position = XL_LABEL_POSITION.ABOVE
    if dilim:
        for k in range(len(v.categories)):
            nokta = p.series[0].points[k].format.fill
            nokta.solid()
            nokta.fore_color.rgb = renkler[k % len(renkler)]
        return
    if tur == "cubuk":
        c.category_axis.reverse_order = True
    c.value_axis.major_gridlines.format.line.color.rgb = CIZGI
    c.value_axis.format.line.fill.background()
    c.value_axis.visible = len(seriler) > 1 or tur == "cizgi"
    c.value_axis.has_major_gridlines = c.value_axis.visible
    c.category_axis.format.line.color.rgb = CIZGI
    for k, sr in enumerate(p.series):
        renk = renkler[k % len(renkler)]
        if tur == "cizgi":
            sr.format.line.color.rgb, sr.format.line.width, sr.smooth = renk, Pt(2.5), False
            sr.marker.format.fill.solid()
            sr.marker.format.fill.fore_color.rgb = renk
        else:
            sr.format.fill.solid()
            sr.format.fill.fore_color.rgb = renk
    if tur != "cizgi":
        p.gap_width = 60


def _resim(s, yol, x, y, w, h):
    from PIL import Image

    p = girdi_yolu(yol)
    veri = svg_png(p, 2000) if p.suffix.lower() == ".svg" else p.read_bytes()
    im = Image.open(io.BytesIO(veri))
    if im.format not in ("PNG", "JPEG", "GIF"):
        b = io.BytesIO()
        im.convert("RGBA").save(b, "PNG")
        veri = b.getvalue()
    oran = min(w / im.width, h / im.height)
    g, b_ = im.width * oran, im.height * oran
    s.shapes.add_picture(io.BytesIO(veri), Inches(x + (w - g) / 2), Inches(y + (h - b_) / 2), Inches(g), Inches(b_))


def _not_bandi(s, metin, y, h, renk):
    _kutu(s, 0.65, y, 12.03, h, ZEMIN, None, True)
    _yazi(s, 0.9, y + 0.08, 11.5, h - 0.16, metin, 13, renk=KOYU, dikey=MSO_ANCHOR.MIDDLE)


def slayt_olustur(baslik: str, slaytlar: list[dict], alt_baslik: str = "", etiket: str = "",
                  konular: list[str] | None = None, tema: str = "lacivert", alt_bilgi: str = "",
                  dosya_adi: str = "") -> str:
    """Kapak ve içerik slaytlarından oluşan, düzenlenebilir bir PowerPoint (.pptx) sunusu üretir."""
    if isinstance(slaytlar, str):
        slaytlar = json.loads(slaytlar)
    if not slaytlar:
        raise ValueError("En az bir slayt gerekli.")
    ana, vurgu, acik = (_renk(r) for r in TEMALAR.get(tema, TEMALAR["lacivert"]))
    if str(tema).startswith("#"):
        vurgu = _renk(tema)
    palet = [vurgu, ana, _renk("#E0883A"), _renk("#2F9E8F"), _renk("#B4476B"), _renk("#94A3B8")]
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    prs.core_properties.title = baslik

    def yeni(zemin):
        s = prs.slides.add_slide(prs.slide_layouts[6])
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = zemin
        return s

    # Kapak
    s = yeni(ana)
    genis = 7.4 if konular else 11.4
    if konular:
        _kutu(s, 8.75, 0, 4.583, 7.5, KOYU)
        _yazi(s, 9.25, 1.55, 3.6, 0.4, "Konular", 14, True, renk=acik)
        _maddeler(s, 9.25, 2.1, 3.65, 4.4, konular, 15, renk=CIZGI, vurgu=acik, koyu=BEYAZ)
    if etiket:
        _yazi(s, 0.85, 1.45, genis, 0.4, etiket, 14, True, renk=acik)
    _yazi(s, 0.85, 1.95, genis, 2.2, baslik, 44, True, renk=BEYAZ, dikey=MSO_ANCHOR.BOTTOM)
    _yazi(s, 0.85, 4.3, genis, 1.2, alt_baslik, 18, renk=_renk("#CBD5E1"))

    toplam = len(slaytlar) + 1
    for no, sl in enumerate(slaytlar, 2):
        d = str(sl.get("duzen") or ("grafik" if sl.get("grafik") else "tablo" if sl.get("tablo") else "maddeler"
                                    if sl.get("maddeler") else "kartlar"))
        if d not in DUZENLER:
            raise ValueError(f"{no}. slayt: '{d}' düzeni yok. Seçenekler: {', '.join(DUZENLER)}")
        ogeler = sl.get("ogeler") or []
        nt = sl.get("not")
        s = yeni(_renk("#F8FAFC"))
        _yazi(s, 0.65, 0.42, 11.0, 0.7, sl.get("baslik", ""), 28, True, dikey=MSO_ANCHOR.MIDDLE)
        if sl.get("alt_baslik"):
            _yazi(s, 0.65, 1.12, 12.0, 0.45, sl["alt_baslik"], 15, renk=SOLUK)
        ust, alt = (1.85 if sl.get("alt_baslik") else 1.45), (6.0 if nt else 6.8)
        boy = alt - ust
        renk = lambda k: _renk(ogeler[k].get("renk"), str(palet[k % len(palet)])) if k < len(ogeler) else vurgu

        if d == "maddeler":
            m = sl.get("maddeler") or [o.get("baslik", "") + (": " + o["metin"] if o.get("metin") else "") for o in ogeler]
            if sl.get("gorsel"):
                _maddeler(s, 0.65, ust, 6.2, boy, m, 19, vurgu=vurgu)
                _resim(s, sl["gorsel"], 7.2, ust, 5.48, boy)
            else:
                _maddeler(s, 0.65, ust, 12.03, boy, m, 21, vurgu=vurgu)
        elif d in ("kartlar", "karsilastirma"):
            n = max(1, min(len(ogeler), 2 if d == "karsilastirma" else 6))
            sutun = n if n <= 4 else 3
            satir = -(-n // sutun)
            w = (12.03 - 0.25 * (sutun - 1)) / sutun
            punto = 20 if n <= 2 else 17 if n == 3 else 15
            h = _kart_boyu(ogeler[:n], w, punto, (boy - 0.25 * (satir - 1)) / satir)
            for k, o in enumerate(ogeler[:n]):
                _kart(s, 0.65 + (k % sutun) * (w + 0.25), ust + (k // sutun) * (h + 0.25), w, h, o, renk(k),
                      punto)
        elif d == "kpi":
            n = max(1, min(len(ogeler), 4))
            w, h = (12.03 - 0.25 * (n - 1)) / n, min(boy, 3.4)
            for k, o in enumerate(ogeler[:n]):
                x = 0.65 + k * (w + 0.25)
                _kutu(s, x, ust, w, h, BEYAZ, CIZGI, True)
                _yazi(s, x + 0.22, ust + 0.25, w - 0.44, 0.95, o.get("deger", ""), 42, True, renk=renk(k), dikey=MSO_ANCHOR.MIDDLE)
                _yazi(s, x + 0.22, ust + 1.25, w - 0.44, 0.45, o.get("baslik", ""), 16, True)
                _yazi(s, x + 0.22, ust + 1.75, w - 0.44, h - 1.95, o.get("metin", ""), 13.5, renk=GOVDE)
        elif d == "zaman_cizelgesi":
            n = max(1, min(len(ogeler), 5))
            w = (12.03 - 0.25 * (n - 1)) / n
            th = _kart_boyu(ogeler[:n], w, 15, boy - 0.75)
            _kutu(s, 0.65 + w / 2, ust + 0.22, 12.03 - w, 0.04, _renk("#CBD5E1"))
            for k, o in enumerate(ogeler[:n]):
                x = 0.65 + k * (w + 0.25)
                bw = min(w * 0.85, 2.2)
                _kutu(s, x + (w - bw) / 2, ust, bw, 0.48, renk(k), None, True)
                _yazi(s, x + (w - bw) / 2, ust, bw, 0.48, o.get("deger") or f"{k + 1}", 14, True, renk=BEYAZ,
                      hiza=PP_ALIGN.CENTER, dikey=MSO_ANCHOR.MIDDLE)
                _kart(s, x, ust + 0.75, w, th, o, renk(k), 15)
        elif d == "grafik":
            gw = 7.5 if ogeler or sl.get("maddeler") else 12.03
            _kutu(s, 0.65, ust, gw, boy, BEYAZ, CIZGI, True)
            _grafik(s, 0.8, ust + 0.1, gw - 0.3, boy - 0.2, sl.get("grafik") or {}, palet)
            if sl.get("maddeler"):
                _maddeler(s, 8.4, ust, 4.28, boy, sl["maddeler"], 17, vurgu=vurgu)
            elif ogeler:
                n = min(len(ogeler), 3)
                h = (boy - 0.2 * (n - 1)) / n
                for k, o in enumerate(ogeler[:n]):
                    _kart(s, 8.4, ust + k * (h + 0.2), 4.28, h, o, renk(k), 14)
        elif d == "tablo":
            t = sl.get("tablo") or {}
            bas, satirlar = t.get("basliklar") or [], t.get("satirlar") or []
            if not bas:
                raise ValueError(f"{no}. slayt: tablo.basliklar boş.")
            sh = min(0.62, boy / (len(satirlar) + 1))
            tb = s.shapes.add_table(len(satirlar) + 1, len(bas), Inches(0.65), Inches(ust), Inches(12.03),
                                    Inches(sh * (len(satirlar) + 1))).table
            punto = 15 if len(satirlar) <= 6 else 12.5 if len(satirlar) <= 10 else 10.5
            for r, st in enumerate([bas] + satirlar):
                for c in range(len(bas)):
                    h = tb.cell(r, c)
                    h.fill.solid()
                    h.fill.fore_color.rgb = ana if r == 0 else BEYAZ if r % 2 else ZEMIN
                    h.vertical_anchor = MSO_ANCHOR.MIDDLE
                    rn = h.text_frame.paragraphs[0].add_run()
                    rn.text = str(st[c]) if c < len(st) else ""
                    rn.font.name, rn.font.size, rn.font.bold = YAZI, Pt(punto), r == 0 or c == 0
                    rn.font.color.rgb = BEYAZ if r == 0 else KOYU if c == 0 else GOVDE
        elif d == "alinti":
            _yazi(s, 1.4, ust + 0.3, 10.5, boy - 1.3, "“" + str(sl.get("metin", "")).strip("“”\"") + "”", 30, False, True, ana,
                  PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
            if sl.get("kaynak"):
                _yazi(s, 1.4, alt - 0.8, 10.5, 0.45, sl["kaynak"], 16, True, renk=vurgu, hiza=PP_ALIGN.CENTER)
        elif d == "gorsel":
            _resim(s, sl.get("gorsel", ""), 0.65, ust, 12.03, boy)
        elif d == "kapanis":
            n = max(1, min(len(ogeler), 4))
            h = min(1.1, (boy - 0.18 * (n - 1)) / n)
            for k, o in enumerate(ogeler[:n]):
                y = ust + k * (h + 0.18)
                _kutu(s, 0.65, y, 12.03, h, BEYAZ, CIZGI, True)
                _yazi(s, 0.85, y, 0.7, h, k + 1, 24, True, renk=renk(k), dikey=MSO_ANCHOR.MIDDLE)
                _yazi(s, 1.6, y, 3.8, h, o.get("baslik", ""), 17, True, dikey=MSO_ANCHOR.MIDDLE)
                _yazi(s, 5.5, y, 7.0, h, o.get("metin", ""), 14.5, renk=GOVDE, dikey=MSO_ANCHOR.MIDDLE)
        if nt:
            _not_bandi(s, nt, 6.15, 0.68, vurgu)
        _yazi(s, 0.65, 7.0, 9, 0.3, alt_bilgi or baslik, 10.5, renk=SOLUK)
        _yazi(s, 11.2, 7.0, 1.48, 0.3, f"{no} / {toplam}", 10.5, renk=SOLUK, hiza=PP_ALIGN.RIGHT)
        if sl.get("konusmaci_notu"):
            s.notes_slide.notes_text_frame.text = str(sl["konusmaci_notu"])

    hedef = cikti_yolu(dosya_adi or baslik, "pptx")
    prs.save(hedef)
    return f"Sunu oluşturuldu: {hedef} ({toplam} slayt)"
