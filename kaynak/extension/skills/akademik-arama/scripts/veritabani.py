"""Akademik veritabanlarının resmi API istemcileri. Her arama fonksiyonu ortak kayıt sözlükleri döndürür.

Kayıtlar yalnızca sunucudan gelen veriyle doldurulur; eksik alan boş kalır.
"""
from __future__ import annotations

import html
import json
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from evren_sdk import ayar

KIMLIK = "NogAiStudio/1.1"
_kilit: dict[str, threading.Lock] = {}
_son: dict[str, float] = {}
_ana = threading.Lock()
# Sunucuların yayımladığı sınırların altında kalmak için iki istek arasındaki en kısa süre (sn).
ARALIK = {"export.arxiv.org": 3.0, "api.semanticscholar.org": 1.1, "eutils.ncbi.nlm.nih.gov": 0.4, "search.trdizin.gov.tr": 1.0, "api.clarivate.com": 1.0}


class SunucuHatasi(RuntimeError):
    pass


def indir(adres: str, param: dict | None = None, baslik: dict | None = None, ham: bool = False, sinir: int = 60_000_000):
    """GET isteği; hız sınırına uyar, 429 ve 503'te iki kez bekleyip yeniden dener."""
    host = urllib.parse.urlsplit(adres).hostname or ""
    tam = adres + ("?" + urllib.parse.urlencode({k: v for k, v in (param or {}).items() if v not in (None, "")}) if param else "")
    with _ana:
        kilit = _kilit.setdefault(host, threading.Lock())
    with kilit:
        for deneme in range(3):
            bekle = ARALIK.get(host, 0.25) - (time.monotonic() - _son.get(host, -99))
            if bekle > 0:
                time.sleep(bekle)
            try:
                istek = urllib.request.Request(tam, headers={"User-Agent": KIMLIK, "Accept": "*/*", **(baslik or {})})
                with urllib.request.urlopen(istek, timeout=30) as y:
                    veri = y.read(sinir + 1)
                if len(veri) > sinir:
                    raise SunucuHatasi("yanıt çok büyük")
                return veri if ham else json.loads(veri.decode("utf-8", "replace"))
            except urllib.error.HTTPError as e:
                if e.code in (429, 503) and deneme < 2:
                    sure = e.headers.get("Retry-After") or ""
                    time.sleep(min(15, int(sure)) if sure.isdigit() else 2 * (deneme + 1))
                    continue
                ek = {401: "anahtar kabul edilmedi", 403: "erişim izni yok", 404: "kayıt bulunamadı", 429: "istek sınırı doldu, biraz sonra yeniden deneyin"}.get(e.code, "sunucu hatası")
                raise SunucuHatasi(f"{ek} (HTTP {e.code})") from None
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                if deneme < 1:
                    continue
                raise SunucuHatasi(f"{host} adresine ulaşılamadı: {getattr(e, 'reason', e)}") from None
            except json.JSONDecodeError:
                raise SunucuHatasi("beklenmeyen yanıt biçimi") from None
            finally:
                _son[host] = time.monotonic()


def temiz(t) -> str:
    t = html.unescape(re.sub(r"<[^>]+>", " ", html.unescape(str(t or ""))))
    return re.sub(r"\s+", " ", t).strip()


def doi_temiz(d) -> str:
    m = re.search(r"10\.\d{4,9}/[^\s\"<>]+", str(d or ""))
    return m.group(0).rstrip(".,;)").lower() if m else ""


def kayit(kaynak, **k) -> dict:
    r = {"baslik": "", "yazarlar": [], "yil": None, "dergi": "", "cilt": "", "sayi": "", "sayfa": "", "yayinci": "", "tur": "makale", "doi": "", "oz": "", "atif": None, "acik_pdf": "", "url": "", "kaynaklar": [kaynak], "no": {}}
    r.update({a: v for a, v in k.items() if v not in (None, "")})
    r["baslik"], r["oz"], r["dergi"], r["doi"] = temiz(r["baslik"]).rstrip("."), temiz(r["oz"]), temiz(r["dergi"]), doi_temiz(r["doi"])
    r["yazarlar"] = [y for y in (temiz(a) for a in r["yazarlar"]) if y]
    try:
        r["yil"] = int(str(r["yil"])[:4]) if r["yil"] else None
    except ValueError:
        r["yil"] = None
    r["url"] = r["url"] or (f"https://doi.org/{r['doi']}" if r["doi"] else "")
    for a in ("url", "acik_pdf"):
        if not re.match(r"https?://", r[a]):
            r[a] = ""
    return r


TUR = {"journal-article": "makale", "article": "makale", "review": "makale", "book": "kitap", "monograph": "kitap", "edited-book": "kitap", "book-chapter": "kitap bölümü", "proceedings-article": "bildiri",
       "dissertation": "tez", "posted-content": "ön baskı", "preprint": "ön baskı", "report": "rapor", "dataset": "veri seti"}


# ---------------------------------------------------------------- OpenAlex
def _oa_kayit(w: dict) -> dict:
    yer = w.get("primary_location") or {}
    kaynak = yer.get("source") or {}
    b = w.get("biblio") or {}
    ters = w.get("abstract_inverted_index") or {}
    oz = " ".join(k for _, k in sorted((i, k) for k, l in ters.items() for i in l))
    sayfa = "-".join(x for x in dict.fromkeys([b.get("first_page"), b.get("last_page")]) if x)
    return kayit("openalex", baslik=w.get("display_name") or w.get("title"), yazarlar=[(a.get("author") or {}).get("display_name") for a in w.get("authorships") or []], yil=w.get("publication_year"),
                 dergi=kaynak.get("display_name"), yayinci=kaynak.get("host_organization_name"), cilt=b.get("volume"), sayi=b.get("issue"), sayfa=sayfa, tur=TUR.get(w.get("type"), w.get("type")), doi=w.get("doi"), oz=oz, atif=w.get("cited_by_count"),
                 acik_pdf=((w.get("best_oa_location") or {}).get("pdf_url")), url=yer.get("landing_page_url"), no={"openalex": str(w.get("id", "")).rsplit("/", 1)[-1]})


def _oa(yol="works", **p):
    return indir("https://api.openalex.org/" + yol, {**p, "api_key": ayar("OPENALEX_KEY", "")})


def openalex(q, bas, son, adet, sirala, acik):
    f = [f"publication_year:{bas or ''}-{son or ''}"] if bas or son else []
    if acik:
        f.append("is_oa:true")
    s = {"atif": "cited_by_count:desc", "yeni": "publication_date:desc"}.get(sirala)
    return [_oa_kayit(w) for w in _oa(search=q, filter=",".join(f), sort=s, per_page=adet).get("results", [])]


def openalex_doi(doi):
    return _oa("works/doi:" + urllib.parse.quote(doi, safe="/"))


def openalex_iliski(doi, yon, adet):
    """yon: 'atif_yapan' bu yayına atıf yapanlar, 'kaynakca' bu yayının kaynakları."""
    w = openalex_doi(doi)
    no = str(w["id"]).rsplit("/", 1)[-1]
    if yon == "atif_yapan":
        y = _oa(filter=f"cites:{no}", sort="cited_by_count:desc", per_page=adet)
        return [_oa_kayit(x) for x in y.get("results", [])], (y.get("meta") or {}).get("count", 0)
    ref = [str(x).rsplit("/", 1)[-1] for x in w.get("referenced_works") or []]
    if not ref:
        return [], 0
    y = _oa(filter="openalex:" + "|".join(ref[:100]), sort="cited_by_count:desc", per_page=min(adet, 100))
    return [_oa_kayit(x) for x in y.get("results", [])], len(ref)


# ---------------------------------------------------------------- Crossref
def _cr(yol, **p):
    return indir("https://api.crossref.org/" + yol, {**p, "mailto": ayar("ILETISIM_EPOSTA", "")})["message"]


def cr_kayit(m: dict) -> dict:
    tarih = next((m[k]["date-parts"][0][0] for k in ("published-print", "published-online", "published", "issued", "created") if (m.get(k) or {}).get("date-parts", [[None]])[0][0]), None)
    y = [f"{a.get('family', '')}, {a.get('given', '')}".strip(", ") if a.get("family") else a.get("name", "") for a in m.get("author") or m.get("editor") or []]
    baslik = (m.get("title") or [""])[0]
    if m.get("subtitle") and m["subtitle"][0] and m["subtitle"][0].lower() not in baslik.lower():
        baslik += ": " + m["subtitle"][0]
    return kayit("crossref", baslik=baslik, yazarlar=y, yil=tarih, dergi=(m.get("container-title") or [""])[0], cilt=m.get("volume"), sayi=m.get("issue"), sayfa=m.get("page") or m.get("article-number"), yayinci=m.get("publisher"),
                 tur=TUR.get(m.get("type"), m.get("type")), doi=m.get("DOI"), oz=re.sub(r"^\s*(Abstract|Özet|Öz)\s+", "", temiz(m.get("abstract"))), atif=m.get("is-referenced-by-count"), url=m.get("URL"))


def crossref(q, bas, son, adet, sirala, acik):
    f = [x for x in (f"from-pub-date:{bas}" if bas else "", f"until-pub-date:{son}" if son else "") if x]
    s = {"atif": "is-referenced-by-count", "yeni": "published"}.get(sirala)
    p = {"query.bibliographic": q, "rows": adet, "filter": ",".join(f), "sort": s, "order": "desc" if s else None}
    return [cr_kayit(m) for m in _cr("works", **p).get("items", []) if m.get("title")]


def crossref_doi(doi):
    return cr_kayit(_cr("works/" + urllib.parse.quote(doi, safe="/")))


# ---------------------------------------------------------------- Semantic Scholar
def semanticscholar(q, bas, son, adet, sirala, acik):
    a = ayar("SEMANTIC_SCHOLAR_KEY", "")
    p = {"query": q, "limit": adet, "year": f"{bas or ''}-{son or ''}" if bas or son else None,
         "fields": "title,abstract,year,venue,journal,authors,externalIds,citationCount,openAccessPdf,publicationTypes,url"}
    if acik:
        p["openAccessPdf"] = "true"
    out = []
    for m in indir("https://api.semanticscholar.org/graph/v1/paper/search", p, {"x-api-key": a} if a else None).get("data") or []:
        j = m.get("journal") or {}
        t = m.get("publicationTypes") or []
        out.append(kayit("semanticscholar", baslik=m.get("title"), yazarlar=[x.get("name") for x in m.get("authors") or []], yil=m.get("year"), dergi=j.get("name") or m.get("venue"), cilt=j.get("volume"), sayfa=j.get("pages"),
                         tur="bildiri" if "Conference" in t else "makale", doi=(m.get("externalIds") or {}).get("DOI"), oz=m.get("abstract"), atif=m.get("citationCount"), acik_pdf=(m.get("openAccessPdf") or {}).get("url"), url=m.get("url")))
    return out


# ---------------------------------------------------------------- PubMed
def _metin(e, yol):
    x = e.find(yol) if e is not None else None
    return "".join(x.itertext()).strip() if x is not None else ""


def pubmed(q, bas, son, adet, sirala, acik):
    taban = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    if acik:
        q = f"({q}) AND free full text[sb]"
    p = {"db": "pubmed", "term": q, "retmode": "json", "retmax": adet, "sort": "pub_date" if sirala == "yeni" else "relevance", "tool": "NogAiStudio"}
    if bas or son:
        p.update(datetype="pdat", mindate=bas or 1800, maxdate=son or time.localtime().tm_year + 1)
    no = indir(taban + "esearch.fcgi", p)["esearchresult"].get("idlist", [])
    if not no:
        return []
    kok = ET.fromstring(indir(taban + "efetch.fcgi", {"db": "pubmed", "id": ",".join(no), "retmode": "xml", "tool": "NogAiStudio"}, ham=True))
    out = []
    for m in kok.iter("PubmedArticle"):
        a = m.find("MedlineCitation/Article")
        if a is None:
            continue
        pmid = _metin(m, "MedlineCitation/PMID")
        kim = {x.get("IdType"): (x.text or "") for x in m.findall("PubmedData/ArticleIdList/ArticleId")}
        yil = _metin(a, "Journal/JournalIssue/PubDate/Year") or _metin(a, "Journal/JournalIssue/PubDate/MedlineDate")[:4]
        oz = " ".join((f"{x.get('Label')}: " if x.get("Label") else "") + "".join(x.itertext()) for x in a.findall("Abstract/AbstractText"))
        yaz = [f"{_metin(y, 'LastName')}, {_metin(y, 'ForeName') or _metin(y, 'Initials')}".strip(", ") if y.find("LastName") is not None else _metin(y, "CollectiveName") for y in a.findall("AuthorList/Author")]
        out.append(kayit("pubmed", baslik=_metin(a, "ArticleTitle"), yazarlar=yaz, yil=yil, dergi=_metin(a, "Journal/Title"), cilt=_metin(a, "Journal/JournalIssue/Volume"), sayi=_metin(a, "Journal/JournalIssue/Issue"), sayfa=_metin(a, "Pagination/MedlinePgn"),
                         doi=kim.get("doi"), oz=oz, url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/", no={"pmid": pmid, **({"pmcid": kim["pmc"]} if kim.get("pmc") else {})}))
    return out


# ---------------------------------------------------------------- arXiv
def arxiv(q, bas, son, adet, sirala, acik):
    sozcuk = re.findall(r'"[^"]+"|[^\s"]+', re.sub(r"[()\\:]", " ", q))
    s = " AND ".join(f"all:{k}" for k in sozcuk if k.upper() not in ("AND", "OR", "NOT")) or f"all:{q}"
    if bas or son:
        s = f"({s}) AND submittedDate:[{bas or 1990}01010000 TO {son or 2100}12312359]"
    p = {"search_query": s, "max_results": adet, "sortBy": "submittedDate" if sirala == "yeni" else "relevance", "sortOrder": "descending"}
    A, X = "{http://www.w3.org/2005/Atom}", "{http://arxiv.org/schemas/atom}"
    out = []
    for e in ET.fromstring(indir("https://export.arxiv.org/api/query", p, ham=True)).iter(A + "entry"):
        url = _metin(e, A + "id")
        no = re.sub(r"v\d+$", "", url.rsplit("/abs/", 1)[-1])
        if "/abs/" not in url:
            continue
        doi = _metin(e, X + "doi")
        out.append(kayit("arxiv", baslik=_metin(e, A + "title"), yazarlar=[_metin(y, A + "name") for y in e.findall(A + "author")], yil=_metin(e, A + "published")[:4], dergi=f"arXiv:{no}", tur="ön baskı",
                         doi=doi or f"10.48550/arXiv.{no}", oz=_metin(e, A + "summary"), acik_pdf=f"https://arxiv.org/pdf/{no}", url=url.replace("http:", "https:"), no={"arxiv": no}))
    return out


# ---------------------------------------------------------------- ERIC, DOAJ
def eric(q, bas, son, adet, sirala, acik):
    if bas or son:
        q = f"({q}) AND publicationdateyear:[{bas or 1900} TO {son or 2100}]"
    out = []
    for m in indir("https://api.ies.ed.gov/eric/", {"search": q, "format": "json", "rows": adet}).get("response", {}).get("docs", []):
        no = m.get("id", "")
        out.append(kayit("eric", baslik=m.get("title"), yazarlar=m.get("author") or [], yil=m.get("publicationdateyear"), dergi=m.get("source"), tur="makale" if no.startswith("EJ") else "rapor", doi=m.get("url"), oz=m.get("description"),
                         url=f"https://eric.ed.gov/?id={no}", acik_pdf=f"https://files.eric.ed.gov/fulltext/{no}.pdf" if m.get("e_fulltextauth") in (1, "1", "T") else "", no={"eric": no}))
    return out


def doaj(q, bas, son, adet, sirala, acik):
    if bas or son:
        q = f"({q}) AND bibjson.year:[{bas or 1900} TO {son or 2100}]"
    p = {"pageSize": adet, **({"sort": "created_date:desc"} if sirala == "yeni" else {})}
    out = []
    for m in indir("https://doaj.org/api/search/articles/" + urllib.parse.quote(q, safe=""), p).get("results", []):
        b = m.get("bibjson") or {}
        j = b.get("journal") or {}
        out.append(kayit("doaj", baslik=b.get("title"), yazarlar=[a.get("name") for a in b.get("author") or []], yil=b.get("year"), dergi=j.get("title"), cilt=j.get("volume"), sayi=j.get("number"), yayinci=j.get("publisher"),
                         sayfa="-".join(x for x in (b.get("start_page"), b.get("end_page")) if x), doi=next((i.get("id") for i in b.get("identifier") or [] if str(i.get("type")).lower() == "doi"), ""), oz=b.get("abstract"),
                         url=next((x.get("url") for x in b.get("link") or []), "")))
    return out


# ---------------------------------------------------------------- TR Dizin (development.trdizin.gov.tr)
def _ilk(d, *adlar):
    """Alan adı sürüme göre değişebildiği için bilinen adları sırayla dener."""
    for a in adlar:
        v = d.get(a) if isinstance(d, dict) else None
        if isinstance(v, dict):
            v = v.get("name") or v.get("title") or v.get("value")
        if v not in (None, "", []):
            return v
    return ""


def trdizin_kayit(m: dict) -> dict:
    ozler = [o for o in m.get("abstracts") or [] if isinstance(o, dict)]
    tr = next((o for o in ozler if str(_ilk(o, "language", "languageCode")).upper().startswith("TUR") or str(_ilk(o, "language")).upper() == "TR"), ozler[0] if ozler else {})
    yaz = [_ilk(a, "inPublicationName", "name", "authorName", "fullName") if isinstance(a, dict) else a for a in m.get("authors") or []]
    j = m.get("journal") if isinstance(m.get("journal"), dict) else {"name": m.get("journal")}
    s = m.get("issue") if isinstance(m.get("issue"), dict) else {"number": m.get("issue")}
    no = str(m.get("id") or "")
    return kayit("trdizin", baslik=_ilk(tr, "title") or _ilk(m, "title", "orderTitle"), yazarlar=yaz, yil=_ilk(m, "publicationYear") or _ilk(s, "year"), dergi=_ilk(j, "name", "title"), cilt=_ilk(s, "volume") or _ilk(m, "volume"), sayi=_ilk(s, "number"),
                 sayfa="-".join(str(x) for x in (m.get("startPage"), m.get("endPage")) if x), doi=m.get("doi"), oz=_ilk(tr, "abstract", "abstractText"), atif=m.get("orderCitationCount"),
                 url=f"https://search.trdizin.gov.tr/tr/yayin/detay/{no}" if no else "", no={"trdizin": no, **({"trdizin_pdf": m["pdf"]} if isinstance(m.get("pdf"), str) and m["pdf"] else {})})


def trdizin(q, bas, son, adet, sirala, acik):
    # Yayımlanan sınır: Türkiye dışı adresler için dakikada 60 istek. limit yalnızca 10, 20, 50, 100 olabilir.
    p = [("q", q), ("order", "relevance-DESC"), ("page", 1), ("limit", next(x for x in (10, 20, 50, 100) if x >= min(adet, 100)))]
    if bas or son:
        ilk, sonra = bas or (son - 15), son or time.localtime().tm_year
        p += [("facet-publication_year", y) for y in range(max(ilk, sonra - 40), sonra + 1)]
    if acik:
        p.append(("facet-accessType", "OPEN"))
    y = indir("https://search.trdizin.gov.tr/api/defaultSearch/publication/?" + urllib.parse.urlencode(p))
    r = [trdizin_kayit(h.get("_source") or {}) for h in (y.get("hits") or {}).get("hits", [])]
    if sirala:
        r.sort(key=lambda k: -((k["atif"] if sirala == "atif" else k["yil"]) or 0))
    return r[:adet]


def trdizin_pdf(no: str) -> str:
    y = indir(f"https://search.trdizin.gov.tr/api/getFile/{urllib.parse.quote(no, safe='')}", {"showViewer": "false"})
    return y if isinstance(y, str) else ""


# ---------------------------------------------------------------- abonelik isteyenler
def scopus(q, bas, son, adet, sirala, acik):
    b = {"X-ELS-APIKey": ayar("SCOPUS_KEY"), "Accept": "application/json"}
    if ayar("SCOPUS_INSTTOKEN", ""):
        b["X-ELS-Insttoken"] = ayar("SCOPUS_INSTTOKEN")
    if not re.search(r"[A-Z-]+\(", q):
        q = f"TITLE-ABS-KEY({q})"
    if acik:
        q += " AND OPENACCESS(1)"
    p = {"query": q, "count": min(adet, 25), "date": f"{bas or 1900}-{son or time.localtime().tm_year + 1}" if bas or son else None, "sort": {"atif": "-citedby-count", "yeni": "-coverDate"}.get(sirala)}
    out = []
    for m in indir("https://api.elsevier.com/content/search/scopus", p, b).get("search-results", {}).get("entry", []):
        if m.get("error"):
            continue
        # Standart görünüm yalnızca ilk yazarı verir; tam künye DOI ile Crossref'ten tamamlanır.
        r = kayit("scopus", baslik=m.get("dc:title"), yazarlar=[m.get("dc:creator")], yil=m.get("prism:coverDate"), dergi=m.get("prism:publicationName"), cilt=m.get("prism:volume"), sayi=m.get("prism:issueIdentifier"), sayfa=m.get("prism:pageRange"),
                  doi=m.get("prism:doi"), oz=m.get("dc:description"), atif=int(m.get("citedby-count") or 0), url=next((x.get("@href") for x in m.get("link") or [] if x.get("@ref") == "scopus"), ""), no={"scopus": m.get("eid", "")})
        r["yarim"] = True
        out.append(r)
    return out


def wos(q, bas, son, adet, sirala, acik):
    if not re.search(r"\b[A-Z]{2}=", q):
        q = f"TS=({q})"
    if bas or son:
        q += f" AND PY=({bas or 1900}-{son or time.localtime().tm_year + 1})"
    p = {"db": "WOS", "q": q, "limit": min(adet, 50), "page": 1, "sortField": {"atif": "TC D", "yeni": "PY D"}.get(sirala, "RS D")}
    out = []
    for m in indir("https://api.clarivate.com/apis/wos-starter/v1/documents", p, {"X-ApiKey": ayar("WOS_KEY")}).get("hits", []):
        s, i = m.get("source") or {}, m.get("identifiers") or {}
        out.append(kayit("wos", baslik=m.get("title"), yazarlar=[a.get("displayName") for a in (m.get("names") or {}).get("authors") or []], yil=s.get("publishYear"), dergi=str(s.get("sourceTitle") or "").title(), cilt=s.get("volume"), sayi=s.get("issue"),
                         sayfa=(s.get("pages") or {}).get("range"), doi=i.get("doi"), atif=next((c.get("count") for c in m.get("citations") or []), None), url=(m.get("links") or {}).get("record"), no={"wos": m.get("uid", "")}))
    return out


def ieee(q, bas, son, adet, sirala, acik):
    p = {"apikey": ayar("IEEE_KEY"), "querytext": q, "format": "json", "max_records": adet, "start_year": bas or None, "end_year": son or None, "open_access": "True" if acik else None}
    if sirala == "yeni":
        p.update(sort_field="publication_year", sort_order="desc")
    out = []
    for m in indir("https://ieeexploreapi.ieee.org/api/v1/search/articles", p).get("articles", []):
        y = m.get("authors") or {}
        y = y.get("authors", []) if isinstance(y, dict) else y
        out.append(kayit("ieee", baslik=m.get("title"), yazarlar=[a.get("full_name") for a in y], yil=m.get("publication_year"), dergi=m.get("publication_title"), cilt=m.get("volume"), sayi=m.get("issue"), sayfa="-".join(str(x) for x in (m.get("start_page"), m.get("end_page")) if x),
                         yayinci=m.get("publisher"), tur="bildiri" if "onference" in str(m.get("content_type")) else "makale", doi=m.get("doi"), oz=m.get("abstract"), atif=m.get("citing_paper_count"), url=m.get("html_url")))
    return out


def springer(q, bas, son, adet, sirala, acik):
    # Yıl süzgeci anahtar türüne göre değiştiği için sonuç burada süzülür.
    out = []
    for m in indir("https://api.springernature.com/meta/v2/json", {"q": q, "p": min(25, adet * 2 if bas or son else adet), "s": 1, "api_key": ayar("SPRINGER_KEY")}).get("records", []):
        b, l = m.get("startingPage"), m.get("url") or []
        k = kayit("springer", baslik=m.get("title"), yazarlar=[a.get("creator") for a in m.get("creators") or []], yil=m.get("publicationDate"), dergi=m.get("publicationName"), cilt=m.get("volume"), sayi=m.get("number"), sayfa="-".join(x for x in (b, m.get("endingPage")) if x),
                  yayinci=m.get("publisher"), tur="kitap bölümü" if "Chapter" in str(m.get("contentType")) else "makale", doi=m.get("doi"), oz=m.get("abstract") if isinstance(m.get("abstract"), str) else "", url=l[0].get("value") if l and isinstance(l[0], dict) else "")
        if (not bas or (k["yil"] or 0) >= bas) and (not son or (k["yil"] or 9999) <= son) and (not acik or str(m.get("openaccess")).lower() == "true"):
            out.append(k)
    return out[:adet]


def core(q, bas, son, adet, sirala, acik):
    q = f"({q})" + (f" AND yearPublished>={bas}" if bas else "") + (f" AND yearPublished<={son}" if son else "")
    out = []
    for m in indir("https://api.core.ac.uk/v3/search/works", {"q": q, "limit": adet}, {"Authorization": "Bearer " + ayar("CORE_KEY")}).get("results", []):
        j = m.get("journals") or []
        out.append(kayit("core", baslik=m.get("title"), yazarlar=[a.get("name") if isinstance(a, dict) else a for a in m.get("authors") or []], yil=m.get("yearPublished"), dergi=j[0].get("title") if j and isinstance(j[0], dict) else "", yayinci=m.get("publisher"), doi=m.get("doi"),
                         oz=m.get("abstract"), atif=m.get("citationCount"), acik_pdf=m.get("downloadUrl"), url=f"https://core.ac.uk/works/{m.get('id')}"))
    return out


# ---------------------------------------------------------------- Avrupa
def europepmc(q, bas, son, adet, sirala, acik):
    if bas or son:
        q = f"({q}) AND PUB_YEAR:[{bas or 1800} TO {son or 2100}]"
    if acik:
        q += " AND OPEN_ACCESS:y"
    out = []
    for m in indir("https://www.ebi.ac.uk/europepmc/webservices/rest/search", {"query": q, "resultType": "core", "format": "json", "pageSize": adet, "sort": {"atif": "CITED desc", "yeni": "P_PDATE_D desc"}.get(sirala)}).get("resultList", {}).get("result", []):
        j = m.get("journalInfo") or {}
        pdf = next((u["url"] for u in (m.get("fullTextUrlList") or {}).get("fullTextUrl", []) if u.get("documentStyle") == "pdf" and u.get("availabilityCode") in ("OA", "F")), "")
        yaz = [f"{a['lastName']}, {a.get('firstName') or a.get('initials', '')}".strip(", ") if a.get("lastName") else a.get("collectiveName") or a.get("fullName") for a in (m.get("authorList") or {}).get("author", [])]
        out.append(kayit("europepmc", baslik=m.get("title"), yazarlar=yaz, yil=m.get("pubYear"), dergi=(j.get("journal") or {}).get("title") or (m.get("bookOrReportDetails") or {}).get("publisher"), cilt=j.get("volume"), sayi=j.get("issue"), sayfa=m.get("pageInfo"), tur="ön baskı" if m.get("source") == "PPR" else "makale",
                         doi=m.get("doi"), oz=m.get("abstractText"), atif=m.get("citedByCount"), acik_pdf=pdf, url=f"https://europepmc.org/article/{m.get('source')}/{m.get('id')}", no={"pmid": m["pmid"]} if m.get("pmid") else {}))
    return out


def openaire(q, bas, son, adet, sirala, acik):
    p = {"search": q, "type": "publication", "page": 1, "pageSize": adet, "fromPublicationDate": bas or None, "toPublicationDate": son or None, "bestOpenAccessRightLabel": "OPEN" if acik else None,
         "sortBy": {"atif": "citationCount DESC", "yeni": "publicationDate DESC"}.get(sirala, "relevance DESC")}
    out = []
    for m in indir("https://api.openaire.eu/graph/v3/research-products", p).get("results") or []:
        kap, ornek = m.get("container") or {}, m.get("instances") or []
        kim = [x for y in [m, *ornek] for x in (y.get("pids") or []) + (y.get("alternateIdentifiers") or [])]
        out.append(kayit("openaire", baslik=m.get("mainTitle"), yazarlar=[f"{a['surname']}, {a.get('name') or ''}".strip(", ") if a.get("surname") else a.get("fullName") for a in m.get("authors") or []], yil=m.get("publicationDate"), dergi=kap.get("name"), cilt=kap.get("vol"), sayi=kap.get("iss"),
                         sayfa="-".join(x for x in (kap.get("sp"), kap.get("ep")) if x), yayinci=m.get("publisher"), tur="tez" if any("hesis" in str(x.get("type")) for x in ornek) else "makale", doi=next((x.get("value") for x in kim if x.get("scheme") == "doi"), ""),
                         oz=(m.get("descriptions") or [""])[0], atif=((m.get("indicators") or {}).get("citationImpact") or {}).get("citationCount"), url=next((u for x in ornek for u in x.get("urls") or []), "")))
    return out


def hal(q, bas, son, adet, sirala, acik):
    p = {"q": q, "rows": adet, "wt": "json", "fl": "title_s,authLastNameFirstName_s,authFullName_s,producedDateY_i,journalTitle_s,bookTitle_s,volume_s,issue_s,page_s,docType_s,abstract_s,doiId_s,uri_s,fileMain_s",
         "fq": f"producedDateY_i:[{bas or 1800} TO {son or 2100}]" if bas or son else None, "sort": "producedDate_tdate desc" if sirala == "yeni" else None}
    tek = lambda v: v[0] if isinstance(v, list) and v else v
    tur = {"COMM": "bildiri", "COUV": "kitap bölümü", "OUV": "kitap", "THESE": "tez", "HDR": "tez", "REPORT": "rapor", "UNDEFINED": "ön baskı"}
    out = []
    for m in indir("https://api.archives-ouvertes.fr/search/", p).get("response", {}).get("docs", []):
        if acik and not m.get("fileMain_s"):
            continue
        out.append(kayit("hal", baslik=tek(m.get("title_s")), yazarlar=m.get("authFullName_s") or [], yil=m.get("producedDateY_i"), dergi=tek(m.get("journalTitle_s")) or tek(m.get("bookTitle_s")), cilt=tek(m.get("volume_s")), sayi=tek(m.get("issue_s")), sayfa=m.get("page_s"),
                         tur=tur.get(m.get("docType_s"), "makale"), doi=m.get("doiId_s"), oz=tek(m.get("abstract_s")), acik_pdf=m.get("fileMain_s"), url=m.get("uri_s")))
    return out


# ---------------------------------------------------------------- Çin
def cin(q, bas, son, adet, sirala, acik):
    """CNKI'nin açık API'si yok; Çin yayınları OpenAlex'ten süzülür.

    Çince sorguda Çince yazılmış yayınlar, başka dildeki sorguda Çin kurumlarının yayınları gelir.
    """
    f = ["language:zh" if re.search(r"[\u4e00-\u9fff]", q) else "institutions.country_code:cn"]
    if bas or son:
        f.append(f"publication_year:{bas or ''}-{son or ''}")
    if acik:
        f.append("is_oa:true")
    l = [_oa_kayit(w) for w in _oa(search=q, filter=",".join(f), sort={"atif": "cited_by_count:desc", "yeni": "publication_date:desc"}.get(sirala), per_page=adet).get("results", [])]
    for k in l:
        k["kaynaklar"] = ["cin"]
    return l


VERITABANLARI = {"openalex": ("OpenAlex", openalex), "crossref": ("Crossref", crossref), "semanticscholar": ("Semantic Scholar", semanticscholar), "trdizin": ("TR Dizin", trdizin), "pubmed": ("PubMed", pubmed), "arxiv": ("arXiv", arxiv),
                 "eric": ("ERIC (eğitim)", eric), "doaj": ("DOAJ", doaj), "europepmc": ("Europe PMC", europepmc), "openaire": ("OpenAIRE (Avrupa)", openaire), "hal": ("HAL (Fransa)", hal), "cin": ("Çin yayınları (OpenAlex)", cin),
                 "scopus": ("Scopus", scopus), "wos": ("Web of Science", wos), "ieee": ("IEEE Xplore", ieee), "springer": ("Springer Nature", springer), "core": ("CORE", core)}
ANAHTARLI = {"scopus": "SCOPUS_KEY", "wos": "WOS_KEY", "ieee": "IEEE_KEY", "springer": "SPRINGER_KEY", "core": "CORE_KEY"}


# ---------------------------------------------------------------- kullanıcının eklediği veritabanları
def _yol(d, yol):
    for p in str(yol).split(".") if yol else []:
        d = d[int(p)] if isinstance(d, list) and p.isdigit() and int(p) < len(d) else [_yol(x, p) for x in d] if isinstance(d, list) else d.get(p) if isinstance(d, dict) else None
    return d


def _ek(t):
    """JSON döndüren bir arama adresini ortak kayda çeviren tanım. Biçim README'de."""
    def ara(q, bas, son, adet, sirala, acik):
        yer = {"sorgu": q, "adet": str(adet), "yil_bas": str(bas or ""), "yil_son": str(son or "")}
        doldur = lambda s, kac: re.sub(r"\{(\w+)\}", lambda m: kac(yer.get(m[1], m[0])), str(s))
        adres = doldur(t["adres"], lambda v: urllib.parse.quote(v, safe=""))
        if not adres.startswith("https://"):
            raise SunucuHatasi("adres https:// ile başlamalı")
        out = []
        for m in _yol(indir(adres, baslik={str(a): str(b) for a, b in (t.get("basliklar") or {}).items()}), t.get("liste", "")) or []:
            v = {a: _yol(m, y) for a, y in t["alanlar"].items()}
            y = v.pop("yazarlar", None)
            v = {a: (x[0] if isinstance(x, list) and x else x) for a, x in v.items() if a in ("baslik", "yil", "dergi", "cilt", "sayi", "sayfa", "yayinci", "doi", "oz", "atif", "acik_pdf", "url")}
            out.append(kayit(t["kimlik"], yazarlar=y if isinstance(y, list) else re.split(r"\s*;\s*", str(y or "")), **v))
        k = [x for x in out if (not bas or not x["yil"] or x["yil"] >= bas) and (not son or not x["yil"] or x["yil"] <= son)]
        return k[:adet]
    return ara


def ekleri_yukle():
    """Ayarlardaki ek tanımları yükler; bozuk tanım diğer veritabanlarını durdurmaz."""
    ham = ayar("EK_VERITABANLARI", "")
    if not ham:
        return
    try:
        l = json.loads(ham)
        for t in l if isinstance(l, list) else [l]:
            t["kimlik"] = "ek-" + re.sub(r"[^a-z0-9]+", "-", str(t["ad"]).lower()).strip("-")
            assert t["adres"] and t["alanlar"]["baslik"]
            VERITABANLARI[t["kimlik"]] = (str(t["ad"]), _ek(t))
    except (ValueError, KeyError, TypeError, AssertionError) as e:
        VERITABANLARI["ek-hatali"] = ("Ek veritabanları", lambda *a, _e=type(e).__name__: (_ for _ in ()).throw(SunucuHatasi(f"ayardaki tanım okunamadı ({_e})")))


def etkinler() -> list[str]:
    """Anahtar istemeyenler ile anahtarı girilmiş olanlar."""
    return [v for v in VERITABANLARI if v not in ANAHTARLI or ayar(ANAHTARLI[v], "")]


def tam_metin(k: dict) -> str:
    """Yayıncı sayfası; kütüphane vekil adresi girilmişse onun üzerinden."""
    u, v = (f"https://doi.org/{k['doi']}" if k["doi"] else k["url"]), ayar("KUTUPHANE_VEKIL", "").strip()
    if not u or not v.startswith("https://"):
        return u
    return v.replace("{url}", urllib.parse.quote(u, safe="")) if "{url}" in v else v + u
