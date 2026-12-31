"""Çalışma ve mola sayacı

Kullanım: python kodlar/28-gunluk/gun_pomodoro.py [T]
  T: varsayılan 0.01
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import time
C, M, T = float(A(1, "0.01")), float(A(2, "0.005")), int(A(3, "2"))  # dakika; gerçek kullanım: 25 5 4
for t in range(1, T + 1):
    for ad, d in (("Çalış", C), ("Mola", M)):
        s = time.time() + d * 60
        while (k := s - time.time()) > 0: print(f"\r{t}. tur {ad}: {int(k // 60):02d}:{int(k % 60):02d}", end=""); time.sleep(min(k, .5))
        print("\a")
