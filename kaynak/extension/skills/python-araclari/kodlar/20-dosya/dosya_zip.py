"""Zip yapar ve güvenle açar

Kullanım: python kodlar/20-dosya/dosya_zip.py [kaynak] [hedef]
  kaynak: varsayılan ornek/fotolar
  hedef: varsayılan cikti/acilan
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import zipfile
kaynak = A(1, "ornek/fotolar"); hedef = A(2, "cikti/acilan")
if os.path.isdir(kaynak):
    with zipfile.ZipFile("cikti/arsiv.zip", "w", zipfile.ZIP_DEFLATED) as z: [z.write(os.path.join(k, d), os.path.relpath(os.path.join(k, d), kaynak)) for k, _, f in os.walk(kaynak) for d in f]
    kaynak = "cikti/arsiv.zip"
with zipfile.ZipFile(kaynak) as z:
    if sum(i.file_size for i in z.infolist()) > 2e9: raise SystemExit("Açılınca çok büyük, durduruldu")
    z.extractall(hedef); print(len(z.namelist()), "dosya açıldı")
