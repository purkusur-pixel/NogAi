"""Resimleri tek PDF'te toplar

Kullanım: python kodlar/17-pdf-belge/pdf_resimlerden.py [desen]
  desen: varsayılan ornek/fotolar/*.jpg
Kurulum: pip install pillow
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import glob
from PIL import Image
desen = A(1, "ornek/fotolar/*.jpg"); r = [Image.open(p).convert("RGB") for p in sorted(glob.glob(desen))]; r[0].save("cikti/resimler.pdf", save_all=True, append_images=r[1:], resolution=150)
