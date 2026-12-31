"""Çekim tarihi ve makine bilgisini okur

Kullanım: python kodlar/05-resim/resim_exif_oku.py [resim]
  resim: varsayılan ornek/exif.jpg
Kurulum: pip install pillow
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from PIL import ExifTags, Image
resim = A(1, "ornek/exif.jpg"); e = Image.open(resim).getexif()
for k, v in {**e, **e.get_ifd(ExifTags.IFD.Exif), **e.get_ifd(ExifTags.IFD.GPSInfo)}.items(): print(ExifTags.TAGS.get(k, k), ":", v)
