"""İki nokta arası kuş uçuşu uzaklık ve yön

Kullanım: python kodlar/26-harita-tarih/har_uzaklik.py
Kurulum: pip install geopy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import math
from geopy.distance import geodesic
a, b = [tuple(map(float, A(i, v).split(","))) for i, v in ((1, "39.93,32.86"), (2, "41.01,28.98"))]; p, q, l = math.radians(a[0]), math.radians(b[0]), math.radians(b[1] - a[1]); y = math.degrees(math.atan2(math.sin(l) * math.cos(q), math.cos(p) * math.sin(q) - math.sin(p) * math.cos(q) * math.cos(l))) % 360; print(f"{geodesic(a, b).km:.1f} km, yön {y:.0f}°")
