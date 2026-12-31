"""Adımların ekran görüntülerine numara ve ok çizer

Kullanım: python kodlar/03-kilavuz/kilavuz_resimle.py [dosya]
  dosya: varsayılan ornek/adimlar.json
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


import json
from PIL import Image, ImageDraw
dosya = A(1, "ornek/adimlar.json"); v = json.load(open(dosya, encoding="utf-8"))
for i, a in enumerate(v["adimlar"], 1):
    im = Image.open(a["resim"]).convert("RGB"); d = ImageDraw.Draw(im); x, y = a["x"], a["y"]; s = 1 if x < im.width / 2 else -1
    d.ellipse((x - 32, y - 32, x + 32, y + 32), outline="#e02424", width=5); x1 = x + s * 40; x2 = x + s * 150
    d.line((x2, y, x1 + s * 15, y), fill="#e02424", width=7); d.polygon([(x1, y), (x1 + s * 24, y - 14), (x1 + s * 24, y + 14)], fill="#e02424")
    d.ellipse((x2 - 24, y - 24, x2 + 24, y + 24), fill="#e02424", outline="white", width=3); d.text((x2, y), str(i), font=yazitipi(26, True), fill="white", anchor="mm")
    a["resim"] = f"cikti/kilavuz_{i:02d}.png"; im.save(a["resim"])
json.dump(v, open("cikti/adimlar_isaretli.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("Sonraki: kilavuz_pdf cikti/adimlar_isaretli.json")
