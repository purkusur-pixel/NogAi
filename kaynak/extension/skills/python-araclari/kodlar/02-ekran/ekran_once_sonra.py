"""Önce ve sonra görüntülerini etiketleyip birleştirir

Kullanım: python kodlar/02-ekran/ekran_once_sonra.py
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
once = Image.open(A(1, "ornek/manzara.jpg")).convert("RGB"); sonra = Image.open(A(2, "ornek/ekran.png")).convert("RGB")
h = 400; r = [i.resize((int(i.width * h / i.height), h)) for i in (once, sonra)]; z = Image.new("RGB", (r[0].width + r[1].width + 10, h + 50), "white"); d = ImageDraw.Draw(z); x = 0
for i, t in zip(r, ("Önce", "Sonra")): z.paste(i, (x, 50)); d.text((x + i.width / 2, 25), t, font=yazitipi(26, True), fill="black", anchor="mm"); x += i.width + 10
z.save("cikti/once_sonra.png")
