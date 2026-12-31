"""Ekran görüntüsüne ok, kutu, numara, yazı ve bulanıklık ekler

Kullanım: python kodlar/02-ekran/ekran_isaretle.py [resim]
  resim: varsayılan ornek/ekran.png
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


# Komutlar: ok:x1,y1,x2,y2  kutu:x1,y1,x2,y2  no:x,y,1  yazi:x,y,metin  bulanik:x1,y1,x2,y2
import math
from PIL import Image, ImageDraw, ImageFilter
resim = A(1, "ornek/ekran.png"); komut = sys.argv[2:] or ["ok:420,330,270,230", "kutu:30,190,270,265", "no:40,137,1", "yazi:430,320,Buraya tıklayın", "bulanik:445,135,680,175"]
im = Image.open(resim).convert("RGB"); R = "#e02424"
for k in komut:
    tur, _, p = k.partition(":"); d = ImageDraw.Draw(im)
    if tur in ("ok", "kutu", "bulanik"): x1, y1, x2, y2 = map(int, p.split(","))
    if tur == "bulanik": kt = (x1, y1, x2, y2); im.paste(im.crop(kt).resize((12, 4)).resize((x2 - x1, y2 - y1), 0).filter(ImageFilter.GaussianBlur(6)), kt)
    elif tur == "kutu": d.rounded_rectangle((x1, y1, x2, y2), 8, outline=R, width=5)
    elif tur == "ok":
        a = math.atan2(y2 - y1, x2 - x1); d.line((x1, y1, x2 - 18 * math.cos(a), y2 - 18 * math.sin(a)), fill=R, width=7)
        d.polygon([(x2, y2)] + [(x2 - 28 * math.cos(a + s), y2 - 28 * math.sin(a + s)) for s in (.45, -.45)], fill=R)
    elif tur in ("no", "yazi"):
        x, y, t = p.split(",", 2); x, y = int(x), int(y)
        if tur == "no": d.ellipse((x - 20, y - 20, x + 20, y + 20), fill=R, outline="white", width=3); d.text((x, y), t, font=yazitipi(22, True), fill="white", anchor="mm")
        else: f = yazitipi(24); b = d.textbbox((x, y), t, font=f); d.rounded_rectangle((b[0] - 10, b[1] - 8, b[2] + 10, b[3] + 8), 8, fill=R); d.text((x, y), t, font=f, fill="white")
im.save("cikti/isaretli.png")
