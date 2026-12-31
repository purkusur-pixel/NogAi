"""Resme yarı saydam filigran döşer

Kullanım: python kodlar/05-resim/resim_filigran.py [resim] [yazi]
  resim: varsayılan ornek/manzara.jpg
  yazi: varsayılan ÖRNEK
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


from PIL import Image, ImageDraw
resim = A(1, "ornek/manzara.jpg"); yazi = A(2, "ÖRNEK"); im = Image.open(resim).convert("RGBA"); k = Image.new("RGBA", im.size); d = ImageDraw.Draw(k)
for y in range(0, im.height, 110):
    for x in range(-40 * (y // 110 % 2), im.width, 220): d.text((x, y), yazi, font=yazitipi(34), fill=(255, 255, 255, 90))
Image.alpha_composite(im, k).convert("RGB").save("cikti/filigranli.jpg")
