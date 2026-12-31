"""Belli aralıklarla ekran görüntüsü alır

Kullanım: python kodlar/02-ekran/ekran_aralikli.py [adet] [saniye]
  adet: varsayılan 3
  saniye: varsayılan 1
Kurulum: pip install mss
Gerekir: ekran
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import mss, mss.tools, time
adet = int(A(1, "3")); saniye = float(A(2, "1"))
with mss.mss() as s:
    for i in range(adet): k = s.grab(s.monitors[0]); mss.tools.to_png(k.rgb, k.size, output=f"cikti/ekran_{i:03d}.png"); time.sleep(saniye)
