"""Tüm ekranın görüntüsünü alır

Kullanım: python kodlar/02-ekran/ekran_goruntusu.py [dosya]
  dosya: varsayılan cikti/ekran.png
Kurulum: pip install mss
Gerekir: ekran
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import mss, mss.tools, time
dosya = A(1, "cikti/ekran.png")
with mss.mss() as s: k = s.grab(s.monitors[0]); mss.tools.to_png(k.rgb, k.size, output=dosya); print(dosya)
