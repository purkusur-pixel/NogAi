"""Kıble yönünü hesaplar

Kullanım: python kodlar/28-gunluk/gun_kible.py
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import math
e, b = math.radians(float(A(1, "39.93"))), math.radians(float(A(2, "32.86"))); E, B = math.radians(21.4225), math.radians(39.8262); print(f"Kıble: gerçek kuzeyden saat yönünde {math.degrees(math.atan2(math.sin(B - b), math.cos(e) * math.tan(E) - math.sin(e) * math.cos(B - b))) % 360:.1f}°")
