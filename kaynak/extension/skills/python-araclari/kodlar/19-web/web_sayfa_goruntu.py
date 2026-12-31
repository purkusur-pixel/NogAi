"""Web sayfasının tam boy görüntüsünü alır

Kullanım: python kodlar/19-web/web_sayfa_goruntu.py [adres]
  adres: varsayılan (boş)
Kurulum: pip install playwright
Gerekir: Chromium (playwright install chromium)
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

from pathlib import Path
from playwright.sync_api import sync_playwright
adres = A(1, ""); 
if not adres: Path("cikti/deneme.html").write_text("<h1>Merhaba</h1><p>Deneme sayfası</p>", encoding="utf-8"); adres = Path("cikti/deneme.html").resolve().as_uri()
with sync_playwright() as p: b = p.chromium.launch(); s = b.new_page(viewport={"width": 1280, "height": 800}); s.goto(adres); s.screenshot(path="cikti/site.png", full_page=True); s.pdf(path="cikti/site.pdf"); b.close()
