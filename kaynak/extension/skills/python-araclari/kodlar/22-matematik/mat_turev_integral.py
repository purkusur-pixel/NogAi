"""Türev, integral ve limit alır

Kullanım: python kodlar/22-matematik/mat_turev_integral.py [f]
  f: varsayılan x**2*sin(x)
Kurulum: pip install sympy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from sympy import Symbol, diff, integrate, limit, sympify
x = Symbol("x"); f = sympify(A(1, "x**2*sin(x)")); print("Türev:", diff(f, x)); print("İntegral:", integrate(f, x)); print("x->0 limiti:", limit(f, x, 0))
