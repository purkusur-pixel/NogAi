"""Bölmeyi adım adım gösterir

Kullanım: python kodlar/22-matematik/mat_adim_adim.py [b]
  b: varsayılan 9875
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

a, b = int(A(1, "9875")), int(A(2, "7")); k = 0; s = ""
for c in str(a): n = k * 10 + int(c); q, y = divmod(n, b); print(f"{n} ÷ {b} = {q}, kalan {y}"); s += str(q); k = y
print("Sonuç:", int(s), "kalan", k)
