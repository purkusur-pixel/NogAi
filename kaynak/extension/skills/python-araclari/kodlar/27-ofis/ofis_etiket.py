"""A4'e barkodlu ürün etiketleri dizer

Kullanım: python kodlar/27-ofis/ofis_etiket.py
Kurulum: pip install python-barcode pillow matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def yazitipi(boy, kalin=False):
    """Türkçe harfleri destekleyen yazı tipi"""
    from matplotlib import font_manager
    from PIL import ImageFont
    return ImageFont.truetype(font_manager.findfont(font_manager.FontProperties(family="DejaVu Sans", weight="bold" if kalin else "normal")), boy)


import barcode
from barcode.writer import ImageWriter
from PIL import Image, ImageDraw
U = [u.split(":") for u in A(1, "Defter:869000000001:45,50;Kalem:869000000002:12,00").split(";")] * 6; z = Image.new("RGB", (1240, 1754), "white"); d = ImageDraw.Draw(z)
for i, (a, k, f) in enumerate(U[:21]): x, y = 30 + i % 3 * 400, 40 + i // 3 * 240; b = barcode.get("ean13", k, ImageWriter()).render({"module_height": 9, "font_size": 7, "text_distance": 3}); b.thumbnail((340, 130)); z.paste(b, (x + 20, y + 60)); d.text((x + 20, y + 12), a, font=yazitipi(26, True), fill="black"); d.text((x + 360, y + 12), f + " TL", font=yazitipi(26), fill="black", anchor="ra"); d.rectangle((x, y, x + 380, y + 215), outline="#bbb")
z.save("cikti/etiketler.pdf", resolution=150)
