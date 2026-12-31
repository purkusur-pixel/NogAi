"""Hazır görünümlerden düzenlenebilir PowerPoint sunusu üretir.

Görünümler kullanıcının önceki iki sunusundan ölçülmüştür (960 x 540 pt). Her slayt etiket, başlık ve
alt alta dizilen bloklardan oluşur; yükseklikler gerçek yazı genişliğiyle hesaplanır, sığmayan slayt bildirilir.
"""
from __future__ import annotations

import functools
import io
import json
import re
import time

from evren_sdk import cikti_yolu, girdi_yolu, svg_png
from PIL import Image, ImageFont
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.oxml.ns import qn
from pptx.util import Pt

SABLONLAR = {
    # "AirFusion-IST": krem/buz mavisi dönüşümlü zemin, mavi vurgu, ince çerçeveli kartlar, altta mavi çizgili sonuç cümlesi
    "proje": dict(zemin=["F7F6F2", "EAEFF6"], kart="FDFCF9", cizgi="D3DAE5", ana="14213D", vurgu="2A78D6", ikinci="C2501F", govde="4A5568",
                  koyu="1C2433", kapak_etiket="8FB8EA", kapak_alt="C9D3E3", chip="E3ECF8", bolum="2A78D6", baslik=32, kapak_baslik=48,
                  kart_baslik=20, metin=15, madde=15, altbilgi=False, etiket_renk="2A78D6", tablo_ust="ECEBE7", tablo_vurgu="DCE8F8",
                  serit=["DCE8F8", "F3E2C7", "F5D6C8", "DDEFE3"]),
    # "ChatGPT Redis Olayı": açık zemin, kırmızı vurgu, hap etiketli beyaz kartlar, altta kaynak ve sayfa numarası
    "olay": dict(zemin=["FBFAF7"], kart="FFFFFF", cizgi="D9DEE8", ana="14213D", vurgu="D1495B", ikinci="2A6F97", govde="2B3447",
                 koyu="2B3447", kapak_etiket="D1495B", kapak_alt="C9D2E3", chip="EEF1F6", bolum="14213D", baslik=32, kapak_baslik=40,
                 kart_baslik=17, metin=14, madde=16, altbilgi=True, etiket_renk="D1495B", tablo_ust="EEF1F6", tablo_vurgu="FBEBED",
                 serit=["DDE9F0", "F3E2C7", "F6D9DD", "DDEFE3"]),
}
SOL, EN, ARA, ALT = 64, 832, 20, 498
SATIRICI = re.compile(r"(\*\*.+?\*\*|(?<![\w*])\*[^*\s][^*]*?\*(?![\w*])|`[^`]+`|\[[^\]]+\]\(https?://[^)\s]+\)|https?://[^\s<>()]+[^\s<>().,;:])")
OLCU = {"Segoe UI": ("segoeui.ttf", "segoeuib.ttf"), "Arial": ("arial.ttf", "arialbd.ttf"), "Calibri": ("calibri.ttf", "calibrib.ttf"),
        "Inter": ("Inter-Regular.ttf", "Inter-Bold.ttf")}


def _rgb(h):
    return RGBColor.from_string(h)


def _buyuk(t):
    return str(t).replace("i", "İ").replace("ı", "I").upper()


def _golgesiz(k):
    """Varsayılan temanın gölge ve efektini kapatır."""
    e = k._element.find(".//" + qn("a:effectRef"))
    if e is not None:
        e.set("idx", "0")


def _duz(t):
    t = re.sub(r"\[([^\]]+)\]\(https?://[^)\s]+\)", r"\1", str(t))
    return re.sub(r"\*\*(.+?)\*\*|`([^`]+)`", lambda m: m[1] or m[2], t)


@functools.lru_cache(None)
def _font(ad, kalin):
    adlar = [OLCU.get(ad, (f"{ad}.ttf", f"{ad} Bold.ttf"))[kalin], ("arialbd.ttf", "arial.ttf")[not kalin],
             ("LiberationSans-Bold.ttf", "LiberationSans-Regular.ttf")[not kalin], ("DejaVuSans-Bold.ttf", "DejaVuSans.ttf")[not kalin]]
    for k, a in enumerate(adlar):
        try:      # asıl yazı tipi bu bilgisayarda yoksa ölçüye pay eklenir
            return ImageFont.truetype(a, 100), 1.0 if k == 0 else 1.08
        except OSError:
            continue
    return None, 1.0


class _S:
    """Bir sununun çizim durumu. f: yazı ölçeği (yoğun slaytta küçülür)."""

    def __init__(self, sablon, yazi):
        self.t, self.yazi, self.f, self.s = SABLONLAR[sablon], yazi, 1.0, None

    # ---- ölçme
    def gen(self, metin, punto, kalin=False):
        f, pay = _font(self.yazi, bool(kalin))
        return f.getlength(metin) * punto / 100 * pay if f else len(metin) * punto * 0.55

    def satir(self, metin, punto, kalin, w):
        n = 0
        for par in _duz(metin).split("\n"):
            top, n = 0.0, n + 1
            for k in par.split(" "):
                g = self.gen(k + " ", punto, kalin) * 1.03      # kalın sözcükler ve yazı tipi farkı için pay
                if top and top + g - punto * 0.25 > w:
                    n, top = n + 1, 0.0
                while g > w and not top:                        # satıra sığmayan tek sözcük
                    n, g = n + 1, g - w
                top += g
        return n

    def boy(self, paralar, w):
        h = 0.0
        for k, p in enumerate(paralar):
            en = w - (p["punto"] * 1.25 if p.get("madde") else 0)
            if p.get("kod"):
                n = str(p["metin"]).count("\n") + 1
            else:
                n = self.satir(p["metin"], p["punto"], p.get("kalin"), en)
            h += n * p["punto"] * p.get("lh", 1.4) + (p.get("once", 0) if k else 0)
        return h

    # ---- çizme
    def paragraflar(self, tf, paralar):
        for k, p in enumerate(paralar):
            for j, satir in enumerate(str(p["metin"]).split("\n")):
                q = tf.paragraphs[0] if k == j == 0 else tf.add_paragraph()
                q.alignment = p.get("hiza", PP_ALIGN.LEFT)
                q.line_spacing = Pt(round(p["punto"] * p.get("lh", 1.4), 1))
                q.space_before, q.space_after = Pt(p.get("once", 0) if k and not j else 0), Pt(0)
                if p.get("madde"):
                    pr = q._p.get_or_add_pPr(); g = int(Pt(p["punto"] * 1.25))
                    pr.set("marL", str(g)); pr.set("indent", str(-g))
                    c = pr.makeelement(qn("a:buClr"), {}); c.append(c.makeelement(qn("a:srgbClr"), {"val": p.get("madde_renk", p["renk"])})); pr.append(c)
                    if p["madde"] is True:
                        f = pr.makeelement(qn("a:buFont"), {"typeface": "Arial"}); pr.append(f)
                        pr.append(pr.makeelement(qn("a:buChar"), {"char": "•"}))
                    else:
                        f = pr.makeelement(qn("a:buFont"), {"typeface": "+mj-lt"}); pr.append(f)
                        pr.append(pr.makeelement(qn("a:buAutoNum"), {"type": "arabicPeriod", "startAt": str(p["madde"])}))
                self.parcalar(q, satir, p)

    def parcalar(self, q, metin, p):
        def ekle(t, **k):
            r = q.add_run(); r.text = t
            f = r.font
            f.size, f.bold, f.italic = Pt(round(p["punto"] * k.get("oran", 1), 1)), k.get("kalin", bool(p.get("kalin"))), k.get("italik", False)
            f.color.rgb = _rgb(k.get("renk", p["renk"]))
            if k.get("yazi"):
                f.name = k["yazi"]
            if p.get("harf"):
                r._r.get_or_add_rPr().set("spc", str(p["harf"]))
            return r
        if p.get("kod"):
            ekle(metin or " ", yazi="Consolas"); return
        for x in SATIRICI.split(metin):
            if not x:
                continue
            if x.startswith("**") and len(x) > 4:
                ekle(x[2:-2], kalin=True)
            elif x.startswith("`") and len(x) > 2:
                ekle(x[1:-1], yazi="Consolas", oran=0.95)
            elif m := re.fullmatch(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", x):
                ekle(m[1], renk=self.t["ikinci"]).hyperlink.address = m[2]
            elif re.match("https?://", x):
                ekle(re.sub("^https?://(www\\.)?", "", x), renk=self.t["ikinci"]).hyperlink.address = x
            elif len(x) > 2 and x[0] == x[-1] == "*":
                ekle(x[1:-1], italik=True)
            else:
                ekle(x)

    def yazi_kutu(self, x, y, w, h, paralar, ad="Metin", dikey=MSO_ANCHOR.TOP):
        k = self.s.shapes.add_textbox(Pt(x), Pt(y), Pt(w), Pt(h)); k.name = ad
        tf = k.text_frame; tf.word_wrap, tf.vertical_anchor = True, dikey
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        self.paragraflar(tf, paralar)
        return k

    def kutu(self, x, y, w, h, dolgu, cizgi=None, kalinlik=1, paralar=None, ic=(0, 0, 0, 0), ad="Kart", dikey=MSO_ANCHOR.TOP, yuvarlak=7.5):
        """Metni kendi içinde taşıyan kutu; PowerPoint'te tek parça olarak düzenlenir."""
        k = self.s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if yuvarlak else MSO_SHAPE.RECTANGLE, Pt(x), Pt(y), Pt(w), Pt(h))
        k.name = ad
        if yuvarlak:
            k.adjustments[0] = min(0.5, yuvarlak / min(w, h))
        k.fill.solid(); k.fill.fore_color.rgb = _rgb(dolgu); _golgesiz(k)
        if cizgi:
            k.line.color.rgb, k.line.width = _rgb(cizgi), Pt(kalinlik)
        else:
            k.line.fill.background()
        tf = k.text_frame; tf.word_wrap, tf.vertical_anchor = True, dikey
        tf.margin_left, tf.margin_top, tf.margin_right, tf.margin_bottom = (Pt(v) for v in ic)
        if paralar:
            self.paragraflar(tf, paralar)
        return k

    def ok(self, x1, y1, x2, y2, renk="737984"):
        c = self.s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Pt(x1), Pt(y1), Pt(x2), Pt(y2)); c.name = "Ok"; _golgesiz(c)
        c.line.color.rgb, c.line.width = _rgb(renk), Pt(1.5)
        ln = c.line._get_or_add_ln(); ln.append(ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"}))

    def renk(self, v, yedek=None):
        """vurgu alanı: true/'vurgu', 'ikinci' (uyarı veya karşı renk) veya #RRGGBB."""
        v = str(v or "").lower()
        if re.fullmatch(r"#[0-9a-f]{6}", v):
            return v[1:].upper()
        return {"true": self.t["vurgu"], "vurgu": self.t["vurgu"], "dolu": self.t["vurgu"], "ikinci": self.t["ikinci"], "uyari": self.t["ikinci"]}.get(v, yedek)

    # ---- bloklar: her biri (x, y, w, h_ver, ciz) alır, kapladığı yüksekliği döndürür
    def b_kartlar(self, b, x, y, w, hv, ciz):
        t, f, og = self.t, self.f, _og(b)
        n = len(og)
        sut = int(b.get("sutun") or (n if n <= 3 else 2 if n == 4 else 3 if n <= 9 else 4))
        if n == 4 and not b.get("sutun") and max(len(str(o.get("metin", ""))) for o in og) < 60:
            sut = 4
        sut = max(1, min(sut, n))
        if w < 480:
            sut = min(sut, 2 if w > 300 else 1)
        g, gap = (w - 17 * (sut - 1)) / sut, 17
        pad = 22 if g > 190 else 15
        def par(o):
            p, m = [], self.renk(o.get("vurgu"))
            if o.get("deger"):
                p.append(dict(metin=o["deger"], punto=(b.get("sp") or 40) * f, kalin=True, renk=m or t["vurgu"], lh=1.2))
            if o.get("baslik"):
                p.append(dict(metin=o["baslik"], punto=t["kart_baslik"] * f, kalin=True, renk=t["ana"], lh=1.27))
            if o.get("metin"):
                p.append(dict(metin=o["metin"], punto=t["metin"] * f, renk=t["govde"], lh=1.43, once=6))
            for v in o.get("maddeler") or []:
                p.append(dict(metin=v, punto=(t["metin"]) * f, renk=t["koyu"], lh=1.43, once=6, madde=True, madde_renk=t["vurgu"] if t["altbilgi"] else t["koyu"]))
            if o.get("kod"):
                p.append(dict(metin=str(o["kod"]).strip("\n"), punto=11.5 * f, renk=t["ana"], lh=1.35, once=6, kod=True))
            if o.get("dipnot"):
                p.append(dict(metin=o["dipnot"], punto=13 * f, renk="737984", lh=1.4, once=8))
            return p or [dict(metin=" ", punto=12, renk=t["govde"])]
        ps = [par(o) for o in og]
        ek = [22 * f if o.get("etiket") else 0 for o in og]
        top = 0.0
        for r in range(0, n, sut):
            dil = range(r, min(n, r + sut))
            h = max(self.boy(ps[k], g - 2 * pad) + ek[k] for k in dil) + 2 * pad - 3
            for c, k in enumerate(dil):
                if ciz:
                    o, m = og[k], self.renk(og[k].get("vurgu"))
                    kx, ky = x + c * (g + gap), y + top
                    dolu = str(o.get("vurgu")).lower() == "dolu"
                    if dolu:
                        ps[k] = [{**p, "renk": "FFFFFF", "madde_renk": "FFFFFF"} for p in ps[k]]
                    self.kutu(kx, ky, g, h, m if dolu else t["kart"], m or t["cizgi"], 1.5 if m else 1, ps[k], (pad, pad + ek[k], pad, 0), f"Kart {k + 1}")
                    if ek[k]:
                        e = str(o["etiket"]); ew = self.gen(e, 10 * f, True) + 16
                        self.kutu(kx + pad, ky + pad - 3, min(ew, g - 2 * pad), 18 * f, t["chip"], None, 1, [dict(metin=e, punto=10 * f, kalin=True, renk=m if m and not dolu else t["ikinci"] if t["altbilgi"] else t["vurgu"], lh=1.2, hiza=PP_ALIGN.CENTER)],
                                  ad="Etiket", dikey=MSO_ANCHOR.MIDDLE, yuvarlak=9)
            top += h + gap
        return top - gap

    def b_sayilar(self, b, x, y, w, hv, ciz):
        og = [dict(o, deger=o.get("deger", "")) for o in _og(b)]
        # Büyük sayı ikiye bölünmesin: önce sütun azalır, tek sütunda da sığmazsa punto küçülür
        enb, pay = max(self.gen(_duz(o["deger"]), 40 * self.f, True) for o in og) * 1.05, 44 if self.t["altbilgi"] else 0
        sut = max(1, min(int(b.get("sutun") or 4), 4, len(og)))
        while sut > 1 and (w - 17 * (sut - 1)) / sut - pay < enb:
            sut -= 1
        sp = 40 * min(1, (w - pay) / enb)
        if self.t["altbilgi"]:                                     # olay: sayılar kart içinde
            return self.b_kartlar({"ogeler": og, "sutun": sut, "sp": sp}, x, y, w, hv, ciz)
        n = len(og)
        g, top = (w - 12 * (sut - 1)) / sut, 0.0
        for r in range(0, n, sut):
            ps = [[dict(metin=o["deger"], punto=sp * self.f, kalin=True, renk=self.renk(o.get("vurgu"), self.t["vurgu"]), lh=1.2),
                   dict(metin=o.get("metin") or o.get("baslik") or " ", punto=13 * self.f, renk=self.t["govde"], lh=1.42)] for o in og[r:r + sut]]
            h = max(self.boy(p, g) for p in ps)
            if ciz:
                for c, p in enumerate(ps):
                    self.yazi_kutu(x + c * (g + 12), y + top, g, h, p, f"Sayı {r + c + 1}")
            top += h + 12
        return top - 12

    def b_adimlar(self, b, x, y, w, hv, ciz):
        t, f, og = self.t, self.f, _og(b)
        n = len(og)
        if b.get("yon") == "dikey":
            g = min(w, 260); kx, top = x + (w - g) / 2, 0.0
            for k, o in enumerate(og):
                m = self.renk(o.get("vurgu"))
                dolu = str(o.get("vurgu")).lower() in ("dolu", "ikinci") or str(o.get("vurgu")).startswith("#")
                c1, c2 = ("FFFFFF", "FFFFFF") if dolu else (m or t["ana"], t["govde"])
                p = [dict(metin=o.get("baslik", ""), punto=14 * f, kalin=True, renk=c1, lh=1.3, hiza=PP_ALIGN.CENTER)]
                if o.get("metin"):
                    p.append(dict(metin=o["metin"], punto=11.5 * f, renk=c2, lh=1.35, hiza=PP_ALIGN.CENTER))
                h = self.boy(p, g - 24) + 18
                if ciz:
                    self.kutu(kx, y + top, g, h, m if dolu else t["kart"], m or t["cizgi"], 1.5 if m else 1, p, (12, 0, 12, 0), f"Adım {k + 1}", MSO_ANCHOR.MIDDLE)
                    if k < n - 1:
                        self.ok(x + w / 2, y + top + h + 1, x + w / 2, y + top + h + 24)
                top += h + 26
            return top - 26
        if n > 6:
            raise ValueError(f"adimlar bloğunda en çok 6 adım olur ({n} verildi); ikiye bölün veya yon=dikey kullanın.")
        ok = 26; g = (w - ok * (n - 1)) / n
        olay, pad = t["altbilgi"], 14 if n > 3 else 18
        ps = []
        for k, o in enumerate(og):
            m = self.renk(o.get("vurgu"))
            dolu = str(o.get("vurgu")).lower() == "dolu"
            hz = PP_ALIGN.CENTER if olay else PP_ALIGN.LEFT
            if olay:
                p = [dict(metin=_buyuk(f"{k + 1} · {o.get('baslik', '')}"), punto=11.5 * f, kalin=True, renk="FFFFFF" if dolu else m or t["ikinci"], lh=1.35, hiza=hz)]
            else:
                p = [dict(metin=str(k + 1), punto=14 * f, kalin=True, renk="FFFFFF" if dolu else t["vurgu"], lh=1.5),
                     dict(metin=o.get("baslik", ""), punto=16 * f, kalin=True, renk="FFFFFF" if dolu else t["ana"], lh=1.22, once=4)]
            if o.get("metin"):
                p.append(dict(metin=o["metin"], punto=13 * f, renk="FFFFFF" if dolu else t["govde"], lh=1.36, once=5, hiza=hz))
            ps.append((p, m, dolu))
        h = max(self.boy(p, g - 2 * pad) for p, _, _ in ps) + 2 * pad
        if ciz:
            for k, (p, m, dolu) in enumerate(ps):
                kx = x + k * (g + ok)
                self.kutu(kx, y, g, h, m if dolu else t["kart"], m or t["cizgi"], 1.5 if m else 1, p, (pad, pad, pad, 0), f"Adım {k + 1}")
                if k < n - 1:
                    self.ok(kx + g + 3, y + h / 2, kx + g + ok - 3, y + h / 2, t["vurgu"] if not olay else "737984")
        return h

    def b_zaman(self, b, x, y, w, hv, ciz):
        t, f, og = self.t, self.f, _og(b)
        tw = min(168, max(self.gen(_duz(o.get("deger", "")), 15 * f, True) for o in og) + 24)
        tw, top, yer = max(tw, 90), 0.0, []
        for k, o in enumerate(og):
            metin = (f"**{o['baslik']}** " if o.get("baslik") else "") + str(o.get("metin", ""))
            p = [dict(metin=metin, punto=15 * f, renk=t["govde"], lh=1.42)]
            h = max(self.boy(p, w - tw - 24), 21 * f); yer.append((top, h, p))
            top += h + 16 * f
        top -= 16 * f
        if ciz:
            cx = x + tw + 4
            if len(og) > 1:
                c = self.s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Pt(cx), Pt(y + 11), Pt(cx), Pt(y + yer[-1][0] + 11)); c.name = "Zaman çizgisi"; _golgesiz(c)
                c.line.color.rgb, c.line.width = _rgb(t["cizgi"]), Pt(1.5)
            for o, (ty, h, p) in zip(og, yer):
                self.yazi_kutu(x, y + ty, tw - 12, 21 * f, [dict(metin=o.get("deger", ""), punto=15 * f, kalin=True, renk=t["ikinci"] if t["altbilgi"] else t["vurgu"], lh=1.42)], "Zaman")
                n = self.s.shapes.add_shape(MSO_SHAPE.OVAL, Pt(cx - 5), Pt(y + ty + 10.5 * f - 5), Pt(10), Pt(10)); n.name = "Nokta"
                n.fill.solid(); n.fill.fore_color.rgb = _rgb(self.renk(o.get("vurgu"), t["vurgu"])); n.line.fill.background(); _golgesiz(n)
                self.yazi_kutu(x + tw + 20, y + ty, w - tw - 20, h, p, "Olay")
        return top

    def b_maddeler(self, b, x, y, w, hv, ciz):
        t, f = self.t, self.f
        m = [str(v if not isinstance(v, dict) else (f"**{v['baslik']}:** " if v.get("baslik") else "") + str(v.get("metin", ""))) for v in b.get("ogeler") or b.get("maddeler") or []]
        if not m:
            raise ValueError("maddeler bloğunda 'maddeler' listesi boş.")
        sut = 2 if int(b.get("sutun") or 1) == 2 else 1
        g = (w - 30 * (sut - 1)) / sut
        bol = -(-len(m) // sut)
        ps = [[dict(metin=v, punto=(t["madde"] + (1 if sut == 1 and w > 600 else 0)) * f, renk=t["govde"] if t["altbilgi"] else t["koyu"], lh=1.45, once=8, madde=True, madde_renk=t["vurgu"]) for v in m[k:k + bol]] for k in range(0, len(m), bol)]
        if ciz:
            for c, p in enumerate(ps):
                self.yazi_kutu(x + c * (g + 30), y, g, self.boy(p, g), p, "Maddeler")
        return max(self.boy(p, g) for p in ps)

    def b_metin(self, b, x, y, w, hv, ciz):
        p = [dict(metin=v, punto=16 * self.f, renk=self.t["koyu"], lh=1.45, once=8) for v in str(b.get("metin", "")).split("\n") if v.strip()] or [dict(metin=" ", punto=12, renk=self.t["koyu"])]
        if ciz:
            self.yazi_kutu(x, y, w, self.boy(p, w), p)
        return self.boy(p, w)

    def b_dipnot(self, b, x, y, w, hv, ciz):
        p = [dict(metin=b.get("metin", ""), punto=13 * self.f, renk="565C65", lh=1.45)]
        if ciz:
            self.yazi_kutu(x, y, w, self.boy(p, w), p, "Dipnot")
        return self.boy(p, w)

    def b_sonuc(self, b, x, y, w, hv, ciz):
        p = [dict(metin=b.get("metin", ""), punto=17 * self.f, renk=self.t["ana"], lh=1.45)]
        h = self.boy(p, w - 20)
        if ciz:
            self.kutu(x, y, 3, h, self.t["vurgu"], ad="Çizgi", yuvarlak=0)
            self.yazi_kutu(x + 17, y, w - 17, h, p, "Sonuç cümlesi")
        return h

    def b_cipler(self, b, x, y, w, hv, ciz):
        t, f = self.t, self.f
        og = [o if isinstance(o, dict) else {"baslik": o} for o in b.get("ogeler") or []]
        if not og:
            raise ValueError("cipler bloğunda 'ogeler' boş.")
        sut = int(b.get("sutun") or (len(og) if len(og) <= 7 else min(7, -(-len(og) // 2)))); g = (w - 9 * (sut - 1)) / sut
        h = max(self.satir(o.get("baslik", ""), 14 * f, True, g - 12) for o in og) * 19 * f + 22
        if ciz:
            for k, o in enumerate(og):
                m = self.renk("ikinci" if str(o.get("vurgu")).lower() == "true" else o.get("vurgu"))
                self.kutu(x + k % sut * (g + 9), y + k // sut * (h + 9), g, h, m or t["kart"], m or t["cizgi"], 1,
                          [dict(metin=o.get("baslik", ""), punto=14 * f, kalin=bool(m), renk="FFFFFF" if m else t["koyu"], lh=1.36, hiza=PP_ALIGN.CENTER)], (5, 0, 5, 0), "Çip", MSO_ANCHOR.MIDDLE, 5)
        return -(-len(og) // sut) * (h + 9) - 9

    def b_serit(self, b, x, y, w, hv, ciz):
        t, f, og = self.t, self.f, _og(b)
        oran = [max(0.1, float(o.get("oran") or 1)) for o in og]
        en = [max(0.14, o / sum(oran)) for o in oran]; en = [e / sum(en) * w for e in en]
        ps = [[dict(metin=o.get("baslik", ""), punto=18 * f, kalin=True, renk=t["koyu"], lh=1.4), dict(metin=o.get("metin") or " ", punto=13 * f, renk=t["koyu"], lh=1.42)] for o in og]
        h = max(self.boy(p, e - 26) for p, e in zip(ps, en)) + 26
        if ciz:
            kx = x
            for k, (p, e) in enumerate(zip(ps, en)):
                self.kutu(kx, y, e, h, self.renk(og[k].get("vurgu")) or t["serit"][k % 4], None, 1, p, (13, 13, 13, 0), f"Bölme {k + 1}", yuvarlak=0); kx += e
        return h

    def b_kod(self, b, x, y, w, hv, ciz):
        return self.b_kartlar({"ogeler": [{"etiket": b.get("etiket") or b.get("baslik"), "kod": b.get("kod") or b.get("metin", ""), "dipnot": b.get("dipnot")}]}, x, y, w, hv, ciz)

    def b_kaynaklar(self, b, x, y, w, hv, ciz):
        m = [str(v if not isinstance(v, dict) else v.get("metin") or v.get("baslik", "")) for v in b.get("ogeler") or b.get("maddeler") or []]
        p = [dict(metin=v, punto=12.5 * self.f, renk=self.t["koyu"], lh=1.4, once=5, madde=k, madde_renk=self.t["vurgu"]) for k, v in enumerate(m, 1)]
        if not p:
            raise ValueError("kaynaklar bloğunda 'ogeler' boş.")
        p = [{**q, "metin": q["metin"]} for q in p]
        if ciz:
            self.yazi_kutu(x, y, w, self.boy(p, w - 8), p, "Kaynaklar")
        return self.boy(p, w - 8)

    def b_tablo(self, b, x, y, w, hv, ciz):
        t, f = self.t, self.f
        bas, sat = [str(v) for v in b.get("basliklar") or []], [[str(v) for v in r] for r in b.get("satirlar") or []]
        if not bas or not sat:
            raise ValueError("tablo bloğunda 'basliklar' ve 'satirlar' gerekli.")
        n = len(bas); sat = [(r + [""] * n)[:n] for r in sat]
        punto = (16 if len(sat) <= 6 and n <= 5 else 14 if len(sat) <= 9 else 12) * f
        ist = [max(self.gen(_duz(r[c]), punto, k == 0) for k, r in enumerate([bas] + sat)) + 24 for c in range(n)]
        en_az = [max(self.gen(k, punto, True) for r in [bas] + sat for k in _duz(r[c]).split(" ")) + 24 for c in range(n)]
        if sum(ist) <= w:
            en = [i + (w - sum(ist)) * i / sum(ist) for i in ist]
        else:
            kal = max(0, w - sum(en_az)); fark = [i - a for i, a in zip(ist, en_az)]
            en = [a + kal * d / (sum(fark) or 1) for a, d in zip(en_az, fark)]
            en = [e * w / sum(en) for e in en]
        sayi = [all(re.fullmatch(r"[\s~≈<>≤≥+\-−–%₺$€\d.,/:×]*\d[\s\d.,%₺$€/×a-zA-Zµ³²°]{0,8}|[-–—]?", _duz(r[c]).strip()) for r in sat) for c in range(n)]
        boylar = [max(self.satir(r[c], punto, k == 0, en[c] - 18) for c in range(n)) * punto * 1.25 + 12 for k, r in enumerate([bas] + sat)]
        h = sum(boylar)
        if ciz:
            gf = self.s.shapes.add_table(len(sat) + 1, n, Pt(x), Pt(y), Pt(w), Pt(h)); gf.name = "Tablo"
            tb = gf.table; tp = gf._element.graphic.graphicData.tbl.tblPr
            tp.set("bandRow", "0"); tp.find(qn("a:tableStyleId")).text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"   # stilsiz
            for c in range(n):
                tb.columns[c].width = Pt(en[c])
            vur = b.get("vurgu_satir"); vur = [vur] if isinstance(vur, (int, str)) else vur or []
            for r, sr in enumerate([bas] + sat):
                tb.rows[r].height = Pt(boylar[r])
                for c, v in enumerate(sr):
                    h_ = tb.cell(r, c); h_.vertical_anchor = MSO_ANCHOR.MIDDLE
                    h_.margin_left = h_.margin_right = Pt(9)
                    h_.margin_top = h_.margin_bottom = Pt(4)
                    zemin = t["tablo_ust"] if r == 0 else t["tablo_vurgu"] if r in vur or sr[0] in vur else None
                    if zemin:
                        h_.fill.solid(); h_.fill.fore_color.rgb = _rgb(zemin)
                    else:
                        h_.fill.background()
                    self.paragraflar(h_.text_frame, [dict(metin=v, punto=punto, kalin=False, renk="565C65" if r == 0 else t["koyu"], lh=1.25, hiza=PP_ALIGN.RIGHT if sayi[c] and c else PP_ALIGN.LEFT)])
                    tc = h_._tc.get_or_add_tcPr()
                    for k, ad in enumerate(("a:lnT", "a:lnB")):
                        ln = tc.makeelement(qn(ad), {"w": "12700"}); sf = ln.makeelement(qn("a:solidFill"), {}); sf.append(sf.makeelement(qn("a:srgbClr"), {"val": "D6D6D2"})); ln.append(sf)
                        tc.insert(k, ln)
        return h

    def b_gorsel(self, b, x, y, w, hv, ciz):
        yol = girdi_yolu(b.get("dosya") or b.get("gorsel") or "")
        if yol.is_dir():
            raise ValueError("gorsel bloğunda 'dosya' yolu gerekli.")
        veri = svg_png(yol, 2000) if yol.suffix.lower() == ".svg" else yol.read_bytes()
        im = Image.open(io.BytesIO(veri))
        if im.format not in ("PNG", "JPEG", "GIF"):
            o = io.BytesIO(); im.convert("RGBA").save(o, "PNG"); veri = o.getvalue()
        yazi = [dict(metin=b["metin"], punto=12 * self.f, renk="565C65", lh=1.4, hiza=PP_ALIGN.CENTER)] if b.get("metin") else None
        ek = self.boy(yazi, w) + 6 if yazi else 0
        oran = min((w - 16) / im.width, (hv - 16 - ek) / im.height)
        g, h = im.width * oran, im.height * oran
        if ciz:
            self.kutu(x, y, w, h + 16, "FFFFFF", self.t["cizgi"] if self.t["altbilgi"] else None, ad="Görsel zemini")
            r = self.s.shapes.add_picture(io.BytesIO(veri), Pt(x + (w - g) / 2), Pt(y + 8), Pt(g), Pt(h)); r.name = "Görsel"
            r._element.nvPicPr.cNvPr.set("descr", str(b.get("metin") or b.get("baslik") or yol.stem))
            if yazi:
                self.yazi_kutu(x, y + h + 22, w, ek - 6, yazi, "Görsel açıklaması")
        return h + 16 + ek

    def b_grafik(self, b, x, y, w, hv, ciz):
        t = self.t
        turler = {"sutun": XL_CHART_TYPE.COLUMN_CLUSTERED, "cubuk": XL_CHART_TYPE.BAR_CLUSTERED, "cizgi": XL_CHART_TYPE.LINE_MARKERS,
                  "halka": XL_CHART_TYPE.DOUGHNUT, "pasta": XL_CHART_TYPE.PIE}
        g = str(b.get("grafik") or "sutun")
        if g not in turler:
            raise ValueError(f"Grafik türü '{g}' yok. Seçenekler: {', '.join(turler)}")
        et = [str(e) for e in b.get("etiketler") or []]
        seri = b.get("seriler") or [{"ad": b.get("baslik") or "Değer", "degerler": b.get("degerler") or []}]
        for s in seri:
            if not et or len(s.get("degerler") or []) != len(et):
                raise ValueError(f"grafik: '{s.get('ad', '')}' serisinde {len(s.get('degerler') or [])} değer, {len(et)} etiket var; sayıları eşit olmalı.")
        if not ciz:
            return hv
        v = CategoryChartData(); v.categories = et
        for s in seri:
            v.add_series(str(s.get("ad", "")), [None if d is None else float(d) for d in s["degerler"]])
        gf = self.s.shapes.add_chart(turler[g], Pt(x), Pt(y), Pt(w), Pt(hv), v); gf.name = "Grafik"
        gf._element.nvGraphicFramePr.cNvPr.set("descr", str(b.get("baslik") or "Grafik"))
        c = gf.chart; c.font.size, c.font.color.rgb = Pt(12), _rgb(t["koyu"])
        c.has_title = bool(b.get("baslik"))
        if c.has_title:
            c.chart_title.text_frame.text = str(b["baslik"]); r = c.chart_title.text_frame.paragraphs[0].runs[0].font
            r.size, r.bold, r.color.rgb = Pt(13), True, _rgb(t["koyu"]); c.chart_title.include_in_layout = False
        dilim, renkler = g in ("halka", "pasta"), [t["vurgu"], t["ikinci"], "2F9E8F", "8B6FC0", "94A3B8", "D9A441"]
        c.has_legend = dilim or len(seri) > 1
        if c.has_legend:
            c.legend.position, c.legend.include_in_layout, c.legend.font.size = XL_LEGEND_POSITION.BOTTOM, False, Pt(12)
        p = c.plots[0]; p.has_data_labels = len(seri) == 1 or g in ("sutun", "cubuk") and len(seri) * len(et) <= 12
        if p.has_data_labels:
            dl = p.data_labels; dl.show_value, dl.font.size = True, Pt(12)
            birim = str(b.get("birim") or "").replace('"', "")
            dl.number_format, dl.number_format_is_linked = f'General"{birim}"' if birim else "General", False
            if dilim:
                dl.font.bold, dl.font.color.rgb = True, _rgb("FFFFFF")
            elif g == "cizgi":
                dl.position = XL_LABEL_POSITION.ABOVE
        if dilim:
            for k in range(len(et)):
                d = p.series[0].points[k].format.fill; d.solid(); d.fore_color.rgb = _rgb(renkler[k % 6])
            return hv
        va, ca = c.value_axis, c.category_axis
        if g == "cubuk":
            ca.reverse_order = True
        va.visible = va.has_major_gridlines = not p.has_data_labels or g == "cizgi"
        va.format.line.fill.background(); ca.format.line.color.rgb = _rgb(t["cizgi"])
        if va.has_major_gridlines:
            va.major_gridlines.format.line.color.rgb = _rgb(t["cizgi"])
        neg = any((d or 0) < 0 for s in seri for d in s["degerler"])
        if g != "cizgi" and not neg:
            va.minimum_scale = 0
        for k, s in enumerate(p.series):
            r = _rgb(renkler[k % 6])
            if g == "cizgi":
                s.format.line.color.rgb, s.format.line.width, s.smooth = r, Pt(2.5), False
                s.marker.format.fill.solid(); s.marker.format.fill.fore_color.rgb = r; s.marker.format.line.color.rgb = r
            else:
                s.format.fill.solid(); s.format.fill.fore_color.rgb = r; s.invert_if_negative = False
                if len(seri) == 1 and b.get("vurgu") in et:
                    d = s.points[et.index(b["vurgu"])].format.fill; d.solid(); d.fore_color.rgb = _rgb(t["ikinci"])
        if g != "cizgi":
            p.gap_width = 55
        return hv

    def b_yan_yana(self, b, x, y, w, hv, ciz):
        sol, sag = _liste(b.get("sol")), _liste(b.get("sag"))
        if not sol or not sag:
            raise ValueError("yan_yana bloğunda 'sol' ve 'sag' blok listeleri gerekli.")
        o = min(0.75, max(0.25, float(b.get("oran") or 0.5))); g = (w - 26) * o
        h1, h2 = self.yig(sol, x, y, g, hv, False), self.yig(sag, x + g + 26, y, w - g - 26, hv, False)
        if ciz:
            h = max(h1, h2)
            # kısa olan taraf, metin ağırlıklıysa diğerinin ortasına hizalanır
            orta = lambda bl, k: (h - k) / 2 if all(q.get("tur") in ("sayilar", "sonuc", "metin") for q in bl) else 0
            self.yig(sol, x, y + orta(sol, h1), g, hv, True); self.yig(sag, x + g + 26, y + orta(sag, h2), w - g - 26, hv, True)
        return max(h1, h2)

    # ---- yığın
    def esnek(self, b):
        return b.get("tur") in ("grafik", "gorsel") or b.get("tur") == "yan_yana" and any(self.esnek(q) for k in ("sol", "sag") for q in _liste(b.get(k)))

    def yig(self, bloklar, x, y, w, hv, ciz):
        top, es = 0.0, [b for b in bloklar if self.esnek(b)]
        sabit = sum(self.blok(b, x, y, w, 0, False) for b in bloklar if not self.esnek(b)) + ARA * (len(bloklar) - 1)
        pay = min(300, max(150, (hv - sabit) / len(es))) if es else 0
        for b in bloklar:
            top += self.blok(b, x, y + top, w, pay if self.esnek(b) else hv, ciz) + ARA
        return top - ARA

    def blok(self, b, x, y, w, hv, ciz):
        f = getattr(self, "b_" + str(b.get("tur", "")), None)
        if not f:
            raise ValueError(f"'{b.get('tur')}' bloğu yok. Seçenekler: {', '.join(BLOKLAR)}")
        return f(b, x, y, w, hv, ciz)


BLOKLAR = [a[2:] for a in dir(_S) if a.startswith("b_")]


def _liste(v):
    return [v] if isinstance(v, dict) else v or []


def _og(b):
    og = [o if isinstance(o, dict) else {"baslik": str(o)} for o in b.get("ogeler") or []]
    if not og:
        raise ValueError(f"{b.get('tur')} bloğunda 'ogeler' listesi boş.")
    return og


def _tema(prs, t, yazi):
    """Sunu temasına yazı tipini ve renkleri yazar; sonradan eklenen öğeler de aynı görünür."""
    m = prs.slide_master.part.part_related_by(RT.THEME)
    x = m.blob.decode("utf-8")
    x = re.sub(r'(<a:(?:major|minor)Font>\s*<a:latin typeface=")[^"]*', lambda k: k[1] + yazi, x)
    for ad, r in dict(dk1=t["koyu"], lt1="FFFFFF", dk2=t["ana"], lt2=t["zemin"][0], accent1=t["vurgu"], accent2=t["ikinci"], accent3="2F9E8F",
                      accent4="8B6FC0", accent5="94A3B8", accent6="D9A441", hlink=t["ikinci"], folHlink="737984").items():
        x = re.sub(rf"(<a:{ad}>).*?(</a:{ad}>)", rf'\1<a:srgbClr val="{r}"/>\2', x, flags=re.S)
    m._blob = x.encode("utf-8")


def sunum_uret(sablon: str, baslik: str, slaytlar: list, alt_baslik: str = "", etiket: str = "", kunye: str = "", kisa_ad: str = "",
               yazi_tipi: str = "", dosya_adi: str = "") -> str:
    """Kapak ile blok blok tarif edilen slaytlardan .pptx üretir."""
    basla = time.perf_counter()
    if sablon not in SABLONLAR:
        raise ValueError(f"'{sablon}' şablonu yok. Seçenekler: {', '.join(SABLONLAR)}")
    if isinstance(slaytlar, str):
        ham = slaytlar if slaytlar.lstrip()[:1] in "[{" else girdi_yolu(slaytlar).read_text(encoding="utf-8-sig")
        slaytlar = json.loads(ham)
        slaytlar = slaytlar.get("slaytlar", slaytlar) if isinstance(slaytlar, dict) else slaytlar
    if not slaytlar:
        raise ValueError("En az bir slayt gerekli.")
    yazi = yazi_tipi or "Segoe UI"
    c = _S(sablon, yazi); t = c.t
    prs = Presentation(); prs.slide_width, prs.slide_height = Pt(960), Pt(540)
    prs.core_properties.title, prs.core_properties.author = baslik, ""
    _tema(prs, t, yazi)
    yalniz = next(l for l in prs.slide_layouts if l.name == "Title Only")
    for l in list(prs.slide_layouts):
        if l is not yalniz and l.name != yalniz.name:
            prs.slide_layouts.remove(l)
    for kap in (prs.slide_master, yalniz):                    # 4:3 varsayılanından kalan yer tutucular
        for ph in list(kap.placeholders):
            if ph.placeholder_format.type == 1:
                ph.left, ph.top, ph.width, ph.height = Pt(SOL), Pt(89), Pt(EN), Pt(40)
            elif kap is yalniz:
                ph._element.getparent().remove(ph._element)
            else:
                ph.left, ph.width = int(ph.left * 960 / 720), int(ph.width * 960 / 720)

    def yeni(zemin, y, boy, metin, punto, renk, lh=1.12, w=EN):
        s = c.s = prs.slides.add_slide(yalniz)
        s.background.fill.solid(); s.background.fill.fore_color.rgb = _rgb(zemin)
        b = s.shapes.title; b.left, b.top, b.width, b.height = Pt(SOL), Pt(y), Pt(w), Pt(boy)
        tf = b.text_frame; tf.word_wrap, tf.vertical_anchor = True, MSO_ANCHOR.TOP
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        c.paragraflar(tf, [dict(metin=metin, punto=punto, kalin=True, renk=renk, lh=lh)])
        return s

    def koyu_slayt(zemin, bas, ust, alt, dip, punto, vur):
        """Kapak, bölüm vurgusu ve kapanış: metinler dikeyde ortalanır."""
        w = 772
        c.f = 1.0
        n = c.satir(bas, punto, True, w)
        while n > 3 and punto > 28:
            punto -= 2; n = c.satir(bas, punto, True, w)
        pa = [dict(metin=alt, punto=20 if punto > 38 else 17, renk=vur, lh=1.42)] if alt else []
        hb, ha = n * punto * 1.17, c.boy(pa, w)
        y = max(110, (540 - hb - ha - 30) / 2 - 8)
        s = yeni(zemin, y, hb, bas, punto, "F7F6F2" if sablon == "proje" else "FFFFFF", 1.17, w)
        if sablon == "olay" and ust != "bolum":
            c.kutu(SOL, y - 28, 66, 4, t["vurgu"], ad="Kapak çizgisi", yuvarlak=2)
        if pa:
            c.yazi_kutu(SOL, y + hb + 16, w, ha, pa, "Alt başlık")
        if dip:
            c.yazi_kutu(SOL, y + hb + ha + 44 if sablon == "olay" else 457, EN, 20, [dict(metin=dip, punto=13, renk=t["kapak_alt"], lh=1.4)], "Künye")
        return s, y

    s, _ = koyu_slayt(t["ana"], baslik, "", alt_baslik, kunye, t["kapak_baslik"], t["kapak_alt"])
    et = lambda metin, y, renk: c.yazi_kutu(SOL, y, EN, 18, [dict(metin=_buyuk(metin), punto=12, kalin=True, renk=renk, lh=1.4, harf=140)], "Etiket")
    if etiket:
        et(etiket, 63, t["kapak_etiket"])

    hatalar, kucuk = [], []
    for no, sl in enumerate(slaytlar, 2):
        try:
            if not isinstance(sl, dict):
                raise ValueError("slayt bir nesne olmalı: {\"baslik\": ..., \"bloklar\": [...]}")
            duzen, bas = sl.get("duzen") or "", str(sl.get("baslik") or "")
            if duzen in ("bolum", "kapanis"):
                s, y = koyu_slayt(t["bolum"] if duzen == "bolum" else t["ana"], bas or "Teşekkürler", duzen, sl.get("metin") or sl.get("alt_baslik") or "", sl.get("kunye", ""), 36 if duzen == "bolum" else 48, "F7F6F2" if duzen == "bolum" else t["kapak_alt"])
                if sl.get("etiket"):
                    et(sl["etiket"], y - 38, "F7F6F2")
            else:
                if not bas:
                    raise ValueError("'baslik' boş.")
                bl = _liste(sl.get("bloklar"))
                if not bl:
                    raise ValueError("'bloklar' boş. Örnek: [{\"tur\": \"maddeler\", \"maddeler\": [\"...\"]}]")
                c.f, punto = 1.0, t["baslik"]
                n = c.satir(bas, punto, True, EN)
                if n > 2:
                    punto = 28; n = c.satir(bas, punto, True, EN)
                ust = 89 + n * punto * 1.12 + 20
                alt = ALT if not sl.get("kaynak") or t["altbilgi"] else 488
                for f in (1.0, 0.95, 0.9, 0.85, 0.8):
                    c.f = f; h = c.yig(bl, SOL, ust, EN, alt - ust, False)
                    if h <= alt - ust + 0.5:
                        break
                else:
                    raise ValueError(f"içerik sığmıyor (yaklaşık %{round((h / (alt - ust) - 1) * 100) + 1} fazla). Metinleri kısaltın veya iki slayta bölün.")
                if f < 0.9:
                    kucuk.append(no)
                s = yeni(t["zemin"][no % len(t["zemin"])], 89, n * punto * 1.12, bas, punto, t["ana"])
                if sl.get("etiket"):
                    et(sl["etiket"], 63, t["etiket_renk"])
                c.yig(bl, SOL, ust, EN, alt - ust, True)
                dip = sl.get("kaynak") or (kisa_ad or (baslik if len(baslik) < 50 else "") if t["altbilgi"] else "")
                if dip:
                    c.yazi_kutu(SOL, 511, 740, 14, [dict(metin=("Kaynak: " if sl.get("kaynak") and not re.match("(?i)kaynak", sl["kaynak"]) else "") + str(dip), punto=10, renk="737984", lh=1.3)], "Alt bilgi")
                if t["altbilgi"]:
                    k = c.yazi_kutu(SOL + EN - 60, 511, 60, 14, [dict(metin=str(no), punto=10, renk="737984", lh=1.3, hiza=PP_ALIGN.RIGHT)], "Slayt numarası")
                    r = k.text_frame.paragraphs[0].runs[0]._r; fl = r.makeelement(qn("a:fld"), {"id": "{F7021451-1387-4CA6-816F-3879F97B5CBC}", "type": "slidenum"})
                    r.getparent().replace(r, fl); [fl.append(e) for e in list(r)]
            if sl.get("konusmaci_notu"):
                s.notes_slide.notes_text_frame.text = str(sl["konusmaci_notu"])
        except (ValueError, FileNotFoundError, KeyError, TypeError) as e:
            hatalar.append(f"{no}. slayt ({str(sl.get('baslik', '') if isinstance(sl, dict) else sl)[:40]}): {e}")
    if hatalar:
        raise ValueError("Sunu kaydedilmedi. Düzeltilecekler:\n" + "\n".join(hatalar))
    hedef = cikti_yolu(dosya_adi or baslik[:60], "pptx"); prs.save(str(hedef))
    return (f"Sunu oluşturuldu: {hedef} ({len(slaytlar) + 1} slayt; {time.perf_counter() - basla:.1f} sn)"
            + (f". Yoğun olduğu için yazısı küçültülen slaytlar: {', '.join(map(str, kucuk))}" if kucuk else ""))
