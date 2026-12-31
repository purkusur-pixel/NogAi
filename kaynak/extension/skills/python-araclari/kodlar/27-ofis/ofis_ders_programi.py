"""Çakışmasız ders programı hazırlar

Kullanım: python kodlar/27-ofis/ofis_ders_programi.py [S]
  S: varsayılan 9A,9B
Kurulum: pip install ortools pandas
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pandas as pd
from ortools.sat.python import cp_model
D = [d.split(":") for d in A(1, "Matematik:Ayşe:4,Fizik:Ayşe:2,Tarih:Can:2,Türkçe:Naz:4,İngilizce:Ece:3").split(",")]; S = A(2, "9A,9B").split(","); m = cp_model.CpModel(); T = range(20); x = {(s, d, t): m.new_bool_var("") for s in S for d in range(len(D)) for t in T}
for s in S: [m.add(sum(x[s, d, t] for t in T) == int(D[d][2])) for d in range(len(D))]; [m.add_at_most_one(x[s, d, t] for d in range(len(D))) for t in T]; [m.add(sum(x[s, d, g * 4 + k] for k in range(4)) <= 2) for d in range(len(D)) for g in range(5)]
for o in {d[1] for d in D}: [m.add_at_most_one(x[s, d, t] for s in S for d in range(len(D)) if D[d][1] == o) for t in T]
z = cp_model.CpSolver(); r = z.solve(m)
for s in S if r in (cp_model.OPTIMAL, cp_model.FEASIBLE) else []: print(s); print(pd.DataFrame([[next((D[d][0] for d in range(len(D)) if z.value(x[s, d, g * 4 + k])), "-") for g in range(5)] for k in range(4)], [f"{k + 1}. ders" for k in range(4)], "Pzt Sal Çar Per Cum".split()))
