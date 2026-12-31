"""Fotoğraflardan kolaj yapar

Kullanım: python kodlar/05-resim/resim_kolaj.py [klasor]
  klasor: varsayılan ornek/fotolar
Kurulum: pip install pillow
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import glob, math
from PIL import Image, ImageOps
klasor = A(1, "ornek/fotolar"); r = sorted(glob.glob(klasor + "/*.jpg")); s = math.ceil(math.sqrt(len(r))); z = Image.new("RGB", (s * 410 + 10, math.ceil(len(r) / s) * 310 + 10), "white")
for i, p in enumerate(r): z.paste(ImageOps.fit(Image.open(p).convert("RGB"), (400, 300)), (10 + i % s * 410, 10 + i // s * 310))
z.save("cikti/kolaj.jpg")
