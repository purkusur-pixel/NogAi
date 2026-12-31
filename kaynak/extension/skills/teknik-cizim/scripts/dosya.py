"""Üretilen çizimleri ve eldeki eski çizimleri tek bir Word/PDF çizim dosyasında toplar."""
from __future__ import annotations

import datetime
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from evren_sdk import cikti_klasoru, cikti_yolu, girdi_yolu

from cizim import UYARI, _s

RESIM = (".jpg", ".jpeg", ".png")
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
EN_COK = 200


def _cizimler(istenen: list) -> list[tuple[Path, dict]]:
    if istenen:
        yollar = []
        for a in istenen:
            k = girdi_yolu(a)
            k = k if k.is_dir() else k.parent
            y = sorted(k.glob("*.cizim.json"))
            if not y:
                raise FileNotFoundError(f"'{a}' klasöründe üretilmiş çizim yok.")
            yollar += y
    else:
        yollar = sorted(cikti_klasoru().glob("*/*.cizim.json"), key=lambda p: p.stat().st_mtime)
    return [(p, json.loads(p.read_text(encoding="utf-8"))) for p in yollar]


def _pdf_sayfalari(yol: Path):
    import pypdfium2
    belge = pypdfium2.PdfDocument(str(yol))
    try:
        for i in range(len(belge)):
            yield belge[i].render(scale=200 / 72).to_pil().convert("RGB")
    finally:
        belge.close()


def _kaynaklar(kok: Path) -> list[tuple[str, list[Path]]]:
    """Alt klasörlere göre gruplar; aynı içerikli dosyayı bir kez alır."""
    gruplar, gorulen = {}, set()
    for p in sorted(kok.rglob("*")):
        if not p.is_file() or p.name.startswith(("~$", ".")) or p.suffix.lower() not in (*RESIM, ".pdf"):
            continue
        oz = hashlib.md5(p.read_bytes()).hexdigest()
        if oz in gorulen:
            continue
        gorulen.add(oz)
        g = p.relative_to(kok)
        gruplar.setdefault(g.parts[0] if len(g.parts) > 1 else "", []).append(p)
    return [(ad, sorted(l, key=lambda p: (p.suffix.lower() == ".pdf", p.name.lower()))) for ad, l in gruplar.items()]


def _pdf_yap(docx: Path) -> Path | None:
    hedef = docx.with_suffix(".pdf")
    if os.name == "nt":
        betik = ("$ErrorActionPreference='Stop';$w=New-Object -ComObject Word.Application;$w.Visible=$false;$w.DisplayAlerts=0;"
                 "try{$d=$w.Documents.Open($env:EVREN_DOCX,$false,$true);$d.ExportAsFixedFormat($env:EVREN_PDF,17);$d.Close($false)}finally{$w.Quit()}")
        try:
            subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", betik], timeout=300, capture_output=True,
                           env={**os.environ, "EVREN_DOCX": str(docx), "EVREN_PDF": str(hedef)}, creationflags=0x08000000)
        except (OSError, subprocess.TimeoutExpired):
            pass
        if hedef.exists():
            return hedef
    for s in (shutil.which("soffice"), shutil.which("libreoffice"), r"C:\Program Files\LibreOffice\program\soffice.exe",
              "/Applications/LibreOffice.app/Contents/MacOS/soffice"):
        if s and os.path.exists(s):
            try:
                subprocess.run([s, "--headless", "--convert-to", "pdf", "--outdir", str(docx.parent), str(docx)], timeout=300, capture_output=True)
            except (OSError, subprocess.TimeoutExpired):
                pass
            if hedef.exists():
                return hedef
    return None


def cizim_dosyasi_olustur(baslik: str, alt_baslik: str = "", aciklama: str = "", cizimler: list | None = None,
                          kaynak_klasor: str = "", aciklamalar: dict | None = None, dosya_adi: str = "") -> str:
    from docx import Document
    from docx.enum.section import WD_ORIENT, WD_SECTION
    from docx.enum.text import WD_ALIGN_PARAGRAPH as Hz
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor
    from PIL import Image

    lacivert, gri, kirmizi = RGBColor(0x1F, 0x3A, 0x5F), RGBColor(0x59, 0x59, 0x59), RGBColor(0xB0, 0, 0x20)
    aciklamalar = json.loads(aciklamalar) if isinstance(aciklamalar, str) else aciklamalar or {}
    liste = _cizimler(cizimler or [])
    kaynak = _kaynaklar(girdi_yolu(kaynak_klasor)) if kaynak_klasor else []
    if not liste and not kaynak:
        raise ValueError("Toplanacak çizim yok. Önce cizim_calistir ile çizim üretin veya kaynak_klasor verin.")

    d = Document()
    for ad, b in (("Normal", 11), ("Heading 1", 18), ("Heading 2", 14)):
        st = d.styles[ad]
        st.font.name, st.font.size = "Calibri", Pt(b)
        f = st.element.get_or_add_rPr().get_or_add_rFonts()
        for t in list(f.attrib):
            if "Theme" in t:
                del f.attrib[t]
        for t in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            f.set(qn(t), "Calibri")
        if ad != "Normal":
            st.font.color.rgb, st.font.bold = lacivert, True
    d.core_properties.title = baslik

    def bolum_ayar(s, yatay):
        s.orientation = WD_ORIENT.LANDSCAPE if yatay else WD_ORIENT.PORTRAIT
        s.page_width, s.page_height = (Cm(29.7), Cm(21)) if yatay else (Cm(21), Cm(29.7))
        s.left_margin = s.right_margin = Cm(2)
        s.top_margin = s.bottom_margin = Cm(1.6)

    def yaz(metin, boy=11, renk=None, kalin=False, orta=False, egik=False):
        p = d.add_paragraph()
        r = p.add_run(metin)
        r.font.size, r.bold, r.italic = Pt(boy), kalin, egik
        if renk:
            r.font.color.rgb = renk
        if orta:
            p.alignment = Hz.CENTER
        p.paragraph_format.space_after = Pt(6)
        return p

    sekil = [0]

    def resim(im, alt, en, boy):
        im = im if isinstance(im, Image.Image) else Image.open(im)
        im = im.convert("RGB")
        im.thumbnail((2600, 2600), Image.LANCZOS)
        akis = io.BytesIO()
        cizgisel = len(im.getcolors(1 << 24) or [0] * 5000) < 1500
        im.save(akis, "PNG") if cizgisel else im.save(akis, "JPEG", quality=88)
        akis.seek(0)
        p = d.add_paragraph()
        p.alignment = Hz.CENTER
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_after = Pt(2)
        w, h = im.size
        p.add_run().add_picture(akis, **({"width": Cm(en)} if w / h > en / boy else {"height": Cm(boy)}))
        sekil[0] += 1
        yaz(f"Şekil {sekil[0]}. {alt}", 9, gri, orta=True, egik=True)

    def tablo(basliklar, satirlar):
        t = d.add_table(rows=1, cols=len(basliklar))
        t.style = "Table Grid"
        for i, b in enumerate(basliklar):
            h = t.rows[0].cells[i]
            h.text = ""
            r = h.paragraphs[0].add_run(b)
            r.bold, r.font.size, r.font.color.rgb = True, Pt(9.5), RGBColor(255, 255, 255)
            g = OxmlElement("w:shd")
            for k, v in (("val", "clear"), ("color", "auto"), ("fill", "1F3A5F")):
                g.set(qn("w:" + k), v)
            h._tc.get_or_add_tcPr().append(g)
        for s in satirlar:
            for h, v in zip(t.add_row().cells, s):
                h.text = ""
                h.paragraphs[0].add_run(str(v)).font.size = Pt(9.5)
        d.add_paragraph().paragraph_format.space_after = Pt(2)

    s0 = d.sections[0]
    bolum_ayar(s0, False)
    s0.different_first_page_header_footer = True
    p = s0.footer.paragraphs[0]
    p.alignment = Hz.CENTER
    r = p.add_run(f"{baslik}  |  Taslak, üretimden önce mühendis kontrolü gerekir  |  Sayfa ")
    r.font.size = Pt(8.5)
    alan = OxmlElement("w:fldSimple")
    alan.set(qn("w:instr"), "PAGE")
    p._p.append(alan)

    # kapak
    for _ in range(3):
        d.add_paragraph()
    yaz(baslik, 30, lacivert, True, True)
    if alt_baslik:
        yaz(alt_baslik, 14, gri, orta=True)
    onizleme = next((y for p, _ in liste if (y := p.with_name(p.name.replace(".cizim.json", "-onizleme.png"))).exists()), None)
    if onizleme:
        im = Image.open(onizleme)
        q = d.add_paragraph()
        q.alignment = Hz.CENTER
        q.add_run().add_picture(str(onizleme), **({"width": Cm(12)} if im.width > im.height else {"height": Cm(11)}))
    adet = sum(len(l) for _, l in kaynak)
    yaz(f"{len(liste)} üretilen çizim" + (f", {adet} eski çizim ve görsel" if adet else ""), 10.5, gri, orta=True)
    bugun = datetime.date.today()
    yaz(f"{AYLAR[bugun.month - 1]} {bugun.year}", 10.5, gri, orta=True)
    yaz(UYARI, 11, kirmizi, True, True)

    d.add_page_break()
    if aciklama:
        d.add_heading("Genel bilgi", 1)
        for x in aciklama.split("\n"):
            if x.strip():
                yaz(x.strip())
    no = 0
    if liste:
        d.add_heading("Üretilen parçalar", 1)
        tablo(["Çizim", "Parça", "Adet", "Malzeme", "Dış boyut (mm)"],
              [[s["bilgi"].get("resim_no") or s["ad"], q["ad"], q["adet"], q["malzeme"] or "belirtilmedi", " x ".join(_s(b) for b in q["boyut_mm"])] for _, s in liste for q in s["parcalar"]])
        vs = [[s["bilgi"].get("resim_no") or s["ad"], a, f"{_s(q['deger'], 3)} {q['birim']}", q["aciklama"]] for _, s in liste for a, q in s["parametreler"].items() if q["varsayim"]]
        if vs:
            d.add_heading("Onay bekleyen varsayılan ölçüler", 2)
            tablo(["Çizim", "Ölçü", "Değer", "Açıklama"], vs)
        ek = [[s["bilgi"].get("resim_no") or s["ad"], e] for _, s in liste for e in s["eksikler"]]
        if ek:
            d.add_heading("Verilmeyen ve çizilmeyen bilgiler", 2)
            tablo(["Çizim", "Eksik bilgi"], ek)
        for yol, s in liste:
            no += 1
            b = d.add_section(WD_SECTION.NEW_PAGE)
            bolum_ayar(b, True)
            b.different_first_page_header_footer = False
            ad = s["bilgi"].get("baslik") or s["ad"]
            d.add_heading(f"{no}. {ad}", 1)
            kok = yol.name.replace(".cizim.json", "")
            hatali = sum(k["durum"] == "hata" for k in s["kontroller"])
            if hatali:
                yaz(f"Bu çizimde {hatali} denetim hatalı; ayrıntı {kok}-rapor.md dosyasında.", 11, kirmizi, True)
            resim(yol.with_name(kok + "-resim.png"), f"{ad}, teknik resim (asıl ölçekli hâli: {kok}.pdf)", 25.5, 14)
    n = 0
    for grup, dosyalar in kaynak:
        ilk = True
        for y in dosyalar:
            if n >= EN_COK:
                break
            alt = aciklamalar.get(y.name) or re.sub(r"[_]+", " ", y.stem)
            for im in (_pdf_sayfalari(y) if y.suffix.lower() == ".pdf" else [y]):
                n += 1
                if ilk:
                    b = d.add_section(WD_SECTION.NEW_PAGE)
                    bolum_ayar(b, True)
                    b.different_first_page_header_footer = False
                    no += 1
                    d.add_heading(f"{no}. {(grup[:1].upper() + grup[1:]) if grup else 'Eski çizimler ve görseller'}", 1)
                    ilk = False
                resim(im, alt, 25.5, 13.5)
    docx = cikti_yolu(dosya_adi or f"{baslik} çizim dosyası", "docx")
    d.save(str(docx))
    pdf = _pdf_yap(docx)
    return (f"Çizim dosyası hazır: {docx}\n" + (f"PDF: {pdf}" if pdf else "PDF yapılamadı: Microsoft Word veya LibreOffice gerekli. Word dosyası tamdır.")
            + (f"\nYalnızca ilk {EN_COK} görsel alındı." if n >= EN_COK else "") + f"\n{UYARI}")
