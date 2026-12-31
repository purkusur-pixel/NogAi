"""Yemeklerden birleşik alışveriş listesi

Kullanım: python kodlar/28-gunluk/gun_alisveris.py
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from collections import defaultdict
Y = {"menemen": {"yumurta": (3, "adet"), "domates": (3, "adet"), "biber": (2, "adet")}, "mercimek çorbası": {"mercimek": (200, "g"), "soğan": (1, "adet"), "havuç": (1, "adet")}, "makarna": {"makarna": (250, "g"), "domates": (2, "adet")}}; L = defaultdict(int)
for y in A(1, "menemen,makarna").split(","): [L.__setitem__((m, b), L[m, b] + n * int(A(2, "2")) / 2) for m, (n, b) in Y[y.strip()].items()]
for (m, b), n in sorted(L.items()): print(f"[ ] {m}: {n:g} {b}")
