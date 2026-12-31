"""Klasördeki resimleri küçültür

Kullanım: python kodlar/05-resim/resim_boyutlandir.py [klasor] [en]
  klasor: varsayılan ornek/fotolar
  en: varsayılan 300
Kurulum: pip install pillow
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import glob
from PIL import Image, ImageOps
klasor = A(1, "ornek/fotolar"); en = int(A(2, "300"))
for p in glob.glob(klasor + "/*.*"): im = ImageOps.exif_transpose(Image.open(p)); im.thumbnail((en, en)); im.convert("RGB").save("cikti/k_" + os.path.basename(p).rsplit(".", 1)[0] + ".jpg", quality=88)
