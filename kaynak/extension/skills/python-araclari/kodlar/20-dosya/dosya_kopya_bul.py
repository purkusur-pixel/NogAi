"""İçeriği aynı dosyaları bulur

Kullanım: python kodlar/20-dosya/dosya_kopya_bul.py [klasor]
  klasor: varsayılan ornek
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import hashlib
from collections import defaultdict
klasor = A(1, "ornek"); B, H = defaultdict(list), defaultdict(list)
for k, _, f in os.walk(klasor):
    for d in f: p = os.path.join(k, d); B[os.path.getsize(p)].append(p)
for g in B.values():
    if len(g) > 1:
        for p in g: H[hashlib.file_digest(open(p, "rb"), "sha256").hexdigest()].append(p)
for g in H.values():
    if len(g) > 1: print("Aynı:", *g)
