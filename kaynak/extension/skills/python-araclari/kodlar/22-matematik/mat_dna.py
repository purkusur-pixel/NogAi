"""İki DNA dizisini hizalar

Kullanım: python kodlar/22-matematik/mat_dna.py [b]
  b: varsayılan ACGTTGCA
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

a, b = A(1, "ACGTTGCA"), A(2, "ACTTGA"); S = [[-i - j if i * j == 0 else 0 for j in range(len(b) + 1)] for i in range(len(a) + 1)]
for i in range(1, len(a) + 1):
    for j in range(1, len(b) + 1): S[i][j] = max(S[i - 1][j - 1] + (1 if a[i - 1] == b[j - 1] else -1), S[i - 1][j] - 1, S[i][j - 1] - 1)
i, j, x, y = len(a), len(b), "", ""
while i or j:
    if i and j and S[i][j] == S[i - 1][j - 1] + (1 if a[i - 1] == b[j - 1] else -1): x, y, i, j = a[i - 1] + x, b[j - 1] + y, i - 1, j - 1
    elif i and S[i][j] == S[i - 1][j] - 1: x, y, i = a[i - 1] + x, "-" + y, i - 1
    else: x, y, j = "-" + x, b[j - 1] + y, j - 1
print(x, "".join("|" if p == q else " " for p, q in zip(x, y)), y, f"Puan: {S[-1][-1]}", sep="\n")
