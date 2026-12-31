"""Word makalesini izlenen değişiklik ve yorumlarla düzenler; hakem yanıt mektubu hazırlar. Kaynak dosya değişmez."""
from __future__ import annotations

import copy
import datetime as dt
import difflib
import re
from pathlib import Path

import docx
from docx.oxml.ns import qn
from docx.oxml.parser import OxmlElement
from docx.shared import Cm, Pt, RGBColor
from docx.text.paragraph import Paragraph
from docx.text.run import Run

from evren_sdk import cikti_yolu, girdi_yolu

YAZAR = "NogAi Studio"
W_SILME, W_EKLEME, W_R, W_T = qn("w:del"), qn("w:ins"), qn("w:r"), qn("w:t")
OZEL = {qn("w:tab"): "\t", qn("w:br"): "\n", qn("w:cr"): "\n", qn("w:noBreakHyphen"): "-"}


def _ac(dosya: str):
    f = girdi_yolu(dosya)
    if f.suffix.lower() != ".docx":
        raise ValueError("Yalnızca .docx dosyası düzenlenebilir. .doc dosyasını Word'de .docx olarak kaydedin.")
    return docx.Document(str(f)), f


def _paragraflar(d) -> list:
    """Gövdedeki ve tablolardaki paragraflar, belge sırasıyla. Numaralar bu sıradır."""
    return [p for p in d.element.body.iter(qn("w:p")) if not any(a.tag == qn("w:txbxContent") for a in p.iterancestors())]


def _silinmis(e) -> bool:
    for a in e.iterancestors():
        if a.tag == W_SILME or a.tag == qn("w:moveFrom"):
            return True
        if a.tag == qn("w:p"):
            return False
    return False


def _kosular(p) -> list:
    return [r for r in p.iter(W_R) if not _silinmis(r) and next(a for a in r.iterancestors() if a.tag == qn("w:p")) is p]


def _parca(c) -> str:
    return c.text or "" if c.tag == W_T else OZEL.get(c.tag, "")


def _metin(p) -> str:
    return "".join(_parca(c) for r in _kosular(p) for c in r)


def _stil(d, p) -> str:
    return Paragraph(p, d).style.name or ""


def _baslik_mi(ad: str) -> bool:
    return bool(re.match(r"(heading|başlık|title|konu başlığı)", ad, re.I))


def _sec(ps, n):
    n = int(n)
    if not 1 <= n <= len(ps):
        raise ValueError(f"{n} numaralı paragraf yok; belgede {len(ps)} paragraf var.")
    return ps[n - 1]


def makale_oku(dosya: str, bas: int = 1, son: int = 0, ara: str = "") -> str:
    """Paragrafları numaralarıyla, yorumları yerleriyle verir."""
    d, f = _ac(dosya)
    ps = _paragraflar(d)
    son = min(son or len(ps), len(ps))
    yer = {}
    for i, p in enumerate(ps, 1):
        for c in p.iter(qn("w:commentRangeStart"), qn("w:commentReference")):
            yer.setdefault(c.get(qn("w:id")), i)
    out, boy, kalan = [], 0, 0
    for i in range(max(1, bas), son + 1):
        t = _metin(ps[i - 1]).strip()
        if not t or (ara and ara.lower() not in t.lower()):
            continue
        s = _stil(d, ps[i - 1])
        satir = f"[{i}]{' (' + s + ')' if _baslik_mi(s) else ''} {t}"
        if boy + len(satir) > 30000:
            kalan = i
            break
        out.append(satir)
        boy += len(satir)
    y = [f"- [{yer.get(str(c.comment_id), '?')}] {c.author or 'Yorum'}: {' '.join(p.text for p in c.paragraphs)}" for c in d.comments]
    izli = sum(1 for _ in d.element.body.iter(W_SILME, W_EKLEME))
    return (f"{f.name}: {len(ps)} paragraf" + (f", {izli} izlenen değişiklik (metin, ekleneni içerir, silineni içermez)" if izli else "") + ".\n\n" + "\n".join(out)
            + (f"\n\n... Devamı için bas={kalan} ile çağırın." if kalan else "") + ("\n\nYorumlar:\n" + "\n".join(y) if y else ""))


# ---------------------------------------------------------------- izlenen değişiklik
class _Iz:
    def __init__(self, d, yazar):
        self.no = max([int(e.get(qn("w:id"))) for e in d.element.body.iter(W_SILME, W_EKLEME) if (e.get(qn("w:id")) or "").isdigit()], default=9000)
        self.yazar, self.zaman = yazar, dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def __call__(self, ad):
        self.no += 1
        e = OxmlElement(ad)
        e.set(qn("w:id"), str(self.no)); e.set(qn("w:author"), self.yazar); e.set(qn("w:date"), self.zaman)
        return e


def _ayir(p) -> list[tuple]:
    """Her koşuyu tek içerikli koşulara böler; [(koşu, metin)] döndürür."""
    out = []
    for r in _kosular(p):
        ic = [c for c in r if c.tag != qn("w:rPr")]
        if len(ic) > 1:
            rpr, onceki = r.find(qn("w:rPr")), r
            for c in ic[1:]:
                y = OxmlElement("w:r")
                if rpr is not None:
                    y.append(copy.deepcopy(rpr))
                y.append(c)
                onceki.addnext(y)
                onceki = y
        x = r
        for c in ic or [None]:
            out.append((x, _parca(c) if c is not None else ""))
            x = x.getnext()
    return out


def _bol(p, konum: int) -> None:
    """Metin konumunda koşu sınırı oluşturur."""
    n = 0
    for r, t in _ayir(p):
        if n < konum < n + len(t):
            y = copy.deepcopy(r)
            a, b = r.find(W_T), y.find(W_T)
            a.text, b.text = t[:konum - n], t[konum - n:]
            for z in (a, b):
                z.set(qn("xml:space"), "preserve")
            r.addnext(y)
            return
        n += len(t)


def _yeni_kosu(ornek, metin: str):
    r = OxmlElement("w:r")
    rpr = ornek.find(qn("w:rPr")) if ornek is not None else None
    if rpr is not None:
        r.append(copy.deepcopy(rpr))
    for i, s in enumerate(re.split(r"([\t\n])", metin)):
        if not s:
            continue
        e = OxmlElement({"\t": "w:tab", "\n": "w:br"}.get(s, "w:t"))
        if s not in "\t\n":
            e.text = s
            e.set(qn("xml:space"), "preserve")
        r.append(e)
    return r


def _degistir(p, a: int, b: int, yeni: str, iz: _Iz) -> list:
    """[a, b) aralığını silinmiş, yeni metni eklenmiş olarak işaretler; etkilenen koşuları döndürür."""
    for k in (a, b):
        _bol(p, k)
    n, sil, once = 0, [], None
    for r, t in _ayir(p):
        if t and a <= n and n + len(t) <= b:
            sil.append(r)
        elif n + len(t) <= a and (t or once is None):
            once = r
        n += len(t)
    dokunan = []
    for r in sil:
        for t in r.findall(W_T):
            y = OxmlElement("w:delText")
            y.text = t.text
            y.set(qn("xml:space"), "preserve")
            t.addnext(y); r.remove(t)
        w = iz("w:del")
        r.addprevious(w); w.append(r)
        dokunan.append(r)
    if yeni:
        ornek = sil[0] if sil else once
        r = _yeni_kosu(ornek, yeni)
        yer = sil[-1].getparent() if sil else once
        ust = yer.getparent() if yer is not None else p
        if ust.tag == W_EKLEME:           # zaten eklenmiş metnin içi: iç içe ekleme geçersizdir
            y = r
        else:
            y = iz("w:ins"); y.append(r)
        if yer is not None:
            yer.addnext(y)
        else:
            ppr = p.find(qn("w:pPr"))
            if ppr is not None: ppr.addnext(y)
            else: p.insert(0, y)
        dokunan.append(r)
    return dokunan


def _yorumla(d, kosular, metin, yazar):
    if kosular:
        # Silinen koşu da yorumun içinde kalsın diye aralık w:del / w:ins öğelerinin dışına konur.
        c = d.add_comment(Run(kosular[0], d), text=metin, author=yazar, initials="".join(x[0] for x in yazar.split())[:3])
        for ad, ucta in (("w:commentRangeStart", kosular[0]), ("w:commentRangeEnd", kosular[-1])):
            e = next(x for x in d.element.body.iter(qn(ad)) if x.get(qn("w:id")) == str(c.comment_id))
            hedef = ucta.getparent() if ucta.getparent().tag in (W_SILME, W_EKLEME) else ucta
            while hedef.getparent().tag in (W_SILME, W_EKLEME):
                hedef = hedef.getparent()
            if ad.endswith("Start"):
                hedef.addprevious(e)
            else:
                ref = next(x for x in d.element.body.iter(qn("w:commentReference")) if x.get(qn("w:id")) == str(c.comment_id)).getparent()
                hedef.addnext(e); e.addnext(ref)


def _bul(t: str, aranan: str, n) -> int:
    k = t.count(aranan)
    if k == 1:
        return t.index(aranan)
    raise ValueError(f"[{n}] '{aranan[:60]}' paragrafta {k} kez geçiyor; tam bir kez geçen, birebir bir bölüm verin." if k else f"[{n}] '{aranan[:60]}' paragrafta bulunamadı. Paragrafı makale_oku ile yeniden okuyun.")


def _kaydet(d, f: Path, ad: str) -> Path:
    h = cikti_yolu(ad or f"{f.stem}-duzeltilmis", "docx")
    d.save(str(h))
    return h


def makale_duzelt(dosya: str, duzeltmeler: list[dict], yazar: str = YAZAR, dosya_adi: str = "") -> str:
    """Düzeltmeleri Word'de kabul veya reddedilebilen izlenen değişiklik olarak işler."""
    d, f = _ac(dosya)
    ps, iz = _paragraflar(d), _Iz(d, yazar)
    tamam, sorun = 0, []
    son_eklenen: dict[int, object] = {}
    for x in duzeltmeler or []:
        n = x.get("paragraf")
        try:
            p = _sec(ps, n)
            neden, yeni, eski = x.get("neden") or "", x.get("yeni") or "", x.get("eski") or ""
            if x.get("yeni_paragraf"):
                y = OxmlElement("w:p")
                ppr = p.find(qn("w:pPr"))
                if ppr is not None:
                    y.append(copy.deepcopy(ppr))
                    for s in y[0].findall(qn("w:sectPr")):
                        y[0].remove(s)
                    if _baslik_mi(_stil(d, p)) and y[0].find(qn("w:pStyle")) is not None:
                        y[0].remove(y[0].find(qn("w:pStyle")))
                ppr = y.find(qn("w:pPr"))
                if ppr is None:
                    ppr = OxmlElement("w:pPr"); y.insert(0, ppr)
                rpr = ppr.find(qn("w:rPr"))
                if rpr is None:
                    rpr = OxmlElement("w:rPr"); ppr.append(rpr)
                rpr.insert(0, iz("w:ins"))
                k = _kosular(p)
                r = _yeni_kosu(None if _baslik_mi(_stil(d, p)) else (k[0] if k else None), yeni)
                w = iz("w:ins"); w.append(r); y.append(w)
                son_eklenen.get(int(n), p).addnext(y)
                son_eklenen[int(n)] = y
                dokunan = [r]
            else:
                t = _metin(p)
                if not eski and not yeni:
                    raise ValueError(f"[{n}] eski veya yeni alanı gerekli.")
                bas = _bul(t, eski, n) if eski else len(t)
                # Yalnızca değişen kelimeler işaretlenir; sondan başa gidildiği için konumlar kaymaz.
                a, b = re.findall(r"\s+|\w+|[^\w\s]", eski), re.findall(r"\s+|\w+|[^\w\s]", yeni)
                fark = [o for o in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if o[0] != "equal"]
                if sum(o[2] - o[1] for o in fark) > 0.6 * max(1, len(a)):
                    fark = [("replace", 0, len(a), 0, len(b))]
                dokunan = []
                for _, i1, i2, j1, j2 in reversed(fark):
                    k1 = bas + len("".join(a[:i1]))
                    dokunan = _degistir(p, k1, k1 + len("".join(a[i1:i2])), "".join(b[j1:j2]), iz) + dokunan
                if not dokunan:
                    raise ValueError(f"[{n}] eski ve yeni metin aynı.")
            if neden:
                _yorumla(d, dokunan, neden, yazar)
            tamam += 1
        except (ValueError, TypeError) as e:
            sorun.append(str(e))
    if not tamam:
        raise ValueError("Hiçbir düzeltme uygulanamadı:\n" + "\n".join(sorun))
    h = _kaydet(d, f, dosya_adi)
    return f"{tamam} düzeltme izlenen değişiklik olarak işlendi: {h}\nWord'de Gözden Geçir sekmesinden kabul veya reddedilebilir. Özgün dosya değişmedi." + ("\n\nUygulanamayanlar:\n" + "\n".join(sorun) if sorun else "")


def makale_yorum(dosya: str, yorumlar: list[dict], yazar: str = YAZAR, dosya_adi: str = "") -> str:
    """Metni değiştirmeden paragrafa veya içindeki bir bölüme yorum ekler."""
    d, f = _ac(dosya)
    ps, n = _paragraflar(d), 0
    for x in yorumlar or []:
        p = _sec(ps, x.get("paragraf"))
        if x.get("metin"):
            a = _bul(_metin(p), x["metin"], x["paragraf"])
            b = a + len(x["metin"])
            _bol(p, a); _bol(p, b)
            k, s = 0, []
            for r, t in _ayir(p):
                if t and a <= k and k + len(t) <= b:
                    s.append(r)
                k += len(t)
        else:
            s = _kosular(p)
        if not s:
            raise ValueError(f"[{x.get('paragraf')}] boş paragrafa yorum eklenemez.")
        _yorumla(d, s, x["yorum"], yazar)
        n += 1
    return f"{n} yorum eklendi: {_kaydet(d, f, dosya_adi or f.stem + '-yorumlu')}"


def degisiklikleri_sonuclandir(dosya: str, islem: str = "kabul", yorumlari_sil: bool = False, dosya_adi: str = "") -> str:
    """Bütün izlenen değişiklikleri kabul veya reddeder, temiz kopya kaydeder."""
    if islem not in ("kabul", "ret"):
        raise ValueError("islem kabul veya ret olmalı.")
    d, f = _ac(dosya)
    b, n = d.element.body, 0
    kalkan, acilan = (W_SILME, W_EKLEME) if islem == "kabul" else (W_EKLEME, W_SILME)
    kalkan_t, acilan_t = (qn("w:moveFrom"), qn("w:moveTo")) if islem == "kabul" else (qn("w:moveTo"), qn("w:moveFrom"))
    for p in list(b.iter(qn("w:p"))):                    # paragraf işaretinin kendisi eklenmiş veya silinmişse
        isr = p.find(f"{qn('w:pPr')}/{qn('w:rPr')}")
        if isr is None:
            continue
        k, a = isr.find(kalkan), isr.find(acilan)
        if a is not None:
            isr.remove(a); n += 1
        if k is not None:
            isr.remove(k); n += 1
            for e in list(p.iter(kalkan)):
                e.getparent().remove(e)
            s = p.getnext()
            kalan = [e for e in p if e.tag != qn("w:pPr")]
            if s is not None and s.tag == qn("w:p"):
                yer = 1 if s.find(qn("w:pPr")) is not None else 0
                for i, e in enumerate(kalan):
                    s.insert(yer + i, e)
                p.getparent().remove(p)
            elif not kalan and len(p.getparent().findall(qn("w:p"))) > 1:
                p.getparent().remove(p)
    for e in list(b.iter(kalkan, kalkan_t)):
        if e.getparent() is not None:
            e.getparent().remove(e); n += 1
    for e in list(b.iter(acilan, acilan_t)):
        for t in list(e.iter(qn("w:delText"))):
            y = OxmlElement("w:t"); y.text = t.text; y.set(qn("xml:space"), "preserve")
            t.addnext(y); t.getparent().remove(t)
        for c in list(e):
            e.addprevious(c)
        e.getparent().remove(e); n += 1
    for ad in ("w:rPrChange", "w:pPrChange", "w:sectPrChange", "w:tblPrChange", "w:tcPrChange", "w:trPrChange"):
        for e in list(b.iter(qn(ad))):
            if islem == "ret":
                eski, ust = e[0] if len(e) else None, e.getparent()
                if eski is not None:
                    ust.addnext(copy.deepcopy(eski)); ust.getparent().remove(ust)
            else:
                e.getparent().remove(e)
            n += 1
    for ad in ("w:moveFromRangeStart", "w:moveFromRangeEnd", "w:moveToRangeStart", "w:moveToRangeEnd"):
        for e in list(b.iter(qn(ad))):
            e.getparent().remove(e)
    if yorumlari_sil:
        for e in list(b.iter(qn("w:commentRangeStart"), qn("w:commentRangeEnd"))):
            e.getparent().remove(e)
        for e in list(b.iter(qn("w:commentReference"))):
            e.getparent().getparent().remove(e.getparent())
        for c in list(d.comments._comments_elm):
            d.comments._comments_elm.remove(c)
    if not n and not yorumlari_sil:
        return "Belgede izlenen değişiklik yok."
    return f"{n} değişiklik işareti {'kabul edildi' if islem == 'kabul' else 'reddedildi'}: {_kaydet(d, f, dosya_adi or f.stem + ('-temiz' if islem == 'kabul' else '-geri-alinmis'))}"


# ---------------------------------------------------------------- hakem yanıtı ve denetim
def _golge(h, renk):
    e = OxmlElement("w:shd")
    e.set(qn("w:val"), "clear"); e.set(qn("w:color"), "auto"); e.set(qn("w:fill"), renk)
    h._tc.get_or_add_tcPr().append(e)


def hakem_yaniti(yanitlar: list[dict], makale_basligi: str = "", dergi: str = "", makale_no: str = "", giris: str = "", kapanis: str = "", dil: str = "tr", dosya_adi: str = "") -> str:
    """Hakem yorumlarına madde madde yanıt mektubu (Word) hazırlar."""
    if not yanitlar:
        raise ValueError("En az bir hakem yorumu gerekli.")
    en = dil == "en"
    A = {"b": "Response to Reviewers", "g": "Dear Editor,\n\nWe thank the editor and the reviewers for their careful reading. Each comment is answered below; changes are marked in the revised manuscript.",
         "h": ["No.", "Reviewer comment", "Response", "Change in manuscript"], "e": "Not answered yet", "m": "Manuscript"} if en else {
         "b": "Hakem Yorumlarına Yanıtlar", "g": "Sayın Editör,\n\nEditöre ve hakemlere ayrıntılı değerlendirmeleri için teşekkür ederiz. Her yorum aşağıda yanıtlanmış, değişiklikler düzeltilmiş metinde işaretlenmiştir.",
         "h": ["No", "Hakem yorumu", "Yanıt", "Metindeki değişiklik"], "e": "Henüz yanıtlanmadı", "m": "Makale"}
    d = docx.Document()
    s = d.sections[0]
    s.page_width, s.page_height = Cm(29.7), Cm(21)
    s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Cm(2)
    d.styles["Normal"].font.name, d.styles["Normal"].font.size = "Calibri", Pt(10.5)
    d.add_heading(A["b"], 0)
    for t in (f"{A['m']}: {makale_basligi}" if makale_basligi else "", " | ".join(x for x in (dergi, makale_no) if x)):
        if t:
            d.add_paragraph(t)
    for t in (giris or A["g"]).split("\n\n"):
        d.add_paragraph(t)
    grup: dict[str, list] = {}
    for y in yanitlar:
        grup.setdefault(str(y.get("hakem") or ("Reviewer" if en else "Hakem")), []).append(y)
    eksik = 0
    for ad, l in grup.items():
        d.add_heading(ad, 1)
        t = d.add_table(1, 4, style="Table Grid")
        t.autofit = False
        gen = [Cm(1.2), Cm(8.5), Cm(9.5), Cm(6.5)]
        for h, b, g in zip(t.rows[0].cells, A["h"], gen):
            h.width = g; _golge(h, "E8EEF7")
            h.paragraphs[0].add_run(b).bold = True
        e = OxmlElement("w:tblHeader"); t.rows[0]._tr.get_or_add_trPr().append(e)
        for i, y in enumerate(l, 1):
            c = t.add_row().cells
            yer = str(y.get("yer") or "")
            for h, m, g in zip(c, (str(i), y.get("yorum") or "", y.get("yanit") or "", "\n".join(x for x in (str(y.get("degisiklik") or ""), f"({yer})" if yer else "") if x)), gen):
                h.width = g
                h.paragraphs[0].text = m
            c[1].paragraphs[0].runs and setattr(c[1].paragraphs[0].runs[0], "italic", True)
            if not (y.get("yanit") or "").strip():
                eksik += 1
                r = c[2].paragraphs[0].add_run(A["e"])
                r.bold, r.font.color.rgb = True, RGBColor(0xB4, 0x23, 0x18)
    if kapanis:
        d.add_paragraph()
        d.add_paragraph(kapanis)
    h = cikti_yolu(dosya_adi or ("response-to-reviewers" if en else "hakem-yanitlari"), "docx")
    d.save(str(h))
    return f"{len(yanitlar)} yorum için yanıt mektubu hazırlandı: {h}" + (f"\n{eksik} yorum henüz yanıtsız; belgede kırmızı işaretli." if eksik else "")


KAYNAKCA = re.compile(r"^\s*[\d.]*\s*(kaynakça|kaynaklar|references|bibliography|works cited)\s*$", re.I)


def makale_denetle(dosya: str) -> str:
    """Bölüm uzunlukları, şekil/tablo göndermeleri ve yazar-yıl atıflarının kaynakçayla uyumu."""
    d, _ = _ac(dosya)
    ps = [(i, _metin(p).strip(), _stil(d, p)) for i, p in enumerate(_paragraflar(d), 1)]
    kb = next((n for n, (_, t, _s) in enumerate(ps) if KAYNAKCA.match(t)), len(ps))
    govde, kaynak = [x for x in ps[:kb] if x[1]], [x for x in ps[kb + 1:] if len(x[1]) > 25 and not _baslik_mi(x[2])]
    bolum, ad = {}, "Başlıktan önce"
    for _, t, s in govde:
        if _baslik_mi(s):
            ad = t[:70]; bolum.setdefault(ad, 0)
        else:
            bolum[ad] = bolum.get(ad, 0) + len(re.findall(r"\w+", t))
    out = [f"Gövde {sum(bolum.values())} kelime, kaynakça {len(kaynak)} girdi.", "\n".join(f"- {a}: {n} kelime" for a, n in bolum.items())]
    sorun = []
    for tur, desen in (("Şekil", r"(?:Şekil|Figure|Fig\.)"), ("Tablo", r"(?:Tablo|Çizelge|Table)")):
        bas = {}
        for i, t, _ in govde:
            m = re.match(desen + r"\s*(\d+)\s*[.:\-–]?\s*\S", t, re.I)
            if m and len(t) < 400 and not re.match(desen + r"\s*\d+\s*['’](?:de|da|te|ta)\b", t, re.I):
                bas.setdefault(int(m[1]), i)
        gonder = {int(x) for i, t, _ in govde if i not in bas.values() for x in re.findall(desen + r"\s*(\d+)", t, re.I)}
        sorun += [f"[{i}] {tur} {n} metinde anılmıyor." for n, i in bas.items() if n not in gonder] + [f"{tur} {n} metinde anılıyor ama başlığı bulunamadı." for n in sorted(gonder - set(bas))]
        if bas and sorted(bas) != list(range(1, len(bas) + 1)):
            sorun.append(f"{tur} numaraları sıralı değil: {', '.join(map(str, sorted(bas)))}.")
    if kaynak:
        ilk = [(re.match(r"\s*(?:\[?\d+[\].]\s*)?([^\s,.(]+)", t), re.search(r"\b((?:19|20)\d{2})[a-z]?\b", t), t, i) for i, t, _ in kaynak]
        anahtar = {(m[1].casefold(), y[1]) for m, y, _, _ in ilk if m and y}
        tum = " ".join(t for _, t, _ in govde)
        atif = {(m[1].casefold(), m[2]) for m in re.finditer(r"([A-ZÇĞİÖŞÜ][\w'’\-]+)(?:\s+(?:ve|and|&)\s+[A-ZÇĞİÖŞÜ][\w'’\-]+|\s+(?:vd\.|et al\.|ve diğerleri))?,?\s*\(?((?:19|20)\d{2})[a-z]?\b", tum)}
        numarali = re.search(r"\[\d+(?:\s*[,–-]\s*\d+)*\]", tum)
        if atif and not numarali:
            sorun += [f"Metinde ({a.title()}, {y}) atfı var, kaynakçada bu soyad ve yıl bulunamadı." for a, y in sorted(atif - anahtar) if len(a) > 2]
            sorun += [f"[{i}] Kaynakçadaki girdi metinde anılmıyor görünüyor: {t[:90]}" for m, y, t, i in ilk if m and y and (m[1].casefold(), y[1]) not in atif]
        num = {int(x) for g in re.findall(r"\[(\d+(?:\s*[,–-]\s*\d+)*)\]", tum) for x in re.findall(r"\d+", g)}
        if num and max(num) > len(kaynak):
            sorun.append(f"Metinde [{max(num)}] numaralı atıf var, kaynakçada {len(kaynak)} girdi bulundu.")
    else:
        sorun.append("Kaynakça başlığı bulunamadı.")
    return "\n\n".join(out) + "\n\n" + ("Bakılması gerekenler (otomatik eşleştirme yanılabilir):\n" + "\n".join("- " + s for s in sorun[:80]) if sorun else "Şekil, tablo ve atıf eşleşmelerinde sorun bulunmadı.")


def ekran_makale(dosya: str) -> dict:
    """Makale ekranı: paragraflar, yorumlar ve izlenen değişiklik sayısı."""
    d, f = _ac(dosya)
    ps, yer = _paragraflar(d), {}
    for i, p in enumerate(ps, 1):
        for c in p.iter(qn("w:commentRangeStart"), qn("w:commentReference")):
            yer.setdefault(c.get(qn("w:id")), i)
    yorum: dict[int, list] = {}
    for c in d.comments:
        yorum.setdefault(yer.get(str(c.comment_id), 0), []).append([c.author or "", " ".join(p.text for p in c.paragraphs)])

    def parca(p):
        out: list[list] = []
        for r in p.iter(W_R):
            if next(a for a in r.iterancestors() if a.tag == qn("w:p")) is not p:
                continue
            sil = _silinmis(r)
            ek = not sil and any(a.tag == W_EKLEME for a in r.iterancestors())
            t = "".join(c.text or "" for c in r.iter(qn("w:delText"))) if sil else "".join(_parca(c) for c in r)
            k = "sil" if sil else "ek" if ek else ""
            if t and out and out[-1][0] == k:
                out[-1][1] += t
            elif t:
                out.append([k, t])
        return out
    return {"ad": f.name, "yol": str(f), "izli": sum(1 for _ in d.element.body.iter(W_SILME, W_EKLEME)),
            "paragraflar": [{"no": i, "baslik": _baslik_mi(_stil(d, p)), "parca": x, "yorum": yorum.get(i, [])} for i, p in enumerate(ps, 1) if (x := parca(p))][:3000]}
