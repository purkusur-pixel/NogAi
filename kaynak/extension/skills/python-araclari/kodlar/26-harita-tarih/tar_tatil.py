"""Resmî tatilleri ve iş günü sayısını hesaplar

Kullanım: python kodlar/26-harita-tarih/tar_tatil.py
Kurulum: pip install holidays
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import holidays
from datetime import date, timedelta
b, s = date.fromisoformat(A(1, "2027-01-01")), date.fromisoformat(A(2, "2027-12-31")); T = holidays.Turkey(years=range(b.year, s.year + 1), language="tr")
for g, a in sorted(T.items()): print(g, a)
print("İş günü:", sum((g := b + timedelta(i)).weekday() < 5 and g not in T for i in range((s - b).days + 1)))
