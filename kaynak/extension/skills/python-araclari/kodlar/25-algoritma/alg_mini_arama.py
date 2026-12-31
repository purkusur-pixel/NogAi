"""Klasördeki metinlerde mini arama motoru

Kullanım: python kodlar/25-algoritma/alg_mini_arama.py [soru]
  soru: varsayılan yapay zekâ
Kurulum: pip install rank-bm25
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import glob, re
from rank_bm25 import BM25Okapi
D = sorted(glob.glob(A(1, "ornek/*.txt")) + glob.glob("ornek/*.md")); T = [re.findall(r"\w+", open(p, encoding="utf-8").read().lower()) for p in D]; soru = A(2, "yapay zekâ")
for p, d in sorted(zip(BM25Okapi(T).get_scores(soru.lower().split()), D), reverse=True)[:5]: print(f"{p:.2f} {d}")
