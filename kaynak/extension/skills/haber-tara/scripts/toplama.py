"""RSS toplama ve yerel arşiv. Yalnızca standart kütüphane; NogAi Studio dışında da çalışır (günlük tarama).

- Yalnızca yayıncının RSS akışı okunur, makale sayfası açılmaz.
- Site isteği reddederse (401, 403, 451) başka yoldan dolanılmaz, durum bildirilir.
- Saklanan: başlık, akıştaki kısa açıklamanın ilk 300 karakteri, bağlantı, tarih.
"""
from __future__ import annotations

import datetime as dt
import email.utils
import hashlib
import html
import json
import os
import re
import sqlite3
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PAKET = Path(__file__).resolve().parent.parent
AJAN = "NogAiStudio-Haber/1.0 (RSS okuyucu)"
TAZE = 30 * 60              # bu süre içinde okunan akış yeniden istenmez
SAKLA = 15                  # gün
OZET_BOYU = 300
BOLGELER = {"turkiye": "Türkiye", "yerel": "Yerel gazeteler", "arap": "Arap dünyası", "asya": "Asya", "cin": "Çin", "avrupa": "Avrupa", "uluslararasi": "Uluslararası"}
TURLER = {"devlet": "devlet yayını", "kamu": "kamu yayıncısı", "devlet-destekli": "devlet destekli", "ozel": ""}


def kok() -> Path:
    t = os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    p = Path(t) / "EvrenStudio" / "haber-tara"
    p.mkdir(parents=True, exist_ok=True)
    return p


# ---------------------------------------------------------------- kaynak listesi
def _kullanici() -> dict:
    try:
        d = json.loads((kok() / "kaynaklarim.json").read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        d = {}
    except ValueError as e:
        raise RuntimeError(f"{kok() / 'kaynaklarim.json'} bozuk: {e}. Düzeltin veya dosyayı silin.") from None
    return {"eklenen": list(d.get("eklenen") or []), "kapali": list(d.get("kapali") or [])}


def kullanici_yaz(d: dict) -> None:
    g = kok() / "kaynaklarim.tmp"
    g.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    g.replace(kok() / "kaynaklarim.json")


def kaynaklar(hepsi: bool = False) -> list[dict]:
    """Hazır liste ve kullanıcının ekledikleri. hepsi=True kapalı olanları da verir."""
    k = _kullanici()
    hazir = json.loads((PAKET / "kaynaklar.json").read_text(encoding="utf-8"))["kaynaklar"]
    l = {x["kimlik"]: {**x, "kapali": x["kimlik"] in k["kapali"]} for x in hazir}
    for x in k["eklenen"]:
        l[x["kimlik"]] = {"tur": "ozel", "ulke": "", **x, "eklenen": True, "kapali": x["kimlik"] in k["kapali"]}
    return [x for x in l.values() if hepsi or not x["kapali"]]


# ---------------------------------------------------------------- arşiv
def baglan() -> sqlite3.Connection:
    b = sqlite3.connect(kok() / "haber.db", timeout=30)
    b.row_factory = sqlite3.Row
    b.executescript("""
      CREATE TABLE IF NOT EXISTS haber(kimlik TEXT PRIMARY KEY, kaynak TEXT, baslik TEXT, ozet TEXT, adres TEXT, tarih REAL, tarihli INTEGER, gorulme REAL);
      CREATE INDEX IF NOT EXISTS haber_tarih ON haber(tarih);
      CREATE TABLE IF NOT EXISTS akis(kaynak TEXT PRIMARY KEY, adres TEXT, etag TEXT, degisme TEXT, son REAL, basari REAL, hata TEXT);
      CREATE TABLE IF NOT EXISTS ozet(anahtar TEXT PRIMARY KEY, zaman REAL, veri TEXT);""")
    return b


# ---------------------------------------------------------------- okuma
def indir(adres: str, basliklar: dict | None = None, sure: int = 15, sinir: int = 5_000_000) -> tuple[bytes, dict]:
    if not re.match(r"https?://", adres):
        raise ValueError("Adres http:// veya https:// ile başlamalı.")
    r = urllib.request.Request(adres, headers={"User-Agent": AJAN, "Accept": "application/rss+xml, application/atom+xml, application/xml;q=0.9, */*;q=0.5", **(basliklar or {})})
    with urllib.request.urlopen(r, timeout=sure) as y:
        veri = y.read(sinir + 1)
        if len(veri) > sinir:
            raise ValueError("Yanıt çok büyük.")
        if (y.headers.get("Content-Encoding") or "").lower() == "gzip" or veri[:2] == b"\x1f\x8b":
            import zlib
            c = zlib.decompressobj(31)
            veri = c.decompress(veri, sinir)
        return veri, {k.lower(): v for k, v in y.headers.items()}


def coz(veri: bytes, tur: str = "") -> str:
    aday = [m.group(1).decode("ascii", "ignore")] if (m := re.search(rb"<\?xml[^>]*encoding=[\"']([\w.-]+)", veri[:300])) else []
    aday += re.findall(r"charset=([\w.-]+)", tur, re.I)
    if veri[:2] in (b"\xff\xfe", b"\xfe\xff"):
        aday.insert(0, "utf-16")
    for k in ["utf-8-sig"] + ["gb18030" if a.lower() in ("gb2312", "gbk") else a for a in aday]:
        try:
            return veri.decode(k)
        except (UnicodeDecodeError, LookupError):
            continue
    return veri.decode("utf-8", "replace")


def duz(metin: str | None, boy: int = 0) -> str:
    """HTML'i düz yazıya çevirir; iki kez kaçışlanmış açıklamalar da çözülür."""
    s = metin or ""
    for _ in range(2):
        s = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", s)
        s = html.unescape(re.sub(r"<[a-zA-Z/!][^>]*>", " ", s))
    s = re.sub(r"[\x00-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2066-\u2069]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    if boy and len(s) > boy:
        s = s[:boy].rsplit(" ", 1)[0].rstrip(" ,;:.") + "…"
    return s


def zaman(s: str | None) -> float | None:
    s = (s or "").strip()
    if not s:
        return None
    try:
        return email.utils.parsedate_to_datetime(s).timestamp()
    except (ValueError, TypeError, IndexError, OverflowError):
        pass
    try:
        t = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        return (t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)).timestamp()
    except (ValueError, OverflowError):
        pass
    for b in ("%Y%m%dT%H%M%SZ", "%Y-%m-%d %H:%M:%S", "%d.%m.%Y %H:%M:%S", "%d.%m.%Y %H:%M"):
        try:
            return dt.datetime.strptime(s, b).replace(tzinfo=dt.timezone.utc).timestamp()
        except ValueError:
            continue
    return None


def _ad(e) -> str:
    return e.tag.rsplit("}", 1)[-1].lower() if isinstance(e.tag, str) else ""


def ayristir(metin: str, temel: str = "") -> list[dict]:
    """RSS 2.0, RSS 1.0 (RDF) ve Atom."""
    s = re.sub(r"^\s*<\?xml[^>]*\?>", "", metin.lstrip("\ufeff \r\n\t"))
    s = re.sub(r"<!DOCTYPE[^>\[]*(\[.*?\])?\s*>", "", s, count=1, flags=re.S)       # dış varlık tanımları okunmaz
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", s)
    # XML'de tanımlı olmayan &nbsp; gibi adlar ve başıboş & işaretleri
    s = re.sub(r"&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)(\w+;)?", lambda m: html.escape(html.unescape(m.group(0))), s)
    try:
        kok_ = ET.fromstring(s)
    except ET.ParseError as e:
        raise ValueError("Yanıt bir RSS akışı değil" if re.search(r"<html\b", s[:2000], re.I) else f"RSS okunamadı ({e})") from None
    out = []
    for g in (e for e in kok_.iter() if _ad(e) in ("item", "entry")):
        a: dict[str, str] = {}
        bag = ""
        for c in g:
            n = _ad(c)
            if not n:
                continue
            if n == "link":
                h = c.get("href")
                if h and (c.get("rel") or "alternate") == "alternate" or not bag:
                    bag = (h or c.text or "").strip() or bag
            elif "mrss" in c.tag or "itunes" in c.tag:           # görselin başlığı haber başlığı sanılmasın
                continue
            elif n not in a:
                a[n] = "".join(c.itertext())
        if not bag and re.match(r"https?://", a.get("guid", "").strip()):
            bag = a["guid"].strip()
        bag = urllib.parse.urljoin(temel, bag.strip()) if bag else ""
        baslik = duz(a.get("title"), 250)
        if not baslik or not re.match(r"https?://[^\s<>\"]+$", bag):
            continue
        t = next((z for k in ("pubdate", "published", "date", "updated", "created") if (z := zaman(a.get(k)))), None)
        out.append({"baslik": baslik, "ozet": duz(a.get("description") or a.get("summary"), OZET_BOYU), "adres": bag, "tarih": t})
    return out


def yalin_adres(u: str) -> str:
    p = urllib.parse.urlsplit(u)
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query) if not re.match(r"(utm_|at_|maca$|fbclid|gclid|ocid|traffic_source|cmp$|ref$|src$|source$|xtor)", k, re.I)]
    return urllib.parse.urlunsplit((p.scheme, p.netloc.lower(), p.path, urllib.parse.urlencode(q), ""))


def hata_yazisi(e: Exception) -> str:
    if isinstance(e, urllib.error.HTTPError):
        return {401: "site erişime izin vermiyor (401)", 403: "site erişime izin vermiyor (403)", 451: "yasal engel (451)", 404: "akış adresi yok (404)", 410: "akış kapatılmış (410)", 429: "site çok istek dedi (429)"}.get(e.code, f"site {e.code} döndürdü")
    if isinstance(e, urllib.error.URLError):
        return f"ulaşılamadı ({str(e.reason)[:80]})"
    if isinstance(e, TimeoutError):
        return "zaman aşımı"
    return str(e)[:120] or type(e).__name__


def topla(liste: list[dict], yenile: bool = False, bildir=None) -> dict:
    """Akışları okuyup arşive ekler: {okunan, onbellek, yeni, hatalar: {kimlik: neden}}."""
    b, simdi = baglan(), time.time()
    durum = {r["kaynak"]: r for r in b.execute("SELECT * FROM akis")}
    say = {"okunan": 0, "onbellek": 0, "yeni": 0, "hatalar": {}}
    is_ = []
    for k in liste:
        d = durum.get(k["kimlik"])
        d = d if d and d["adres"] == k["rss"] else None
        if d and simdi - d["son"] < (60 if yenile else TAZE):
            say["onbellek"] += 1
            if d["hata"]:
                say["hatalar"][k["kimlik"]] = d["hata"]
            continue
        is_.append((k, d))
    kilit, biten = threading.Lock(), [0]

    def oku(x):
        k, d = x
        h = {}
        if d and not d["hata"]:
            h = {a: v for a, v in (("If-None-Match", d["etag"]), ("If-Modified-Since", d["degisme"])) if v}
        try:
            try:
                veri, bas = indir(k["rss"], h)
            except urllib.error.HTTPError as e:
                if e.code != 304:
                    raise
                return k, d, None, None, ""
            return k, d, ayristir(coz(veri, bas.get("content-type", "")), k["rss"]), bas, ""
        except Exception as e:  # noqa: BLE001 - bir kaynağın hatası taramayı durdurmaz
            return k, d, None, None, hata_yazisi(e)
        finally:
            with kilit:
                biten[0] += 1
                if bildir and biten[0] % 10 == 0:
                    bildir(f"{biten[0]}/{len(is_)} kaynak okundu")

    with ThreadPoolExecutor(12) as h:
        sonuc = list(h.map(oku, is_))
    for k, d, haberler, bas, hata in sonuc:
        if haberler is not None and not hata:
            gunler = [x["tarih"] for x in haberler if x["tarih"]]
            if not haberler or gunler and max(gunler) < simdi - 7 * 86400:
                hata = "akış güncellenmiyor" if haberler else "akış boş"
        if hata:
            say["hatalar"][k["kimlik"]] = hata
        else:
            say["okunan"] += 1
        b.execute("INSERT OR REPLACE INTO akis VALUES(?,?,?,?,?,?,?)", (k["kimlik"], k["rss"],
                  bas.get("etag", "") if bas else (d["etag"] if d else ""), bas.get("last-modified", "") if bas else (d["degisme"] if d else ""),
                  simdi, (d["basari"] if d else None) if hata else simdi, hata))
        for x in haberler or []:
            u = yalin_adres(x["adres"])
            z = x["tarih"] and x["tarih"] - float(k.get("kayma") or 0) * 3600
            t = z if z and z <= simdi + 300 else None      # ileri tarihli kayıtta görülme zamanı kullanılır
            say["yeni"] += b.execute("INSERT OR IGNORE INTO haber VALUES(?,?,?,?,?,?,?,?)", (
                hashlib.sha1(u.encode()).hexdigest(), k["kimlik"], x["baslik"], x["ozet"], u, t or simdi, int(bool(t)), simdi)).rowcount
    b.execute("DELETE FROM haber WHERE max(tarih, gorulme) < ?", (simdi - SAKLA * 86400,))
    b.execute("DELETE FROM ozet WHERE zaman < ?", (simdi - 2 * 86400,))
    b.commit()
    b.close()
    return say


def arsivden(kimlikler: list[str], bas: float) -> list[dict]:
    b = baglan()
    r = [dict(x) for x in b.execute("SELECT * FROM haber WHERE tarih >= ? ORDER BY tarih DESC", (bas,)) if x["kaynak"] in set(kimlikler)]
    b.close()
    return r


def akis_bul(adres: str) -> tuple[str, list[dict]]:
    """Verilen adres RSS ise kendisini, site sayfasıysa sayfanın duyurduğu ilk çalışan akışı döndürür."""
    veri, bas = indir(adres)
    metin = coz(veri, bas.get("content-type", ""))
    try:
        return adres, ayristir(metin, adres)
    except ValueError:
        pass
    for e in re.findall(r"<link\b[^>]*>", metin, re.I)[:200]:
        if re.search(r"application/(rss|atom)\+xml", e, re.I) and (h := re.search(r"href=[\"']([^\"']+)", e, re.I)):
            u = urllib.parse.urljoin(adres, html.unescape(h.group(1)))
            try:
                v, bb = indir(u)
                if l := ayristir(coz(v, bb.get("content-type", "")), u):
                    return u, l
            except Exception:  # noqa: BLE001 - sonraki aday denenir
                continue
    raise ValueError("Bu adreste RSS akışı bulunamadı. Sitenin RSS sayfasındaki adresi verin.")
