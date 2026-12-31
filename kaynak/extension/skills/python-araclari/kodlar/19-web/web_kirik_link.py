"""Sayfadaki kırık bağlantıları bulur

Kullanım: python kodlar/19-web/web_kirik_link.py [adres]
  adres: varsayılan https://example.com
Kurulum: pip install httpx beautifulsoup4
Gerekir: internet
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import httpx
from bs4 import BeautifulSoup
from urllib.parse import urljoin
adres = A(1, "https://example.com")
with httpx.Client(follow_redirects=True, timeout=15) as c:
    for l in {urljoin(adres, a["href"]) for a in BeautifulSoup(c.get(adres).text, "html.parser").select("a[href]")}:
        if not l.startswith("http"): continue
        try: k = c.get(l).status_code
        except httpx.HTTPError as h: k = type(h).__name__
        if k != 200: print(k, l)
