"""Açık lisanslı görsel arama ve indirme: Openverse, Wikimedia Commons, Pexels (kullanıcının anahtarıyla).

İndirilen her görselin kaynağı, lisansı ve atıf satırı aynı klasördeki KAYNAKLAR.json dosyasına yazılır.
Unsplash bağlı değildir: API koşulları görselin kopyalanmasını değil, kendi adresinden gösterilmesini şart koşar.
"""
from __future__ import annotations

import datetime
import html
import ipaddress
import json
import re
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

from evren_sdk import ayar, calisma_klasoru, cikti_klasoru

OPENVERSE = "https://api.openverse.org/v1/images/"
COMMONS = "https://commons.wikimedia.org/w/api.php"
PEXELS = "https://api.pexels.com/v1/search"
KAYNAK = "KAYNAKLAR.json"
EN_BUYUK = 40_000_000
YON = {"yatay": ("wide", "landscape"), "dikey": ("tall", "portrait"), "kare": ("square", "square")}


def _ajan() -> str:
    iletisim = str(ayar("ILETISIM", " ")).strip()      # yalnızca kullanıcı kendisi yazdıysa gönderilir
    return "NogAiStudio-GorselBul/1.0" + (f" ({iletisim})" if iletisim else "")


def _acik_adres(adres: str) -> None:
    u = urllib.parse.urlsplit(adres)
    if u.scheme != "https" or not u.hostname:
        raise RuntimeError("Adres https değil.")
    try:
        sonuc = socket.getaddrinfo(u.hostname, u.port or 443, proto=socket.IPPROTO_TCP)
    except socket.gaierror:
        if urllib.request.getproxies().get("https"):   # kurum vekil sunucusu: adı bu bilgisayar değil vekil çözer
            return
        raise
    for b in sonuc:
        if not ipaddress.ip_address(b[4][0]).is_global:
            raise RuntimeError("Adres internette açık bir sunucu değil.")


class _Yonlendirme(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _acik_adres(newurl)
        yeni = super().redirect_request(req, fp, code, msg, headers, newurl)
        if yeni:
            yeni.headers.pop("Authorization", None)
        return yeni


_acici = urllib.request.build_opener(_Yonlendirme)


def _al(adres: str, basliklar: dict | None = None, sinir: int = 8_000_000) -> bytes:
    sunucu = urllib.parse.urlsplit(adres).netloc
    for deneme in range(2):
        try:
            with _acici.open(urllib.request.Request(adres, headers={"User-Agent": _ajan(), **(basliklar or {})}), timeout=60) as r:
                veri = r.read(sinir + 1)
            if len(veri) > sinir:
                raise RuntimeError(f"dosya {sinir // 1_000_000} MB sınırını aşıyor")
            return veri
        except urllib.error.HTTPError as e:
            bekle = e.headers.get("Retry-After") or ""
            if e.code == 429 and deneme == 0 and bekle.isdigit() and int(bekle) <= 20:
                time.sleep(int(bekle))
                continue
            ipucu = {401: "anahtar geçersiz", 403: "erişim reddedildi", 429: "çok sık istek; " + (f"{bekle} saniye sonra deneyin" if bekle.isdigit() else "daha sonra deneyin")}.get(e.code, "")
            raise RuntimeError(f"{sunucu} {e.code} {ipucu}".strip()) from None
        except (urllib.error.URLError, OSError) as e:
            raise RuntimeError(f"{sunucu} adresine ulaşılamadı ({getattr(e, 'reason', e)})") from None


def _duz(m) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", str(m or "")))).strip()


AYLAR = {a: i for i, a in enumerate("january february march april may june july august september october november december".split(), 1)}


def _tarih(alan: dict | None) -> str:
    """Commons açıklama sayfasındaki kesin çekim tarihi: 1975, 1975-04, 1975-04-12 veya saatli. Yaklaşık ya da belirsizse boş."""
    if not alan or alan.get("source") != "commons-desc-page":   # dosyanın içindeki tarih, taranmış fotoğrafta tarama günüdür
        return ""
    m = re.sub(r"(?i)^taken on ", "", re.sub(r"\s*date QS:.*$", "", _duz(alan.get("value")))).strip()
    if e := re.fullmatch(r"(?:(\d{1,2}) )?([A-Za-z]+) (\d{4})", m):
        ay = AYLAR.get(e[2].lower())
        if not ay:
            return ""
        m = f"{e[3]}-{ay:02d}" + (f"-{int(e[1]):02d}" if e[1] else "")
    m = re.sub(r"^(\d{4}-\d\d-\d\d)[T ](\d\d:\d\d)$", r"\1 \2:00", m)
    for bicim in ("%Y", "%Y-%m", "%Y-%m-%d", "%Y-%m-%d %H:%M:%S"):
        try:
            d = datetime.datetime.strptime(m, bicim)
        except ValueError:
            continue
        return m if d.strftime(bicim).lstrip("0") == m and 1800 <= d.year <= datetime.date.today().year else ""
    return ""


def _openverse(q, yon, lisans, adet):
    p = {"q": q, "page_size": adet, "mature": "false"}
    if lisans == "ticari":
        p["license_type"] = "commercial,modification"
    if yon:
        p["aspect_ratio"] = YON[yon][0]
    out = []
    for x in json.loads(_al(OPENVERSE + "?" + urllib.parse.urlencode(p))).get("results") or []:
        k = x.get("license") or ""
        if not (x.get("url") and k):
            continue
        serbest = k in ("cc0", "pdm")
        ad = {"cc0": "CC0", "pdm": "Kamu malı"}.get(k) or f"CC {k.upper()} {x.get('license_version') or ''}".strip()
        out.append({"baslik": _duz(x.get("title")), "yapan": _duz(x.get("creator")), "lisans": ad, "lisans_adresi": x.get("license_url") or "", "atif_zorunlu": not serbest,
                    "sayfa": x.get("foreign_landing_url") or "", "adres": [x["url"]], "en": x.get("width"), "boy": x.get("height")})
    return out


def _commons(q, yon, lisans, adet):
    p = {"action": "query", "format": "json", "formatversion": 2, "generator": "search", "gsrsearch": q + " filetype:bitmap", "gsrnamespace": 6,
         "gsrlimit": adet * 2 if yon else adet, "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1920,
         "iiextmetadatafilter": "LicenseShortName|LicenseUrl|Artist|AttributionRequired|ObjectName|Restrictions|DateTimeOriginal"}
    out = []
    y = json.loads(_al(COMMONS + "?" + urllib.parse.urlencode(p)))
    if y.get("error"):                     # Wikimedia bazı hataları 200 koduyla bildirir
        raise RuntimeError(f"{y['error'].get('code')}: {_duz(y['error'].get('info'))[:200]}")
    sayfalar = (y.get("query") or {}).get("pages") or []
    for s in sorted(sayfalar, key=lambda s: s.get("index", 0)):
        i = (s.get("imageinfo") or [{}])[0]
        m = {k: _duz(v.get("value")) for k, v in (i.get("extmetadata") or {}).items()}
        if i.get("mime") not in ("image/jpeg", "image/png", "image/webp", "image/gif") or not m.get("LicenseShortName"):
            continue
        en, boy = i.get("width") or 0, i.get("height") or 0
        if yon and not {"yatay": en > boy * 1.1, "dikey": boy > en * 1.1, "kare": boy and 0.9 <= en / boy <= 1.1}[yon]:
            continue
        ad = m["LicenseShortName"]
        out.append({"baslik": m.get("ObjectName") or re.sub(r"^File:|\.\w+$", "", s["title"]), "yapan": m.get("Artist", ""), "lisans": ad, "lisans_adresi": m.get("LicenseUrl", ""),
                    "atif_zorunlu": m.get("AttributionRequired", "").lower() != "false" and not re.match(r"(?i)cc0|public domain|pd", ad), "sayfa": i.get("descriptionurl") or "",
                    "adres": [a for a in (i.get("thumburl"), i.get("url")) if a], "en": en, "boy": boy, "kisit": m.get("Restrictions", ""),
                    "tarih": _tarih((i.get("extmetadata") or {}).get("DateTimeOriginal"))})
    return out[:adet]


def _pexels(q, yon, lisans, adet):
    p = {"query": q, "per_page": adet}
    if yon:
        p["orientation"] = YON[yon][1]
    y = json.loads(_al(PEXELS + "?" + urllib.parse.urlencode(p), {"Authorization": ayar("PEXELS_API_KEY").strip()}))
    return [{"baslik": _duz(x.get("alt")), "yapan": _duz(x.get("photographer")), "lisans": "Pexels lisansı", "lisans_adresi": "https://www.pexels.com/license/", "atif_zorunlu": False,
             "sayfa": x.get("url") or "", "adres": [x["src"]["original"]], "en": x.get("width"), "boy": x.get("height")} for x in y.get("photos") or []]


KAYNAKLAR = {"openverse": _openverse, "commons": _commons, "pexels": _pexels}


def _satir(x: dict) -> str:
    return f"{x['yapan'] or 'Yapan bilinmiyor'} – {x['baslik'][:80] or 'Adsız'} ({x['lisans']}, {urllib.parse.urlsplit(x['sayfa']).netloc.removeprefix('www.')})"


def _bellek():
    return calisma_klasoru() / ".evren-medya" / "arama.json"


def gorsel_ara(sorgu: str, yon: str = "", kaynak: str = "", lisans: str = "ticari", adet: int = 6) -> str:
    """Açık lisanslı görsel arar. Ücretsizdir, dosya indirmez."""
    if yon and yon not in YON:
        raise ValueError("yon: yatay, dikey veya kare")
    if kaynak and kaynak not in KAYNAKLAR:
        raise ValueError(f"kaynak: {', '.join(KAYNAKLAR)}")
    pexels = bool(str(ayar("PEXELS_API_KEY", " ")).strip())
    if kaynak == "pexels" and not pexels:
        raise ValueError("Pexels anahtarı girilmemiş. Ücretsiz anahtar: https://www.pexels.com/api/ (skill ayarlarına yazılır).")
    bulunan, hata = {}, []
    for ad in [kaynak] if kaynak else [k for k in KAYNAKLAR if k != "pexels" or pexels]:
        try:
            for x in KAYNAKLAR[ad](sorgu.strip(), yon, lisans, max(1, min(adet, 15))):
                x["kaynak"] = ad
                if x["sayfa"].startswith("https://") and all(x["sayfa"] != y["sayfa"] for y in bulunan.values()):
                    bulunan["G" + uuid.uuid4().hex[:5]] = x
        except (RuntimeError, ValueError, KeyError) as e:
            hata.append(f"{ad}: {e}")
    b = _bellek()
    b.parent.mkdir(parents=True, exist_ok=True)
    try:
        eski = json.loads(b.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        eski = {}
    b.write_text(json.dumps(dict(list({**eski, **bulunan}.items())[-300:]), ensure_ascii=False, indent=1), encoding="utf-8")
    out = [f"{no} | {x['baslik'][:80] or 'Adsız'} | {x['yapan'][:50] or '?'} | {x['lisans']}{', ad vermek zorunlu' if x['atif_zorunlu'] else ''} | {x['en']}x{x['boy']} | {x['sayfa']}"
           + (f" | tarih: {x['tarih']}" if x.get("tarih") else "") + (f" | kısıt: {x['kisit']}" if x.get("kisit") else "") for no, x in bulunan.items()]
    return ("\n".join(out) or "Sonuç yok. Kısa İngilizce sözcüklerle yeniden deneyin.") + ("\nUlaşılamayan: " + "; ".join(hata) if hata else "")


def _uzanti(v: bytes) -> str:
    return ("png" if v[:8] == b"\x89PNG\r\n\x1a\n" else "jpg" if v[:3] == b"\xff\xd8\xff" else "gif" if v[:6] in (b"GIF87a", b"GIF89a")
            else "webp" if v[:4] == b"RIFF" and v[8:12] == b"WEBP" else "")


def gorsel_indir(numaralar: list, dosya_adi: str = "") -> str:
    """Aramada bulunan görselleri çıktı klasöründeki gorseller klasörüne indirir; kaynak ve lisansı kaydeder."""
    b = _bellek()
    kayitlar = json.loads(b.read_text(encoding="utf-8")) if b.exists() else {}
    kok = cikti_klasoru() / "gorseller"
    kok.mkdir(exist_ok=True)
    kj = kok / KAYNAK
    out = []
    for no in numaralar[:20]:
        x = kayitlar.get(no)
        if not x:
            out.append(f"{no}: böyle bir sonuç yok, önce gorsel_ara çağırın.")
            continue
        veri, hata = b"", ""
        for a in x["adres"]:
            try:
                _acik_adres(a)
                veri = _al(a, sinir=EN_BUYUK)
                if _uzanti(veri):
                    break
                hata = "adresten görsel gelmedi"
            except (RuntimeError, OSError) as e:
                hata = str(e)
        uz = _uzanti(veri)
        if not uz:
            out.append(f"{no}: indirilemedi ({hata}). Sayfası: {x['sayfa']}")
            continue
        ad = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", dosya_adi or x["baslik"] or "gorsel")[:60].strip(" .") or "gorsel"
        hedef = kok / f"{ad}-{no}.{uz}"
        hedef.write_bytes(veri)
        k = json.loads(kj.read_text(encoding="utf-8")) if kj.exists() else {}
        k[hedef.name] = {"satir": _satir(x), "sayfa": x["sayfa"], "lisans": x["lisans"], "lisans_adresi": x["lisans_adresi"], "atif_zorunlu": x["atif_zorunlu"],
                         **({"tarih": x["tarih"]} if x.get("tarih") else {})}
        kj.write_text(json.dumps(k, ensure_ascii=False, indent=1), encoding="utf-8")
        out.append(f"{no}: {hedef}\n  {'Atıf (zorunlu)' if x['atif_zorunlu'] else 'Kaynak'}: {_satir(x)} {x['sayfa']}"
                   + ("\n  Değiştirilmiş hali de aynı lisansla paylaşılmalı." if "SA" in x["lisans"] else ""))
    return "\n".join(out)
