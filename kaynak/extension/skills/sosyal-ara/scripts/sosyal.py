"""Sosyal medyada konu araması. Resmi API'si olan yerde API, olmayan yerde kullanıcının kendi tarayıcısı.

Giriş, robot engeli veya kullanım koşulu aşılmaz; API'siz sitelerin sayfası okunmaz, yalnızca arama sayfası açılır.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import html
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

from evren_sdk import ayar

YT = "https://www.googleapis.com/youtube/v3/"
X = "https://api.x.com/2/tweets/search/recent"
X_UCRET = 0.005              # dolar / okunan gönderi, docs.x.com/x-api/getting-started/pricing
OMUR = {"youtube": 12 * 3600, "x": 24 * 3600}

# ad, arama adresi ({q} konu, {bas} başlangıç günü), durum
PLATFORM = {
    "x": ("X", "https://x.com/search?q={q}%20since%3A{bas}&f=live", "Resmi API var, ücretli: okunan her gönderi 0,005 dolar; son 7 gün. Anahtar girilirse x_ara çalışır, girilmezse arama tarayıcıda açılır."),
    "youtube": ("YouTube", "https://www.youtube.com/results?search_query={q}", "Resmi API var, ücretsiz: günde 100 arama. Google Cloud'dan alınan anahtar gerekir."),
    "facebook": ("Facebook", "https://www.facebook.com/search/posts?q={q}", "Herkese açık gönderilerde konu araması yapan genel API yok. Pages API yalnızca sayfa adı arar; sayfa gönderilerini okumak işletme doğrulaması ve Meta incelemesi ister. Arama tarayıcıda açılır."),
    "instagram": ("Instagram", "https://www.instagram.com/explore/search/keyword/?q={q}", "Yalnızca etiket araması var: işletme veya içerik üretici hesabı, Meta uygulama incelemesi ve 7 günde en çok 30 etiket. Kişisel kullanım için uygun olmadığından arama tarayıcıda açılır."),
    "reddit": ("Reddit", "https://www.reddit.com/search/?q={q}&sort=new&t={t}", "Yeni API başvurusu 31 Ekim 2026'da, RSS desteği 13 Kasım 2026'da kapandı; kalan API erişimi Mart 2027'de bitiyor. Arama tarayıcıda açılır."),
    "eksi": ("Ekşi Sözlük", "https://eksisozluk.com/?q={q}", "Resmi bir API bulunamadı; kullanım koşulları sayfası otomatik okunamadığı için otomatik okumaya izin var sayılmadı. Arama tarayıcıda açılır."),
}
ES = {"twitter": "x", "ekşi": "eksi", "ekşisözlük": "eksi", "ekşi sözlük": "eksi", "eksisozluk": "eksi", "eksi sozluk": "eksi", "ıg": "instagram", "fb": "facebook", "yt": "youtube"}


def _kok() -> Path:
    t = os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    p = Path(t) / "EvrenStudio" / "sosyal-ara"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _konu(k: str) -> str:
    """Konu araması içindir: hesap, telefon ve e-posta ile kişi izleme aramaları yapılmaz."""
    k = re.sub(r"\s+", " ", str(k or "")).strip()
    if not k:
        raise ValueError("Aranacak konuyu yazın.")
    if len(k) > 200:
        raise ValueError("Konu en çok 200 karakter olsun.")
    if re.search(r"(^|\s)@\w|\b(from|to|retweets_of|user|author|conversation_id|url)\s*:|[\w.+-]+@[\w-]+\.\w|(?:\+?\d[\s().-]?){10,}", k, re.I):
        raise ValueError("Bu araç konu arar; hesap adı, telefon veya e-posta ile kişi araması yapmaz.")
    return k


def _onbellek(ad: str, anahtar: str, veri=None):
    k = _kok() / "onbellek"
    k.mkdir(exist_ok=True)
    for f in k.glob("*.json"):                       # süresi dolan API verisi diskte tutulmaz
        if time.time() - f.stat().st_mtime > OMUR.get(f.name.split("-")[0], 0):
            f.unlink(missing_ok=True)
    f = k / f"{ad}-{hashlib.sha1(anahtar.encode()).hexdigest()}.json"
    if veri is None:
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
    f.write_text(json.dumps(veri, ensure_ascii=False), encoding="utf-8")
    return veri


def _iste(adres: str, param: dict, basliklar: dict) -> dict:
    r = urllib.request.Request(adres + "?" + urllib.parse.urlencode(param), headers={"User-Agent": "NogAiStudio-Sosyal/1.0", **basliklar})
    try:
        with urllib.request.urlopen(r, timeout=30) as y:
            return json.loads(y.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        ham = e.read()[:3000].decode("utf-8", "replace")
        try:
            d = json.loads(ham)
            h = d.get("error")
            m = (h.get("message") if isinstance(h, dict) else "") or d.get("detail") or d.get("title") or ""
        except (ValueError, AttributeError):
            m = ""
        ek = {401: "Anahtar geçersiz.", 402: "Hesapta kredi yok.", 403: "Erişim reddedildi; anahtar bu API için açık olmayabilir veya kota dolmuştur.", 429: "Kullanım sınırı doldu, daha sonra deneyin."}.get(e.code, "")
        raise RuntimeError(f"{urllib.parse.urlsplit(adres).hostname} {e.code}: {ek} {re.sub('<[^>]+>', '', html.unescape(str(m)))[:250]}".strip()) from None
    except urllib.error.URLError as e:
        raise RuntimeError(f"{urllib.parse.urlsplit(adres).hostname} adresine ulaşılamadı: {e.reason}") from None


def _duz(s, n: int) -> str:
    s = re.sub(r"\s+", " ", html.unescape(str(s or ""))).strip()
    s = s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + "…"
    return re.sub(r"([\[\]*_`<>|\\])", r"\\\1", s)


def _tarih(s: str) -> str:
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone().strftime("%d.%m.%Y %H:%M")
    except ValueError:
        return s


def _bas(gun: int) -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=gun)


def _sayi(n) -> str:
    return f"{int(n or 0):,}".replace(",", ".")


# ---------------------------------------------------------------- araçlar
def youtube_ara(konu: str, gun: int = 7, adet: int = 10, dil: str = "tr", sirala: str = "ilgi") -> str:
    """YouTube Data API v3 ile konu araması."""
    k, gun, adet = _konu(konu), max(1, min(365, int(gun))), max(1, min(25, int(adet)))
    a = str(ayar("YOUTUBE_API_KEY", ""))
    if not a:
        return "YouTube anahtarı girilmemiş. Ücretsiz anahtar: Google Cloud Console'da YouTube Data API v3 açılıp API anahtarı oluşturulur, Ayarlar > Skill'ler > Sosyal medyada ara bölümüne girilir. Anahtarsız yol: sosyal_ac ile aramayı tarayıcıda aç."
    sira = {"ilgi": "relevance", "yeni": "date", "izlenme": "viewCount"}.get(sirala)
    if not sira:
        raise ValueError("sirala: ilgi, yeni veya izlenme")
    anahtar = json.dumps([k.casefold(), gun, adet, dil, sira])
    d = _onbellek("youtube", anahtar)
    if d is None:
        p = {"part": "snippet", "type": "video", "q": k, "maxResults": adet, "order": sira, "safeSearch": "moderate",
             "publishedAfter": _bas(gun).strftime("%Y-%m-%dT00:00:00Z"), **({"relevanceLanguage": dil} if dil else {})}
        l = _iste(YT + "search", p, {"X-Goog-Api-Key": a}).get("items") or []
        kimlik = [x["id"]["videoId"] for x in l if (x.get("id") or {}).get("videoId")]
        s = {x["id"]: x.get("statistics") or {} for x in _iste(YT + "videos", {"part": "statistics", "id": ",".join(kimlik)}, {"X-Goog-Api-Key": a}).get("items") or []} if kimlik else {}
        d = _onbellek("youtube", anahtar, [{"id": x["id"]["videoId"], **{n: x["snippet"].get(n, "") for n in ("title", "channelTitle", "publishedAt", "description")}, **s.get(x["id"]["videoId"], {})} for x in l if (x.get("id") or {}).get("videoId")])
    if not d:
        return f"YouTube'da son {gun} günde “{k}” için video bulunamadı."
    return f"# YouTube: {_duz(k, 200)} (son {gun} gün)\n\n" + "\n".join(
        f"{i}. [{_duz(x['title'], 150)}](https://www.youtube.com/watch?v={x['id']})\n   Kanal: {_duz(x['channelTitle'], 80)}, {_tarih(x['publishedAt'])}"
        + (f", {_sayi(x['viewCount'])} izlenme" if x.get("viewCount") else "") + (f", {_sayi(x['commentCount'])} yorum" if x.get("commentCount") else "")
        + (f"\n   {_duz(x['description'], 200)}" if x.get("description") else "") for i, x in enumerate(d, 1)) + "\n\nKaynak: YouTube Data API. Videoların içeriği izlenmedi, başlık ve açıklamalardır."


def _x_sayac(ek: int = 0) -> int:
    f, ay = _kok() / "x-sayac.json", dt.datetime.now(dt.timezone.utc).strftime("%Y-%m")
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    n = int(d.get(ay, 0)) + ek
    if ek:
        f.write_text(json.dumps({ay: n}), encoding="utf-8")
    return n


def x_ara(konu: str, gun: int = 7, adet: int = 10, dil: str = "tr") -> str:
    """X API v2 son 7 gün araması. Okunan gönderi başına ücretlidir."""
    k, gun, adet = _konu(konu), max(1, min(7, int(gun))), max(10, min(50, int(adet)))
    a = str(ayar("X_BEARER_TOKEN", ""))
    if not a:
        return "X anahtarı girilmemiş. X API ücretlidir: okunan her gönderi 0,005 dolar, kredi önceden yüklenir (console.x.com). Ücretsiz yol: sosyal_ac ile aramayı tarayıcıda aç."
    sorgu = f"({k}) -is:retweet" + (f" lang:{dil}" if re.fullmatch(r"[a-z]{2,3}", dil or "") else "")
    anahtar = json.dumps([sorgu.casefold(), gun, adet])
    d = _onbellek("x", anahtar)
    yeni = d is None
    if yeni:
        sinir, n = int(ayar("X_AYLIK_GONDERI", 200)), _x_sayac()
        if n + adet > sinir:
            raise RuntimeError(f"Bu ay {n} gönderi okundu; {adet} gönderi daha okumak aylık {sinir} sınırını aşar. Sınır skill ayarlarından değiştirilir. Ücretsiz yol: sosyal_ac.")
        # 7 günün tam sınırı reddedilmesin diye bir dakika içeriden başlanır
        p = {"query": sorgu, "max_results": adet, "tweet.fields": "created_at,public_metrics", "sort_order": "relevancy", "start_time": (_bas(gun) + dt.timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")}
        l = _iste(X, p, {"Authorization": "Bearer " + a}).get("data") or []
        _x_sayac(len(l))
        d = _onbellek("x", anahtar, l)
    if not d:
        return f"X'te son {gun} günde “{k}” için gönderi bulunamadı."
    m = [x.get("public_metrics") or {} for x in d]
    return f"# X: {_duz(k, 200)} (son {gun} gün)\n\n" + "\n".join(
        f"{i}. {_duz(re.sub(r'https://t[.]co/[A-Za-z0-9]+', '', x['text']), 280)}\n   {_tarih(x.get('created_at', ''))}, {_sayi(y.get('like_count'))} beğeni, {_sayi(y.get('retweet_count'))} yeniden paylaşım, [gönderi](https://x.com/i/status/{x['id']})"
        for i, (x, y) in enumerate(zip(d, m), 1)) + (f"\n\nBu arama {len(d)} gönderi okudu, yaklaşık {len(d) * X_UCRET:.3f} dolar. " if yeni else "\n\nÖnbellekten geldi, ücret yok. ") + f"Bu ay okunan: {_x_sayac()}. Sonuçlar örnektir, kamuoyunun geneli sayılmaz."


def sosyal_ac(konu: str, platformlar: list[str] | None = None, gun: int = 7) -> str:
    """Aramayı kullanıcının varsayılan tarayıcısında açar. Sayfayı okumaz."""
    k = _konu(konu)
    l = [platformlar] if isinstance(platformlar, str) else list(platformlar or PLATFORM)
    l = list(dict.fromkeys(ES.get(str(p).strip().lower(), str(p).strip().lower()) for p in l))
    if kotu := [p for p in l if p not in PLATFORM]:
        raise ValueError(f"Bilinmeyen platform: {', '.join(kotu)}. Seçenekler: {', '.join(PLATFORM)}")
    gun = max(1, int(gun))
    out = []
    for p in l:
        ad, adres, _ = PLATFORM[p]
        u = adres.replace("{q}", urllib.parse.quote(k, safe="")).replace("{bas}", _bas(gun).date().isoformat()).replace("{t}", "day" if gun <= 1 else "week" if gun <= 7 else "month" if gun <= 31 else "year")
        out.append(f"- [{ad}]({u}): {'tarayıcıda açıldı' if webbrowser.open_new_tab(u) else 'açılamadı, bağlantıya tıklayın'}")
    return "\n".join(out) + "\n\nBu sayfaları NogAi okumadı. Kullanıcı giriş isteyen sitede kendisi girer; özetlenmesini istediği yazıyı kopyalayıp sohbete yapıştırabilir."


def sosyal_durum() -> str:
    """Her platform için kullanılabilen yol, ücret ve kısıt."""
    v = {"x": bool(ayar("X_BEARER_TOKEN", "")), "youtube": bool(ayar("YOUTUBE_API_KEY", ""))}
    return "\n".join(f"- {ad}: {d}" + ("" if p not in v else " Anahtar girilmiş." if v[p] else " Anahtar girilmemiş.") for p, (ad, _, d) in PLATFORM.items()) + "\n\nEkşi Sözlük dışındaki bilgiler platformların resmi belgelerinden alındı (Aralık 2026); koşullar ve ücretler değişebilir."
