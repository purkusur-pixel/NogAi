"""Ürün fiyatı düşünce haber verir

Kullanım: python kodlar/19-web/web_fiyat_takip.py [adres] [hedef]
  adres: varsayılan https://example.com/urun
  hedef: varsayılan 500
Kurulum: pip install httpx beautifulsoup4
Gerekir: internet
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import httpx, json, re
from bs4 import BeautifulSoup
adres = A(1, "https://example.com/urun"); hedef = float(A(2, "500")); s = BeautifulSoup(httpx.get(adres, follow_redirects=True, timeout=20).text, "html.parser"); f = None
for j in s.select('script[type="application/ld+json"]'):
    b = re.search(r'"price"\s*:\s*"?([\d.]+)', j.string or ""); f = f or (float(b[1]) if b else None)
print("Fiyat bulunamadı" if f is None else f"{f} TL " + ("ALINABİLİR" if f <= hedef else "henüz yüksek"))
