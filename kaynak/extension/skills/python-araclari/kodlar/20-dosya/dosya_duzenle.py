"""Dosyaları türüne göre klasörlere kopyalar

Kullanım: python kodlar/20-dosya/dosya_duzenle.py [kaynak] [hedef]
  kaynak: varsayılan ornek
  hedef: varsayılan cikti/duzenli
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import shutil
kaynak = A(1, "ornek"); hedef = A(2, "cikti/duzenli"); T = {"Resim": "jpg jpeg png gif webp heic svg", "Belge": "pdf docx doc txt md pptx xlsx csv", "Video": "mp4 mov mkv", "Ses": "mp3 wav m4a"}; U = {u: k for k, v in T.items() for u in v.split()}; n = 0
for d in os.scandir(kaynak):
    if d.is_file(): k = os.path.join(hedef, U.get(d.name.rsplit(".", 1)[-1].lower(), "Diğer")); os.makedirs(k, exist_ok=True); shutil.copy2(d.path, k); n += 1
print(n, "dosya kopyalandı")
