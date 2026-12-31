"""Asal sayı eleği ve çarpanlara ayırma

Kullanım: python kodlar/25-algoritma/alg_asal.py [n]
  n: varsayılan 100
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

n = int(A(1, "100")); e = bytearray([1]) * (n + 1); e[:2] = b"\0\0"
for i in range(2, int(n ** .5) + 1):
    if e[i]: e[i * i::i] = bytes(len(range(i * i, n + 1, i)))
print("Asallar:", [i for i, v in enumerate(e) if v][-10:]); x, p, F = n, 2, []
while p * p <= x:
    while x % p == 0: F.append(p); x //= p
    p += 1
print(n, "=", " x ".join(map(str, F + [x] * (x > 1))))
