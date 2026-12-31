"""PDF araçlarının ortak parçaları: dosya açma, sayfa aralığı, yazı tipi, harf konumları."""
from __future__ import annotations

import ctypes
import io
import os
import re
import shutil
from pathlib import Path

import pikepdf

from evren_sdk import ayar, cikti_klasoru, cikti_yolu, girdi_yolu

MM = 72 / 25.4


# ---------- açma ve kaydetme ----------

def parola_sec(parola: str = "") -> str:
    return str(parola or ayar("PDF_PAROLA", " ")).strip()


def pdf_ac(dosya, parola: str = "", amac: str = "degistir") -> pikepdf.Pdf:
    """PDF'i bellekten açar. Parola yalnızca kullanıcının verdiğidir; tahmin edilmez.

    amac: "oku" kısıtlamaya bakmaz; "cikar" metin/görsel almaya, "degistir" yeni kopya üretmeye izin ister.
    """
    yol = girdi_yolu(dosya)
    veri = yol.read_bytes()
    if b"%PDF" not in veri[:2048]:
        raise ValueError(f"{yol.name} bir PDF değil.")
    parola, kullanilan = parola_sec(parola), ""
    try:
        pdf = pikepdf.open(io.BytesIO(veri))
    except pikepdf.PasswordError:
        if not parola:
            raise ValueError(f"{yol.name} parolalı. Parolayı kullanıcıdan isteyin.") from None
        pdf = _parolayla(veri, parola, yol)
        kullanilan = parola
    except pikepdf.PdfError as e:
        raise ValueError(f"{yol.name} açılamadı, dosya bozuk olabilir. pdf_onar aracını deneyin. ({e})") from None
    if pdf.is_encrypted and not kullanilan and parola:
        # Parolasız açılan ama kısıtlanmış belge: verilen parola sahip parolası olabilir.
        try:
            pdf = _parolayla(veri, parola, yol)
        except ValueError:
            pass
    if pdf.is_encrypted and not pdf.owner_password_matched and amac != "oku":
        izin = pdf.allow
        if not (izin.extract if amac == "cikar" else all(izin)):
            raise ValueError(f"{yol.name} sahibi tarafından kısıtlanmış. Bu işlem için sahip (izin) parolası gerekiyor.")
    return pdf


def _parolayla(veri, parola, yol):
    try:
        return pikepdf.open(io.BytesIO(veri), password=parola)
    except pikepdf.PasswordError:
        raise ValueError(f"{yol.name} için verilen parola yanlış.") from None


def baytlar(pdf: pikepdf.Pdf, **k) -> bytes:
    b = io.BytesIO()
    pdf.save(b, **{"object_stream_mode": pikepdf.ObjectStreamMode.generate, "encryption": False, **k})
    return b.getvalue()


def pdfium(pdf: pikepdf.Pdf):
    """Aynı belgeyi metin ve görüntü için PDFium ile açar."""
    import pypdfium2

    d = pypdfium2.PdfDocument(baytlar(pdf))
    if "/AcroForm" in pdf.Root:
        d.init_forms()
    return d


def kaydet(pdf: pikepdf.Pdf, ad: str, **k) -> Path:
    hedef = cikti_yolu(ad, "pdf")
    yaz(hedef, baytlar(pdf, **k))
    return hedef


def yaz(hedef: Path, veri: bytes) -> None:
    with open(hedef, "xb") as f:      # var olan dosyanın üzerine yazılmaz
        f.write(veri)


def yeni_klasor(ad: str) -> Path:
    ad = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", ad).strip(" .") or "sayfalar"
    k, n = cikti_klasoru() / ad, 2
    while k.exists():
        k = cikti_klasoru() / f"{ad}-{n}"
        n += 1
    k.mkdir(parents=True)
    return k


def ad_sec(dosya_adi, dosya, ek) -> str:
    return dosya_adi or f"{Path(str(dosya)).stem}-{ek}"


def boyut(b: int) -> str:
    return f"{b / 1048576:.1f} MB" if b >= 1048576 else f"{max(1, round(b / 1024))} KB"


# ---------- sayfa aralığı ----------

def araliklar(metin, toplam: int) -> list[list[int]]:
    """'1-3, 5, 8-' -> [[0,1,2],[4],[7,...]]. '5-1' ters sıra, 'son' son sayfa, 'tek'/'cift' de olur."""
    out = []
    for p in re.split(r"[,;]+", str(metin)):
        p = p.strip().lower().replace("–", "-")
        if not p:
            continue
        p = re.sub(r"\bson\b", str(toplam), p)
        if p in ("hepsi", "tümü", "tumu", "tüm"):
            out.append(list(range(toplam)))
            continue
        if p in ("tek", "çift", "cift"):
            out.append(list(range(0 if p == "tek" else 1, toplam, 2)))
            continue
        m = re.fullmatch(r"(\d*)\s*-\s*(\d*)", p)
        if m and (m[1] or m[2]):
            a, b = int(m[1] or 1), int(m[2] or toplam)
        elif p.isdigit():
            a = b = int(p)
        else:
            raise ValueError(f'"{p}" anlaşılamadı. Örnek: 1-3, 5, 8-')
        if min(a, b) < 1 or max(a, b) > toplam:
            raise ValueError(f'"{p}" geçersiz; belgede {toplam} sayfa var.')
        out.append([i - 1 for i in (range(a, b + 1) if a <= b else range(a, b - 1, -1))])
    return out


def sayfa_sec(metin, toplam: int) -> list[int]:
    """Sıralı ve tekrarsız sayfa dizinleri. Boş metin bütün sayfalar demektir."""
    if not str(metin or "").strip():
        return list(range(toplam))
    return sorted({i for g in araliklar(metin, toplam) for i in g})


def kisa(sayfalar) -> str:
    """[0,1,2,6] -> '1-3, 7'"""
    out, s = [], sorted(set(sayfalar))
    for i in s:
        if out and out[-1][1] == i - 1:
            out[-1][1] = i
        else:
            out.append([i, i])
    return ", ".join(f"{a + 1}" if a == b else f"{a + 1}-{b + 1}" for a, b in out)


# ---------- sayfa silme (içerik dosyada kalmadan) ----------

def bosalt(pdf, sayfa_nesneleri) -> None:
    """Belgeden çıkan sayfanın içeriğini siler. Bir bağlantı eski sayfayı göstermeye devam etse de metni dosyada kalmaz."""
    if not sayfa_nesneleri:
        return
    form_buda(pdf, sayfa_nesneleri)
    for s in sayfa_nesneleri:
        for k in list(s.keys()):
            if k != "/Type":
                del s[k]
    # Yapı ağacı silinen sayfanın metnini (ActualText, Alt) taşıyabilir.
    for k in ("/StructTreeRoot", "/MarkInfo", "/Threads"):
        if k in pdf.Root:
            del pdf.Root[k]


def form_buda(pdf, sayfa_nesneleri) -> int:
    """Verilen sayfalardaki form alanlarını alan ağacından çıkarır."""
    if "/AcroForm" not in pdf.Root:
        return 0
    giden = set()
    for s in sayfa_nesneleri:
        for a in s.get("/Annots", []) or []:
            if isinstance(a, pikepdf.Dictionary) and a.get("/Subtype") == "/Widget":
                giden.add(a.objgen)
    giden.discard((0, 0))
    if not giden:
        return 0
    say = 0

    def buda(dizi, derin=0):
        nonlocal say
        kalan = []
        for f in dizi:
            if f.objgen in giden:
                say += 1
                continue
            cocuk = f.get("/Kids")
            if cocuk is not None and derin < 40:
                yeni = buda(cocuk, derin + 1)
                if len(yeni) != len(cocuk):
                    if not yeni:
                        continue
                    f["/Kids"] = pikepdf.Array(yeni)
            kalan.append(f)
        return kalan

    form = pdf.Root.AcroForm
    form["/Fields"] = pikepdf.Array(buda(form.get("/Fields", pikepdf.Array())))
    for k in ("/XFA", "/CO"):
        if k in form:
            del form[k]
    return say


def yer_imleri(pdf) -> list[tuple[str, int, int]]:
    """[(başlık, sayfa dizini veya -1, düzey)]"""
    sira = {s.obj.objgen: i for i, s in enumerate(pdf.pages)}
    out = []

    def gez(ogeler, d):
        for o in ogeler:
            out.append((str(o.title), _hedef_sayfa(pdf, o, sira), d))
            if d < 20:
                gez(o.children, d + 1)

    if "/Outlines" in pdf.Root:
        try:
            with pdf.open_outline() as ol:
                gez(ol.root, 0)
        except Exception:  # noqa: BLE001 - bozuk yer imi ağacı işlemi durdurmasın
            pass
    return out


def _hedef_sayfa(pdf, o, sira) -> int:
    h = o.destination
    if h is None and o.action is not None and o.action.get("/S") == "/GoTo":
        h = o.action.get("/D")
    for _ in range(3):
        if isinstance(h, pikepdf.Dictionary):
            h = h.get("/D")
        elif isinstance(h, (pikepdf.String, pikepdf.Name, str)):
            h = _adli(pdf, h)
        else:
            break
    try:
        if isinstance(h, pikepdf.Array) and len(h):
            return sira.get(h[0].objgen, -1)
    except AttributeError:
        pass
    return -1


def _adli(pdf, ad):
    eski = pdf.Root.get("/Dests")
    if eski is not None and str(ad) in eski:
        return eski[str(ad)]
    agac = pdf.Root.get("/Names", pikepdf.Dictionary()).get("/Dests")
    if agac is None:
        return None
    try:
        return pikepdf.NameTree(agac).get(str(ad))
    except Exception:  # noqa: BLE001
        return None


def yer_imi_yaz(pdf, liste) -> None:
    """[(başlık, sayfa dizini, düzey)] listesinden yer imi ağacı kurar; hedefsizleri atar."""
    if "/Outlines" in pdf.Root:
        del pdf.Root["/Outlines"]
    liste = [x for x in liste if 0 <= x[1] < len(pdf.pages)]
    if not liste:
        return
    with pdf.open_outline() as ol:
        yigin = []
        for baslik, s, d in liste:
            o = pikepdf.OutlineItem(baslik, s)
            while yigin and yigin[-1][0] >= d:
                yigin.pop()
            (yigin[-1][1].children if yigin else ol.root).append(o)
            yigin.append((d, o))


def sayfa_birak(pdf, kalan: list[int]) -> None:
    """Belgede yalnızca `kalan` sayfalarını, verilen sırayla bırakır."""
    nesneler = [s.obj for s in pdf.pages]
    imler = yer_imleri(pdf)
    if kalan != list(range(len(nesneler))):
        yeni = {eski: i for i, eski in enumerate(kalan)}
        while len(pdf.pages):
            del pdf.pages[-1]
        for i in kalan:
            pdf.pages.append(pikepdf.Page(nesneler[i]))
        bosalt(pdf, [n for i, n in enumerate(nesneler) if i not in yeni])
        if imler:
            yer_imi_yaz(pdf, [(b, yeni.get(s, -1), d) for b, s, d in imler])
        if "/PageLabels" in pdf.Root:
            del pdf.Root["/PageLabels"]


# ---------- yazı tipi ----------

_AILE = ""


def yazi_tipi() -> str:
    """Türkçe harfleri içeren bir yazı tipi ailesini reportlab'a tanıtır ve adını döndürür."""
    global _AILE
    if _AILE:
        return _AILE
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    win = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    dj, mac = Path("/usr/share/fonts/truetype/dejavu"), Path("/System/Library/Fonts/Supplemental")
    for ad, k, ds in [
        ("Arial", win, ("arial.ttf", "arialbd.ttf", "ariali.ttf", "arialbi.ttf")),
        ("Segoe", win, ("segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf", "segoeuiz.ttf")),
        ("DejaVu", dj, ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans-Oblique.ttf", "DejaVuSans-BoldOblique.ttf")),
        ("MacArial", mac, ("Arial.ttf", "Arial Bold.ttf", "Arial Italic.ttf", "Arial Bold Italic.ttf")),
    ]:
        if not (k / ds[0]).exists():
            continue
        for ek, d in zip(("", "-B", "-I", "-BI"), ds):
            pdfmetrics.registerFont(TTFont(ad + ek, str(k / d if (k / d).exists() else k / ds[0])))
        pdfmetrics.registerFontFamily(ad, normal=ad, bold=ad + "-B", italic=ad + "-I", boldItalic=ad + "-BI")
        _AILE = ad
        return ad
    raise RuntimeError("Türkçe karakter içeren bir yazı tipi bulunamadı (Arial, Segoe UI veya DejaVu Sans).")


# ---------- harfler (görünen sayfa düzeninde, sol üst köşe 0,0) ----------

class Harf:
    __slots__ = ("ch", "x0", "y0", "x1", "y1", "ox", "taban", "punto", "font", "kalin", "italik", "renk", "aci", "gizli", "sira", "ara")

    def __init__(self, *d):
        for k, v in zip(self.__slots__, d):
            setattr(self, k, v)


class Sayfa:
    """PDFium sayfası ve görünen düzene çevirme. Ölçüler punto (1/72 inç)."""

    def __init__(self, belge, no: int):
        self.belge, self.no, self.s = belge, no, belge[no]
        self.en, self.boy = self.s.get_size()
        self.don = self.s.get_rotation()
        l, b, r, t = self.s.get_bbox() if hasattr(self.s, "get_bbox") else self.s.get_cropbox()
        self.kutu = (min(l, r), min(b, t), max(l, r), max(b, t))
        self._h = None

    def nokta(self, x, y):
        l, b, r, t = self.kutu
        return {0: (x - l, t - y), 90: (y - b, x - l), 180: (r - x, y - b), 270: (t - y, r - x)}[self.don]

    def dik(self, l, b, r, t):
        (x0, y0), (x1, y1) = self.nokta(l, b), self.nokta(r, t)
        return min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)

    def goruntu(self, dpi=150):
        return self.s.render(scale=dpi / 72).to_pil().convert("RGB")

    def harfler(self) -> list[Harf]:
        if self._h is None:
            self._h = _harf_oku(self)
        return self._h


def font_coz(ad: str) -> tuple[str, bool, bool]:
    """'ABCDEF+TimesNewRomanPS-BoldMT' -> ('Times New Roman', True, False)"""
    ad = re.sub(r"^[A-Z]{6}\+", "", ad or "")
    kucuk = ad.lower()
    kalin, italik = bool(re.search(r"bold|black|heavy|demi", kucuk)), bool(re.search(r"italic|oblique", kucuk))
    aile = re.split(r"[-,]", ad)[0]
    aile = re.sub(r"(PSMT|PS|MT)$", "", aile)
    aile = re.sub(r"(Bold|Italic|Oblique|Regular|Semibold|Light|Black|Medium|Thin|Condensed)+$", "", aile, flags=re.I) or aile
    aile = re.sub(r"([a-z])([A-Z])", r"\1 \2", aile).replace("Deja Vu", "DejaVu").strip()
    # TeX yazı tipleri Word'de bulunmaz.
    if re.match(r"^(CM|SF|LM)[A-Z]*\d|^(LMRoman|Nimbus ?Rom|Times|Tex ?Gyre ?Termes)", aile, re.I):
        aile = "Times New Roman"
    elif re.match(r"^(Helvetica|Nimbus ?San|Arial)", aile, re.I):
        aile = "Arial"
    return aile or "Calibri", kalin, italik


_BILINEN = {"Arial", "Arial Narrow", "Calibri", "Cambria", "Cambria Math", "Candara", "Comic Sans", "Consolas", "Constantia", "Corbel", "Courier New",
            "Garamond", "Georgia", "Palatino Linotype", "Segoe UI", "Tahoma", "Times New Roman", "Trebuchet", "Verdana", "Book Antiqua",
            "Bookman Old Style", "Century Gothic", "Franklin Gothic", "Aptos"}
_ESLER = {"DejaVu Sans": "Verdana", "Liberation Serif": "Times New Roman", "Liberation Sans": "Arial", "Liberation Mono": "Courier New",
          "Carlito": "Calibri", "Caladea": "Cambria", "Segoe": "Segoe UI", "Courier": "Courier New", "Palatino": "Palatino Linotype", "Aptos Display": "Aptos"}


def _yerine(aile: str, bayrak: int) -> str:
    """Windows'ta bulunmayan yazı tipinin yerine genişliği yakın olanı seçer."""
    if aile in _BILINEN:
        return aile
    if aile in _ESLER:
        return _ESLER[aile]
    return "Courier New" if bayrak & 1 else "Times New Roman" if bayrak & 2 or "Serif" in aile or "Roman" in aile else "Arial"


def _harf_oku(sf: Sayfa) -> list[Harf]:
    import math

    import pypdfium2.raw as r

    tp = sf.s.get_textpage()
    n = tp.count_chars()
    kutu, d = r.FS_RECTF(), ctypes.c_double
    ox, oy, m = d(), d(), r.FS_MATRIX()
    R, G, B, A = (ctypes.c_uint() for _ in range(4))
    bayrak, tampon = ctypes.c_int(), ctypes.create_string_buffer(256)
    fontlar, nesneler, out, ara = {}, {}, [], False
    for i in range(n):
        kod = r.FPDFText_GetUnicode(tp, i)
        if kod in (0, 0xFFFE, 0xFFFF) or 0xDC00 <= kod < 0xE000:
            continue
        if 0xD800 <= kod < 0xDC00:
            alt = r.FPDFText_GetUnicode(tp, i + 1)
            kod = 0x10000 + ((kod - 0xD800) << 10) + (alt - 0xDC00) if 0xDC00 <= alt < 0xE000 else 0xFFFD
        ch = chr(kod)
        if kod == 2:       # PDFium'un satır sonu tiresi işareti
            ch = "-"
        if ch in "\r\n" or r.FPDFText_IsGenerated(tp, i) == 1:
            ara = True      # PDFium burada kelime arası görüyor
            continue
        if not r.FPDFText_GetLooseCharBox(tp, i, kutu):
            continue
        x0, y0, x1, y1 = sf.dik(kutu.left, kutu.bottom, kutu.right, kutu.top)
        r.FPDFText_GetCharOrigin(tp, i, ox, oy)
        px, py = sf.nokta(ox.value, oy.value)
        nes = r.FPDFText_GetTextObject(tp, i)
        ch = {"\uf0b7": "•", "\uf0a7": "▪", "\uf0d8": "➢", "\uf0fc": "✓"}.get(ch, ch)     # Symbol/Wingdings maddeleri
        adr = ctypes.cast(nes, ctypes.c_void_p).value if nes else 0
        if adr not in nesneler:
            r.FPDFText_GetMatrix(tp, i, m)
            olcek = math.hypot(m.c, m.d) or 1
            aci = (math.degrees(math.atan2(m.b, m.a)) - sf.don) % 360
            r.FPDFText_GetFontInfo(tp, i, tampon, 256, bayrak)
            ham = tampon.value.decode("utf-8", "replace")
            if ham not in fontlar:
                fontlar[ham] = font_coz(ham)
            f = (_yerine(fontlar[ham][0], bayrak.value), *fontlar[ham][1:])
            kalin = f[1] or bool(bayrak.value & (1 << 18)) or (r.FPDFText_GetFontWeight(tp, i) or 0) >= 650
            renk = "000000"
            if r.FPDFText_GetFillColor(tp, i, R, G, B, A):
                renk = f"{R.value:02X}{G.value:02X}{B.value:02X}"
            kip = r.FPDFTextObj_GetTextRenderMode(nes) if nes else 0
            punto = r.FPDFText_GetFontSize(tp, i) * olcek
            nesneler[adr] = (punto or (y1 - y0), f[0], kalin, f[2] or bool(bayrak.value & 64), renk, aci, kip in (3, 7))
        out.append(Harf(ch, x0, y0, x1, y1, px, py, *nesneler[adr], i, ara))
        ara = False
    tp.close()
    return out


def ara_mi(once: Harf, h: Harf) -> bool:
    """İki komşu harf arasında, dosyada boşluk harfi olmasa da kelime arası var mı?"""
    fark, p = h.x0 - once.x1, max(h.punto, once.punto)
    return fark > 0.17 * p or (h.ara and h.sira > once.sira and fark > -0.1 * p)


def yatay(h: Harf) -> bool:
    return h.aci < 12 or h.aci > 348


# ---------- satırlar ----------

class Satir:
    __slots__ = ("hs", "x0", "x1", "y0", "y1", "taban", "punto")

    def __init__(self, hs):
        self.hs = hs
        dolu = [h for h in hs if not h.ch.isspace()] or hs
        self.x0, self.x1 = min(h.x0 for h in dolu), max(h.x1 for h in dolu)
        self.y0, self.y1 = min(h.y0 for h in dolu), max(h.y1 for h in dolu)
        say = {}
        for h in dolu:
            k = (round(h.punto * 2) / 2, round(h.taban, 1))
            say[k] = say.get(k, 0) + 1
        (self.punto, self.taban) = max(say, key=lambda k: (say[k], k[0]))

    def parcalar(self):
        """[(metin, harf biçimi, üst/alt simge kayması)] aynı biçimli ardışık harfler."""
        out, once = [], None
        for h in self.hs:
            kay = self.taban - h.taban
            simge = 0 if abs(kay) < self.punto * 0.12 or h.punto > self.punto * 0.92 else (1 if kay > 0 else -1)
            bicim = (h.font, round(h.punto * 2) / 2, h.kalin, h.italik, h.renk, simge)
            ch = " " if h.ch.isspace() or h.ch == "\u00a0" else h.ch
            bosluk = once is not None and ch != " " and not once.ch.isspace() and ara_mi(once, h)
            if out and (out[-1][1] == bicim or ch == " "):
                out[-1][0] += (" " if bosluk else "") + ch
            else:
                if out and bosluk:
                    out[-1][0] += " "
                out.append([ch, bicim])
            once = h
        for p in out:
            p[0] = re.sub(r" {2,}", " ", p[0])
        return [(a, b) for a, b in out]

    def metin(self):
        return re.sub(r"\s+", " ", "".join(p[0] for p in self.parcalar())).strip()


def satirlar(harfler, sutun_boslugu=None) -> list[Satir]:
    """Harfleri taban çizgisine göre satıra toplar; geniş boşlukta satırı böler."""
    hs = sorted((h for h in harfler if yatay(h)), key=lambda h: (h.taban, h.ox))
    ham: list[list] = []
    for h in hs:
        for g in reversed(ham[-6:]):
            if abs(g[0] - h.taban) <= 0.2 * max(g[1], h.punto):
                g[2].append(h)
                g[1] = max(g[1], h.punto)
                break
        else:
            ham.append([h.taban, h.punto, [h]])
    # Üst/alt simgeleri bitişik oldukları satıra kat (küçük punto, dikeyde örtüşen).
    buyuk = []
    for g in ham:
        ev = [b for b in ham if b is not g and g[1] < b[1] * 0.85 and abs(b[0] - g[0]) < b[1] * 0.6]
        kalan, kume = [], []
        sirali = sorted(g[2], key=lambda h: h.ox) if ev else []
        for i, h in enumerate(sirali):
            kume.append(h)
            if i + 1 < len(sirali) and sirali[i + 1].x0 - h.x1 < 0.6 * g[1]:
                continue
            pay = 0.6 * g[1]
            # Satır içi simge, ev sahibi harflerin üstüne binmez
            for b in ev if len(kume) <= 15 else []:
                if not any(min(k.x1, kume[-1].x1) - max(k.x0, kume[0].x0) > 0.25 * k.punto for k in b[2] if not k.ch.isspace()) and any(-pay < kume[0].x0 - k.x1 < pay or -pay < k.x0 - kume[-1].x1 < pay for k in b[2] if not k.ch.isspace()):
                    b[2].extend(kume)
                    break
            else:
                kalan += kume
            kume = []
        if ev:
            g[2] = kalan
        buyuk.append(g)
    buyuk = [g for g in buyuk if g[2]]
    out = []
    for g in buyuk:
        sat = sorted(g[2], key=lambda h: h.ox)
        temiz = []
        for h in sat:     # sahte kalın: aynı harf üst üste iki kez basılmış (ff gibi birleşik harfler ardışıktır, elenmez)
            if any(k.ch == h.ch and abs(k.sira - h.sira) > 1 and abs(k.x0 - h.x0) < max(0.6, h.punto * 0.08) and not h.ch.isspace() for k in temiz[-2:]):
                temiz[-1].kalin = True
                continue
            temiz.append(h)
        parca, once = [], None
        for h in temiz:
            if h.ch.isspace():
                if parca:
                    parca.append(h)
                continue
            buyuk_p, kucuk_p = (max(h.punto, once.punto), min(h.punto, once.punto)) if once else (1, 1)
            if once is not None and (h.x0 - once.x1 > (sutun_boslugu or 1.1) * buyuk_p or buyuk_p > 2.2 * kucuk_p):
                out.append(Satir(parca))
                parca = []
            parca.append(h)
            once = h
        if once is not None and parca:
            out.append(Satir(parca))
    return sorted(out, key=lambda s: (s.taban, s.x0))


def arac_bul(*adlar) -> str:
    for a in adlar:
        if (p := shutil.which(a)) or (os.path.isabs(a) and os.path.exists(a) and (p := a)):
            return p
    return ""


__all__ = [n for n in dir() if not n.startswith("__")]
