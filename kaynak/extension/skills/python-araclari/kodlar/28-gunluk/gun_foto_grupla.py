"""Fotoğrafları çekildiği aya göre klasörler (kopyalar)

Kullanım: python kodlar/28-gunluk/gun_foto_grupla.py [klasor]
  klasor: varsayılan ornek
Kurulum: pip install pillow
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import shutil, time
from PIL import Image
klasor = A(1, "ornek"); n = 0
for d in os.scandir(klasor):
    if d.name.lower().endswith((".jpg", ".jpeg")): e = Image.open(d.path).getexif(); t = e.get_ifd(0x8769).get(36867) or e.get(306); ay = t[:7].replace(":", "-") if t else time.strftime("%Y-%m", time.localtime(d.stat().st_mtime)) + "_tahmini"; h = f"cikti/fotolar/{ay}"; os.makedirs(h, exist_ok=True); shutil.copy2(d.path, h); n += 1
print(n, "fotoğraf:", sorted(os.listdir("cikti/fotolar")))
