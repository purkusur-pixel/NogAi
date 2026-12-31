"""EVREN — Web arama yeteneği.

- Çoklu arama motoru (DDG / DuckDuckGo HTML / Bing / Wikipedia) ile yedekli arama
- `deep_search`: arama → sayfa indirme → temiz metin çıkarma → kaynaklı özet
- Ayarlanabilir zaman aşımı, UA başlıkları ve disk önbelleği
"""
from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.parse
import tempfile
import urllib.request
from pathlib import Path

CACHE_DIR = Path(tempfile.gettempdir()) / "evren-web-onbellek"

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)
HEADERS = {
    "User-Agent": UA,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
}

_CACHE_TTL_SECONDS = 60 * 30  # 30 dk


# ---------------------------------------------------------------- önbellek
def _cache_file(key: str) -> Path:
    digest = hashlib.sha1(key.encode("utf-8")).hexdigest()
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return CACHE_DIR / f"web_{digest}.json"


def _cache_get(key: str):
    f = _cache_file(key)
    if f.exists() and (time.time() - f.stat().st_mtime) < _CACHE_TTL_SECONDS:
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            return None
    return None


def _cache_set(key: str, value) -> None:
    try:
        _cache_file(key).write_text(
            json.dumps(value, ensure_ascii=False), encoding="utf-8"
        )
    except Exception:
        pass


# ---------------------------------------------------------------- HTTP
def http_get(url: str, timeout: int = 20) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
    for enc in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def html_to_text(html: str, max_chars: int = 12000) -> str:
    try:
        from bs4 import BeautifulSoup
    except Exception:
        text = re.sub(r"<[^>]+>", " ", html)
        return " ".join(text.split())[:max_chars]

    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "nav", "footer", "aside", "form"]):
        tag.decompose()
    main = soup.find("article") or soup.find("main") or soup.body or soup
    text = " ".join(main.get_text(separator=" ").split())
    return text[:max_chars]


# ---------------------------------------------------------------- motor 1: DDG paketi
def _search_ddg_package(query: str, max_results: int) -> list:
    results = []
    DDGS = None
    try:
        from ddgs import DDGS as _DDGS  # yeni paket adı
        DDGS = _DDGS
    except Exception:
        try:
            from duckduckgo_search import DDGS as _DDGS  # eski paket adı
            DDGS = _DDGS
        except Exception:
            return []

    with DDGS() as ddgs:
        for r in ddgs.text(query, max_results=max_results):
            results.append(
                {
                    "title": r.get("title") or "",
                    "url": r.get("href") or r.get("url") or "",
                    "snippet": r.get("body") or r.get("description") or "",
                    "engine": "ddg",
                }
            )
    return results


# ---------------------------------------------------------------- motor 2: DDG HTML
def _search_ddg_html(query: str, max_results: int) -> list:
    url = "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(query)
    try:
        html = http_get(url, timeout=20)
    except Exception:
        return []
    results = []
    pattern = re.compile(
        r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>', re.S
    )
    snips = re.findall(r'<a[^>]+class="result__snippet"[^>]*>(.*?)</a>', html, re.S)

    for idx, (href, title) in enumerate(pattern.findall(html)[:max_results]):
        clean_title = re.sub(r"<[^>]+>", "", title).strip()
        href = href.replace("&amp;", "&")
        if "uddg=" in href:
            href = urllib.parse.parse_qs(urllib.parse.urlparse(href).query).get("uddg", [href])[0]
        snippet = re.sub(r"<[^>]+>", "", snips[idx]) if idx < len(snips) else ""
        results.append(
            {"title": clean_title, "url": href, "snippet": " ".join(snippet.split()), "engine": "ddg-html"}
        )
    return results


# ---------------------------------------------------------------- motor 3: Wikipedia
def _search_wikipedia(query: str, max_results: int) -> list:
    api = (
        "https://tr.wikipedia.org/w/api.php?action=query&list=search&format=json&utf8=1"
        f"&srlimit={max_results}&srsearch=" + urllib.parse.quote(query)
    )
    try:
        data = json.loads(http_get(api, timeout=15))
    except Exception:
        return []
    out = []
    for item in (data.get("query", {}) or {}).get("search", []) or []:
        title = item.get("title", "")
        out.append(
            {
                "title": title,
                "url": "https://tr.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_")),
                "snippet": re.sub(r"<[^>]+>", "", item.get("snippet", "")),
                "engine": "wikipedia",
            }
        )
    return out


# ---------------------------------------------------------------- birleşik arama
def _dedupe(results: list) -> list:
    seen = set()
    out = []
    for r in results:
        key = (r.get("url") or "").split("#")[0].rstrip("/")
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(r)
    return out


def search_raw(query: str, max_results: int = 8) -> list:
    cached = _cache_get(f"search::{query}::{max_results}")
    if cached is not None:
        return cached

    results: list = []
    for fn in (_search_ddg_package, _search_ddg_html, _search_wikipedia):
        try:
            results.extend(fn(query, max_results))
        except Exception:
            continue
        results = _dedupe(results)
        if len(results) >= max_results:
            break

    results = _dedupe(results)[:max_results]
    _cache_set(f"search::{query}::{max_results}", results)
    return results


def web_search(query: str, max_results: int = 8) -> str:
    """Ajan aracı: insan-okunur biçimde arama sonuçları döner."""
    try:
        results = search_raw(query, max_results)
        if not results:
            return (
                f"'{query}' için sonuç bulunamadı.\n"
                "İpucu: pip install ddgs  (veya duckduckgo_search) kurulu olmalı."
            )
        lines = [f"ARAMA: {query}  ({len(results)} sonuç)\n"]
        for i, r in enumerate(results, 1):
            lines.append(
                f"{i}. {r['title']}\n   URL: {r['url']}\n   Özet: {(r['snippet'] or '')[:300]}"
            )
        return "\n".join(lines)
    except Exception as exc:
        return f"Web arama hatası: {exc}"


def fetch_webpage(url: str, max_chars: int = 12000) -> str:
    """Ajan aracı: URL içeriğini temiz metin olarak getirir."""
    try:
        key = f"page::{url}::{max_chars}"
        cached = _cache_get(key)
        if cached is not None:
            return cached
        html = http_get(url, timeout=25)
        title_match = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
        title = " ".join(title_match.group(1).split()) if title_match else url
        text = html_to_text(html, max_chars=max_chars)
        out = f"BAŞLIK: {title}\nURL: {url}\n\n{text}"
        _cache_set(key, out)
        return out
    except Exception as exc:
        return f"Sayfa çekme hatası ({url}): {exc}"


def deep_search(query: str, max_pages: int = 3) -> str:
    """Derin (detaylı) internet araştırması.

    1. Çoklu motorda arama yapar.
    2. En iyi N sonucun sayfasını indirir.
    3. İçerikleri çıkarır, anahtar cümleleri seçer.
    4. Kaynak listesiyle birleşik bir rapor döner.
    """
    if max_pages < 1:
        max_pages = 1
    if max_pages > 5:
        max_pages = 5  # bağlam taşmasını önle

    results = search_raw(query, max_results=8)
    if not results:
        return f"'{query}' için detaylı araştırma yapılamadı: arama sonucu yok."

    report = [f"DERİN ARAŞTIRMA RAPORU\nSorgu: {query}\nKaynak sayısı: {max_pages}\n"]
    sources = []

    for idx, r in enumerate(results[:max_pages], 1):
        url = r.get("url", "")
        page = fetch_webpage(url, max_chars=4000)
        if page.startswith("Sayfa çekme hatası"):
            report.append(f"\n[{idx}] {r.get('title','')}\nURL: {url}\n(İçerik alınamadı)\n")
            continue
        sources.append(url)

        body = page.split("\n\n", 1)[-1]
        sentences = re.split(r"(?<=[.!?])\s+", body)
        keywords = [w for w in re.findall(r"[A-Za-zÇĞİÖŞÜçğıöşü]{5,}", query.lower())]
        picked = []
        for sent in sentences:
            low = sent.lower()
            if any(k in low for k in keywords):
                picked.append(sent.strip())
            if len(picked) >= 6:
                break
        if not picked:
            picked = [s.strip() for s in sentences[:5]]

        report.append(
            f"\n[{idx}] {r.get('title','(başlık yok)')}\n"
            f"URL: {url}\n"
            f"Özet: {(r.get('snippet') or '')[:250]}\n"
            "Öne çıkan cümleler:\n- " + "\n- ".join(p[:320] for p in picked)
        )

    report.append("\n\nKAYNAKLAR:")
    for s in sources:
        report.append(f"- {s}")
    return "\n".join(report)
