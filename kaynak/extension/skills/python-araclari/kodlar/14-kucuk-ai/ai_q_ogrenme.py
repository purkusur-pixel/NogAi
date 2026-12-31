"""Q-öğrenme ile engelli yolda hedefe gitmeyi öğrenir

Kullanım: python kodlar/14-kucuk-ai/ai_q_ogrenme.py
Kurulum: pip install numpy
"""
import os, sys


import numpy as np
H = ["B..#....", ".#.#.##.", ".#...#..", ".####.#.", "......#H"]; r = np.random.default_rng(0); D = [(0, 1), (1, 0), (0, -1), (-1, 0)]; Q = np.zeros((5, 8, 4))
def git(y, x, a): n, m = y + D[a][0], x + D[a][1]; return (n, m) if 0 <= n < 5 and 0 <= m < 8 and H[n][m] != "#" else (y, x)
for _ in range(3000):
    s = (0, 0)
    for _ in range(100):
        a = r.integers(4) if r.random() < .2 else Q[s].argmax(); n = git(*s, a); o = H[n[0]][n[1]] == "H"; Q[s][a] += .3 * ((10 if o else -.1) + (0 if o else .95 * Q[n].max()) - Q[s][a]); s = n
        if o: break
s = (0, 0); y = {s}
while H[s[0]][s[1]] != "H" and len(y) < 40: s = git(*s, Q[s].argmax()); y.add(s)
print("\n".join("".join("*" if (i, j) in y and c == "." else c for j, c in enumerate(l)) for i, l in enumerate(H)))
