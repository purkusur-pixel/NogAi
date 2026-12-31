"""Kargo desisini hesaplar

Kullanım: python kodlar/27-ofis/ofis_desi.py
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import math
g, e, y, kg = (float(A(i, v)) for i, v in enumerate(("40", "30", "20", "3"), 1)); d = g * e * y / 3000; print(f"Desi: {d:.1f}, ücrete esas: {math.ceil(max(d, kg))} (bölen 3000 alındı, kargo firmanıza göre değiştirin)")
