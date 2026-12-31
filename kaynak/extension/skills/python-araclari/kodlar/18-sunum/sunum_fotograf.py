"""Fotoğraflardan albüm sunumu

Kullanım: python kodlar/18-sunum/sunum_fotograf.py [klasor]
  klasor: varsayılan ornek/fotolar
Kurulum: pip install python-pptx pillow
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import glob
from PIL import Image
from pptx import Presentation
klasor = A(1, "ornek/fotolar"); p = Presentation(); G, H = p.slide_width, p.slide_height
for f in sorted(glob.glob(klasor + "/*.jpg")): s = p.slides.add_slide(p.slide_layouts[6]); w, h = Image.open(f).size; o = min(G / w, H / h) * .92; s.shapes.add_picture(f, int((G - w * o) / 2), int((H - h * o) / 2), int(w * o), int(h * o))
p.save("cikti/album.pptx")
