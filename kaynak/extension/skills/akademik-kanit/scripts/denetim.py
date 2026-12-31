"""Kaynak denetimi: varlık, künye uyumu, geri çekilme ve iddianın kaynakça desteklenmesi."""
from __future__ import annotations

import re
import sys
import urllib.parse
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ortak as O
from ortak import K, V

GERI = {"retraction": "geri çekildi", "partial_retraction": "kısmen geri çekildi", "withdrawal": "geri çekildi", "removal": "yayından kaldırıldı"}
ENDISE = {"expression_of_concern": "endişe bildirimi var"}
DUZELTME = {"correction": "düzeltme yayımlandı", "corrigendum": "düzeltme yayımlandı", "erratum": "düzeltme yayımlandı"}
SINIF = {"DOĞRULANDI": "iyi", "GERİ ÇEKİLMİŞ": "kotu", "UYUŞMUYOR": "kotu", "BULUNAMADI": "kotu", "DOI GEÇERSİZ": "kotu", "DENETLENEMEDİ": "uyar",
         "DESTEKLİYOR": "iyi", "KISMEN": "uyar", "DESTEKLEMİYOR": "kotu", "ÇELİŞİYOR": "kotu", "DOĞRULANAMADI": "uyar"}


# ---------------------------------------------------------------- künye çözümleme
VANCOUVER = re.compile(r"(?:[A-ZÇĞİÖŞÜa-z][\w’'\- ]*? [A-ZÇĞİÖŞÜ]{1,3}(?:,\s*|\.\s+))+(?:(?:et al|vd|ve ark)\.\s+)?")


def coz_girdi(s: str) -> dict:
    """Kaynakça satırından başlık, soyadlar ve yılı çıkarır; emin olunmayan alan boş kalır."""
    s = re.sub(r"^\s*(\[\d+\]\s*|\d+[.)]\s+)", "", s).strip()
    doi = O.doi_bul(s)
    d = {"ham": s, "doi": doi, "baslik": "", "soyadlar": [], "yil": None, "arxiv": ""}
    m = re.search(r"arxiv[:./ ]*(?:abs/|pdf/)?(\d{4}\.\d{4,5})", s, re.I)
    d["arxiv"] = m.group(1) if m else ""
    govde = re.sub(r"(https?://|doi:?\s*|arxiv:)\S+", "", s, flags=re.I)
    tirnak = re.search(r"[“\"‘«]([^”\"’»]{12,})[”\"’»]", govde)
    apa = re.search(r"\((?:19|20)\d\d[a-z]?(?:,[^)]*)?\)[.,:]?\s*", govde)
    nokta = lambda t: re.split(r"(?<=[?!])\s|(?<!\b\d)(?<!\b\d\d)\.\s|\.$", t.strip(), maxsplit=1)[0].strip()
    if tirnak:
        d["baslik"] = tirnak.group(1).strip(" ,.")
    elif apa:
        d["baslik"] = nokta(govde[apa.end():])
    elif v := VANCOUVER.match(govde):                       # Soyad AB, Soyad C. Başlık. Dergi. yıl;...
        d["baslik"] = nokta(govde[v.end():])
        d["soyadlar"] = [x.strip() for x in re.findall(r"([^,.]+?)\s+[A-ZÇĞİÖŞÜ]{1,3}(?=[,.])", v.group(0))]
    else:
        p = re.split(r"(?<!\b[A-ZÇĞİÖŞÜ])\.\s+", govde)
        if len(p) >= 3 and re.search(r"(19|20)\d\d", " ".join(p[2:])):
            d["baslik"] = p[1].strip()
    d["baslik"] = re.sub(r"\s*\([^()]*(?:ed\.|baskı|vol\.|cilt)[^()]*\)\s*$", "", d["baslik"], flags=re.I)
    y = apa or re.search(r"\b(?:19|20)\d\d\b(?!\s*[-–]\s*\d)", govde)
    yil = re.search(r"(19|20)\d\d", y.group(0)) if y else None
    d["yil"] = int(yil.group(0)) if yil else None
    if apa:
        d["soyadlar"] = [x.strip() for x in re.findall(r"([A-ZÇĞİÖŞÜ][\w’'\-]+(?:\s[A-ZÇĞİÖŞÜ][\w’'\-]+)*),\s*(?=[A-ZÇĞİÖŞÜ]\.)", govde[:apa.start()])]
    return d


def kucuk(durum: str) -> str:
    return durum.replace("DOI", "\0").replace("İ", "i").replace("I", "ı").lower().replace("\0", "DOI")


def kisa(hata) -> str:
    return "adrese ulaşılamadı" if "ulaşılamadı" in str(hata) else str(hata)[:90]


def _kelime(t):
    return [x for x in K.sade(t).split() if len(x) > 2 or x.isdigit()]


def baslik_uyumu(aranan: dict, kayit: dict) -> float:
    k = kayit["baslik"]
    ad = re.sub(r"^(retracted|withdrawn|removed)( article| chapter)?\s*:\s*", "", k, flags=re.I)
    kk = _kelime(ad)
    if not kk:
        return 0.0
    if len(kk) >= 6 and f" {K.sade(ad)} " in f" {K.sade(aranan['ham'])} ":       # tam başlık satırda aynen geçiyor
        return 1.0
    if aranan["baslik"]:
        a, b = K.sade(aranan["baslik"]), K.sade(ad)
        ana = lambda t: K.sade(re.split(r"[:?–—]\s", t + " ")[0])
        x, y = ana(aranan["baslik"]), ana(ad)
        if x == y and len(x.split()) >= 4 or a == b:        # alt başlık yazılmamış olabilir
            return 1.0
        return SequenceMatcher(None, a, b, autojunk=False).ratio()
    ham = K.sade(aranan["ham"])
    if K.sade(ad) in ham:
        return 1.0 if len(kk) >= 3 else 0.6
    if len(kk) < 4:
        return 0.0
    var = set(ham.split())
    return 0.95 * sum(w in var for w in kk) / len(kk)


def karsilastir(a: dict, k: dict) -> tuple[float, list[str], list[str]]:
    """(başlık benzerliği, uyuşmayan alanlar, küçük notlar)"""
    fark, not_ = [], []
    b = baslik_uyumu(a, k)
    if b < 0.85:
        fark.append("başlık")
    kay = [K.sade(K.ad_bol(y)[0]) for y in k["yazarlar"]]
    tum = K.sade(" ".join(k["yazarlar"]))
    bas = K.sade(a["ham"]) if not a.get("yapili") else K.sade(" ".join(a["soyadlar"]))
    gecer = lambda s, t: bool(s) and re.search(rf"(^| ){re.escape(s)}( |$)", t) is not None
    if kay:
        ilk = K.sade(a["soyadlar"][0]) if a["soyadlar"] else ""
        if ilk:
            if not (gecer(kay[0], ilk) or gecer(ilk, kay[0])):
                fark.append("ilk yazar")
            yabanci = [s for s in a["soyadlar"][1:] if not gecer(K.sade(s), tum) and not any(gecer(x, K.sade(s)) for x in kay)]
            if yabanci:
                fark.append("yazarlar (kayıtta olmayan: " + ", ".join(yabanci) + ")")
        elif bas and not gecer(kay[0], bas):
            fark.append("ilk yazar")
    elif a["soyadlar"]:
        not_.append("kayıtta yazar yok, yazar denetlenemedi")
    if a["yil"] and k["yil"]:
        if abs(a["yil"] - k["yil"]) > 1:
            fark.append(f"yıl (kayıtta {k['yil']})")
        elif a["yil"] != k["yil"]:
            not_.append(f"kayıtta yıl {k['yil']} (çevrim içi ve basılı tarih farkı olabilir)")
    else:
        not_.append("yıl karşılaştırılamadı")
    if k["dergi"] and k["tur"] == "makale":
        d = _kelime(k["dergi"])
        ham = K.sade(a["ham"]).split()
        if d and sum(any(h == w or len(h) > 2 and w.startswith(h) for h in ham) for w in d) / len(d) < 0.5:
            not_.append(f"dergi farklı olabilir, kayıtta: {k['dergi']}")
    return b, fark, not_


# ---------------------------------------------------------------- kayıt arama
def _cr_ham(doi):
    return V._cr("works/" + urllib.parse.quote(doi, safe="/"))


def _arxiv_no(no):
    p = {"id_list": no}
    A = "{http://www.w3.org/2005/Atom}"
    for x in ET.fromstring(V.indir("https://export.arxiv.org/api/query", p, ham=True)).iter(A + "entry"):
        ad = V._metin(x, A + "title")
        if ad and ad != "Error":
            return V.kayit("arxiv", baslik=ad, yazarlar=[V._metin(y, A + "name") for y in x.findall(A + "author")], yil=V._metin(x, A + "published")[:4], dergi=f"arXiv:{no}", tur="ön baskı",
                           doi=f"10.48550/arXiv.{no}", oz=V._metin(x, A + "summary"), url=f"https://arxiv.org/abs/{no}")
    return None


def _arxiv_baslik(a):
    q = " ".join(re.sub(r"[^\w\s]", " ", a["baslik"]).split()[:14])
    p = {"search_query": f'ti:"{q}"', "max_results": 3}
    A, out = "{http://www.w3.org/2005/Atom}", []
    for x in ET.fromstring(V.indir("https://export.arxiv.org/api/query", p, ham=True)).iter(A + "entry"):
        no = re.sub(r"v\d+$", "", V._metin(x, A + "id").rsplit("/abs/", 1)[-1])
        out.append(V.kayit("arxiv", baslik=V._metin(x, A + "title"), yazarlar=[V._metin(y, A + "name") for y in x.findall(A + "author")], yil=V._metin(x, A + "published")[:4],
                           dergi=f"arXiv:{no}", tur="ön baskı", doi=f"10.48550/arXiv.{no}", oz=V._metin(x, A + "summary")))
    return out


def _epmc_baslik(a):
    q = " ".join(_kelime(a["baslik"])[:20])
    r = V.indir("https://www.ebi.ac.uk/europepmc/webservices/rest/search", {"query": f"TITLE:({q})", "format": "json", "resultType": "core", "pageSize": 3})
    return [V.kayit("europepmc", baslik=m.get("title"), yil=m.get("pubYear"), doi=m.get("doi"), oz=m.get("abstractText"), dergi=((m.get("journalInfo") or {}).get("journal") or {}).get("title"),
                    yazarlar=[f"{y.get('lastName', '')}, {y.get('firstName', '')}".strip(", ") or y.get("collectiveName", "") for y in (m.get("authorList") or {}).get("author") or []],
                    url=f"https://europepmc.org/article/{m.get('source')}/{m.get('id')}") for m in (r.get("resultList") or {}).get("result") or []]


def _google_kitap(a):
    r = V.indir("https://www.googleapis.com/books/v1/volumes", {"q": "intitle:" + " ".join(_kelime(a["baslik"])[:10]), "maxResults": 5})
    return [V.kayit("Google Kitaplar", baslik=": ".join(x for x in (v.get("title"), v.get("subtitle")) if x), yazarlar=v.get("authors") or [], yil=str(v.get("publishedDate") or "")[:4], yayinci=v.get("publisher"),
                    tur="kitap", url=v.get("infoLink")) for v in ((m.get("volumeInfo") or {}) for m in r.get("items") or [])]


CR_ALAN = "DOI,title,subtitle,author,editor,issued,published,published-print,published-online,container-title,volume,issue,page,publisher,type,abstract,URL,is-referenced-by-count"
ARAMALAR = [("Crossref", lambda a: [V.cr_kayit(m) for m in V._cr("works", **{"query.bibliographic": re.sub(r"https?://\S+", "", a["ham"])[:400], "rows": 12, "select": CR_ALAN}).get("items", []) if m.get("title") and m.get("type") not in ("peer-review", "component")], False),
            ("arXiv", _arxiv_baslik, True), ("Europe PMC", _epmc_baslik, True),
            ("OpenAlex", lambda a: V.openalex(a["baslik"][:300], 0, 0, 5, "", False), True), ("TR Dizin", lambda a: V.trdizin(a["baslik"][:200], 0, 0, 10, "", False), True), ("Google Kitaplar", _google_kitap, True)]


def geri_cekilme(doi: str, ham: dict | None, baslik: str = "") -> tuple[list[dict], list[str]]:
    """(bildirimler, bakılan kaynaklar). Bakılan kaynak yoksa durum bilinmiyor demektir."""
    out, bakilan = [], []
    if ham is not None:
        bakilan.append("Crossref ve Retraction Watch")
        for u in ham.get("updated-by") or []:
            t = str(u.get("type", "")).lower().replace("-", "_").replace(" ", "_")
            for grup, ad in ((GERI, "geri"), (ENDISE, "endise"), (DUZELTME, "duzeltme")):
                if t in grup:
                    out.append({"tur": ad, "ad": grup[t], "tarih": "-".join(f"{x:02d}" for x in ((u.get("updated") or {}).get("date-parts") or [[]])[0]), "duyuru": str(u.get("DOI", "")).lower()})
        if any(str(u.get("type", "")).lower() in GERI for u in ham.get("update-to") or []):
            out.append({"tur": "geri", "ad": "bu kayıt makalenin kendisi değil, bir geri çekme duyurusu", "tarih": "", "duyuru": doi})
    if doi:
        try:
            x = O.europepmc(doi)
            if x:
                bakilan.append("Europe PMC")
                if "Retracted Publication" in ((x.get("pubTypeList") or {}).get("pubType") or []):
                    out.append({"tur": "geri", "ad": GERI["retraction"], "tarih": "", "duyuru": ""})
                if any("expression of concern in" in str(c.get("type", "")).lower() for c in (x.get("commentCorrectionList") or {}).get("commentCorrection") or []):
                    out.append({"tur": "endise", "ad": ENDISE["expression_of_concern"], "tarih": "", "duyuru": ""})
        except V.SunucuHatasi:
            pass
        if not bakilan:
            try:
                bakilan.append("OpenAlex") if (w := V.openalex_doi(doi)) else None
                if w.get("is_retracted"):
                    out.append({"tur": "geri", "ad": GERI["retraction"], "tarih": "", "duyuru": ""})
            except V.SunucuHatasi:
                pass
    if re.match(r"\s*(retracted|withdrawn)\b", baslik, re.I):
        out.append({"tur": "geri", "ad": GERI["retraction"], "tarih": "", "duyuru": ""})
    tek: dict = {}
    for x in sorted(out, key=lambda x: not (x["tarih"] or x["duyuru"])):       # ayrıntılı bildirim öne
        tek.setdefault(x["ad"] if x["tur"] != "duzeltme" else x["duyuru"], x)
    return list(tek.values()), bakilan


def denetle(a: dict) -> dict:
    """Tek kaynağı denetler. a: coz_girdi çıktısı veya kaynakça kaydından üretilmiş aynı biçim."""
    s = {"girdi": a["ham"], "durum": "", "neden": "", "notlar": [], "kayit": None, "oneri": None, "bildirim": [], "bakilan": [], "geri_bakilan": []}
    ham = kay = None
    hatali: list[str] = []
    if a["doi"] or a["arxiv"]:
        if a["doi"] and not a["doi"].startswith("10.48550/"):
            try:
                ham = _cr_ham(a["doi"])
                kay = V.cr_kayit(ham)
                s["bakilan"].append("Crossref")
            except V.SunucuHatasi as e:
                if "404" not in str(e):
                    hatali.append(f"Crossref ({kisa(e)})")
                try:
                    kay = O.csl_doi(a["doi"])
                    s["bakilan"].append("doi.org")
                except V.SunucuHatasi as e2:
                    if "404" in str(e2):
                        s["bakilan"].append("doi.org")
                        s["doi_yok"] = True
                    else:
                        hatali.append(f"doi.org ({kisa(e2)})")
        else:
            no = a["arxiv"] or a["doi"].split("arxiv.")[-1]
            try:
                kay = _arxiv_no(no)
                s["bakilan"].append("arXiv")
                s["doi_yok"] = kay is None
            except (V.SunucuHatasi, ET.ParseError) as e:
                hatali.append(f"arXiv ({kisa(e)})")
    en = None
    if kay:
        b, fark, not_ = karsilastir(a, kay)
        en = (b, fark, not_, kay)
    if en is None or en[1]:
        aday = []
        for ad, fn, baslikli in ARAMALAR:
            if baslikli and len(_kelime(a["baslik"])) < 3:
                continue
            try:
                l = fn(a)
                s["bakilan"].append(ad)
            except (V.SunucuHatasi, ET.ParseError) as e:
                hatali.append(f"{ad} ({kisa(e)})")
                continue
            except Exception as e:  # noqa: BLE001 - beklenmeyen yanıt biçimi
                hatali.append(f"{ad} (yanıt işlenemedi: {type(e).__name__})")
                continue
            for k in l:
                b, fark, not_ = karsilastir(a, k)
                if b >= 0.85:
                    aday.append((b, fark, not_, k))
            if any(not x[1] for x in aday):
                break
        aday.sort(key=lambda x: (len(x[1]), -x[0]))
        if kay is None:
            en = aday[0] if aday else None
        elif aday and not aday[0][1]:
            s["oneri"] = aday[0][3]
    s["bakilan"] = list(dict.fromkeys(s["bakilan"]))
    s["hatali"] = hatali
    if en:
        b, fark, s["notlar"], k = en
        s["kayit"] = k
        if ham is None and k["doi"] and not k["doi"].startswith("10.48550/"):
            try:
                ham = _cr_ham(k["doi"])
            except V.SunucuHatasi:
                pass
        s["bildirim"], s["geri_bakilan"] = geri_cekilme(k["doi"], ham, k["baslik"])
        if kay and "başlık" in fark:
            s["durum"], s["neden"] = "UYUŞMUYOR", f"DOI başka bir yayına ait görünüyor: {k['baslik']}"
        elif fark:
            s["durum"], s["neden"] = "UYUŞMUYOR", "Farklı olan: " + ", ".join(fark)
        else:
            s["durum"] = "DOĞRULANDI"
        if s.get("doi_yok"):
            s["durum"], s["neden"] = "UYUŞMUYOR", f"Yayın var ama yazılan DOI kayıtlı değil ({a['doi']}). " + s["neden"]
        if any(x["tur"] == "geri" for x in s["bildirim"]):
            s["neden"] = (("Künye de uyuşmuyor. " + s["neden"]) if s["durum"] == "UYUŞMUYOR" else s["neden"]).strip()
            s["durum"] = "GERİ ÇEKİLMİŞ"
    elif s.get("doi_yok"):
        s["durum"], s["neden"] = "DOI GEÇERSİZ", "Bu DOI kayıtlı değil ve başlık aranan veritabanlarında yok. Uydurma olma olasılığı yüksek."
    elif "Crossref" in s["bakilan"] and len(s["bakilan"]) > 1 or len(s["bakilan"]) > 2:
        s["durum"], s["neden"] = "BULUNAMADI", "Aranan veritabanlarında eşleşen kayıt yok. Kitap, tez veya DOI almayan dergi olabilir; elle denetleyin."
    else:
        s["durum"], s["neden"] = "DENETLENEMEDİ", "Yeterli sayıda veritabanına ulaşılamadı veya künyeden başlık çıkarılamadı."
    return s


def _kayittan(a: str, k: dict) -> dict:
    return {"ham": f"{'; '.join(k['yazarlar'])} ({k['yil'] or 't.y.'}). {k['baslik']}. {k['dergi']} {k['doi']}", "doi": O.doi_bul(k["doi"]), "arxiv": (k.get("no") or {}).get("arxiv", ""), "baslik": k["baslik"],
            "soyadlar": [K.ad_bol(y)[0] for y in k["yazarlar"]], "yil": k["yil"], "yapili": True, "kimlik": a}


def kaynak_satirlari(metin: str, pdf: bool = False) -> list[str]:
    m = list(re.finditer(r"(?im)^[#\s*]*(?:\d+[.)]?\s*)?(kaynakça|kaynaklar|kaynak listesi|yararlanılan kaynaklar|references|bibliography)[\s:*]*$", metin))
    if not m:
        return []
    l = [re.sub(r"^[-*•]\s+", "", x.strip()) for x in metin[m[-1].end():].splitlines()]
    out: list[str] = []
    for s in l:
        if not s:
            continue
        if re.match(r"(?i)^#*\s*(ekler?|appendix|özgeçmiş|teşekkür)\b", s) and len(s) < 60:
            break
        yeni = not pdf or not out or re.match(r"\[\d+\]|\d{1,3}\.\s+[A-ZÇĞİÖŞÜ]", s) or (       # PDF'te bölünen satır öncekinin devamıdır
            re.match(r"[A-ZÇĞİÖŞÜ][\w’'\- ]+,\s*[A-ZÇĞİÖŞÜ]\.", s) and re.search(r"(19|20)\d\d", out[-1]) and not re.search(r"([,&\-–:]|\b(ve|and|in|içinde))$", out[-1], re.I))
        if yeni:
            out.append(s)
        else:
            out[-1] += ("" if re.search(r"https?://\S*[/\-_.]$", out[-1]) else " ") + s
    return [s for s in out if len(s) > 25]


def _topla(kaynaklar, dosya) -> list[dict]:
    if kaynaklar:
        l = []
        for x in [kaynaklar] if isinstance(kaynaklar, str) else kaynaklar:
            ad = str(x).strip().strip("[]@")
            d = K.oku()
            d = d if ad in d else K.bulunanlar()
            if ad in d:
                l.append(_kayittan(ad, d[ad]))
            elif re.fullmatch(r"(https?://(dx\.)?doi\.org/|doi:\s*)?10\.\d{4,9}/\S+", ad, re.I):
                l.append({**coz_girdi(ad), "yalniz_doi": True})
            else:
                l.append(coz_girdi(str(x)))
        return l
    if dosya:
        f = O.girdi_yolu(dosya)
        if f.suffix.lower() in (".bib", ".ris"):
            y = (K.bibtex_oku if f.suffix.lower() == ".bib" else K.ris_oku)(f.read_text(encoding="utf-8-sig", errors="replace"))
            return [_kayittan(a, k) for a, k in y.items()]
        t = O.dosya_metni(dosya)
        l = [coz_girdi(s) for s in kaynak_satirlari(t, f.suffix.lower() == ".pdf")]
        if not l:
            kay = K.oku()
            l = [_kayittan(a, kay[a]) for a in dict.fromkeys(re.findall(r"@([\w:.-]+)", t)) if a in kay]
        return l
    return [_kayittan(a, k) for a, k in K.oku().items()]


def _yalniz_doi(a: dict) -> dict:
    """Yalnızca DOI verildiyse karşılaştıracak künye yoktur; kaydın kendisi ve geri çekilme durumu verilir."""
    s = denetle_doi(a["doi"])
    if s["kayit"]:
        s["notlar"].append("yalnızca DOI verildi; künyenin metindekiyle aynı olduğu denetlenmedi")
    return s


def denetle_doi(doi: str) -> dict:
    s = {"girdi": doi, "durum": "", "neden": "", "notlar": [], "kayit": None, "oneri": None, "bildirim": [], "bakilan": [], "geri_bakilan": [], "hatali": []}
    ham = None
    for ad, al in (("Crossref", _cr_ham), ("doi.org", O.csl_doi)):
        try:
            y = al(doi)
            s["bakilan"].append(ad)
            ham, s["kayit"] = (y, V.cr_kayit(y)) if ad == "Crossref" else (None, y)
            break
        except V.SunucuHatasi as e:
            (s["bakilan"] if "404" in str(e) else s["hatali"]).append(ad if "404" in str(e) else f"{ad} ({kisa(e)})")
    if s["kayit"]:
        s["bildirim"], s["geri_bakilan"] = geri_cekilme(doi, ham, s["kayit"]["baslik"])
        s["durum"] = "GERİ ÇEKİLMİŞ" if any(x["tur"] == "geri" for x in s["bildirim"]) else "DOĞRULANDI"
    elif "doi.org" in s["bakilan"]:
        s["durum"], s["neden"] = "DOI GEÇERSİZ", "Bu DOI kayıtlı değil."
    else:
        s["durum"], s["neden"] = "DENETLENEMEDİ", "DOI kaydına ulaşılamadı."
    return s


def _hepsi(l: list[dict]) -> list[dict]:
    say = [0]

    def tek(a):
        r = _yalniz_doi(a) if a.get("yalniz_doi") else denetle(a)
        r["kimlik"] = a.get("kimlik", "")
        say[0] += 1
        print(f"{say[0]}/{len(l)} {r['durum']}: {a['ham'][:70]}", file=sys.stderr)
        return r
    with ThreadPoolExecutor(4) as h:
        return list(h.map(tek, l))


def _bildirim(s) -> str:
    if s["bildirim"]:
        return "; ".join(x["ad"] + (f" ({x['tarih']})" if x["tarih"] else "") + (f", duyuru: https://doi.org/{x['duyuru']}" if x["duyuru"] else "") for x in s["bildirim"])
    if not s["kayit"]:
        return ""
    return f"geri çekilme bildirimi yok (bakılan: {', '.join(s['geri_bakilan'])})" if s["geri_bakilan"] else "GERİ ÇEKİLME DENETLENEMEDİ"


def _ozet(l) -> str:
    say: dict = {}
    for x in l:
        say[x["durum"]] = say.get(x["durum"], 0) + 1
    return ", ".join(f"{n} {kucuk(a)}" for a, n in say.items())


def _kaynak_html(s) -> str:
    k = s["kayit"]
    p = [f'<div class="kart"><span class="d {SINIF[s["durum"]]}">{O.e(s["durum"])}</span> {O.e(s["girdi"][:500])}']
    if s["neden"]:
        p.append(f"<div>{O.e(s['neden'])}</div>")
    if k:
        p.append(f"<small>Kayıt: {O.e(K.apa({**k, 'doi': '', 'url': ''}))} {O.bag(k['url'])}</small>")
    if s["oneri"]:
        p.append(f"<small>Doğru kayıt bu olabilir: {O.e(K.apa({**s['oneri'], 'doi': '', 'url': ''}))} {O.bag(s['oneri']['url'])}</small>")
    for x in [_bildirim(s), *s["notlar"], "bakılamayan: " + "; ".join(s["hatali"]) if s["hatali"] else ""]:
        if x:
            p.append(f"<small>{O.e(x)}</small>")
    return "".join(p) + "</div>"


def _kaynak_metin(s) -> str:
    out = f"{s['durum']}: {('[@' + s['kimlik'] + '] ') if s.get('kimlik') else ''}{s['girdi'][:200]}"
    for x in (s["neden"], s["kayit"] and "Kayıt: " + K.apa(s["kayit"]), s["oneri"] and "Doğru kayıt bu olabilir: " + K.apa(s["oneri"]), _bildirim(s), "; ".join(s["notlar"]), s["hatali"] and "Bakılamayan: " + "; ".join(s["hatali"])):
        if x:
            out += "\n  " + x
    return out


NOT = ("“Bulunamadı” kaynağın uydurma olduğunu kanıtlamaz; kitap, tez ve DOI almayan dergiler veritabanlarında olmayabilir. "
       "Geri çekilme bildirimi olmaması, yalnızca bakılan veritabanlarında kayıt bulunmadığını gösterir.")


# ---------------------------------------------------------------- iddia
def yargila(iddia: str, kimlik: str, k: dict, dosya: str = "") -> dict:
    """Kaynağın iddiayı destekleyip desteklemediğini, kaynakta gerçekten geçen bir alıntıyla gösterir."""
    metin, duzey = O.kanit_metni(kimlik, k, dosya)
    s = {"iddia": iddia, "kimlik": kimlik, "kayit": k, "duzey": duzey, "alinti": "", "gerekce": "", "notlar": []}
    if len(metin.strip()) < 80:
        return {**s, "karar": "DOĞRULANAMADI", "gerekce": "Kaynağın özüne veya tam metnine ulaşılamadı. PDF'i verin ya da yayını tarayıcıda açtırın."}
    parca = O.parcala(metin, O.ipucu(iddia) if len(metin) > O.TAM_SINIR else "")
    y = O.sor_json(f"""Bir makalede şu cümle yazılmış ve aşağıdaki yayına atıf verilmiş. Yayın bu iddiayı destekliyor mu?

İddia: {iddia}

Yayın: {k['baslik']} ({k['yil'] or 'yıl yok'})
Eldeki metin: {duzey}
<metin>
{parca}
</metin>

Kurallar:
- "destekliyor": metin iddianın tamamını, aynı yönde ve aynı kapsamda söylüyor.
- "kısmen": yalnızca bir bölümünü söylüyor, ya da iddia bulguyu abartıyor (ör. ilişkiyi neden gibi yazmak, örneklemi genellemek).
- "çelişiyor": metin tersini söylüyor.
- "desteklemiyor": metin konuyla ilgili ama iddiayı söylemiyor ya da konu başka.
- "yetersiz": eldeki metin karar vermeye yetmiyor (ör. yalnızca öz var ve ayrıntı özde yok).
- alinti: kararı gösteren cümleyi metinden harfi harfine, kendi dilinde kopyala. Uygun cümle yoksa boş bırak.
{{"karar": "...", "alinti": "...", "gerekce": "Türkçe tek cümle"}}""")
    if not isinstance(y, dict):
        return {**s, "karar": "DOĞRULANAMADI", "gerekce": "Model okunabilir bir yanıt vermedi."}
    karar = {"destekliyor": "DESTEKLİYOR", "kısmen": "KISMEN", "kismen": "KISMEN", "çelişiyor": "ÇELİŞİYOR", "desteklemiyor": "DESTEKLEMİYOR"}.get(str(y.get("karar", "")).strip().lower(), "DOĞRULANAMADI")
    s["alinti"], s["gerekce"] = str(y.get("alinti") or "").strip(), str(y.get("gerekce") or "").strip()
    if s["alinti"] and not O.alinti_var(s["alinti"], parca):
        s["alinti"] = ""
        s["notlar"].append("modelin verdiği alıntı kaynakta bulunamadı ve atıldı")
    if karar in ("DESTEKLİYOR", "KISMEN", "ÇELİŞİYOR") and not s["alinti"]:
        s["notlar"].append(f"model “{kucuk(karar)}” dedi ama kaynakta geçen bir alıntı gösteremedi")
        karar = "DOĞRULANAMADI"
    if karar == "DESTEKLEMİYOR" and duzey == "öz":
        karar = "DOĞRULANAMADI"
        s["notlar"].append("özde bu iddia yok; tam metinde olabilir")
    if s["alinti"]:
        yalin = re.sub(r"\([^()]*(?:19|20)\d\d[^()]*\)|\[[^\]]*\]", " ", iddia)      # atıfın yılı ve numarası iddia sayılmaz
        eksik = O.sayilar(yalin) - O.sayilar(parca)
        if eksik:
            s["notlar"].append("iddiadaki şu sayılar kaynakta rakamla geçmiyor: " + ", ".join(sorted(eksik)))
            karar = "KISMEN" if karar == "DESTEKLİYOR" else karar
    return {**s, "karar": karar}


def _iddia_metin(s) -> str:
    out = f"{s['karar']}: {s['iddia'][:300]}\n  Kaynak: [{s['kimlik']}] {s['kayit']['baslik'][:140]} ({s['duzey'] or 'metin yok'})"
    return out + (f"\n  Kaynaktan: “{s['alinti']}”" if s["alinti"] else "") + (f"\n  Gerekçe: {s['gerekce']}" if s["gerekce"] else "") + "".join(f"\n  Not: {x}" for x in s["notlar"])


def _iddia_html(s) -> str:
    return (f'<div class="kart"><span class="d {SINIF[s["karar"]]}">{O.e(s["karar"])}</span> {O.e(s["iddia"])}' + (f"<blockquote>{O.e(s['alinti'])}</blockquote>" if s["alinti"] else "")
            + f"<div>{O.e(s['gerekce'])}</div><small>{O.e(s['kayit']['baslik'])} · dayanak: {O.e(s['duzey'] or 'metin yok')} {O.bag(s['kayit']['url'])}</small>" + "".join(f"<small>{O.e(x)}</small>" for x in s["notlar"]) + "</div>")


# ---------------------------------------------------------------- metindeki atıflar
KISALTMA = re.compile(r"\b(vd|vb|vs|bkz|ör|örn|s|ss|et al|al|e\.g|i\.e|Dr|Prof|No|Şek|Fig|M\.Ö|M\.S|ca|[A-ZÇĞİÖŞÜ])\.")
AD = r"[A-ZÇĞİÖŞÜ][\w’'\-]+"
COK = r"(?:\s+(?:vd\.?|ve ark\.?|ve diğerleri|et al\.?))?"
YIL = r"((?:19|20)\d\d)[a-z]?"


def cumleler(metin: str) -> list[str]:
    t = re.sub(r"\s+", " ", KISALTMA.sub(lambda m: m.group(0)[:-1] + "\x00", metin))
    return [x.replace("\x00", ".").strip() for x in re.split(r"(?<=[.!?])\s+(?=[\"“(]?[A-ZÇĞİÖŞÜ0-9])", t) if x.strip()]


def atiflar(cumle: str) -> list[tuple[str, object]]:
    """[('kimlik', x) | ('no', n) | ('yazar', (soyad, yıl))]"""
    out: list = [("kimlik", x) for g in re.findall(r"\[(@[^\]]+)\]", cumle) for x in re.findall(r"@([\w:.-]+)", g)]
    for g in re.findall(r"\[(\d+(?:\s*[,;–-]\s*\d+)*)\]", cumle):
        for p in re.split(r"[,;]", g):
            u = [int(x) for x in re.findall(r"\d+", p)]
            out += [("no", n) for n in (range(u[0], min(u[-1], u[0] + 30) + 1) if len(u) > 1 else u)]
    for g in re.findall(r"\(([^()]*(?:19|20)\d\d[^()]*)\)", cumle):
        for p in g.split(";"):
            m = re.match(rf"\s*(?:bkz\.?|ör\.?|see|e\.g\.,?)?\s*({AD}(?:\s{AD})?).*?,?\s*{YIL}", p.strip())
            if m:
                out.append(("yazar", (m.group(1), int(m.group(2)))))
    for m in re.finditer(rf"({AD})(?:\s+(?:ve|and|&)\s+{AD})?{COK}(?:['’]\w+)?\s*\({YIL}", cumle):
        out.append(("yazar", (re.sub(r"['’]\w+$", "", m.group(1)), int(m.group(2)))))
    return list(dict.fromkeys(out))


def _esle(tur, x, kaynaklar: list[dict]) -> int | None:
    for i, a in enumerate(kaynaklar):
        if tur == "kimlik" and a.get("kimlik") == x:
            return i
        if tur == "no":
            m = re.match(r"\s*\[?(\d+)[\].)]", a.get("satir", ""))
            if (int(m.group(1)) if m else i + 1) == x:
                return i
        if tur == "yazar" and a["yil"] == x[1]:
            ilk = K.sade(a["soyadlar"][0] if a["soyadlar"] else a["ham"].split(",")[0].split(" ")[0])
            if ilk and (ilk == K.sade(x[0]) or K.sade(x[0]).split()[0] in ilk.split() or ilk.split()[-1] == K.sade(x[0]).split()[-1]):
                return i
    return None


# ---------------------------------------------------------------- araçlar
def kaynak_denetle(kaynaklar: list[str] | None = None, dosya: str = "") -> str:
    """Kaynakların varlığını, künyesini ve geri çekilme durumunu denetler."""
    l = _topla(kaynaklar, dosya)
    if not l:
        raise ValueError("Denetlenecek kaynak bulunamadı. Künye, DOI, kaynakça kimliği veya kaynakçası olan bir dosya verin.")
    r = _hepsi(l[:100])
    sira = ["GERİ ÇEKİLMİŞ", "DOI GEÇERSİZ", "UYUŞMUYOR", "BULUNAMADI", "DENETLENEMEDİ", "DOĞRULANDI"]
    r.sort(key=lambda x: sira.index(x["durum"]))
    f = O.html_yaz("kaynak-denetimi", "Kaynak denetimi", f"<p>{O.e(_ozet(r))}</p><p class='not'>{O.e(NOT)}</p>" + "".join(map(_kaynak_html, r)))
    return f"{len(r)} kaynak: {_ozet(r)}" + (f" (ilk 100 / {len(l)})" if len(l) > 100 else "") + f"\nRapor: {f}\n{NOT}\n\n" + "\n".join(map(_kaynak_metin, r))


def iddia_denetle(iddia: str, kaynak: str = "", dosya: str = "") -> str:
    """Bir cümledeki iddiayı verilen kaynakla karşılaştırır."""
    if not kaynak and not dosya:
        raise ValueError("Kaynak kimliği, DOI veya yayının dosyasını verin.")
    a, k = O.coz(kaynak) if kaynak else (Path(dosya).stem, V.kayit("dosya", baslik=Path(dosya).stem))
    on = ""
    if k["doi"]:
        d = denetle_doi(k["doi"])
        if d["durum"] != "DOĞRULANDI":
            on = f"DİKKAT, kaynak {d['durum']}: {_bildirim(d) or d['neden']}\n"
    return on + _iddia_metin(yargila(iddia, a, k, dosya))


def makale_denetle(dosya: str, azami_iddia: int = 40) -> str:
    """Bir metnin bütün kaynaklarını ve atıf verilen cümlelerini denetler."""
    f = O.girdi_yolu(dosya)
    metin = O.dosya_metni(dosya)
    satir = kaynak_satirlari(metin, f.suffix.lower() == ".pdf")
    if satir:
        govde = metin[:metin.rfind(satir[0][:40])] if satir[0][:40] in metin else metin
        kaynaklar = [{**coz_girdi(s), "satir": s} for s in satir]
    else:
        govde, kaynaklar = metin, []
    kay = K.oku()
    for a in dict.fromkeys(x for g in re.findall(r"\[(@[^\]]+)\]", govde) for x in re.findall(r"@([\w:.-]+)", g)):
        if a in kay:
            kaynaklar.append(_kayittan(a, kay[a]))
    if not kaynaklar:
        raise ValueError("Metinde kaynakça bölümü veya projedeki kaynakçaya ait [@kimlik] atıfı bulunamadı.")
    ciftler, kopuk, anilan = [], [], set()
    for c in cumleler(re.sub(r"(?m)^#.*$", "", govde)):
        for tur, x in atiflar(c):
            i = _esle(tur, x, kaynaklar)
            if i is None:
                kopuk.append(f"{x if tur != 'yazar' else f'{x[0]}, {x[1]}'}: {c[:140]}")
            else:
                anilan.add(i)
                ciftler.append((c, i))
    sonuc = _hepsi(kaynaklar[:100])
    sinir = max(0, min(150, int(azami_iddia)))
    secili = [(c, i) for c, i in dict.fromkeys(ciftler) if i < len(sonuc)]

    def tek(p):
        c, i = p
        s = sonuc[i]
        k = s["kayit"] if s["kayit"] and s["durum"] in ("DOĞRULANDI", "GERİ ÇEKİLMİŞ") else None
        if k is None:
            return {"iddia": c, "kimlik": str(i + 1), "kayit": V.kayit("", baslik=s["girdi"][:200]), "duzey": "", "alinti": "", "gerekce": f"Kaynağın kendisi doğrulanmadı ({kucuk(s['durum'])}), bu yüzden iddia denetlenmedi.", "notlar": [], "karar": "DOĞRULANAMADI"}
        a = kaynaklar[i].get("kimlik") or k["doi"] or str(i + 1)
        try:
            r = yargila(c, a, {**k, "oz": k["oz"] or kay.get(a, {}).get("oz", "")})
        except RuntimeError as e:
            r = {"iddia": c, "kimlik": a, "kayit": k, "duzey": "", "alinti": "", "gerekce": str(e)[:200], "notlar": [], "karar": "DOĞRULANAMADI"}
        if s["durum"] == "GERİ ÇEKİLMİŞ":
            r["notlar"].append("BU KAYNAK GERİ ÇEKİLMİŞ")
        print(f"iddia {r['karar']}: {c[:70]}", file=sys.stderr)
        return r
    with ThreadPoolExecutor(3) as h:
        iddialar = list(h.map(tek, secili[:sinir]))
    atifsiz = [kaynaklar[i]["ham"][:160] for i in range(len(kaynaklar)) if i not in anilan]
    say: dict = {}
    for x in iddialar:
        say[x["karar"]] = say.get(x["karar"], 0) + 1
    iozet = ", ".join(f"{n} {kucuk(a)}" for a, n in say.items()) or "iddia denetlenmedi"
    kalan = len(secili) - len(iddialar)
    liste = lambda ad, l: f"<h2>{ad}</h2>" + "".join(f'<div class="kart">{O.e(x)}</div>' for x in l) if l else ""
    sira = ["ÇELİŞİYOR", "DESTEKLEMİYOR", "DOĞRULANAMADI", "KISMEN", "DESTEKLİYOR"]
    idd = sorted(iddialar, key=lambda x: sira.index(x["karar"]))
    rapor = O.html_yaz(f"{f.stem}-denetim", f"Kaynak ve iddia denetimi: {f.name}", f"<p>Kaynaklar: {O.e(_ozet(sonuc))}. İddialar: {O.e(iozet)}{f', {kalan} iddia sınır nedeniyle denetlenmedi' if kalan else ''}.</p>"
                       f"<p class='not'>{O.e(NOT)} İddia kararlarını model verir; alıntının kaynakta geçtiği ayrıca denetlenir. Son kararı siz verin.</p>"
                       + liste("Kaynakçada karşılığı olmayan atıflar", kopuk) + liste("Metinde atıf verilmeyen kaynaklar", atifsiz)
                       + "<h2>Atıf verilen cümleler</h2>" + "".join(map(_iddia_html, idd)) + "<h2>Kaynaklar</h2>" + "".join(map(_kaynak_html, sonuc)))
    p = [f"Kaynaklar: {_ozet(sonuc)}", f"İddialar: {iozet}" + (f"; {kalan} iddia sınır nedeniyle denetlenmedi" if kalan else ""), f"Rapor: {rapor}", NOT]
    if kopuk:
        p += ["", "Kaynakçada karşılığı olmayan atıflar:", *kopuk[:30]]
    if atifsiz:
        p += ["", "Metinde atıf verilmeyen kaynaklar:", *atifsiz[:30]]
    return "\n".join(p + ["", *[_iddia_metin(x) for x in idd if x["karar"] != "DESTEKLİYOR"][:30], "", *[_kaynak_metin(x) for x in sonuc if x["durum"] != "DOĞRULANDI" or x["bildirim"]]])
