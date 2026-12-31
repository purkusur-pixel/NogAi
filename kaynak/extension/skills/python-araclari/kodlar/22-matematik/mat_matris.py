"""Determinant, ters ve özdeğer

Kullanım: python kodlar/22-matematik/mat_matris.py
Kurulum: pip install numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import numpy as np
m = np.array([[float(x) for x in s.split(",")] for s in A(1, "4,1;2,3").split(";")]); print("Determinant:", np.linalg.det(m).round(4)); print("Ters:\n", np.linalg.inv(m).round(4)); print("Özdeğerler:", np.linalg.eigvals(m).round(4))
