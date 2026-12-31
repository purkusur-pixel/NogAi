"""Kelimeleri tek tek göstererek hızlı okutur

Kullanım: python kodlar/24-egitim/egt_hizli_oku.py [dosya] [hiz]
  dosya: varsayılan ornek/metin.txt
  hiz: varsayılan 3000
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import time
dosya = A(1, "ornek/metin.txt"); hiz = int(A(2, "3000"))
for k in open(dosya, encoding="utf-8").read().split(): print("\r" + k.center(40), end="", flush=True); time.sleep(60 / hiz * (1.6 if k[-1] in ".,!?" else 1))
