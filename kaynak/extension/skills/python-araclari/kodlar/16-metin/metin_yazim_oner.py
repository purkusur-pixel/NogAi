"""Yanlış yazılan kelimeye öneri verir

Kullanım: python kodlar/16-metin/metin_yazim_oner.py [kaynak] [cumle]
  kaynak: varsayılan ornek/metin.txt
  cumle: varsayılan istanbl kalabalk bir şehr
Kurulum: pip install rapidfuzz
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import re
from rapidfuzz import process
kaynak = A(1, "ornek/metin.txt"); cumle = A(2, "istanbl kalabalk bir şehr"); S = set(re.findall(r"\w+", open(kaynak, encoding="utf-8").read().replace("İ", "i").replace("I", "ı").lower()))
for k in cumle.split():
    if k not in S: print(k, "->", [w for w, *_ in process.extract(k, S, limit=3)])
