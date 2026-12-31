"""Hazır görünümlerden Word raporu üretir.

Görünümler (SABLONLAR) kullanıcının önceki belgelerinden ölçülmüştür: sayfa, yazı tipi, başlık,
tablo, kutu ve kod biçimleri buradadır. İçerik Markdown olarak gelir; model biçimle uğraşmaz.
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import sys
import time
from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH as HIZA
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaynakca as K  # word-belgesi ile aynı dosya
from evren_sdk import cikti_yolu, girdi_yolu, svg_png

AYLAR = "Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık".split()
SAYFALAR = {"a4": (21.0, 29.7), "letter": (21.59, 27.94)}

# boy: punto, once/sonra: paragraf boşluğu (pt), aralik: satır aralığı, kenar: cm
SABLONLAR = {
    # "ML 10 Konu" ve "Öğrenme Kılavuzu": sola yaslı kapak, içindekiler, her bölüm yeni sayfada, alt çizgili başlık
    "kilavuz": dict(
        yazi="Calibri", baslik_yazi="Calibri", renk="000000", boy=11, aralik=1.1, sonra=7, kenar=2.54, iki_yana=False,
        kapak="sol", baslik=dict(boy=30, renk="000000", once=150, sonra=10), alt=dict(boy=14, renk="404040", kalin=True, sonra=18),
        kunye=dict(boy=11, renk="404040"), icindekiler=True, bolum_sayfa=True, baslik_cizgi="000000",
        h=[dict(boy=20, renk="000000", once=0, sonra=10), dict(boy=14, renk="000000", once=16, sonra=6), dict(boy=12, renk="000000", once=12, sonra=4)],
        tablo=dict(boy=9.5, cizgi="8C8C8C", ust="E7E6E6", ust_yazi="000000", serit=None), madde="•", madde_sonra=3, sayfa_no=True),
    # "LOSO Literatür Taraması": ortalı kapak, lacivert/mavi başlıklar, koyu tablo başlığı, çalışma künyeleri
    "literatur": dict(
        yazi="Arial", baslik_yazi="Arial", renk="1C2433", boy=11, aralik=1.25, sonra=6, kenar=2.0, iki_yana=True,
        kapak="orta", ust_etiket=dict(boy=13, renk="2A78D6"), baslik=dict(boy=20, renk="14213D", once=0, sonra=18), alt=dict(boy=12, renk="4A5568", kalin=False, sonra=6),
        kunye=dict(boy=11, renk="4A5568"), icindekiler=False, bolum_sayfa=False, baslik_cizgi=None,
        h=[dict(boy=16, renk="14213D", once=18, sonra=8), dict(boy=13, renk="2A78D6", once=13, sonra=6), dict(boy=11.5, renk="14213D", once=10, sonra=5)],
        tablo=dict(boy=8.5, cizgi="B8C2D1", ust="1F3A63", ust_yazi="FFFFFF", serit="F2F5F9"), madde="•", madde_sonra=3, sayfa_no=True),
    # "Kalite değerlendirmesi P1": kapaksız, serif gövde, mavi başlıklar, çizgisiz tablo, sık maddeler
    "degerlendirme": dict(
        yazi="Cambria", baslik_yazi="Calibri", renk="000000", boy=11, aralik=1.0, sonra=8, kenar=2.54, iki_yana=False,
        kapak="yok", baslik=dict(boy=18, renk="345A8A", once=12, sonra=8), alt=dict(boy=12, renk="345A8A", kalin=False, sonra=6),
        kunye=dict(boy=11, renk="000000"), icindekiler=False, bolum_sayfa=False, baslik_cizgi=None,
        h=[dict(boy=16, renk="4F81BD", once=22, sonra=4), dict(boy=14, renk="4F81BD", once=10, sonra=4), dict(boy=12, renk="4F81BD", once=10, sonra=3)],
        tablo=dict(boy=10.5, cizgi=None, ust=None, ust_yazi="000000", serit=None), madde="•", madde_sonra=2, sayfa_no=True),
    # "Commons Lang 3 Deneme Özet": 2-3 sayfa, ince ortalı başlık, açık mavi tablo başlığı, renkli farklı hücreler
    "ozet": dict(
        yazi="Calibri", baslik_yazi="Calibri", renk="000000", boy=11, aralik=1.0, sonra=8, kenar=2.0, iki_yana=False,
        kapak="yok", baslik=dict(boy=22, renk="1F3864", once=18, sonra=10, kalin=False), alt=dict(boy=13, renk="1F3864", kalin=False, sonra=8),
        kunye=dict(boy=11, renk="404040"), icindekiler=False, bolum_sayfa=False, baslik_cizgi=None,
        h=[dict(boy=16, renk="1F3864", once=18, sonra=4, kalin=False), dict(boy=13, renk="1F3864", once=12, sonra=3, kalin=False), dict(boy=11.5, renk="1F3864", once=8, sonra=2, kalin=False)],
        tablo=dict(boy=9.5, cizgi="A6A6A6", ust="D9E2F3", ust_yazi="000000", serit=None), madde="–", madde_sonra=3, sayfa_no=False),
}
VURGU = {"": "FCE4D6", "turuncu": "FCE4D6", "yesil": "E2F0D9", "kirmizi": "F8CBCB", "sari": "FFF2CC", "mavi": "D9E2F3"}
SATIRICI = re.compile(r"(\*\*.+?\*\*|(?<![\w*])\*[^*\s][^*]*?\*(?![\w*])|`[^`]+`|\[@[^\]]+\]|\[[^\]]+\]\(https?://[^)\s]+\)|https?://[^\s<>()]+[^\s<>().,;:])")
KAYNAKCA = re.compile(r"^(\d+[.)]?\s*)?(kaynakça|kaynaklar|references)$", re.I)


def _xml(etiket, **oz):
    e = OxmlElement(etiket)
    for a, d in oz.items():
        e.set(qn("w:" + a), str(d))
    return e


def _yazi_tipi(stil, ad, boy=None, renk=None, kalin=None):
    f = stil.font
    f.name = ad
    rf = stil.element.get_or_add_rPr().get_or_add_rFonts()
    for a in list(rf.attrib):
        if "heme" in a:
            del rf.attrib[a]
    for a in ("ascii", "hAnsi", "eastAsia", "cs"):
        rf.set(qn("w:" + a), ad)
    f.italic = False
    if boy:
        f.size = Pt(boy)
    if renk:
        f.color.rgb = RGBColor.from_string(renk)
    if kalin is not None:
        f.bold = kalin


class _Belge:
    def __init__(self, sablon, sayfa, stil, dil, kapak=None, icindekiler=None):
        self.s = s = dict(SABLONLAR[sablon])
        if kapak is not None:
            s["kapak"] = ("sol" if s["kapak"] == "yok" else s["kapak"]) if kapak else "yok"
        if icindekiler is not None:
            s["icindekiler"] = icindekiler
        self.d = Document()
        self.stil, self.dil = K.stil_adi(stil), dil if dil in K.SOZ else "tr"
        self.kayit, self.sira, self.goruldu, self.no = {}, [], set(), 100
        self.icerik_en = SAYFALAR[sayfa][0] - 2 * s["kenar"]
        self.basliklar, self.uyari, self.ilk_baslik, self.sekil, self.kaynakcada = [], [], True, 0, False
        self._stiller(sayfa)
        z = self.d.settings.element.find(qn("w:zoom"))
        if z is not None:
            z.set(qn("w:percent"), "100")

    # ---- stiller
    def _stiller(self, sayfa):
        d, s = self.d, self.s
        b = d.sections[0]
        b.page_width, b.page_height = (Cm(x) for x in SAYFALAR[sayfa])
        b.left_margin = b.right_margin = b.top_margin = b.bottom_margin = Cm(s["kenar"])
        n = d.styles["Normal"]
        _yazi_tipi(n, s["yazi"], s["boy"], s["renk"])
        n.element.get_or_add_rPr().append(_xml("w:lang", val="en-US" if self.dil == "en" else "tr-TR"))
        n.paragraph_format.line_spacing, n.paragraph_format.space_after = s["aralik"], Pt(s["sonra"])
        for i, h in enumerate(s["h"], 1):
            st = d.styles[f"Heading {i}"]
            _yazi_tipi(st, s["baslik_yazi"], h["boy"], h["renk"], h.get("kalin", True))
            pf = st.paragraph_format
            pf.space_before, pf.space_after, pf.line_spacing, pf.keep_with_next = Pt(h["once"]), Pt(h["sonra"]), 1.0, True
        if s["baslik_cizgi"]:
            self._cizgi(d.styles["Heading 1"].element.get_or_add_pPr(), s["baslik_cizgi"], "bottom", 8, 4)

        def ek(ad, taban="Normal"):
            st = d.styles.add_style(ad, WD_STYLE_TYPE.PARAGRAPH)
            st.base_style = d.styles[taban]
            return st
        st = ek("NogAi Kutu"); _yazi_tipi(st, s["yazi"], s["boy"] - 0.5, "1F1F1F")
        kenar, zemin = (("7F7F7F", "F2F2F2") if s["h"][1]["renk"] == "000000" else (s["h"][1]["renk"], "F2F5F9"))
        self._cizgi(st.element.get_or_add_pPr(), kenar, "left", 18, 8, zemin)
        st.paragraph_format.left_indent, st.paragraph_format.right_indent = Pt(10), Pt(5)
        st.paragraph_format.space_before, st.paragraph_format.space_after = Pt(0), Pt(0)
        st = ek("NogAi Kod"); _yazi_tipi(st, "Consolas", 8.5, "1F1F1F")
        self._cizgi(st.element.get_or_add_pPr(), "BFBFBF", "left", 12, 6, "F5F5F5")
        pf = st.paragraph_format; pf.left_indent, pf.space_after, pf.line_spacing = Pt(6), Pt(0), 1.0
        st = d.styles["Caption"]; _yazi_tipi(st, s["yazi"], max(9, s["boy"] - 2), "595959", False)
        st.font.italic = True
        st.paragraph_format.alignment, st.paragraph_format.space_after = HIZA.CENTER, Pt(10)
        st = ek("NogAi Formul"); _yazi_tipi(st, "Cambria Math", s["boy"]); st.font.italic = True
        st.paragraph_format.alignment, st.paragraph_format.space_before = HIZA.CENTER, Pt(3)
        st = ek("NogAi Kaynak"); st.font.size = Pt(min(10, s["boy"]))
        pf = st.paragraph_format; pf.left_indent, pf.first_line_indent, pf.space_after = Pt(20), Pt(-20), Pt(5)
        st = ek("NogAi Tablo"); st.font.size = Pt(s["tablo"]["boy"])
        pf = st.paragraph_format; pf.space_after, pf.line_spacing = Pt(1), 1.0

    @staticmethod
    def _cizgi(ppr, renk, yan, kalinlik, bosluk, zemin=None):
        for ad in ("w:pBdr", "w:shd"):
            for e in ppr.findall(qn(ad)):
                ppr.remove(e)
        b = OxmlElement("w:pBdr"); b.append(_xml(f"w:{yan}", val="single", sz=kalinlik, space=bosluk, color=renk))
        ekle = [b] + ([_xml("w:shd", val="clear", color="auto", fill=zemin)] if zemin else [])
        # şema sırası: pBdr ve shd; tabs, spacing, ind, jc, outlineLvl'den önce gelir
        yer = next((i for i, e in enumerate(ppr) if e.tag in {qn("w:" + x) for x in ("tabs", "suppressAutoHyphens", "spacing", "ind", "contextualSpacing", "jc", "outlineLvl", "rPr")}), len(ppr))
        for k, e in enumerate(ekle):
            ppr.insert(yer + k, e)

    # ---- atıflar
    def atiflari_topla(self, metin):
        # Kod bloklarındaki [@...] atıf değildir
        metin = re.sub(r"(?ms)^```.*?^```|`[^`\n]+`", "", metin)
        kim = [k.strip().lstrip("@") for g in re.findall(r"\[@[^\]]+\]", metin) for k in g.strip("[]").split(";") if k.strip()]
        if not kim:
            return
        self.kayit = K.oku()
        yok = sorted({k for k in kim if k not in self.kayit})
        if yok:
            raise ValueError("Kaynakçada olmayan atıf: " + ", ".join(yok) + ". Önce yayin_ara ve kaynakca_ekle ile ekleyin; kimliği uydurmayın.")
        self.sira = K.diz({k: self.kayit[k] for k in dict.fromkeys(kim)}, self.stil)

    @staticmethod
    def _iz(k):
        return "k" + hashlib.sha1(k.encode()).hexdigest()[:16]

    def _imli(self, p, ad, ic=None):
        self.no += 1
        p.append(_xml("w:bookmarkStart", id=self.no, name=ad))
        if ic is not None:
            p.append(ic)
        p.append(_xml("w:bookmarkEnd", id=self.no))

    def _bag(self, p, metin, hedef=None, adres=None, renk=None, kalin=False):
        """Paragrafa bağlantı ekler. Metin düz okuyucularda da görünür (içerik denetimi kullanılmaz)."""
        h = OxmlElement("w:hyperlink")
        if adres:
            h.set(qn("r:id"), p.part.relate_to(adres, RT.HYPERLINK, is_external=True))
        else:
            h.set(qn("w:anchor"), hedef)
        r = p.add_run(metin); r.bold = kalin or None
        if renk:
            r.font.color.rgb = RGBColor.from_string(renk)
            r.font.underline = bool(adres)
        h.append(r._r); p._p.append(h)

    # ---- metin
    def satirici(self, p, metin, kalin=False, renk=None):
        for x in SATIRICI.split(metin):
            if not x:
                continue
            if x.startswith("[@"):
                kim = [k.strip().lstrip("@") for k in x.strip("[]").split(";") if k.strip()]
                tum = dict(self.sira)
                for t, a in K.atif_parca([(a, tum[a]) for a in kim], self.stil, self.dil):
                    self._bag(p, t, self._iz(a)) if a else p.add_run(t)
                continue
            if m := re.fullmatch(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", x):
                self._bag(p, m[1], adres=m[2], renk=renk or "0563C1", kalin=kalin); continue
            if re.match(r"https?://", x):
                self._bag(p, x, adres=x, renk=renk or "0563C1", kalin=kalin); continue
            if x.startswith("**") and len(x) > 4:
                r = p.add_run(x[2:-2]); r.bold = True
            elif x.startswith("`") and len(x) > 2:
                r = p.add_run(x[1:-1]); r.font.name = "Consolas"
                r._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:cs"), "Consolas")
                boy = p.style.font.size or self.d.styles["Normal"].font.size
                r.font.size = Pt(boy.pt - 1)
            elif x.startswith("*") and len(x) > 2 and x.endswith("*"):
                r = p.add_run(x[1:-1]); r.italic = True
            else:
                r = p.add_run(x)
            if kalin:
                r.bold = True
            if renk:
                r.font.color.rgb = RGBColor.from_string(renk)

    def paragraf(self, metin, stil=None):
        p = self.d.add_paragraph(style=stil)
        if stil is None and self.s["iki_yana"]:
            p.alignment = HIZA.JUSTIFY
        self.satirici(p, metin)
        return p

    def ozel(self, metin, b, hiza=None, stil=None):
        p = self.d.add_paragraph(style=stil)
        if stil == "Title":
            ppr = p._p.get_or_add_pPr()
            ppr.append(parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="nil"/></w:pBdr>'))
        pf = p.paragraph_format
        pf.space_before, pf.space_after, pf.line_spacing = Pt(b.get("once", 0)), Pt(b.get("sonra", 3)), 1.05
        p.alignment = hiza
        r = p.add_run(metin)
        r.font.name, r.font.size, r.font.color.rgb = self.s["baslik_yazi"], Pt(b["boy"]), RGBColor.from_string(b["renk"])
        rf = r._r.get_or_add_rPr().get_or_add_rFonts()
        for a in ("eastAsia", "cs"):
            rf.set(qn("w:" + a), self.s["baslik_yazi"])
        r.bold, r.italic = b.get("kalin", True), False
        r.font.all_caps = False
        return p

    # ---- kapak ve içindekiler
    def kapak(self, baslik, alt_baslik, etiket, kunye, tarih):
        s = self.s
        tur = s["kapak"]
        orta = HIZA.CENTER if tur != "sol" else None
        if tur == "orta":
            self.ozel(etiket or "RAPOR", {**s.get("ust_etiket", dict(boy=13, renk=s["h"][1]["renk"])), "once": 120, "sonra": 12}, orta)
            self.ozel(baslik, s["baslik"], orta, "Title")
        else:
            if etiket:
                self.ozel(etiket, dict(boy=12, renk=s["h"][1]["renk"], once=130 if tur == "sol" else 0, sonra=6), orta)
            once = 6 if etiket else s["baslik"]["once"] if tur != "sol" else 150
            self.ozel(baslik, {**s["baslik"], "once": once}, orta, "Title")
        for x in [a for a in alt_baslik.split("\n") if a.strip()]:
            self.ozel(x.strip(), s["alt"], orta)
        parca = [k for k in kunye if k] + ([tarih] if tarih else [])
        if tur == "orta":
            if parca:
                self.ozel(" · ".join(parca), {**s["kunye"], "once": 60, "kalin": False}, orta)
        else:
            for k in parca:
                self.ozel(k, {**s["kunye"], "sonra": 2 if tur == "sol" else 6, "kalin": False}, orta)

    def icindekiler(self, basliklar):
        """Tıklanır içindekiler. Word'de sağ tık > Alanı Güncelleştir denince sayfa numaraları da gelir."""
        p = self.d.add_paragraph(style="Heading 1")
        p.paragraph_format.page_break_before = self.s["kapak"] != "yok"
        p.add_run("Contents" if self.dil == "en" else "İçindekiler").font.size = Pt(16)
        p._p.get_or_add_pPr().append(_xml("w:outlineLvl", val=9))
        for i, (duzey, metin, im) in enumerate(basliklar):
            p = self.d.add_paragraph()
            pf = p.paragraph_format
            pf.space_before, pf.space_after, pf.left_indent = Pt(5 if duzey == 1 else 0), Pt(1), Pt(15 * (duzey - 1))
            if i == 0:
                self._alan(p, 'TOC \\o "1-2" \\h \\z \\u', kapat=False)
            self._bag(p, metin, im, kalin=duzey == 1)
            if i == len(basliklar) - 1:
                p.add_run()._r.append(_xml("w:fldChar", fldCharType="end"))

    @staticmethod
    def _alan(p, kod, kapat=True):
        for tur in ("begin", None, "separate") + (("end",) if kapat else ()):
            r = p.add_run()._r
            if tur:
                r.append(_xml("w:fldChar", fldCharType=tur))
            else:
                e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = kod; r.append(e)

    def baslik(self, duzey, metin, yeni_sayfa=False):
        duz = re.sub(r"[*`]", "", metin)
        p = self.d.add_paragraph(style=f"Heading {min(3, duzey)}")
        self._imli(p._p, self.im(duz, len(self.basliklar)))
        p.add_run(duz)
        self.basliklar.append(duz)
        if duzey == 1:
            if (self.s["bolum_sayfa"] and not (self.ilk_baslik and self.s["kapak"] == "yok" and not self.s["icindekiler"])) or yeni_sayfa:
                p.paragraph_format.page_break_before = True
            elif self.ilk_baslik and self.s["kapak"] != "yok":
                p.paragraph_format.page_break_before = True
            self.ilk_baslik = False
        self.kaynakcada = bool(KAYNAKCA.match(duz.strip())) or (self.kaynakcada and duzey > 1)

    @staticmethod
    def im(metin, sira):
        return "b" + hashlib.sha1(f"{sira}{metin}".encode()).hexdigest()[:16]

    # ---- listeler
    def liste(self, ogeler):
        """[(düzey, sıralı mı, başlangıç, metin)]; her liste kendi numarasından başlar."""
        num = self.d.part.numbering_part.element
        var = [int(a.get(qn("w:abstractNumId"))) for a in num.findall(qn("w:abstractNum"))]
        kim = max(var, default=0) + 1
        sirali = {}
        for dz, sr, bas, _ in ogeler:
            sirali.setdefault(dz, (sr, bas))
        a = _xml("w:abstractNum", abstractNumId=kim)
        a.append(_xml("w:multiLevelType", val="hybridMultilevel"))
        for dz in range(3):
            sr, bas = sirali.get(dz, (False, 1))
            isaret = self.s["madde"] if dz == 0 else "–" if self.s["madde"] != "–" else "•"
            lv = _xml("w:lvl", ilvl=dz)
            for e in (_xml("w:start", val=bas), _xml("w:numFmt", val="decimal" if sr else "bullet"),
                      _xml("w:lvlText", val=f"%{dz + 1}." if sr else isaret), _xml("w:lvlJc", val="left")):
                lv.append(e)
            pp = OxmlElement("w:pPr"); pp.append(_xml("w:ind", left=500 + 360 * dz, hanging=300)); lv.append(pp)
            a.append(lv)
        ilk = num.find(qn("w:num"))
        num.insert(list(num).index(ilk), a) if ilk is not None else num.append(a)
        nkim = max([int(n.get(qn("w:numId"))) for n in num.findall(qn("w:num"))], default=0) + 1
        n = _xml("w:num", numId=nkim); n.append(_xml("w:abstractNumId", val=kim)); num.append(n)
        for dz, _, _, metin in ogeler:
            p = self.d.add_paragraph()
            pr = OxmlElement("w:numPr"); pr.append(_xml("w:ilvl", val=dz)); pr.append(_xml("w:numId", val=nkim))
            p._p.get_or_add_pPr().insert(0, pr)
            p.paragraph_format.space_after = Pt(self.s["madde_sonra"])
            self.satirici(p, metin)
        p.paragraph_format.space_after = Pt(self.s["sonra"])

    # ---- tablo
    def tablo(self, satirlar, hizalar):
        t_ = self.s["tablo"]
        kunye = not any(h.strip() for h in satirlar[0])      # başlıksız tablo: çalışma künyesi
        if kunye:
            satirlar = satirlar[1:]
        elif len(satirlar[0]) == 2 and re.sub(r"\W", "", satirlar[0][0]).lower() == "künye":
            kunye = True                                     # başlık satırına yazılmış künye de aynı görünür
        if not satirlar:
            return
        en = max(len(r) for r in satirlar)
        satirlar = [r + [""] * (en - len(r)) for r in satirlar]
        duz = [[re.sub(r"[*`]|^\{!\w*\}\s*", "", h) for h in r] for r in satirlar]
        if kunye and en == 2:
            gen = [0.21, 0.79]
        else:
            # Uzun metinli sütun daha geniş; en uzun sözcük bölünmesin diye alt sınır var
            punto_cm = t_["boy"] * 0.56 / 72 * 2.54
            alt = [min(0.5, (max((len(w) for r in duz for w in re.split(r"[\s/]+", r[c])), default=1) * punto_cm + 0.45) / self.icerik_en) for c in range(en)]
            ist = [min(60, max(len(r[c]) for r in duz)) ** 0.75 + 2 for c in range(en)]
            gen = [i / sum(ist) for i in ist]
            for _ in range(6):
                eksik = [c for c in range(en) if gen[c] < alt[c]]
                serbest = [c for c in range(en) if c not in eksik]
                if not eksik or not serbest:
                    break
                kalan = 1 - sum(alt[c] for c in eksik)
                top = sum(gen[c] for c in serbest)
                gen = [alt[c] if c in eksik else gen[c] / top * max(0.05, kalan) for c in range(en)]
            gen = [g / sum(gen) for g in gen]
        t = self.d.add_table(rows=len(satirlar), cols=en)
        t.autofit = False
        pr = t._tbl.tblPr
        if t_["cizgi"]:
            bd = OxmlElement("w:tblBorders")
            for y in ("top", "left", "bottom", "right", "insideH", "insideV"):
                bd.append(_xml("w:" + y, val="single", sz=4, space=0, color=t_["cizgi"]))
            yer = pr.find(qn("w:tblLayout")); pr.insert(list(pr).index(yer), bd) if yer is not None else pr.append(bd)
        yer = pr.find(qn("w:tblBorders")) if t_["cizgi"] else pr.find(qn("w:tblLayout"))
        yer.addprevious(_xml("w:tblInd", w=90, type="dxa"))
        m = OxmlElement("w:tblCellMar")
        for y, d in (("top", 45), ("left", 90), ("bottom", 45), ("right", 90)):
            m.append(_xml("w:" + y, w=d, type="dxa"))
        look = pr.find(qn("w:tblLook")); pr.insert(list(pr).index(look), m) if look is not None else pr.append(m)
        for c, g in enumerate(t._tbl.tblGrid.findall(qn("w:gridCol"))):
            g.set(qn("w:w"), str(round(gen[c] * self.icerik_en * 567) - (90 if c == en - 1 else 0)))
        for i, (sat, r) in enumerate(zip(t.rows, satirlar)):
            tp = sat._tr.get_or_add_trPr(); tp.append(OxmlElement("w:cantSplit"))
            ust = i == 0 and not kunye
            if ust:
                tp.append(OxmlElement("w:tblHeader"))
            for c, h in enumerate(sat.cells):
                h.width = Cm(gen[c] * self.icerik_en) - (Pt(4.5) if c == en - 1 else 0)
                metin, zemin = r[c], None
                if v := re.match(r"\{!(\w*)\}\s*", metin):    # {!} veya {!yesil}: hücreyi renklendir
                    metin, zemin = metin[v.end():], VURGU.get(v[1], VURGU[""])
                if ust:
                    zemin = t_["ust"] or zemin
                elif not zemin and t_["serit"] and i % 2 == (0 if kunye else 1) and (kunye or i % 2):
                    zemin = t_["serit"]
                if zemin:
                    h._tc.get_or_add_tcPr().append(_xml("w:shd", val="clear", color="auto", fill=zemin))
                p = h.paragraphs[0]; p.style = self.d.styles["NogAi Tablo"]
                p.alignment = {"c": HIZA.CENTER, "r": HIZA.RIGHT}.get(hizalar[c] if c < len(hizalar) else "")
                self.satirici(p, metin, kalin=ust, renk=t_["ust_yazi"] if ust and t_["ust_yazi"] != "000000" else None)
                if i < len(satirlar) - 1 and len(satirlar) <= 6:
                    p.paragraph_format.keep_with_next = True
        p = self.d.add_paragraph(); p.paragraph_format.space_after = Pt(2); p.paragraph_format.line_spacing = Pt(8)

    # ---- görsel
    def gorsel(self, veri, yazi, en=None):
        p = self.d.add_paragraph(); p.alignment = HIZA.CENTER
        p.paragraph_format.space_after, p.paragraph_format.line_spacing = Pt(4), 1.0
        p.paragraph_format.keep_with_next = bool(yazi)
        s = p.add_run().add_picture(veri)
        s._inline.docPr.set("descr", yazi or "Görsel")
        hedef = Cm(min(en or self.icerik_en, self.icerik_en))
        oran = min(hedef / s.width, Cm(18) / s.height) if en is None else hedef / s.width
        if en is None:
            oran = min(oran, max(1.0, Cm(9) / s.width))      # küçük görseli bulanık büyütme
        s.width, s.height = int(s.width * oran), int(s.height * oran)
        if yazi:
            self.d.add_paragraph(style="Caption").add_run(yazi)

    # ---- Markdown
    def isle(self, metin):
        st, i = metin.replace("\r", "").replace("\t", "    ").split("\n"), 0
        LISTE = re.compile(r"^(\s*)([-*•–]|\d+[.)])\s+(.*)")
        OZEL = re.compile(r"\s*(#{1,6}\s|```|>|\||!\[|\$\$|-{3,}\s*$|([-*•–]|\d+[.)])\s)")
        while i < len(st):
            s = st[i]
            if not s.strip():
                i += 1
            elif m := re.match(r"\s*```\s*([\wçğıöşü-]*)", s):
                blok, i = [], i + 1
                while i < len(st) and not st[i].strip().startswith("```"):
                    blok.append(st[i]); i += 1
                i += 1
                if m[1] in ("grafik", "akis"):
                    import grafik as G
                    try:
                        t = json.loads("\n".join(blok))
                    except ValueError as e:
                        raise ValueError(f"```{m[1]} bloğundaki JSON okunamadı: {e}. Metin: {' '.join(blok)[:120]}") from None
                    self.gorsel(io.BytesIO(G.ciz(t, m[1], self.s["yazi"])), t.get("yazi", ""), 15.5)
                else:
                    for k, x in enumerate(blok or [""]):
                        p = self.d.add_paragraph(style="NogAi Kod"); p.add_run(x)
                    p.paragraph_format.space_after = Pt(9)
            elif m := re.match(r"(#{1,6})\s+(.*?)\s*#*$", s):
                self.baslik(len(m[1]), m[2]); i += 1
            elif re.match(r"\s*-{3,}\s*$", s):
                self.d.add_page_break(); i += 1
            elif m := re.match(r"\s*!\[([^\]]*)\]\(([^)]+)\)", s):
                f = girdi_yolu(m[2].strip())
                self.gorsel(io.BytesIO(svg_png(f, 1800)) if f.suffix.lower() == ".svg" else str(f), m[1]); i += 1
            elif s.strip().startswith("$$"):
                g = s.strip()[2:]; i += 1
                while not g.rstrip().endswith("$$") and i < len(st):
                    g += " " + st[i].strip(); i += 1
                self.d.add_paragraph(style="NogAi Formul").add_run(g.rstrip().removesuffix("$$").strip())
            elif s.lstrip().startswith("|") and i + 1 < len(st) and re.match(r"\s*\|?[\s:|-]*-[\s:|-]*\|?\s*$", st[i + 1]):
                sat = []
                while i < len(st) and st[i].lstrip().startswith("|"):
                    sat.append([h.strip().replace("\\|", "|") for h in re.split(r"(?<!\\)\|", re.sub(r"^\||(?<!\\)\|$", "", st[i].strip()))]); i += 1
                ay = sat.pop(1)
                self.tablo(sat, ["c" if a.startswith(":") and a.endswith(":") else "r" if a.endswith(":") else "" for a in ay])
            elif LISTE.match(s):
                og, girinti = [], []
                while i < len(st):
                    if m := LISTE.match(st[i]):
                        g = len(m[1])
                        while girinti and g < girinti[-1]:
                            girinti.pop()
                        if not girinti or g > girinti[-1]:
                            girinti.append(g)
                        sr = m[2][0].isdigit()
                        # aynı düzeyde maddeden numaraya geçiş: yeni liste
                        if og and len(girinti) == 1 and sr != next(o[1] for o in og if o[0] == 0):
                            break
                        og.append([min(2, len(girinti) - 1), sr, int(re.sub(r"\D", "", m[2])) if sr else 1, m[3].strip()]); i += 1
                    elif og and st[i].strip() and st[i].startswith("  ") and not OZEL.match(st[i]):
                        og[-1][3] += " " + st[i].strip(); i += 1
                    elif not st[i].strip() and i + 1 < len(st) and LISTE.match(st[i + 1]):
                        i += 1
                    else:
                        break
                self.liste(og)
            elif s.lstrip().startswith(">"):
                satir = []
                while i < len(st) and st[i].lstrip().startswith(">"):
                    satir.append(re.sub(r"^\s*>\s?", "", st[i]).strip()); i += 1
                par = [" ".join(x) for x in _bol(satir)]
                for k, x in enumerate(par):
                    x = re.sub(r"^([A-ZÇĞİÖŞÜ][^:*.]{1,28}:)(?=\s)", r"**\1**", x)      # "Dikkat: ..." etiketi kalın
                    p = self.d.add_paragraph(style="NogAi Kutu"); self.satirici(p, x)
                    son = k == len(par) - 1
                    p.paragraph_format.space_after, p.paragraph_format.keep_with_next = Pt(9 if son else 5), not son
            else:
                p = [s.strip()]; i += 1
                while i < len(st) and st[i].strip() and not OZEL.match(st[i]):
                    p.append(st[i].strip()); i += 1
                q = self.paragraf(" ".join(p), "NogAi Kaynak" if self.kaynakcada else None)
                sonraki = next((x for x in st[i:] if x.strip()), "")
                if not self.kaynakcada and len(" ".join(p)) < 240 and re.match(r"\s*(\||!\[|```|([-*•–]|\d+[.)])\s)", sonraki):
                    q.paragraph_format.keep_with_next = True       # listeyi tanıtan satır sayfa sonunda yalnız kalmasın

    def kaynakca(self):
        for a, k in self.sira:
            p = self.d.add_paragraph(style="NogAi Kaynak")
            self._imli(p._p, self._iz(a))
            for metin, italik in K.girdi(k, self.stil, self.dil, k["no"]):
                for x in re.split(r"(https?://\S+)", metin):
                    if x.startswith("http"):
                        self._bag(p, x, adres=x, renk="0563C1")
                    elif x:
                        p.add_run(x).italic = italik or None


def _bol(satirlar):
    """Boş satırda ve 'Etiket: ' ile başlayan satırda yeni paragraf."""
    out = [[]]
    for s in satirlar:
        if not s:
            out.append([])
        elif out[-1] and re.match(r"(\*\*)?[A-ZÇĞİÖŞÜ][^:.]{1,28}:(\*\*)?\s", s):
            out.append([s])
        else:
            out[-1].append(s)
    return [o for o in out if o] or [[""]]


def rapor_iskeleti(sablon: str) -> str:
    """Şablonun bölüm düzenini Markdown taslağı olarak verir."""
    if sablon not in SABLONLAR:
        raise ValueError(f"'{sablon}' şablonu yok. Seçenekler: {', '.join(SABLONLAR)}")
    return (Path(__file__).resolve().parent.parent / "iskelet" / f"{sablon}.md").read_text(encoding="utf-8")


def rapor_uret(sablon: str, baslik: str, icerik: str = "", dosyalar: list | None = None, alt_baslik: str = "", etiket: str = "",
               yazar: str = "", kunye: list | None = None, tarih: str = "", kapak: bool | None = None, icindekiler: bool | None = None,
               sayfa: str = "a4", stil: str = "apa", dil: str = "tr", dosya_adi: str = "") -> str:
    """Seçilen görünümle Word raporu üretir. İçerik Markdown metni ve/veya sırayla birleştirilen .md dosyalarıdır."""
    basla = time.perf_counter()
    if sablon not in SABLONLAR:
        raise ValueError(f"'{sablon}' şablonu yok. Seçenekler: {', '.join(SABLONLAR)}")
    if sayfa.lower() not in SAYFALAR:
        raise ValueError("sayfa a4 veya letter olmalı.")
    dosyalar = [dosyalar] if isinstance(dosyalar, str) else dosyalar or []
    metin = "\n\n".join([icerik] * bool(icerik.strip()) + [girdi_yolu(f).read_text(encoding="utf-8-sig") for f in dosyalar])
    if not metin.strip():
        raise ValueError("İçerik boş. 'icerik' alanına Markdown yazın veya 'dosyalar' ile .md dosyaları verin.")
    # Başlık içerikte de yazılmışsa iki kez çıkmasın
    metin = re.sub(r"<(https?://[^\s<>]+)>", r"\1", metin)
    metin = re.sub(r"\A\s*#\s+" + re.escape(baslik.strip()) + r"\s*\n", "", metin)
    b = _Belge(sablon, sayfa.lower(), stil, dil, kapak, icindekiler)
    b.atiflari_topla(metin)
    elle = b.sira and re.search(r"(?im)^#+\s*(\d+[.)]?\s*)?(kaynakça|kaynaklar|references)\s*$", metin)
    d = b.d
    d.core_properties.title, d.core_properties.author, d.core_properties.comments = baslik, yazar, ""
    if not tarih:
        g = date.today()
        tarih = g.strftime("%d %B %Y") if b.dil == "en" else f"{g.day} {AYLAR[g.month - 1]} {g.year}"
    b.kapak(baslik, alt_baslik, etiket, [yazar] + ([kunye] if isinstance(kunye, str) else kunye or []), "" if tarih == "-" else tarih)

    if b.s["icindekiler"]:
        tara, sira = [], 0
        for m in re.finditer(r"(?m)^(#{1,6})\s+(.*?)\s*#*$", re.sub(r"(?ms)^\s*```.*?^\s*```", "", metin)):
            duz = re.sub(r"[*`]", "", m[2])
            if len(m[1]) <= 2:
                tara.append((len(m[1]), duz, b.im(duz, sira)))
            sira += 1
        if b.sira and not elle:
            ad = "References" if b.dil == "en" else "Kaynakça"
            tara.append((1, ad, b.im(ad, sira)))
        if tara:
            b.icindekiler(tara)
    b.isle(metin)
    if b.sira:
        b.baslik(1, "References" if b.dil == "en" else "Atıf yapılan kaynaklar" if elle else "Kaynakça")
        b.kaynakca()
    if b.s["sayfa_no"]:
        p = d.sections[0].footer.paragraphs[0]; p.alignment = HIZA.CENTER; b._alan(p, "PAGE")
    f = cikti_yolu(dosya_adi or baslik[:60], "docx")
    d.save(str(f))
    return (f"Word raporu oluşturuldu: {f} ({len(b.basliklar)} başlık, {len(d.tables)} tablo, {len(d.inline_shapes)} şekil"
            + (f", {len(b.sira)} kaynak" if b.sira else "") + f"; {time.perf_counter() - basla:.1f} sn)")
