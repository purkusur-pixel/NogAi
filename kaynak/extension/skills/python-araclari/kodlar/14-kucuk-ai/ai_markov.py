"""Metni taklit eden Markov zinciri

Kullanım: python kodlar/14-kucuk-ai/ai_markov.py [dosya] [n]
  dosya: varsayılan ornek/metin.txt
  n: varsayılan 30
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import random
from collections import defaultdict
dosya = A(1, "ornek/metin.txt"); n = int(A(2, "30")); k = open(dosya, encoding="utf-8").read().split(); z = defaultdict(list)
for a, b in zip(k, k[1:]): z[a].append(b)
s = [random.choice(k)]
for _ in range(n): s.append(random.choice(z[s[-1]] or k))
print(" ".join(s))
