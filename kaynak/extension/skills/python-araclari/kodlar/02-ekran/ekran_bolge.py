"""Seçilen dikdörtgeni yakalar

Kullanım: python kodlar/02-ekran/ekran_bolge.py [x] [y] [g] [h]
  x: varsayılan 0
  y: varsayılan 0
  g: varsayılan 400
  h: varsayılan 300
Kurulum: pip install mss
Gerekir: ekran
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import mss, mss.tools
x = int(A(1, "0")); y = int(A(2, "0")); g = int(A(3, "400")); h = int(A(4, "300"))
with mss.mss() as s: k = s.grab({"left": x, "top": y, "width": g, "height": h}); mss.tools.to_png(k.rgb, k.size, output="cikti/bolge.png")
