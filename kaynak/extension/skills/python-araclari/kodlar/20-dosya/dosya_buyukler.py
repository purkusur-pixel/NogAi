"""En çok yer kaplayan dosyaları listeler

Kullanım: python kodlar/20-dosya/dosya_buyukler.py [klasor] [n]
  klasor: varsayılan .
  n: varsayılan 10
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

klasor = A(1, "."); n = int(A(2, "10")); L = []
for k, _, f in os.walk(klasor):
    for d in f:
        try: L.append((os.path.getsize(p := os.path.join(k, d)), p))
        except OSError: pass
for b, p in sorted(L, reverse=True)[:n]: print(f"{b / 1e6:9.2f} MB  {p}")
