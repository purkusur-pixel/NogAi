"""PNG resimleri katman katman tek PSD yapar

Kullanım: python kodlar/31-secim-duzenleme/psd_birlestir.py
Kurulum: pip install psd-tools pillow
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

def katman_koy(p, im, name, **k):
    """PSD'ye katman ekler; Türkçe adlar için adı sonradan yazar"""
    l = p.create_pixel_layer(im, name="Katman", **k); l.name = name
    return l


from PIL import Image
from psd_tools import PSDImage
D = sys.argv[1:] or ["ornek/manzara.jpg", "ornek/logo.png", "ornek/qr.png"]; R = [Image.open(d).convert("RGBA") for d in D]; p = PSDImage.new("RGB", R[0].size)
for d, r in zip(D, R): katman_koy(p, r, name=os.path.splitext(os.path.basename(d))[0])
p.save("cikti/birlesik.psd"); print([l.name for l in p])
