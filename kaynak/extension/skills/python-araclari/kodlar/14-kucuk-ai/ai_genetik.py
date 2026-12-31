"""Genetik algoritmayla hedef cümleyi evrimleştirir

Kullanım: python kodlar/14-kucuk-ai/ai_genetik.py [H]
  H: varsayılan merhaba dünya
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import random
H = A(1, "merhaba dünya"); C = "abcçdefgğhıijklmnoöprsştuüvyz "; P = ["".join(random.choice(C) for _ in H) for _ in range(200)]; u = lambda s: sum(a == b for a, b in zip(s, H))
for nesil in range(2000):
    P.sort(key=u, reverse=True)
    if nesil % 20 == 0 or P[0] == H: print(nesil, P[0])
    if P[0] == H: break
    P = P[:20] + ["".join(random.choice(C) if random.random() < .03 else random.choice(c) for c in zip(*random.sample(P[:50], 2))) for _ in range(180)]
