"""iPhone HEIC fotoğraflarını JPG yapar

Kullanım: python kodlar/05-resim/resim_heic_jpg.py [resim]
  resim: varsayılan ornek/manzara.jpg
Kurulum: pip install pillow-heif pillow
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

from PIL import Image
from pillow_heif import register_heif_opener
register_heif_opener(); resim = A(1, "ornek/manzara.jpg"); Image.open(resim).convert("RGB").save("cikti/cevrilen.jpg", quality=92)
