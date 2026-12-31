"""Klasörü tarihli zip'e yedekler, eskileri sayıyla sınırlar

Kullanım: python kodlar/20-dosya/dosya_yedekle.py [klasor] [hedef] [tut]
  klasor: varsayılan ornek/fotolar
  hedef: varsayılan cikti/yedek
  tut: varsayılan 5
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import glob, shutil, time
klasor = A(1, "ornek/fotolar"); hedef = A(2, "cikti/yedek"); tut = int(A(3, "5")); os.makedirs(hedef, exist_ok=True); ad = os.path.basename(os.path.normpath(klasor)); print(shutil.make_archive(os.path.join(hedef, f"{ad}_{time.strftime('%Y%m%d_%H%M%S')}"), "zip", klasor))
for e in sorted(glob.glob(os.path.join(hedef, ad + "_????????_??????.zip")))[:-tut]: os.remove(e); print("Eski yedek silindi:", e)
