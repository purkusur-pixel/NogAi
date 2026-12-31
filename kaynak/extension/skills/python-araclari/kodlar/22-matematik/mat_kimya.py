"""Kimyasal denklemi denkleştirir

Kullanım: python kodlar/22-matematik/mat_kimya.py [denklem]
  denklem: varsayılan C3H8 + O2 -> CO2 + H2O
Kurulum: pip install sympy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import re
from collections import Counter
from functools import reduce
from sympy import Matrix, ilcm
denklem = A(1, "C3H8 + O2 -> CO2 + H2O")
def say(f):
    y = [Counter()]
    for e, n, ac, kapa, k in re.findall(r"([A-Z][a-z]?)(\d*)|(\()|(\))(\d*)", f):
        if ac: y.append(Counter())
        elif kapa: t = y.pop(); [y[-1].update({a: v * int(k or 1)}) for a, v in t.items()]
        else: y[-1][e] += int(n or 1)
    return y[0]
sol, sag = [[x.strip() for x in t.split("+")] for t in denklem.split("->")]; F = [say(x) for x in sol + sag]; E = sorted(set().union(*F)); v = Matrix([[f[e] * (1 if i < len(sol) else -1) for i, f in enumerate(F)] for e in E]).nullspace()[0]; v = v * reduce(ilcm, [x.q for x in v]); y = [f"{c if c != 1 else ''}{x}" for c, x in zip(v, sol + sag)]; print(" + ".join(y[:len(sol)]), "->", " + ".join(y[len(sol):]))
