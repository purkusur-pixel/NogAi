"""Adil haftalık vardiya listesi hazırlar

Kullanım: python kodlar/27-ofis/ofis_vardiya.py [K]
  K: varsayılan Ali,Ece,Can,Naz,Efe
Kurulum: pip install ortools pandas
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pandas as pd
from ortools.sat.python import cp_model
K = A(1, "Ali,Ece,Can,Naz,Efe").split(","); V = ["Sabah", "Akşam", "Gece"]; G = "Pzt Sal Çar Per Cum Cmt Paz".split(); m = cp_model.CpModel(); x = {(k, g, v): m.new_bool_var("") for k in K for g in range(7) for v in range(3)}
for g in range(7): [m.add_exactly_one(x[k, g, v] for k in K) for v in range(3)]; [m.add_at_most_one(x[k, g, v] for v in range(3)) for k in K]
for k in K:
    n = sum(x[k, g, v] for g in range(7) for v in range(3)); m.add(n >= 21 // len(K)); m.add(n <= -(-21 // len(K))); [m.add_implication(x[k, g, 2], ~x[k, g + 1, 0]) for g in range(6)]
s = cp_model.CpSolver(); d = s.solve(m); print(pd.DataFrame([[next(k for k in K if s.value(x[k, g, v])) for g in range(7)] for v in range(3)], V, G) if d in (cp_model.OPTIMAL, cp_model.FEASIBLE) else "Çözüm yok, kişi ekleyin")
