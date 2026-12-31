"""PSD'ye resim veya yazı katmanı ekler

Kullanım: python kodlar/31-secim-duzenleme/psd_ekle.py [dosya] [ne] [x] [y] [renk] [boy]
  dosya: varsayılan ornek/katmanli.psd
  ne: varsayılan İndirim %50
  x: varsayılan 40
  y: varsayılan 300
  renk: varsayılan #ffffff
  boy: varsayılan 56
Kurulum: pip install psd-tools pillow matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def yazitipi(boy, kalin=False):
    """Türkçe harfleri destekleyen yazı tipi"""
    from matplotlib import font_manager
    from PIL import ImageFont
    return ImageFont.truetype(font_manager.findfont(font_manager.FontProperties(family="DejaVu Sans", weight="bold" if kalin else "normal")), boy)


def katman_koy(p, im, name, **k):
    """PSD'ye katman ekler; Türkçe adlar için adı sonradan yazar"""
    l = p.create_pixel_layer(im, name="Katman", **k); l.name = name
    return l


from PIL import Image, ImageDraw
from psd_tools import PSDImage
dosya = A(1, "ornek/katmanli.psd"); ne = A(2, "İndirim %50"); x = int(A(3, "40")); y = int(A(4, "300")); renk = A(5, "#ffffff"); boy = int(A(6, "56")); p = PSDImage.open(dosya)
if os.path.exists(ne): im = Image.open(ne).convert("RGBA")
else: f = yazitipi(boy, True); b = f.getbbox(ne); im = Image.new("RGBA", (b[2] + 8, b[3] + 8)); ImageDraw.Draw(im).text((4, 4), ne, font=f, fill=renk)
katman_koy(p, im, name=os.path.basename(ne), left=x, top=y); p.save("cikti/eklenmis.psd"); PSDImage.open("cikti/eklenmis.psd").composite(force=True).save("cikti/eklenmis.png")
