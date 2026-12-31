"""Boyutu değişse bile aynı fotoğrafları bulur

Kullanım: python kodlar/05-resim/resim_kopya_bul.py [klasor]
  klasor: varsayılan ornek/fotolar
Kurulum: pip install imagehash pillow
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import glob, imagehash
from PIL import Image
klasor = A(1, "ornek/fotolar"); h = [(p, imagehash.phash(Image.open(p))) for p in sorted(glob.glob(klasor + "/*.*"))]
for i, (a, x) in enumerate(h):
    for b, y in h[i + 1:]:
        if x - y <= 6: print("Aynı:", a, "=", b)
