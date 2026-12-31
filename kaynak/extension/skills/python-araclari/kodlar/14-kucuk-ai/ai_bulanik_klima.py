"""Bulanık mantıkla klima ayarı

Kullanım: python kodlar/14-kucuk-ai/ai_bulanik_klima.py [isi] [nem]
  isi: varsayılan 29
  nem: varsayılan 60
Kurulum: pip install numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import numpy as np
isi = float(A(1, "29")); nem = float(A(2, "60")); u = lambda x, a, b, c: float(np.clip(min((x - a) / (b - a), (c - x) / (c - b)), 0, 1)); soguk, ilik, sicak = u(isi, 5, 15, 23), u(isi, 18, 24, 30), u(isi, 25, 38, 55); nemli = u(nem, 40, 85, 130)
K = [(soguk, 0), (ilik * (1 - nemli), 25), (min(ilik, nemli), 45), (sicak * (1 - nemli), 75), (min(sicak, nemli), 100)]; t = sum(k for k, _ in K); print(f"Klima gücü: %{sum(k * g for k, g in K) / t:.0f}" if t else "Kapalı")
