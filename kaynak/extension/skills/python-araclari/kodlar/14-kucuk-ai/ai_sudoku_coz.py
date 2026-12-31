"""Sudoku bulmacasını çözer

Kullanım: python kodlar/14-kucuk-ai/ai_sudoku_coz.py [s]
  s: varsayılan 530070000600195000098000060800060003400803001700020006060000280000419005000080079
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

s = A(1, "530070000600195000098000060800060003400803001700020006060000280000419005000080079"); t = [int(c) for c in s]
def coz():
    B = [(len(a := set(range(1, 10)) - {t[j] for j in range(81) if j // 9 == i // 9 or j % 9 == i % 9 or (j // 27 == i // 27 and j % 9 // 3 == i % 9 // 3)}), i, a) for i in range(81) if not t[i]]
    if not B: return True
    _, i, a = min(B, key=lambda b: b[0])
    for n in a:
        t[i] = n
        if coz(): return True
    t[i] = 0; return False
print("\n".join(" ".join(map(str, t[i:i + 9])) for i in range(0, 81, 9)) if coz() else "Çözüm yok")
