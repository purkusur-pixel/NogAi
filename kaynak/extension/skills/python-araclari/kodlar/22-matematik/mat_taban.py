"""Sayı tabanlarını çevirir

Kullanım: python kodlar/22-matematik/mat_taban.py [n]
  n: varsayılan 255
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

n = int(A(1, "255"), int(A(2, "10"))); print("İkilik:", bin(n)[2:], "| Sekizlik:", oct(n)[2:], "| Onaltılık:", hex(n)[2:].upper(), "| Onluk:", n)
