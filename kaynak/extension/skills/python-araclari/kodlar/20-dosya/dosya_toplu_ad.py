"""Dosyaları sıralı adlandırır (önce gösterir)

Kullanım: python kodlar/20-dosya/dosya_toplu_ad.py [desen] [on] [uygula]
  desen: varsayılan ornek/fotolar/*.jpg
  on: varsayılan tatil
  uygula: varsayılan goster
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import glob
desen = A(1, "ornek/fotolar/*.jpg"); on = A(2, "tatil"); uygula = A(3, "goster") == "uygula"; D = sorted(glob.glob(desen)); Y = [os.path.join(os.path.dirname(e), f"{on}_{i:03d}{os.path.splitext(e)[1]}") for i, e in enumerate(D, 1)]
if uygula and any(os.path.exists(y) and y not in D for y in Y): raise SystemExit("Aynı adda dosya var, durduruldu")
for e, y in zip(D, Y): print(e, "->", y)
if uygula: [os.rename(e, e + ".tmp~") for e in D]; [os.rename(e + ".tmp~", y) for e, y in zip(D, Y)]
else: print("Değiştirmek için 3. parametre: uygula")
