"""Kalan izin günlerini hesaplar

Kullanım: python kodlar/27-ofis/ofis_izin.py [hak]
  hak: varsayılan 14
Kurulum: pip install holidays
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import holidays
from datetime import date, timedelta
hak = int(A(1, "14")); I = [tuple(map(date.fromisoformat, i.split("/"))) for i in A(2, "2026-06-01/2026-06-05,2026-08-03/2026-08-07").split(",")]; T = holidays.Turkey(years=range(min(b.year for b, _ in I), max(s.year for _, s in I) + 1)); n = sum((g := b + timedelta(i)).weekday() != 6 and g not in T for b, s in I for i in range((s - b).days + 1)); print(f"Kullanılan {n}, kalan {hak - n} gün (pazar ve resmî tatiller sayılmadı)")
