"""Konum dahil tüm gizli bilgileri siler

Kullanım: python kodlar/05-resim/resim_exif_sil.py [resim]
  resim: varsayılan ornek/exif.jpg
Kurulum: pip install pillow
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

from PIL import Image, ImageOps
resim = A(1, "ornek/exif.jpg"); im = ImageOps.exif_transpose(Image.open(resim)).convert("RGB"); t = Image.new("RGB", im.size); t.paste(im); t.save("cikti/bilgisiz.jpg", quality=95)
