"""PSD katmanına müdahale eder: gizle, taşı, sil, saydamlık, sıra, ad

Kullanım: python kodlar/31-secim-duzenleme/psd_katman.py [dosya]
  dosya: varsayılan ornek/katmanli.psd
Kurulum: pip install psd-tools pillow
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def katman_tasi(l, x, y):
    """Katmanı maskesiyle birlikte taşır"""
    l.offset = (l.left + x, l.top + y); m = l._record.mask_data
    if m: m.left += x; m.right += x; m.top += y; m.bottom += y


# Komutlar: gizle:Ad goster:Ad sil:Ad opaklik:Ad=50 tasi:Ad=dx,dy ad:Eski=Yeni yukari:Ad asagi:Ad cogalt:Ad
from psd_tools import PSDImage
dosya = A(1, "ornek/katmanli.psd"); p = PSDImage.open(dosya)
for k in sys.argv[2:] or ["tasi:Logo=-60,40", "opaklik:Logo=60", "ad:Logo=Marka"]:
    e, _, g = k.partition(":"); ad, _, d = g.partition("="); l = next((x for x in p.descendants() if x.name == ad), None)
    if l is None: raise SystemExit(f"'{ad}' katmanı yok. Olanlar: {[x.name for x in p.descendants()]}")
    if e in ("gizle", "goster"): l.visible = e == "goster"
    elif e == "sil": l.parent.remove(l)
    elif e == "opaklik": l.opacity = round(float(d) * 2.55)
    elif e == "tasi": x, y = map(int, d.split(",")); katman_tasi(l, x, y)
    elif e == "ad": l.name = d
    elif e == "yukari": l.move_up()
    elif e == "asagi": l.move_down()
    elif e == "cogalt": l.duplicate().name = ad + " kopya"
    else: raise SystemExit("Bilinmeyen komut: " + e)
p.save("cikti/duzenli.psd"); PSDImage.open("cikti/duzenli.psd").composite(force=True).save("cikti/duzenli.png"); print("Katmanlar:", [x.name for x in p.descendants()])
