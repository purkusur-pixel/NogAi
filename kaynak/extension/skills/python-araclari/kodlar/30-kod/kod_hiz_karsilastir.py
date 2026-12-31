"""İki kod parçasının hızını karşılaştırır

Kullanım: python kodlar/30-kod/kod_hiz_karsilastir.py [b]
  b: varsayılan ''.join(str(i) for i in range(500))
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import timeit
a, b = A(1, "''.join(str(i) for i in range(500))"), A(2, "''.join(map(str, range(500)))"); x, y = (min(timeit.repeat(k, number=2000, repeat=5)) for k in (a, b)); print(f"A: {x * 1000:.1f} ms\nB: {y * 1000:.1f} ms\nHızlı olan: {'A' if x < y else 'B'} ({max(x, y) / min(x, y):.2f} kat)")
