"""Birim çevirir

Kullanım: python kodlar/22-matematik/mat_birim.py
Kurulum: pip install pint
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pint
u = pint.UnitRegistry(); print(u.Quantity(float(A(1, "5")), A(2, "mile")).to(A(3, "km")))
