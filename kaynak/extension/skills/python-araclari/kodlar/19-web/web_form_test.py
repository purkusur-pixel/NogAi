"""Kendi formunu otomatik doldurup sınar

Kullanım: python kodlar/19-web/web_form_test.py
Kurulum: pip install playwright
Gerekir: Chromium (playwright install chromium)
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

from pathlib import Path
from playwright.sync_api import sync_playwright
Path("cikti/form.html").write_text('<meta charset="utf-8"><label>Ad <input id="ad"></label><button onclick="s.textContent=\'Merhaba \'+ad.value">Gönder</button><p id="s"></p>', encoding="utf-8")
with sync_playwright() as p: b = p.chromium.launch(); s = b.new_page(); s.goto(Path("cikti/form.html").resolve().as_uri()); s.get_by_label("Ad").fill("Ayşe"); s.get_by_role("button", name="Gönder").click(); assert s.locator("#s").inner_text() == "Merhaba Ayşe"; print("Form testi geçti"); b.close()
