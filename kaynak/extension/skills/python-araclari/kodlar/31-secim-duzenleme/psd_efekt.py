"""Tek bir katmana renk, bulanıklık veya gölge efekti uygular

Kullanım: python kodlar/31-secim-duzenleme/psd_efekt.py [dosya] [ad] [efekt] [guc]
  dosya: varsayılan ornek/katmanli.psd
  ad: varsayılan Logo
  efekt: varsayılan golge
  guc: varsayılan 1.4
Kurulum: pip install psd-tools pillow
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def katman_koy(p, im, name, **k):
    """PSD'ye katman ekler; Türkçe adlar için adı sonradan yazar"""
    l = p.create_pixel_layer(im, name="Katman", **k); l.name = name
    return l


def katman_al(l):
    """Katman resmini, varsa maskesini saydamlığa işleyerek verir"""
    from PIL import Image, ImageChops
    im = l.topil()
    if im is None: return None
    im = im.convert("RGBA")
    if l.has_mask() and l.mask.topil():
        m = Image.new("L", im.size, l.mask.background_color); m.paste(l.mask.topil().convert("L"), (l.mask.left - l.left, l.mask.top - l.top)); im.putalpha(ImageChops.multiply(im.getchannel("A"), m))
    return im


from PIL import Image, ImageEnhance, ImageFilter, ImageOps
from psd_tools import PSDImage
dosya = A(1, "ornek/katmanli.psd"); ad = A(2, "Logo"); efekt = A(3, "golge"); guc = float(A(4, "1.4")); p = PSDImage.open(dosya); l = next(x for x in p.descendants() if x.name == ad); im = katman_al(l); a = im.getchannel("A"); x, y = l.offset; P = 0
if efekt == "golge": P = 24; z = Image.new("L", (im.width + 2 * P, im.height + 2 * P)); z.paste(a, (P + 6, P + 8)); g = Image.new("RGBA", z.size); g.putalpha(z.filter(ImageFilter.GaussianBlur(8)).point(lambda v: v * .6)); g.alpha_composite(im, (P, P)); y2 = g
elif efekt == "bulanik": y2 = im.filter(ImageFilter.GaussianBlur(guc * 3))
else: r = im.convert("RGB"); y2 = {"parlak": lambda: ImageEnhance.Brightness(r).enhance(guc), "canli": lambda: ImageEnhance.Color(r).enhance(guc), "kontrast": lambda: ImageEnhance.Contrast(r).enhance(guc), "siyahbeyaz": lambda: ImageOps.grayscale(r).convert("RGB")}[efekt]().convert("RGBA"); y2.putalpha(a)
i = l.parent.index(l); u = l.parent; n = katman_koy(p, y2, name=ad, left=x - P, top=y - P, opacity=l.opacity); p.remove(n); u.insert(i, n); u.remove(l); p.save("cikti/efektli.psd"); PSDImage.open("cikti/efektli.psd").composite(force=True).save("cikti/efektli.png")
