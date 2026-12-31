"""Alışkanlıkları işaretler, seriyi sayar

Kullanım: python kodlar/28-gunluk/gun_aliskanlik.py [a]
  a: varsayılan kitap okuma
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import json
from datetime import date, timedelta
f = "cikti/aliskanlik.json"; K = json.load(open(f)) if os.path.exists(f) else {}; a = A(1, "kitap okuma"); g = set(K.get(a, [])) | {str(date.today())}; K[a] = sorted(g); json.dump(K, open(f, "w"), ensure_ascii=False); n = 0
while str(date.today() - timedelta(n)) in g: n += 1
print(f"{a}: {n} günlük seri"); print("".join("■" if str(date.today() - timedelta(i)) in g else "□" for i in range(29, -1, -1)))
