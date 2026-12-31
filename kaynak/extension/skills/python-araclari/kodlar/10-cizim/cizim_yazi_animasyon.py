"""Yazıyı daktilo gibi yazan video

Kullanım: python kodlar/10-cizim/cizim_yazi_animasyon.py [yazi]
  yazi: varsayılan Merhaba, bu yazı harf harf beliriyor.
Kurulum: pip install pillow matplotlib opencv-python numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def yazitipi(boy, kalin=False):
    """Türkçe harfleri destekleyen yazı tipi"""
    from matplotlib import font_manager
    from PIL import ImageFont
    return ImageFont.truetype(font_manager.findfont(font_manager.FontProperties(family="DejaVu Sans", weight="bold" if kalin else "normal")), boy)


import cv2, numpy as np
from PIL import Image, ImageDraw
yazi = A(1, "Merhaba, bu yazı harf harf beliriyor."); f = yazitipi(44); v = cv2.VideoWriter("cikti/daktilo.mp4", cv2.VideoWriter_fourcc(*"mp4v"), 25, (1280, 720))
for i in range(len(yazi) * 2 + 40):
    z = Image.new("RGB", (1280, 720), "#101820"); ImageDraw.Draw(z).text((100, 330), yazi[:i // 2] + ("|" if i // 8 % 2 else ""), font=f, fill="#f2f2f2"); v.write(np.array(z)[..., ::-1].copy())
v.release()
