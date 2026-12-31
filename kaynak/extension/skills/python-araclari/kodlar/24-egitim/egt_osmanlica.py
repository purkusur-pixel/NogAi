"""Osmanlıca harf alıştırma kartları

Kullanım: python kodlar/24-egitim/egt_osmanlica.py
Kurulum: pip install pillow arabic-reshaper python-bidi matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def yazitipi(boy, kalin=False):
    """Türkçe harfleri destekleyen yazı tipi"""
    from matplotlib import font_manager
    from PIL import ImageFont
    return ImageFont.truetype(font_manager.findfont(font_manager.FontProperties(family="DejaVu Sans", weight="bold" if kalin else "normal")), boy)


import arabic_reshaper
from bidi.algorithm import get_display
from PIL import Image, ImageDraw, features
sekil = (lambda m: m) if features.check("raqm") else (lambda m: get_display(arabic_reshaper.reshape(m)))  # raqm varsa Pillow kendisi dizer
K = [k.split("=") for k in A(1, "کتاب=kitab;قلم=kalem;دفتر=defter;مکتب=mekteb").split(";")]
for i, (o, l) in enumerate(K): z = Image.new("RGB", (700, 420), "#fbf6e9"); d = ImageDraw.Draw(z); d.text((350, 170), sekil(o), font=yazitipi(120), fill="#222", anchor="mm"); d.text((350, 350), l, font=yazitipi(40), fill="#8a5a00", anchor="mm"); z.save(f"cikti/osmanlica_{i}.png")
