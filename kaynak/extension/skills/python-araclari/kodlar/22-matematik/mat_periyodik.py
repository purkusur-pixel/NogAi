"""Element bilgisi sorgular

Kullanım: python kodlar/22-matematik/mat_periyodik.py [f]
  f: varsayılan H2O
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

E = {"H": (1, "Hidrojen", 1.008), "C": (6, "Karbon", 12.011), "N": (7, "Azot", 14.007), "O": (8, "Oksijen", 15.999), "Na": (11, "Sodyum", 22.990), "Cl": (17, "Klor", 35.45), "Ca": (20, "Kalsiyum", 40.078), "Fe": (26, "Demir", 55.845), "Cu": (29, "Bakır", 63.546), "S": (16, "Kükürt", 32.06)}
import re
f = A(1, "H2O"); P = [(s, int(n or 1)) for s, n in re.findall(r"([A-Z][a-z]?)(\d*)", f)]; [print(s, *E[s], f"x{n}") for s, n in P]; print(f"{f} mol kütlesi: {sum(E[s][2] * n for s, n in P):.3f} g/mol")
