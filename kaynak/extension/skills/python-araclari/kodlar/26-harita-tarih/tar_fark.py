"""Yaş ve iki tarih arası farkı hesaplar

Kullanım: python kodlar/26-harita-tarih/tar_fark.py
Kurulum: pip install python-dateutil
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from datetime import date
from dateutil.relativedelta import relativedelta
a, b = date.fromisoformat(A(1, "1990-05-15")), date.fromisoformat(A(2, date.today().isoformat())); f = relativedelta(b, a); print(f"{f.years} yıl {f.months} ay {f.days} gün, toplam {(b - a).days} gün"); y = a + relativedelta(years=f.years + 1); print("Sonraki yıl dönümü:", (y - b).days, "gün sonra")
