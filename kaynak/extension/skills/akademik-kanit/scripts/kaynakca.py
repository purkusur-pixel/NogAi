"""Kaynakça: APA, IEEE, Vancouver, Chicago, MLA, Harvard biçimleri; BibTeX ve RIS. Kayıtlar projedeki kaynakca.json dosyasında durur."""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

from evren_sdk import calisma_klasoru


def dosya() -> Path:
    return calisma_klasoru() / "kaynakca.json"


def _oku(f: Path) -> dict:
    if not f.exists():
        return {}
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except ValueError:
        raise RuntimeError(f"{f.name} okunamadı. Dosya bozulmuş; düzeltin veya adını değiştirin.") from None
    return d if isinstance(d, dict) else {}


def _yaz(f: Path, d: dict) -> None:
    f.parent.mkdir(parents=True, exist_ok=True)
    g = f.with_suffix(".tmp")
    g.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    g.replace(f)


def oku() -> dict:
    return _oku(dosya())


def yaz(d: dict) -> None:
    _yaz(dosya(), d)


def bellek() -> Path:
    return calisma_klasoru() / ".evren" / "bulunan-yayinlar.json"


def bulunanlar() -> dict:
    try:
        return _oku(bellek())
    except RuntimeError:
        return {}


def bulunan_yaz(d: dict) -> None:
    _yaz(bellek(), dict(list(d.items())[-3000:]))


def sade(t: str) -> str:
    t = str(t).translate(str.maketrans("ıİşŞğĞ", "iIsSgG"))
    return re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()).strip()


def ad_bol(y: str) -> tuple[str, str]:
    """('Soyad', 'Ad') döndürür."""
    if "," in y:
        s, a = y.split(",", 1)
        return s.strip(), a.strip()
    p = y.split()
    if len(p) < 2:
        return y.strip(), ""
    ek = {"van", "von", "de", "der", "den", "da", "di", "del", "la", "le", "bin", "al"}
    i = len(p) - 1
    while i > 1 and p[i - 1].lower() in ek:
        i -= 1
    return " ".join(p[i:]), " ".join(p[:i])


def anahtar(k: dict, dolu) -> str:
    soyad = sade(ad_bol(k["yazarlar"][0])[0]).replace(" ", "") if k["yazarlar"] else "anonim"
    kelime = next((x for x in sade(k["baslik"]).split() if len(x) > 3), "")
    temel = f"{soyad}{k['yil'] or 'ty'}{kelime}"[:48]
    a, n = temel, 0
    while a in dolu:
        n += 1
        a = temel + (chr(96 + n) if n < 27 else str(n))
    return a


STILLER = {"apa": "APA 7", "ieee": "IEEE", "vancouver": "Vancouver", "chicago": "Chicago (yazar-tarih)", "mla": "MLA 9", "harvard": "Harvard"}
NUMARALI = ("ieee", "vancouver")
SOZ = {"tr": {"ve": "ve", "vd": "vd.", "ic": "İçinde", "ty": "t.y."}, "en": {"ve": "and", "vd": "et al.", "ic": "In", "ty": "n.d."}}


def stil_adi(s: str) -> str:
    s = sade(s or "apa").split(" ")[0]
    if s not in STILLER:
        raise ValueError(f"Bilinmeyen kaynakça stili: {s}. Seçenekler: {', '.join(STILLER)}")
    return s


def _bas(ad: str, ayrac: str = " ", nokta: str = ".") -> str:
    return ayrac.join("-".join(q[0].upper() + nokta for q in p.split("-") if q) for p in ad.replace(".", ". ").split() if p[0].isalpha())


def _dizi(y: list[str], ve: str, virgul: bool) -> str:
    return y[0] if len(y) == 1 else f"{y[0]}{', ' if virgul == 'hep' else ' '}{ve} {y[1]}" if len(y) == 2 else ", ".join(y[:-1]) + f"{',' if virgul else ''} {ve} {y[-1]}" if y else ""


def _yazarlar(l: list[str], stil: str, dil: str) -> str:
    s, ad = SOZ[dil], [ad_bol(y) for y in l]
    ters = lambda x, b: ", ".join(z for z in (x[0], b) if z)
    duz = lambda x, b: " ".join(z for z in (b, x[0]) if z)
    if stil == "apa":
        y = [ters(x, _bas(x[1])) for x in ad]
        return ", ".join(y[:19]) + ", … " + y[-1] if len(y) > 20 else _dizi(y, "&" if dil == "en" else "ve", "hep" if dil == "en" else True)
    if stil == "ieee":
        y = [duz(x, _bas(x[1])) for x in ad]
        return f"{y[0]} {s['vd']}" if len(y) > 6 else _dizi(y, s["ve"], True)
    if stil == "vancouver":
        y = [" ".join(z for z in (x[0], _bas(x[1], "", "").replace("-", "")) if z) for x in ad]
        return ", ".join(y[:6]) + f", {s['vd']}" if len(y) > 6 else ", ".join(y)
    if stil == "harvard":
        y = [ters(x, _bas(x[1], "")) for x in ad]
        return f"{y[0]} {s['vd']}" if len(y) > 3 else _dizi(y, s["ve"], False)
    y = [ters(x, x[1]) if i == 0 else duz(x, x[1]) for i, x in enumerate(ad)]      # chicago, mla
    if len(y) > (2 if stil == "mla" else 10):
        return f"{y[0]}, {s['vd']}" if stil == "mla" else ", ".join(y[:7]) + f", {s['vd']}"
    return _dizi(y, s["ve"], "hep")


def girdi(k: dict, stil: str = "apa", dil: str = "tr", no: int = 0) -> list[tuple[str, bool]]:
    """Kaynakça girdisini (metin, italik) parçaları olarak verir; Word çıktısı italikleri korur."""
    s, yazar = SOZ[dil], _yazarlar(k["yazarlar"], stil, dil)
    yil, baslik, dergi = f"{k['yil'] or s['ty']}{k.get('harf', '') if stil in ('apa', 'chicago', 'harvard') else ''}", k["baslik"].rstrip("."), k["dergi"]
    cilt, sayi, sayfa = str(k["cilt"] or ""), str(k["sayi"] or ""), re.sub(r"\s*-+\s*", "–", str(k["sayfa"] or ""))
    son = f"https://doi.org/{k['doi']}" if k["doi"] else k["url"]
    butun = k["tur"] in ("kitap", "tez", "rapor") or not dergi          # başlığı italik yazılan bağımsız yapıt
    ic = f"{s['ic']} " if k["tur"] in ("kitap bölümü", "bildiri") and not butun else ""
    yay = "" if dergi and not butun else k["yayinci"]
    p: list[tuple[str, bool]] = []
    e = lambda t, i=False: p.append((t, i)) if t else None
    nokta = lambda t: t + ("" if t.endswith((".", "?", "!")) else ".")
    if stil == "apa":
        e(f"{nokta(yazar)} ({yil}). " if yazar else ""); e(baslik, butun); e("" if yazar else f". ({yil})"); e(" " if baslik.endswith(("?", "!")) and yazar else ". ")
        if not butun:
            e(ic); e(dergi, True)
            if cilt:
                e(", "); e(cilt, True)
            e((f"({sayi})" if cilt else f", ({sayi})") if sayi else ""); e(f", {sayfa}" if sayfa else ""); e(". ")
        e(f"{nokta(yay)} " if yay else ""); e(son)
    elif stil == "ieee":
        e(f"[{no}] " if no else ""); e(f"{yazar}, " if yazar else "")
        if butun:
            e(baslik, True); e(". " if yay else ", "); e(f"{yay}, " if yay else "")
        else:
            e(f"“{baslik},” "); e(ic.lower()); e(dergi, True); e(", "); e(f"vol. {cilt}, " if cilt else ""); e(f"no. {sayi}, " if sayi else ""); e(f"{'pp' if '–' in sayfa else 'p'}. {sayfa}, " if sayfa else "")
        e(yil); e(f", doi: {k['doi']}." if k["doi"] else f". [Online]. Available: {son}" if son else ".")
    elif stil == "vancouver":
        e(f"{no}. " if no else ""); e(f"{nokta(yazar)} " if yazar else ""); e(nokta(baslik) + " ")
        if butun:
            e(f"{yay}; " if yay else ""); e(f"{yil}. ")
        else:
            e(ic.replace(" ", ": ") if ic else ""); e(f"{nokta(dergi)} {yil}"); e(f";{cilt}" if cilt else ""); e(f"({sayi})" if sayi else ""); e(f":{sayfa}" if sayfa else ""); e(". ")
        e(f"doi:{k['doi']}" if k["doi"] else son)
    elif stil == "harvard":
        e(f"{yazar} ({yil}) " if yazar else "")
        if butun:
            e(baslik, True); e("" if yazar else f" ({yil})"); e(". "); e(f"{nokta(yay)} " if yay else "")
        else:
            e(f"‘{baslik}’, "); e("" if yazar else f"({yil}) "); e(ic.lower()); e(dergi, True); e(f", {cilt}" if cilt else ""); e((f"({sayi})" if cilt else f", ({sayi})") if sayi else ""); e(f", {'pp' if '–' in sayfa else 'p'}. {sayfa}" if sayfa else ""); e(". ")
        e(f"doi:{k['doi']}" if k["doi"] else son)
    else:
        mla = stil == "mla"
        e(f"{nokta(yazar)} " if yazar else ""); e(f"{yil}. " if not mla and yazar else "")
        if butun:
            e(baslik, True); e("" if baslik.endswith(("?", "!")) else "."); e(" " if yazar or mla else f" {yil}. "); e((f"{yay}, {yil}. " if yay else f"{yil}. ") if mla else f"{nokta(yay)} " if yay else "")
        else:
            e(f"“{nokta(baslik)}” "); e("" if yazar or mla else f"{yil}. "); e(ic); e(dergi, True)
            if mla:
                e(f", vol. {cilt}" if cilt else ""); e(f", no. {sayi}" if sayi else ""); e(f", {yil}"); e(f", {'pp' if '–' in sayfa else 'p'}. {sayfa}" if sayfa else ""); e(", " if son else ".")
            else:
                e(f" {cilt}" if cilt else ""); e((f" ({sayi})" if cilt else f", no. {sayi}") if sayi else ""); e((f": {sayfa}" if cilt or sayi else f", {sayfa}") if sayfa else ""); e(". ")
        e(son + "." if son else "")
    return p


def apa(k: dict, stil: str = "apa", dil: str = "tr", no: int = 0) -> str:
    return "".join(t for t, _ in girdi(k, stil, dil, no)).strip()


def atif_parca(kayitlar: list[tuple[str, dict]], stil: str = "apa", dil: str = "tr") -> list[tuple[str, str]]:
    """Metin içi atıfı (metin, kimlik) parçaları olarak verir; ayraçların kimliği boştur."""
    s = SOZ[dil]

    def tek(k):
        if stil in NUMARALI:
            return f"[{k['no']}]" if stil == "ieee" else str(k["no"])
        y = [ad_bol(x)[0] for x in k["yazarlar"]]
        ve = "&" if stil == "apa" and dil == "en" else s["ve"]
        kisa = f"“{' '.join(k['baslik'].split()[:4])}”"
        cok = len(y) > (3 if stil in ("chicago", "harvard") else 2)
        ad = f"{y[0]} {s['vd']}" if cok else _dizi(y, ve, True) if y else kisa
        if stil == "mla":
            return ad + (f", {kisa}" if y and k.get("cakisma") else "")
        return f"{ad}{' ' if stil == 'chicago' else ', '}{k['yil'] or s['ty']}{k.get('harf', '')}"
    l = sorted(((tek(k), a, k) for a, k in kayitlar), key=(lambda x: x[2]["no"]) if stil in NUMARALI else (lambda x: sade(x[0])))
    ac, ara, kapa = {"ieee": ("", ", ", ""), "vancouver": ("(", ",", ")")}.get(stil, ("(", "; ", ")"))
    out = [(ac, "")]
    for i, (m, a, _) in enumerate(l):
        out += ([(ara, "")] if i else []) + [(m, a)]
    return [x for x in [*out, (kapa, "")] if x[0]]


def metin_ici(kayitlar: list[tuple[str, dict]], stil: str = "apa", dil: str = "tr") -> str:
    return "".join(t for t, _ in atif_parca(kayitlar, stil, dil))


def diz(d: dict, stil: str = "apa") -> list[tuple[str, dict]]:
    """Kaynakçayı stilin sırasıyla verir. Numaralı stillerde sıra, sözlükteki (metinde geçiş) sırasıdır."""
    if stil in NUMARALI:
        return [(a, {**k, "no": i}) for i, (a, k) in enumerate(d.items(), 1)]
    l, say = sirali(d), {}
    for _, k in l:
        y = tuple(k["yazarlar"][:1]); say[y] = say.get(y, 0) + 1
    return [(a, {**k, "no": 0, "cakisma": say[tuple(k["yazarlar"][:1])] > 1}) for a, k in l]


def sirali(d: dict) -> list[tuple[str, dict]]:
    """APA sırası; aynı yazar ve yıldaki kayıtlara a, b, c harfi verir."""
    l = sorted(d.items(), key=lambda x: (sade(" ".join(x[1]["yazarlar"]) or x[1]["baslik"]), x[1]["yil"] or 0, sade(x[1]["baslik"])))
    grup: dict = {}
    for a, k in l:
        grup.setdefault((tuple(sade(ad_bol(y)[0]) for y in (k["yazarlar"] if len(k["yazarlar"]) < 3 else k["yazarlar"][:1])), k["yil"]), []).append(a)
    harf = {a: chr(97 + i) for g in grup.values() if len(g) > 1 for i, a in enumerate(g[:26])}
    return [(a, {**k, "harf": harf.get(a, "")}) for a, k in l]


def bibtex(d: dict) -> str:
    tur = {"makale": "article", "kitap": "book", "kitap bölümü": "incollection", "bildiri": "inproceedings", "tez": "phdthesis", "rapor": "techreport"}
    k_ = lambda t: re.sub(r"([&%$#_])", r"\\\1", str(t)).replace("{", "").replace("}", "")
    out = []
    for a, k in sirali(d):
        t = tur.get(k["tur"], "misc")
        alan = {"title": "{" + k_(k["baslik"]) + "}", "author": " and ".join(k_(", ".join(x for x in ad_bol(y) if x)) for y in k["yazarlar"]), "year": k["yil"],
                ("booktitle" if t in ("incollection", "inproceedings") else "journal"): k_(k["dergi"]), "volume": k["cilt"], "number": k["sayi"], "pages": str(k["sayfa"]).replace("-", "--"), "publisher": k_(k["yayinci"]), "doi": k["doi"], "url": k["url"]}
        out.append(f"@{t}{{{a},\n" + ",\n".join(f"  {x} = {{{y}}}" for x, y in alan.items() if y) + "\n}")
    return "\n\n".join(out) + "\n"


def ris(d: dict) -> str:
    tur = {"makale": "JOUR", "kitap": "BOOK", "kitap bölümü": "CHAP", "bildiri": "CPAPER", "tez": "THES", "rapor": "RPRT"}
    out = []
    for a, k in sirali(d):
        s = re.split(r"\s*[-–]+\s*", str(k["sayfa"]), maxsplit=1)
        satir = [("TY", tur.get(k["tur"], "GEN")), ("ID", a), ("TI", k["baslik"]), *[("AU", ", ".join(x for x in ad_bol(y) if x)) for y in k["yazarlar"]], ("PY", k["yil"]), ("T2", k["dergi"]), ("VL", k["cilt"]), ("IS", k["sayi"]),
                 ("SP", s[0]), ("EP", s[1] if len(s) > 1 else ""), ("PB", k["yayinci"]), ("DO", k["doi"]), ("UR", k["url"]), ("AB", k["oz"])]
        out.append("\n".join(f"{x}  - {y}" for x, y in satir if y) + "\nER  - \n")
    return "\n".join(out)


# ---------------------------------------------------------------- içe aktarma
def _bos(**k) -> dict:
    return {"baslik": "", "yazarlar": [], "yil": None, "dergi": "", "cilt": "", "sayi": "", "sayfa": "", "yayinci": "", "tur": "makale", "doi": "", "oz": "", "atif": None, "acik_pdf": "", "url": "", "kaynaklar": ["dosya"], "no": {}, **k}


def _latex(t: str) -> str:
    im = {'"': "\u0308", "'": "\u0301", "`": "\u0300", "^": "\u0302", "~": "\u0303", "c": "\u0327", "u": "\u0306", "v": "\u030c", ".": "\u0307", "=": "\u0304"}
    t = re.sub(r"\\i(?![a-zA-Z])\s*", "ı", t)
    t = re.sub(r"\\([\"'`^~.=]|[cuv](?=[\s{]))\s*\{?\s*(\w)\s*\}?", lambda m: unicodedata.normalize("NFC", m[2] + im[m[1]]), t)
    return re.sub(r"\s+", " ", re.sub(r"\\([&%$#_])", r"\1", t).replace("{", "").replace("}", "")).strip()


def bibtex_oku(metin: str) -> dict:
    tur = {"article": "makale", "book": "kitap", "incollection": "kitap bölümü", "inbook": "kitap bölümü", "inproceedings": "bildiri", "conference": "bildiri", "phdthesis": "tez", "mastersthesis": "tez", "thesis": "tez", "techreport": "rapor", "report": "rapor"}
    out = {}
    for m in re.finditer(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", metin):
        if m[1].lower() in ("comment", "string", "preamble"):
            continue
        i, alan = m.end(), {}
        while f := re.compile(r"[\s,]*([\w-]+)\s*=\s*").match(metin, i):
            i = f.end()
            if metin[i:i + 1] in ("{", '"'):
                kapa, der, j = '"' if metin[i] == '"' else "}", 0, i + 1
                while j < len(metin) and (der or metin[j] != kapa):
                    der += (metin[j] == "{") - (metin[j] == "}"); j += 2 if metin[j] == "\\" else 1
                v, i = metin[i + 1:j], j + 1
            else:
                v = re.compile(r"[^,}\s]*").match(metin, i)[0]; i += len(v)
            alan[f[1].lower()] = _latex(v)
        g = alan.get
        yil = re.search(r"\d{4}", g("year") or g("date") or "")
        out[m[2]] = _bos(baslik=g("title", ""), yazarlar=[y.strip() for y in re.split(r"\s+and\s+", g("author", "")) if y.strip()], yil=int(yil[0]) if yil else None, dergi=g("journal") or g("journaltitle") or g("booktitle") or "", cilt=g("volume", ""), sayi=g("number") or g("issue") or "",
                         sayfa=re.sub(r"[-–]+", "-", g("pages", "")), yayinci=g("publisher") or g("school") or g("institution") or "", tur=tur.get(m[1].lower(), "makale"), doi=re.sub(r"^https?://(dx\.)?doi\.org/", "", g("doi", "")).lower(), url=g("url", ""), oz=g("abstract", ""))
    return out


def ris_oku(metin: str) -> dict:
    tur = {"BOOK": "kitap", "CHAP": "kitap bölümü", "CPAPER": "bildiri", "CONF": "bildiri", "THES": "tez", "RPRT": "rapor"}
    out: dict = {}
    for blok in re.split(r"(?m)^ER  -.*$", metin):
        al: dict[str, list[str]] = {}
        for a, v in re.findall(r"(?m)^([A-Z][A-Z0-9])  - ?(.*)$", blok):
            if v.strip():
                al.setdefault(a, []).append(v.strip())
        g = lambda *a: next((al[x][0] for x in a if x in al), "")
        if not g("TI", "T1"):
            continue
        yil = re.search(r"\d{4}", g("PY", "Y1", "DA"))
        k = _bos(baslik=g("TI", "T1"), yazarlar=al.get("AU") or al.get("A1") or [], yil=int(yil[0]) if yil else None, dergi=g("T2", "JO", "JF", "JA"), cilt=g("VL"), sayi=g("IS"), sayfa="-".join(x for x in (g("SP"), g("EP")) if x), yayinci=g("PB"), tur=tur.get(g("TY"), "makale"),
                 doi=re.sub(r"^https?://(dx\.)?doi\.org/", "", g("DO")).lower(), url=g("UR"), oz=g("AB", "N2"))
        out[g("ID") if re.fullmatch(r"[\w:-]+", g("ID")) and g("ID") not in out else anahtar(k, out)] = k
    return out
