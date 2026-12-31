"""Sayfadan başlık, bağlantı ve metin çeker

Kullanım: python kodlar/19-web/web_veri_cek.py [adres]
  adres: varsayılan https://example.com
Kurulum: pip install httpx beautifulsoup4
Gerekir: internet
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import httpx
from bs4 import BeautifulSoup
adres = A(1, "https://example.com"); s = BeautifulSoup(httpx.get(adres, follow_redirects=True, timeout=20, headers={"User-Agent": "ornek-betik/1.0"}).raise_for_status().text, "html.parser"); print(s.title.text if s.title else ""); print([h.get_text(" ", strip=True) for h in s.select("h1,h2,h3")]); print(sorted({a["href"] for a in s.select("a[href^=http]")})[:20])
