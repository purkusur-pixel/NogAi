"""Sistem tepsisine menülü simge koyar

Kullanım: python kodlar/02-ekran/tepsi_simgesi.py
Kurulum: pip install pystray pillow
Gerekir: ekran
"""
import os, sys


import pystray
from PIL import Image
menu = pystray.Menu(pystray.MenuItem("Merhaba", lambda i: i.notify("Merhaba!")), pystray.MenuItem("Çık", lambda i: i.stop()))
pystray.Icon("ornek", Image.new("RGB", (64, 64), "#1f5fd0"), "Örnek", menu).run()
