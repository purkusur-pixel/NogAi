"""Her katmanı ayrı PNG olarak kaydeder

Kullanım: python kodlar/31-secim-duzenleme/psd_disa_aktar.py [dosya]
  dosya: varsayılan ornek/katmanli.psd
Kurulum: pip install psd-tools pillow
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def katman_al(l):
    """Katman resmini, varsa maskesini saydamlığa işleyerek verir"""
    from PIL import Image, ImageChops
    im = l.topil()
    if im is None: return None
    im = im.convert("RGBA")
    if l.has_mask() and l.mask.topil():
        m = Image.new("L", im.size, l.mask.background_color); m.paste(l.mask.topil().convert("L"), (l.mask.left - l.left, l.mask.top - l.top)); im.putalpha(ImageChops.multiply(im.getchannel("A"), m))
    return im


import re
from psd_tools import PSDImage
dosya = A(1, "ornek/katmanli.psd"); n = 0
for l in PSDImage.open(dosya).descendants():
    if not l.is_group() and (im := katman_al(l)): n += 1; ad = re.sub(r"[^\w-]+", "_", l.name); im.save(f"cikti/katman_{n:02d}_{ad}.png")
print(n, "katman")
