"""Namaz vakitlerini hesaplar (yaklaşık)

Kullanım: python kodlar/28-gunluk/gun_namaz.py [z]
  z: varsayılan 39.93
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import math
from datetime import date, datetime, timedelta
e, b, z = float(A(1, "39.93")), float(A(2, "32.86")), float(A(3, "3")); t = date.fromisoformat(A(4, date.today().isoformat())); R, D = math.radians, math.degrees; g = (t - date(2000, 1, 1)).days - .5; m = R(357.529 + .98560028 * g); q = 280.459 + .98564736 * g; l = R(q + 1.915 * math.sin(m) + .02 * math.sin(2 * m)); o = R(23.439); d = math.asin(math.sin(o) * math.sin(l)); ra = D(math.atan2(math.cos(o) * math.sin(l), math.cos(l))); ogle = 12 + z - b / 15 - ((q - ra + 180) % 360 - 180) / 15
s = lambda a: D(math.acos((-math.sin(R(a)) - math.sin(R(e)) * math.sin(d)) / (math.cos(R(e)) * math.cos(d)))) / 15; ik = s(-D(math.atan(1 / (1 + math.tan(abs(R(e) - d)))))); w = lambda h: (datetime(2000, 1, 1) + timedelta(hours=h % 24)).strftime("%H:%M")
for ad, h in {"İmsak": ogle - s(18), "Güneş": ogle - s(.833), "Öğle": ogle, "İkindi": ogle + ik, "Akşam": ogle + s(.833), "Yatsı": ogle + s(17)}.items(): print(f"{ad:7} {w(h)}")
print("(Temkin payı yoktur; ibadet için Diyanet vakitlerini esas alın)")
