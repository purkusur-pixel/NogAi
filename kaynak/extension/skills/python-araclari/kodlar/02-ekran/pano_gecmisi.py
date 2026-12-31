"""Kopyalanan metinleri dosyada saklar

Kullanım: python kodlar/02-ekran/pano_gecmisi.py
Kurulum: pip install pyperclip
Gerekir: ekran
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import pyperclip, time
son = ""
while True:
    m = pyperclip.paste()
    if m and m != son: son = m; open("cikti/pano.txt", "a", encoding="utf-8").write(m + "\n---\n"); print(m[:60])
    time.sleep(1)
