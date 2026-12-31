"""Hanoi kulelerinin hamlelerini yazar

Kullanım: python kodlar/25-algoritma/alg_hanoi.py
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

def h(n, a="A", b="B", c="C"): return [] if n == 0 else h(n - 1, a, c, b) + [f"{n}: {a}->{c}"] + h(n - 1, b, a, c)
s = h(int(A(1, "3"))); print(len(s), "hamle:", ", ".join(s))
