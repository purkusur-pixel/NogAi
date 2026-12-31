"""Akademik istemcileri belgelerdeki örnek yanıt biçimleriyle dener (ağ kullanmaz)."""
import sys
from pathlib import Path
K = Path(__file__).resolve().parent.parent / "extension"
sys.path[:0] = [str(K / "python"), str(K / "skills/akademik-arama/scripts")]
import evren_sdk
import veritabani as V
evren_sdk._kur({"ayarlar": {k: "x" for k in ("SCOPUS_KEY", "WOS_KEY", "IEEE_KEY", "SPRINGER_KEY", "CORE_KEY")} | {"EK_VERITABANLARI": '[{"ad":"Örnek DB","adres":"https://api.ornek.org/ara?q={sorgu}&n={adet}","basliklar":{"X-Key":"k"},"liste":"veri.kayitlar","alanlar":{"baslik":"ad","yazarlar":"yazar.isim","yil":"tarih","doi":"doi","dergi":"dergi.0"}}]'}})
B = "Öğretmen eğitimi"
Y = {
    "api.openalex.org": {"results": [{"id": "https://openalex.org/W1", "doi": "https://doi.org/10.1234/abc", "title": B, "display_name": B, "publication_year": 2023, "type": "article", "cited_by_count": 4, "authorships": [{"author": {"display_name": "Ali Öz"}}], "primary_location": {"source": {"display_name": "Dergi", "host_organization_name": "Y"}}, "biblio": {"volume": "1", "issue": "2", "first_page": "3", "last_page": "9"}, "open_access": {"is_oa": True, "oa_url": "https://x/y.pdf"}, "best_oa_location": {"pdf_url": "https://x/y.pdf"}, "abstract_inverted_index": {"Bir": [0], "öz": [1]}}]},
    "api.semanticscholar.org": {"data": [{"paperId": "p", "title": B, "abstract": "öz", "year": 2023, "venue": "Dergi", "citationCount": 4, "externalIds": {"DOI": "10.1234/ABC"}, "openAccessPdf": {"url": "https://x/y.pdf"}, "authors": [{"name": "Ali Öz"}], "journal": {"name": "Dergi", "volume": "1", "pages": "3-9"}, "publicationTypes": ["JournalArticle"], "url": "https://s2/p"}]},
    "search.trdizin.gov.tr": {"hits": {"hits": [{"_id": "5", "_source": {"id": 5, "publicationType": "PAPER", "abstracts": [{"title": B, "abstract": "öz", "language": "TUR"}], "authors": [{"name": "Ali Öz"}], "journal": {"name": "Dergi"}, "issue": {"volume": "1", "number": "2", "year": 2023}, "publicationYear": 2023, "doi": "10.1234/abc", "accessType": "OPEN", "orderCitationCount": 4, "startPage": "3", "endPage": "9", "pdf": "uuid-1"}}]}},
    "api.ies.ed.gov": {"response": {"docs": [{"id": "EJ1", "title": B, "author": ["Öz, Ali"], "description": "öz", "source": "Dergi", "publicationdateyear": 2023, "publisher": "Y"}]}},
    "doaj.org": {"results": [{"id": "d", "bibjson": {"title": B, "abstract": "öz", "year": "2023", "author": [{"name": "Ali Öz"}], "journal": {"title": "Dergi", "volume": "1", "number": "2", "publisher": "Y"}, "start_page": "3", "end_page": "9", "identifier": [{"type": "doi", "id": "10.1234/abc"}], "link": [{"type": "fulltext", "url": "https://x"}]}}]},
    "api.openaire.eu": {"results": [{"mainTitle": B, "authors": [{"fullName": "Ali Öz", "name": "Ali", "surname": "Öz"}], "publicationDate": "2023-01-02", "container": {"name": "Dergi", "vol": "1", "iss": "2", "sp": "3", "ep": "9"}, "descriptions": ["öz"], "pids": [{"scheme": "doi", "value": "10.1234/abc"}], "instances": [{"type": "Article", "urls": ["https://x"]}], "indicators": {"citationImpact": {"citationCount": 4}}}, {"mainTitle": "Boş", "authors": None, "descriptions": None, "pids": None, "instances": None, "indicators": None, "container": None}]},
    "api.archives-ouvertes.fr": {"response": {"docs": [{"title_s": [B], "authFullName_s": ["Ali Öz"], "producedDateY_i": 2023, "journalTitle_s": "Dergi", "docType_s": "ART", "abstract_s": ["öz"], "doiId_s": "10.1234/abc", "uri_s": "https://hal/1"}]}},
    "api.elsevier.com": {"search-results": {"entry": [{"dc:title": B, "dc:creator": "Öz A.", "prism:publicationName": "Dergi", "prism:coverDate": "2023-01-01", "prism:doi": "10.1234/abc", "citedby-count": "4", "prism:volume": "1", "prism:issueIdentifier": "2", "prism:pageRange": "3-9", "eid": "2-s2.0-1", "link": [{"@ref": "scopus", "@href": "https://scopus/1"}]}]}},
    "api.clarivate.com": {"hits": [{"uid": "WOS:1", "title": B, "names": {"authors": [{"displayName": "Öz, Ali"}]}, "source": {"sourceTitle": "Dergi", "publishYear": 2023, "volume": "1", "issue": "2", "pages": {"range": "3-9"}}, "identifiers": {"doi": "10.1234/abc"}, "links": {"record": "https://wos/1"}, "citations": [{"db": "WOS", "count": 4}]}]},
    "ieeexploreapi.ieee.org": {"articles": [{"title": B, "authors": {"authors": [{"full_name": "Ali Öz"}]}, "publication_year": 2023, "publication_title": "Dergi", "volume": "1", "start_page": "3", "end_page": "9", "doi": "10.1234/abc", "abstract": "öz", "citing_paper_count": 4, "html_url": "https://ieee/1", "content_type": "Conferences"}]},
    "api.springernature.com": {"records": [{"title": B, "creators": [{"creator": "Öz, Ali"}], "publicationName": "Dergi", "publicationDate": "2023-01-01", "doi": "10.1234/abc", "abstract": "öz", "url": [{"value": "https://sn/1"}], "openaccess": "true"}]},
    "api.core.ac.uk": {"results": [{"id": 1, "title": B, "authors": [{"name": "Öz, Ali"}], "yearPublished": 2023, "doi": "10.1234/abc", "abstract": "öz", "journals": [{"title": "Dergi"}], "downloadUrl": "https://x/y.pdf", "citationCount": 4}]},
    "api.ornek.org": {"veri": {"kayitlar": [{"ad": B, "yazar": [{"isim": "Öz, Ali"}], "tarih": "2023", "doi": "10.1234/abc", "dergi": ["Dergi"]}]}},
}
istekler = []
def sahte(adres, param=None, baslik=None, ham=False, **k):
    istekler.append((adres, param))
    return Y[V.urllib.parse.urlsplit(adres).hostname]
V.indir = sahte
V.ekleri_yukle()
atla = {"crossref", "pubmed", "arxiv", "europepmc"}     # bunlar canlı denendi
hata = 0
for v, (ad, fn) in V.VERITABANLARI.items():
    if v in atla:
        continue
    for yil in ((0, 0), (2020, 2024)):
        k = fn("öğretmen & eğitim", *yil, 5, "atif", False)[0]
        eksik = [x for x in ("baslik", "yazarlar", "yil", "dergi") if not k[x]] + ([] if v == "eric" or k["doi"] == "10.1234/abc" else ["doi"])
        if eksik or k["yil"] != 2023 or k["baslik"] != B:
            hata += 1; print("KOTU", v, eksik, k)
print("veritabanı tamam" if not hata else f"{hata} hata")
sys.exit(bool(hata))
