"""Sitenin sayfalarını gezip sitemap.xml çıkarır

Kullanım: python kodlar/19-web/web_site_haritasi.py [kok] [sinir]
  kok: varsayılan https://example.com/
  sinir: varsayılan 50
Kurulum: pip install httpx beautifulsoup4
Gerekir: internet
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import httpx, time
from bs4 import BeautifulSoup
from urllib.parse import urldefrag, urljoin, urlparse
from urllib.robotparser import RobotFileParser
from xml.sax.saxutils import escape
kok = A(1, "https://example.com/"); sinir = int(A(2, "50")); r = RobotFileParser(urljoin(kok, "/robots.txt")); r.read(); S, G = [kok], []
with httpx.Client(follow_redirects=True, timeout=15) as c:
    while S and len(G) < sinir:
        a = S.pop(0)
        if a in G or not r.can_fetch("*", a): continue
        y = c.get(a); time.sleep(1)
        if "html" not in y.headers.get("content-type", ""): continue
        G.append(a); S += [l for x in BeautifulSoup(y.text, "html.parser").select("a[href]") if urlparse(l := urldefrag(urljoin(a, x["href"]))[0]).netloc == urlparse(kok).netloc and l not in G and l not in S]
open("cikti/sitemap.xml", "w").write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{escape(g)}</loc></url>" for g in G) + "</urlset>"); print(len(G), "sayfa")
