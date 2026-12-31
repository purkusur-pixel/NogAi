"""Listedeki herkese sertifika basar

Kullanım: python kodlar/10-cizim/cizim_sertifika.py [adlar] [konu]
  adlar: varsayılan Ayşe Yılmaz,Mehmet Öz
  konu: varsayılan Python Temelleri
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
adlar = A(1, "Ayşe Yılmaz,Mehmet Öz").split(","); konu = A(2, "Python Temelleri")
for ad in adlar:
    z = Image.new("RGB", (1600, 1130), "#fffdf5"); d = ImageDraw.Draw(z); d.rectangle((40, 40, 1560, 1090), outline="#b8860b", width=10)
    for y, t, b in ((220, "BAŞARI BELGESİ", 80), (420, "Bu belge", 34), (540, ad, 88), (680, f"{konu} eğitimini tamamladığı için verilmiştir.", 34)): d.text((800, y), t, font=yazitipi(b, b > 50), fill="#222", anchor="mm")
    z.save(f"cikti/sertifika_{ad.replace(' ', '_')}.pdf")
