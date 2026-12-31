"""Boşluk doldurma alıştırması üretir

Kullanım: python kodlar/24-egitim/egt_bosluk.py [belge]
  belge: varsayılan ornek/metin.txt
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import random, re
random.seed(1); belge = A(1, "ornek/metin.txt"); C = []
for i, c in enumerate(re.split(r"(?<=[.!?])\s+", open(belge, encoding="utf-8").read())[:8], 1):
    k = [w for w in re.findall(r"\w+", c) if len(w) > 5]
    if k: s = random.choice(k); C.append(s); print(f"{i}. {c.replace(s, '_' * 10, 1)}")
random.shuffle(C); print("\nKelimeler:", ", ".join(C))
