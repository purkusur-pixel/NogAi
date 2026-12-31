"""Anahtar kelimeleri çıkarır

Kullanım: python kodlar/16-metin/metin_anahtar.py [dosya]
  dosya: varsayılan ornek/metin.txt
Kurulum: pip install yake
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import yake
dosya = A(1, "ornek/metin.txt")
for k, p in yake.KeywordExtractor(lan="tr", n=2, top=8).extract_keywords(open(dosya, encoding="utf-8").read()): print(f"{p:.3f}  {k}")
