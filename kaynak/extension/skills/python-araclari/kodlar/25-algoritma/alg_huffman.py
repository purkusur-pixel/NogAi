"""Metni Huffman koduyla sıkıştırır

Kullanım: python kodlar/25-algoritma/alg_huffman.py [m]
  m: varsayılan ornek/metin.txt
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import heapq
from collections import Counter
m = open(A(1, "ornek/metin.txt"), encoding="utf-8").read(); q = [(n, i, {c: ""}) for i, (c, n) in enumerate(Counter(m).items())]; heapq.heapify(q); i = len(q)
while len(q) > 1: a, b = heapq.heappop(q), heapq.heappop(q); heapq.heappush(q, (a[0] + b[0], i, {**{c: "0" + k for c, k in a[2].items()}, **{c: "1" + k for c, k in b[2].items()}})); i += 1
K = q[0][2]; n = sum(len(K[c]) for c in m); print(f"{len(m.encode()) * 8} bit -> {n} bit (%{100 * n / len(m.encode()) / 8:.0f})"); print({c: k for c, k in sorted(K.items(), key=lambda x: len(x[1]))[:6]})
