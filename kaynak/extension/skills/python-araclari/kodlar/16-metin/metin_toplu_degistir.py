"""Klasördeki dosyalarda bul-değiştir (kopyaya yazar)

Kullanım: python kodlar/16-metin/metin_toplu_degistir.py [desen] [eski] [yeni]
  desen: varsayılan ornek/*.txt
  eski: varsayılan Ankara
  yeni: varsayılan ANKARA
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import glob
desen = A(1, "ornek/*.txt"); eski = A(2, "Ankara"); yeni = A(3, "ANKARA")
for p in glob.glob(desen):
    m = open(p, encoding="utf-8").read(); n = m.count(eski)
    if n: open("cikti/d_" + os.path.basename(p), "w", encoding="utf-8").write(m.replace(eski, yeni)); print(p, n, "değişiklik")
