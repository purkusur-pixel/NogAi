"""Kelimeye kafiyeli kelimeler bulur

Kullanım: python kodlar/16-metin/metin_kafiye.py [kelime] [dosya]
  kelime: varsayılan şehir
  dosya: varsayılan ornek/metin.txt
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import re
kelime = A(1, "şehir"); dosya = A(2, "ornek/metin.txt"); s = set(re.findall(r"\w+", open(dosya, encoding="utf-8").read().lower())); o = lambda a, b: next((i for i, (x, y) in enumerate(zip(a[::-1], b[::-1])) if x != y), min(len(a), len(b))); print(sorted((k for k in s if k != kelime and o(k, kelime) >= 2), key=lambda k: -o(k, kelime)))
