"""Markdown metinden akademik biçimli Word (.docx) belgesi üretir."""
from __future__ import annotations

import copy
import hashlib
import io
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaynakca as K  # akademik-arama skill'iyle aynı dosya
from evren_sdk import cikti_yolu, girdi_yolu, svg_png

SATIRICI = re.compile(r"(\*\*.+?\*\*|(?<!\*)\*[^*\s][^*]*?\*(?!\*)|`[^`]+`|\[@[^\]]+\]|\[[^\]]+\]\(https?://[^)]+\))")


def _alan(p, kod):
    """Word alanı ekler (sayfa numarası, içindekiler)."""
    r = p.add_run()
    for tur, metin in (("begin", None), (None, kod), ("separate", None), ("end", None)):
        e = OxmlElement("w:fldChar" if tur else "w:instrText")
        if tur:
            e.set(qn("w:fldCharType"), tur)
        else:
            e.set(qn("xml:space"), "preserve"); e.text = metin
        r._r.append(e)


class _Atif:
    """[@kimlik] işaretlerini kaynakca.json kayıtlarıyla çözer; bilinmeyen kimlikte durur.

    Atıflar içerik denetimi (sdt) içinde, kaynakça girdisine giden iç bağlantı olarak yazılır.
    Böylece atıftan kaynağa, kaynaktan ilk atıfa geçilir ve stil sonradan değiştirilebilir.
    """

    def __init__(self, stil="apa", dil="tr"):
        self.stil, self.dil = K.stil_adi(stil), dil if dil in K.SOZ else "tr"
        self.kayit, self.kullanilan, self.sira = K.oku(), {}, []
        self.no, self.goruldu, self.sayi = 100, set(), 0

    @staticmethod
    def ayir(metin):
        return [k.strip().lstrip("@") for k in re.split(r"[;,]\s*(?=@)|;", metin.strip("[]")) if k.strip()]

    def topla(self, kimlikler):
        yok = sorted({k for k in kimlikler if k not in self.kayit})
        if yok:
            raise ValueError("Kaynakçada olmayan atıf: " + ", ".join(yok) + ". Önce yayin_ara ile bulup kaynakca_ekle ile ekleyin; kimliği uydurmayın.")
        self.sira = K.diz({k: self.kayit[k] for k in dict.fromkeys(kimlikler)}, self.stil)
        self.kullanilan = dict(self.sira)

    @staticmethod
    def iz(kimlik):
        return hashlib.sha1(kimlik.encode()).hexdigest()[:16]

    def _run(self, metin, italik=False, rpr=None):
        r = OxmlElement("w:r")
        if rpr is not None:
            r.append(copy.deepcopy(rpr))
        if italik:
            pr = OxmlElement("w:rPr"); pr.append(OxmlElement("w:i")); r.append(pr)
        t = OxmlElement("w:t"); t.text = metin; t.set(qn("xml:space"), "preserve"); r.append(t)
        return r

    def _bag(self, hedef, ic):
        h = OxmlElement("w:hyperlink"); h.set(qn("w:anchor"), hedef); h.set(qn("w:history"), "1"); h.append(ic)
        return h

    def _imli(self, ad, ic):
        self.no += 1
        b, s = OxmlElement("w:bookmarkStart"), OxmlElement("w:bookmarkEnd")
        b.set(qn("w:id"), str(self.no)); b.set(qn("w:name"), ad); s.set(qn("w:id"), str(self.no))
        return [b, ic, s]

    def _kutu(self, etiket):
        sdt, pr, ic = OxmlElement("w:sdt"), OxmlElement("w:sdtPr"), OxmlElement("w:sdtContent")
        t = OxmlElement("w:tag"); t.set(qn("w:val"), etiket); pr.append(t); sdt.append(pr); sdt.append(ic)
        return sdt, ic

    def atif(self, kimlikler, rpr=None):
        self.sayi += 1
        sdt, ic = self._kutu("evren-atif")
        for metin, a in K.atif_parca([(a, self.kullanilan[a]) for a in kimlikler], self.stil, self.dil):
            if not a:
                ic.append(self._run(metin, rpr=rpr)); continue
            h = self._bag("k" + self.iz(a), self._run(metin, rpr=rpr))
            for e in (self._imli("a" + self.iz(a), h) if a not in self.goruldu else [h]):
                ic.append(e)
            self.goruldu.add(a)
        return sdt

    def kaynakca(self):
        sdt, ic = self._kutu("evren-kaynakca")
        for a, k in self.sira:
            p, pr, ind = OxmlElement("w:p"), OxmlElement("w:pPr"), OxmlElement("w:ind")
            ind.set(qn("w:left"), "567" if self.stil in K.NUMARALI else "709"); ind.set(qn("w:hanging"), "567" if self.stil in K.NUMARALI else "709"); pr.append(ind); p.append(pr)
            parca = K.girdi(k, self.stil, self.dil, k["no"])
            for e in self._imli("k" + self.iz(a), self._bag("a" + self.iz(a), self._run(*parca[0]))):
                p.append(e)
            for metin, italik in parca[1:]:
                p.append(self._run(metin, italik))
            ic.append(p)
        return sdt


def atif_stili_degistir(dosya: str, stil: str, dil: str = "tr", dosya_adi: str = "") -> str:
    """word_olustur ile üretilmiş belgede atıfları ve kaynakçayı başka stile çevirir."""
    f = girdi_yolu(dosya)
    d = Document(str(f))
    kok = d.element.body
    kutu = [s for s in kok.iter(qn("w:sdt")) if (t := s.find(qn("w:sdtPr") + "/" + qn("w:tag"))) is not None and t.get(qn("w:val")) in ("evren-atif", "evren-kaynakca")]
    atiflar = [s for s in kutu if s.find(qn("w:sdtPr") + "/" + qn("w:tag")).get(qn("w:val")) == "evren-atif"]
    if not atiflar:
        raise ValueError("Bu belgede NogAi'nin yazdığı atıf yok. Başka programda yazılmış belgede önce kaynakca_ice_aktar ile kaynakları alın, metni [@kimlik] atıflarıyla word_olustur aracına verin.")
    A = _Atif(stil, dil)
    iz = {"k" + A.iz(a): a for a in A.kayit}
    hepsi = [[h.get(qn("w:anchor")) for h in s.iter(qn("w:hyperlink"))] for s in atiflar]
    if any(x not in iz for l in hepsi for x in l):
        raise ValueError("Belgedeki bazı atıflar bu klasördeki kaynakca.json dosyasında yok. Belgenin üretildiği klasörü açın.")
    A.topla([iz[x] for l in hepsi for x in l])
    for s, l in zip(atiflar, hepsi):
        r = next(s.iter(qn("w:r")), None)
        s.getparent().replace(s, A.atif([iz[x] for x in l], r.find(qn("w:rPr")) if r is not None else None))
    for s in kutu:
        if s not in atiflar:
            s.getparent().replace(s, A.kaynakca())
    h = cikti_yolu(dosya_adi or f"{re.sub(r'-(' + '|'.join(K.STILLER) + r')$', '', f.stem)}-{A.stil}", "docx")
    d.save(str(h))
    return f"{len(atiflar)} atıf ve {len(A.sira)} kaynak {K.STILLER[A.stil]} biçimine çevrildi: {h}"


VURGULU_ATIF = re.compile(r"(\*\*|(?<!\*)\*(?![\s*]))((?:(?!\1).)*?\[@[^\]]+\](?:(?!\1).)*?)\1")


def _vurgu_ayir(m):
    """**metin [@a]** -> **metin** [@a]: kalın veya italik yazının içindeki atıf da çözülür."""
    out = ""
    for x in re.split(r"(\[@[^\]]+\])", m[2]):
        ic = x.strip()
        out += x if not ic or x.startswith("[@") else x.replace(ic, m[1] + ic + m[1])
    return out


def _satirici(p, metin, atif):
    metin = VURGULU_ATIF.sub(_vurgu_ayir, metin)
    for s in SATIRICI.split(metin):
        if not s:
            continue
        if s.startswith("**"):
            p.add_run(s[2:-2]).bold = True
        elif s.startswith("[@"):
            p._p.append(atif.atif(atif.ayir(s)))
        elif s.startswith("`"):
            r = p.add_run(s[1:-1]); r.font.name = "Consolas"; r.font.size = Pt(10)
        elif s.startswith("["):
            m = re.match(r"\[([^\]]+)\]\(([^)]+)\)", s)
            p.add_run(m[1] if m[1] == m[2] else f"{m[1]} ({m[2]})")
        elif s.startswith("*") and len(s) > 2:
            p.add_run(s[1:-1]).italic = True
        else:
            p.add_run(s)


def word_olustur(baslik: str, icerik: str, yazar: str = "", kurum: str = "", ozet: str = "", anahtar_kelimeler: str = "", icindekiler: bool = False, yazi_tipi: str = "Times New Roman", punto: int = 12, satir_araligi: float = 1.5, stil: str = "apa", dil: str = "tr", dosya_adi: str = "") -> str:
    """Markdown içerikten Word belgesi üretir."""
    atif = _Atif(stil, dil)
    atif.topla([k for g in re.findall(r"\[@[^\]]+\]", ozet + "\n" + icerik) for k in atif.ayir(g)])

    d = Document()
    b = d.sections[0]
    b.page_width, b.page_height = Cm(21), Cm(29.7)
    b.left_margin = b.right_margin = b.top_margin = b.bottom_margin = Cm(2.5)
    ana = d.styles["Normal"]
    ana.font.name, ana.font.size = yazi_tipi, Pt(punto)
    ana.element.rPr.rFonts.set(qn("w:eastAsia"), yazi_tipi)
    ana.paragraph_format.line_spacing, ana.paragraph_format.space_after = satir_araligi, Pt(6)
    for i, boy in ((1, punto + 2), (2, punto), (3, punto)):
        s = d.styles[f"Heading {i}"]
        s.font.name, s.font.size, s.font.bold, s.font.italic, s.font.color.rgb = yazi_tipi, Pt(boy), True, i == 3, RGBColor(0, 0, 0)
        rf = s.element.get_or_add_rPr().get_or_add_rFonts()
        for a in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
            rf.attrib.pop(qn("w:" + a), None)
        rf.set(qn("w:hAnsi"), yazi_tipi)
        s.paragraph_format.space_before, s.paragraph_format.space_after = Pt(12), Pt(6)
    alt = b.footer.paragraphs[0]; alt.alignment = WD_ALIGN_PARAGRAPH.CENTER; _alan(alt, "PAGE")
    d.core_properties.title, d.core_properties.author = baslik, yazar

    def orta(metin, **k):
        p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(metin); r.bold = k.get("kalin", False)
        if k.get("boy"):
            r.font.size = Pt(k["boy"])
        return p
    orta(baslik, kalin=True, boy=punto + 4)
    for x in (yazar, kurum):
        if x:
            orta(x)

    def govde(metin):
        p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY; _satirici(p, metin, atif)
        return p
    if ozet:
        d.add_heading("Abstract" if atif.dil == "en" else "Özet", 1); govde(ozet)
    if anahtar_kelimeler:
        p = d.add_paragraph(); p.add_run("Keywords: " if atif.dil == "en" else "Anahtar kelimeler: ").italic = True; p.add_run(anahtar_kelimeler)
    if icindekiler:
        d.add_heading("İçindekiler", 1); _alan(d.add_paragraph(), 'TOC \\o "1-3" \\h \\z \\u')
        e = OxmlElement("w:updateFields"); e.set(qn("w:val"), "true"); d.settings.element.append(e)
        d.add_page_break()

    st, i = icerik.replace("\r", "").split("\n"), 0
    # Kaynakça bölümü kayıtlardan yazılır; modelin elle yazdığı liste atılmaz, kullanıcıya bildirilir.
    elle = bool(atif.sira) and bool(re.search(r"(?im)^#+\s*(kaynakça|kaynaklar|references)\s*$", icerik))
    while i < len(st):
        s = st[i]
        if not s.strip():
            i += 1
        elif m := re.match(r"(#{1,4})\s+(.*)", s):
            d.add_heading(re.sub(r"[*`]", "", m[2]), min(3, len(m[1]))); i += 1
        elif re.match(r"\s*-{3,}\s*$", s):
            d.add_page_break(); i += 1
        elif m := re.match(r"\s*!\[([^\]]*)\]\(([^)]+)\)", s):
            f = girdi_yolu(m[2])
            veri = io.BytesIO(svg_png(f, 1600)) if f.suffix.lower() == ".svg" else str(f)
            p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.keep_with_next = True
            sekil = p.add_run().add_picture(veri, width=Cm(14))
            if sekil.height > Cm(20):
                sekil.width, sekil.height = int(sekil.width * Cm(20) / sekil.height), Cm(20)
            if m[1]:
                orta(m[1])
            i += 1
        elif s.lstrip().startswith("|") and i + 1 < len(st) and re.match(r"\s*\|[\s:|-]+\|\s*$", st[i + 1]):
            satir = []
            while i < len(st) and st[i].lstrip().startswith("|"):
                satir.append([h.strip() for h in st[i].strip().strip("|").split("|")]); i += 1
            satir.pop(1)
            t = d.add_table(rows=0, cols=len(satir[0])); t.style = "Table Grid"
            for n, sat in enumerate(satir):
                for h, metin in zip(t.add_row().cells, sat):
                    p = h.paragraphs[0]; p.paragraph_format.line_spacing, p.paragraph_format.space_after = 1, Pt(2)
                    _satirici(p, f"**{metin}**" if n == 0 and metin and "**" not in metin else metin, atif)
            d.add_paragraph()
        elif m := re.match(r"\s*([-*•]|\d+[.)])\s+(.*)", s):
            p = d.add_paragraph(style="List Number" if m[1][0].isdigit() else "List Bullet"); _satirici(p, m[2], atif); i += 1
        elif s.lstrip().startswith(">"):
            p = govde(re.sub(r"^\s*>\s?", "", s)); p.paragraph_format.left_indent = p.paragraph_format.right_indent = Cm(1.25); i += 1
        else:
            p = [s.strip()]; i += 1
            while i < len(st) and st[i].strip() and not re.match(r"\s*(#{1,4}\s|[-*•]\s|\d+[.)]\s|>|\||!\[|-{3,}\s*$)", st[i]):
                p.append(st[i].strip()); i += 1
            govde(" ".join(p))
    if atif.sira:
        d.add_heading("Atıf yapılan kaynaklar" if elle else "References" if atif.dil == "en" else "Kaynakça", 1)
        d.element.body.insert_element_before(atif.kaynakca(), "w:sectPr")
    f = cikti_yolu(dosya_adi or baslik[:60], "docx")
    d.save(str(f))
    return f"Word belgesi oluşturuldu: {f}" + (f" ({atif.sayi} atıf, {len(atif.sira)} kaynak yazıldı. Atıflar tıklanabilir alanlardır: python-docx ile paragraph.text okununca görünmezler, bu bir eksik değildir.)" if atif.sira else " Belgede hiç atıf yok: metinde [@kimlik] işareti bulunamadı.") + (" Uyarı: içerikte elle yazılmış bir kaynakça başlığı da var; onu çıkarıp yeniden oluştur." if elle else "")
