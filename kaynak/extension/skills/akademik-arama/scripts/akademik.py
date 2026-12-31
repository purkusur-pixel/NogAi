"""Akademik yayın arama ve kaynakça araçları."""
from __future__ import annotations

import re
import sys
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaynakca as K
import veritabani as V
from evren_sdk import ayar, cikti_klasoru, cikti_yolu, docx_metni, girdi_yolu


# ---------------------------------------------------------------- ortak
def _benzer(a: str, b: str) -> float:
    a, b = K.sade(a), K.sade(b)
    return SequenceMatcher(None, a, b).ratio() if a and b else 0.0


def _birlestir(gruplar: list[list[dict]]) -> list[dict]:
    """Aynı yayını tek kayıtta toplar; veritabanlarının sıralarını harmanlar."""
    out: list[dict] = []
    doi: dict[str, dict] = {}
    bas: dict[tuple, dict] = {}
    for sira in range(max(map(len, gruplar), default=0)):
        for g in gruplar:
            if sira >= len(g) or not g[sira]["baslik"]:
                continue
            k = g[sira]
            k["puan"] = 1 / (10 + sira)
            ad = K.sade(k["baslik"])
            v = doi.get(k["doi"]) if k["doi"] else None
            if v is None:
                # Aynı başlık, yakın yıl: DOI'ler çelişiyorsa (ör. ön baskı ve dergi) ayrı kalır.
                a = bas.get(ad)
                v = a if a and len(ad) > 20 and abs((a["yil"] or 0) - (k["yil"] or 0)) <= 1 and not (a["doi"] and k["doi"]) else None
            if v is None:
                out.append(k)
                v = k
            else:
                yarim = v.pop("yarim", False)
                v["puan"] += k["puan"]      # birden çok veritabanının öne çıkardığı yayın yükselir
                for x in ("yazarlar", "yil", "dergi", "cilt", "sayi", "sayfa", "yayinci", "doi", "oz", "acik_pdf", "url"):
                    if not v[x] or (yarim and x == "yazarlar"):
                        v[x] = k[x] or v[x]
                if any("," in y for y in k["yazarlar"]) and not any("," in y for y in v["yazarlar"]) and len(k["yazarlar"]) >= len(v["yazarlar"]):
                    v["yazarlar"] = k["yazarlar"]     # "Soyad, Ad" biçimi soyadını kesin verir
                v["atif"] = max((x for x in (v["atif"], k["atif"]) if x is not None), default=None)
                v["kaynaklar"] += [x for x in k["kaynaklar"] if x not in v["kaynaklar"]]
                v["no"].update(k["no"])
            if v["doi"]:
                doi[v["doi"]] = v
            bas.setdefault(ad, v)
    out.sort(key=lambda k: -k.pop("puan"))
    return out


def _sakla(l: list[dict]) -> list[tuple[str, dict]]:
    """Bulunan kayıtlara kalıcı kimlik verir. Kaynakçaya yalnızca bu kayıtlar girebilir."""
    b, kay = K.bulunanlar(), K.oku()
    iz = lambda k: k["doi"] or f"{K.sade(k['baslik'])}|{k['yil']}"
    ters = {iz(k): a for a, k in [*b.items(), *kay.items()]}
    out = []
    for k in l:
        a = ters.get(iz(k)) or K.anahtar(k, {**b, **kay})
        ters[iz(k)] = a
        b[a] = k
        out.append((a, k))
    K.bulunan_yaz(b)
    return out


def _ara(sorgu, veritabanlari=None, yil_bas=0, yil_son=0, adet=10, siralama="", acik_erisim=False):
    if not str(sorgu).strip():
        raise ValueError("Arama sözcüklerini yazın.")
    V.ekleri_yukle()
    secili = [str(v).lower().replace(" ", "") for v in (veritabanlari or V.etkinler())]
    bilinmeyen = [v for v in secili if v not in V.VERITABANLARI]
    if bilinmeyen:
        raise ValueError(f"Bilinmeyen veritabanı: {', '.join(bilinmeyen)}. Seçenekler: {', '.join(V.VERITABANLARI)}")
    siralama = siralama if siralama in ("atif", "yeni") else ""
    adet = max(1, min(50, int(adet or 10)))
    durum: dict[str, dict] = {}

    def tek(v):
        ad, fn = V.VERITABANLARI[v]
        try:
            if v in V.ANAHTARLI and not ayar(V.ANAHTARLI[v], ""):
                raise V.SunucuHatasi("API anahtarı girilmemiş")
            l = fn(str(sorgu).strip(), int(yil_bas or 0), int(yil_son or 0), adet, siralama, bool(acik_erisim))
            durum[v] = {"ad": ad, "adet": len(l)}
            return l
        except V.SunucuHatasi as e:
            durum[v] = {"ad": ad, "hata": str(e)}
        except Exception as e:  # noqa: BLE001 - bir veritabanının hatası diğerlerini durdurmaz
            durum[v] = {"ad": ad, "hata": f"yanıt işlenemedi ({type(e).__name__})"}
        print(f"{ad}: {durum[v]['hata']}", file=sys.stderr)
        return []

    with ThreadPoolExecutor(max(1, len(secili))) as h:
        gruplar = list(h.map(tek, secili))
    l = _birlestir(gruplar)
    if siralama:
        l.sort(key=lambda k: -((k["atif"] if siralama == "atif" else k["yil"]) or 0))
    return _sakla(l), {v: durum[v] for v in secili}


def _satir(a: str, k: dict, oz: int = 0) -> str:
    y = [K.ad_bol(x)[0] for x in k["yazarlar"]]
    ad = ", ".join(y[:3]) + (" vd." if len(y) > 3 else "") or "Yazar yok"
    s = f"[{a}] {ad} ({k['yil'] or 't.y.'}). {k['baslik']}. {k['dergi']}".rstrip(". ") + "."
    s += "".join([f" DOI: {k['doi']}" if k["doi"] else f" {k['url']}", f" | atıf: {k['atif']}" if k["atif"] is not None else "", " | açık PDF" if k["acik_pdf"] or k["no"].get("trdizin_pdf") else "",
                  f" | {', '.join(V.VERITABANLARI.get(x, (x,))[0] for x in k['kaynaklar'])}"])
    if oz and k["oz"]:
        s += f"\n  Öz: {k['oz'][:oz]}{'…' if len(k['oz']) > oz else ''}"
    return s


def _bul(kimlik: str) -> tuple[str, dict]:
    kimlik = str(kimlik).strip().strip("[]@")
    for d in (K.oku(), K.bulunanlar()):
        if kimlik in d:
            return kimlik, d[kimlik]
    doi = V.doi_temiz(kimlik)
    if not doi:
        raise ValueError(f"'{kimlik}' bulunamadı. Önce yayin_ara ile arayın veya DOI verin.")
    try:
        k = V.crossref_doi(doi)
    except V.SunucuHatasi:
        k = V._oa_kayit(V.openalex_doi(doi))   # Crossref dışındaki DOI'ler (ör. DataCite)
    return _sakla([k])[0]


# ---------------------------------------------------------------- ajan araçları
def yayin_ara(sorgu: str, veritabanlari: list[str] | None = None, yil_bas: int = 0, yil_son: int = 0, adet: int = 10, siralama: str = "ilgi", acik_erisim: bool = False) -> str:
    """Akademik veritabanlarında yayın arar."""
    l, durum = _ara(sorgu, veritabanlari, yil_bas, yil_son, adet, siralama, acik_erisim)
    ozet = "; ".join(f"{d['ad']}: {d.get('hata') or str(d['adet']) + ' kayıt'}" for d in durum.values())
    return f"{len(l)} ayrı yayın ({ozet})\n\n" + "\n".join(_satir(a, k, 280) for a, k in l[:40])


def yayin_ayrinti(kimlik: str) -> str:
    """Bir yayının tam künyesini ve özünü getirir."""
    a, k = _bul(kimlik)
    if k["doi"] and not (k["oz"] and k["atif"] is not None and k["acik_pdf"]):
        try:
            _sakla(_birlestir([[k], [V._oa_kayit(V.openalex_doi(k["doi"]))]]))
        except V.SunucuHatasi:
            pass
    return f"[{a}]\nAPA: {K.apa(k)}\nTür: {k['tur']}\nAtıf sayısı: {k['atif'] if k['atif'] is not None else 'bilinmiyor'}\nAçık PDF: {k['acik_pdf'] or ('TR Dizin' if k['no'].get('trdizin_pdf') else 'yok')}\nTam metin (kullanıcının tarayıcısında, kurum erişimiyle): {V.tam_metin(k) or 'adres yok'}\nKayıt: {', '.join(k['kaynaklar'])} {k['url']}\n\nÖz: {k['oz'] or 'Veritabanlarında öz yok.'}"


def atif_tara(kimlik: str, yon: str = "atif_yapan", adet: int = 20) -> str:
    """Bir yayına atıf yapanları veya o yayının kaynaklarını listeler."""
    a, k = _bul(kimlik)
    if not k["doi"]:
        raise ValueError("Bu kaydın DOI'si yok; atıf taraması DOI ister.")
    l, toplam = V.openalex_iliski(k["doi"], "kaynakca" if yon == "kaynakca" else "atif_yapan", max(1, min(50, int(adet))))
    return f"[{a}] için {'kaynakçasındaki' if yon == 'kaynakca' else 'atıf yapan'} yayınlar, toplam {toplam} (OpenAlex), en çok atıf alan {len(l)} kayıt:\n\n" + "\n".join(_satir(x, y, 160) for x, y in _sakla(l))


def makale_indir(kimlik: str) -> str:
    """Yayının açık erişimli PDF'ini indirir."""
    a, k = _bul(kimlik)
    adres = k["acik_pdf"]
    if not adres and k["no"].get("trdizin_pdf"):
        adres = V.trdizin_pdf(k["no"]["trdizin_pdf"])
    if not adres and k["doi"]:
        adres = V._oa_kayit(V.openalex_doi(k["doi"]))["acik_pdf"]
    if not re.match(r"https?://", adres or ""):
        raise ValueError(f"Bu yayının açık erişimli PDF'i bulunamadı. Kurum aboneliğiniz varsa tarayıcıda açın: {V.tam_metin(k)}")
    veri = V.indir(adres, ham=True)
    if b"%PDF" not in veri[:1024]:
        raise ValueError(f"Yayıncı PDF yerine sayfa döndürdü. Tarayıcıda açın: {V.tam_metin(k) or adres}")
    d = cikti_klasoru() / "makaleler"
    d.mkdir(exist_ok=True)
    f = d / f"{a}.pdf"
    f.write_bytes(veri)
    return f"PDF indirildi: {f}\nOkumak için pdf_metin_oku kullan."


def kaynakca_ekle(kimlikler: list[str]) -> str:
    """Aramada bulunan yayınları veya DOI'leri projenin kaynakçasına ekler."""
    eklenen, hata = [], []
    for x in [kimlikler] if isinstance(kimlikler, str) else kimlikler:
        try:
            a, k = _bul(x)
            if k["doi"] and (k.pop("yarim", False) or not k["cilt"] or any("," not in y for y in k["yazarlar"])):
                try:                                   # künyeyi yayıncının Crossref kaydıyla tamamla
                    c = V.crossref_doi(k["doi"])
                    k.update({z: c[z] for z in ("baslik", "yazarlar", "yil", "dergi", "cilt", "sayi", "sayfa", "yayinci", "tur") if c[z]})
                except V.SunucuHatasi:
                    pass
            d = K.oku()
            d[a] = k
            K.yaz(d)
            eklenen.append(f"[@{a}] {K.apa(k)}")
        except (ValueError, V.SunucuHatasi) as e:
            hata.append(f"{x}: {e}")
    if not eklenen:
        raise ValueError("Hiçbir kaynak eklenmedi. " + " | ".join(hata))
    return f"{len(eklenen)} kaynak kaynakca.json dosyasına eklendi:\n" + "\n".join(eklenen) + ("\n\nEklenemeyen:\n" + "\n".join(hata) if hata else "")


def kaynakca_cikar(kimlikler: list[str]) -> str:
    """Kaynakçadan kayıt çıkarır."""
    d = K.oku()
    n = [x for x in ([kimlikler] if isinstance(kimlikler, str) else kimlikler) if d.pop(str(x).strip("[]@"), None)]
    K.yaz(d)
    return f"{len(n)} kaynak çıkarıldı, {len(d)} kaynak kaldı."


def kaynakca_yaz(bicim: str = "liste", stil: str = "apa", dil: str = "tr", kimlikler: list[str] | None = None) -> str:
    """Kaynakçayı seçilen stilde listeler veya dosyaya yazar."""
    d, stil = K.oku(), K.stil_adi(stil)
    dil = dil if dil in K.SOZ else "tr"
    if kimlikler:
        d = {a: k for a, k in d.items() if a in {str(x).strip("[]@") for x in kimlikler}}
    if not d:
        return "Kaynakça boş. yayin_ara ile bulup kaynakca_ekle ile ekleyin."
    if bicim == "bibtex":
        f = cikti_yolu("kaynakca", "bib"); f.write_text(K.bibtex(d), encoding="utf-8")
    elif bicim == "ris":
        f = cikti_yolu("kaynakca", "ris"); f.write_text(K.ris(d), encoding="utf-8")
    elif bicim == "metin":
        f = cikti_yolu(f"kaynakca-{stil}", "txt"); f.write_text("\n".join(K.apa(k, stil, dil, k["no"]) for _, k in K.diz(d, stil)) + "\n", encoding="utf-8")
    else:
        return "\n".join(f"[@{a}] {K.apa(k, stil, dil, k['no'])}" for a, k in K.diz(d, stil))
    return f"{len(d)} kaynak yazıldı: {f}"


def kaynakca_ice_aktar(dosya: str) -> str:
    """BibTeX, RIS dosyasındaki veya bir makalenin kaynakçasındaki kayıtları projeye alır."""
    f = girdi_yolu(dosya)
    d, uyari = K.oku(), []
    if f.suffix.lower() in (".bib", ".ris"):
        yeni = (K.bibtex_oku if f.suffix.lower() == ".bib" else K.ris_oku)(f.read_text(encoding="utf-8-sig", errors="replace"))
    else:
        yeni, satirlar = {}, _kaynak_satirlari(_belge_metni(dosya))
        for s in satirlar[:80]:
            durum, not_, aday = _eslestir(s)
            if durum == "DOĞRULANDI":
                yeni[K.anahtar(aday, {**d, **yeni})] = aday
            else:
                uyari.append(f"{durum}: {s[:160]}" + (f" ({not_.strip()})" if not_ else ""))
    if not yeni and not uyari:
        raise ValueError("Dosyada kaynak bulunamadı.")
    var = {k["doi"] for k in d.values() if k["doi"]}
    n = 0
    for a, k in yeni.items():
        if k["doi"] and k["doi"] in var:
            continue
        d[a if a not in d else K.anahtar(k, d)] = k
        n += 1
    K.yaz(d)
    return f"{n} kaynak eklendi, {len(yeni) - n} kaynak zaten vardı." + ("\n\nCrossref kaydıyla eşleşmediği için eklenmeyenler:\n" + "\n".join(uyari) if uyari else "")


def _belge_metni(yol: str) -> str:
    f = girdi_yolu(yol)
    if f.suffix.lower() == ".docx":
        return docx_metni(f)
    if f.suffix.lower() == ".pdf":
        import pypdf
        return "\n".join(p.extract_text() or "" for p in pypdf.PdfReader(str(f)).pages)
    return f.read_text(encoding="utf-8", errors="replace")


def _kaynak_satirlari(metin: str) -> list[str]:
    m = list(re.finditer(r"(?im)^\s*(?:\d+[.)]?\s*)?(kaynakça|kaynaklar|kaynak listesi|references|bibliography)\s*:?\s*$", metin))
    if m:
        metin = metin[m[-1].end():]
    out: list[str] = []
    for s in (x.strip() for x in metin.splitlines()):
        if not s:
            continue
        # PDF'te bölünen satırlar: yıl içermeyen veya küçük harfle başlayan satır öncekinin devamıdır.
        yeni = re.match(r"(\[\d+\]|\d+\.\s|[A-ZÇĞİÖŞÜ][\w’'\- ]+,\s*[A-ZÇĞİÖŞÜ]\.)", s) or not out or re.search(r"(https?://\S+|\.)$", out[-1]) and re.search(r"\((19|20)\d\d", s)
        if yeni:
            out.append(s)
        else:
            out[-1] += ("" if re.search(r"https?://\S*[/\-_.]$", out[-1]) else " ") + s
    return [s for s in out if len(s) > 25]


def _eslestir(s: str) -> tuple[str, str, dict | None]:
    """Kaynakça satırını Crossref kaydıyla karşılaştırır: (durum, not, kayıt)."""
    doi, not_, aday = V.doi_temiz(s), "", None
    try:
        if doi:
            try:
                aday = V.crossref_doi(doi)
            except V.SunucuHatasi as e:
                if "404" not in str(e):
                    raise
                not_ = f"{doi} Crossref'te yok (başka bir kurumdan alınmış DOI olabilir). "
        if aday is None:
            p = V._cr("works", **{"query.bibliographic": re.sub(r"https?://\S+", "", s)[:400], "rows": 3}).get("items", [])
            aday = max((V.cr_kayit(m) for m in p if m.get("title")), key=lambda k: K.sade(k["baslik"]) in K.sade(s), default=None)
    except V.SunucuHatasi as e:
        return "DENETLENEMEDİ", f"Crossref: {e}. ", None
    if not aday:
        return "BULUNAMADI", not_, None
    sade, ad = K.sade(s), K.sade(aday["baslik"])
    kelime = [x for x in ad.split() if len(x) > 2]
    baslik = bool(ad) and (ad in sade or sum(x in sade.split() for x in kelime) / max(1, len(kelime)) >= 0.85)
    ana = K.sade(aday["baslik"].split(":")[0])      # Crossref başlığa alt başlığı da ekler
    baslik = baslik or (len(ana.split()) >= 4 and ana in sade)
    yazar = not aday["yazarlar"] or K.sade(K.ad_bol(aday["yazarlar"][0])[0]) in sade
    yil = not aday["yil"] or any(str(aday["yil"] + i) in s for i in (-1, 0, 1))
    if baslik and doi and doi == aday["doi"] and not (yazar and yil):
        fark = [x for x, y in ((f"ilk yazar Crossref'te {aday['yazarlar'][0] if aday['yazarlar'] else '-'}", yazar), (f"yıl Crossref'te {aday['yil']}", yil)) if not y]
        return "DOĞRULANDI", not_ + "DOI ve başlık doğru; " + ", ".join(fark) + ". ", aday
    if baslik and yazar and yil:
        return "DOĞRULANDI", not_, aday
    if (baslik and (yazar or yil)) or doi == aday["doi"] and doi:
        return "UYUŞMUYOR", not_ + "Farklı olan: " + ", ".join(x for x, y in (("başlık", baslik), ("ilk yazar", yazar), ("yıl", yil)) if not y) + ". ", aday
    return "BULUNAMADI", not_, None


def kaynak_dogrula(kaynaklar: list[str] | None = None, dosya: str = "") -> str:
    """Kaynakça girdilerinin gerçek olup olmadığını Crossref kaydıyla karşılaştırır."""
    l = [kaynaklar] if isinstance(kaynaklar, str) else list(kaynaklar or [])
    if dosya:
        l += _kaynak_satirlari(_belge_metni(dosya))
    if not l:
        raise ValueError("Doğrulanacak kaynak bulunamadı." + (" Belgede 'Kaynakça', 'Kaynaklar' veya 'References' başlığı altında liste yok." if dosya else ""))
    out, say = [], {}
    for s in l[:80]:
        d, not_, aday = _eslestir(s)
        say[d] = say.get(d, 0) + 1
        out.append(f"{d}: {s[:220]}" + (f"\n  {not_}" if not_ else "") + (f"\n  Crossref kaydı: {K.apa(aday)}" if aday else ""))
    ad = {"DOĞRULANDI": "doğrulandı", "UYUŞMUYOR": "uyuşmuyor", "BULUNAMADI": "bulunamadı", "DENETLENEMEDİ": "denetlenemedi"}
    return "Özet: " + ", ".join(f"{n} {ad[a]}" for a, n in say.items()) + (f" (ilk 80 / {len(l)})" if len(l) > 80 else "") + "\nBulunamadı, kaynağın uydurma olduğunu kanıtlamaz: kitaplar, tezler ve DOI almayan Türkçe dergiler Crossref'te olmayabilir.\n\n" + "\n".join(out)


# ---------------------------------------------------------------- Literatür ekranı
def ekran_ara(**k):
    l, durum = _ara(**k)
    kay = K.oku()
    return {"durum": durum, "yayinlar": [{**y, "kimlik": a, "ekli": a in kay, "tam_metin": V.tam_metin(y)} for a, y in l]}


def ekran_basla():
    V.ekleri_yukle()
    e = V.etkinler()
    return {"veritabanlari": [{"id": v, "ad": a, "etkin": v in e} for v, (a, _) in V.VERITABANLARI.items()], **ekran_kaynakca()}


def ekran_kaynakca(stil: str = "apa", dil: str = "tr"):
    return {"stiller": K.STILLER, "stil": stil, "dil": dil, "yayinlar": [{**y, "kimlik": a, "ekli": True, "tam_metin": V.tam_metin(y), "girdi": K.girdi(y, stil, dil, y["no"]), "atif_metni": K.metin_ici([(a, y)], stil, dil)} for a, y in K.diz(K.oku(), stil)]}
