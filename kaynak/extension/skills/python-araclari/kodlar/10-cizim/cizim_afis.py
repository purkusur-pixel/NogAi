"""Başlık, metin ve resimden afiş

Kullanım: python kodlar/10-cizim/cizim_afis.py [baslik] [metin] [resim]
  baslik: varsayılan Kahve Günü
  metin: varsayılan Cumartesi 14.00, Şehir Kütüphanesi
  resim: varsayılan ornek/manzara.jpg
Kurulum: pip install pillow matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def yazitipi(boy, kalin=False):
    """Türkçe harfleri destekleyen yazı tipi"""
    from matplotlib import font_manager
    from PIL import ImageFont
    return ImageFont.truetype(font_manager.findfont(font_manager.FontProperties(family="DejaVu Sans", weight="bold" if kalin else "normal")), boy)


import textwrap
from PIL import Image, ImageDraw, ImageOps
baslik = A(1, "Kahve Günü"); metin = A(2, "Cumartesi 14.00, Şehir Kütüphanesi"); resim = A(3, "ornek/manzara.jpg"); z = Image.new("RGB", (1080, 1350), "#1d2b3a"); z.paste(ImageOps.fit(Image.open(resim).convert("RGB"), (1080, 760)), (0, 0)); d = ImageDraw.Draw(z); y = 830
for s in textwrap.wrap(baslik, 16): d.text((70, y), s, font=yazitipi(100, True), fill="#ffd166"); y += 118
for s in textwrap.wrap(metin, 34): d.text((70, y + 20), s, font=yazitipi(46), fill="white"); y += 60
z.save("cikti/afis.png")
