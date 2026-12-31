"""Denklem çözer

Kullanım: python kodlar/22-matematik/mat_denklem.py [denklem]
  denklem: varsayılan x**2 - 5*x + 6 = 0
Kurulum: pip install sympy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from sympy import Eq, solve, sympify
denklem = A(1, "x**2 - 5*x + 6 = 0"); a, b = denklem.split("="); e = Eq(sympify(a), sympify(b)); print({str(s): solve(e, s) for s in e.free_symbols})
