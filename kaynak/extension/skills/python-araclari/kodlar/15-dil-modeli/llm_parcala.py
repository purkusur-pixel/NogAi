"""Belgeyi örtüşen parçalara böler

Kullanım: python kodlar/15-dil-modeli/llm_parcala.py [belge] [n] [o]
  belge: varsayılan ornek/metin.txt
  n: varsayılan 60
  o: varsayılan 10
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

belge = A(1, "ornek/metin.txt"); n = int(A(2, "60")); o = int(A(3, "10")); k = open(belge, encoding="utf-8").read().split(); P = [" ".join(k[i:i + n]) for i in range(0, max(len(k) - o, 1), n - o)]
for i, p in enumerate(P, 1): print(i, len(p.split()), "kelime:", p[:60], "...")
