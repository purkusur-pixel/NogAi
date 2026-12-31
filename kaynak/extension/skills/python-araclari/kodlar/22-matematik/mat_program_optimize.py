"""Kârı en yükseğe çıkaran üretim planı

Kullanım: python kodlar/22-matematik/mat_program_optimize.py
Kurulum: pip install scipy
"""
import os, sys


from scipy.optimize import linprog
# Masa: 70 TL kâr, 4 saat, 3 tahta | Sandalye: 50 TL kâr, 2 saat, 1 tahta
s = linprog([-70, -50], A_ub=[[4, 2], [3, 1]], b_ub=[240, 100], bounds=[(0, None), (0, 80)], integrality=[1, 1]); print(f"Masa: {s.x[0]:.0f}, Sandalye: {s.x[1]:.0f}, Kâr: {-s.fun:.0f} TL")
