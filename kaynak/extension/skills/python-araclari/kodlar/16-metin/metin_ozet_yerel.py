"""İnternetsiz özet: en önemli cümleleri seçer

Kullanım: python kodlar/16-metin/metin_ozet_yerel.py [dosya] [n]
  dosya: varsayılan ornek/metin.txt
  n: varsayılan 3
Kurulum: pip install scikit-learn
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import re
from sklearn.feature_extraction.text import TfidfVectorizer
dosya = A(1, "ornek/metin.txt"); n = int(A(2, "3")); C = [c.strip() for c in re.split(r"(?<=[.!?])\s+", open(dosya, encoding="utf-8").read()) if len(c) > 20]; X = TfidfVectorizer().fit_transform(C); p = (X @ X.T).sum(axis=1).A1 if hasattr((X @ X.T).sum(axis=1), "A1") else (X @ X.T).sum(axis=1); print(*[C[i] for i in sorted(sorted(range(len(C)), key=lambda i: -p[i])[:n])], sep="\n")
