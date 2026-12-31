"""A* ile engelli haritada en kısa yol

Kullanım: python kodlar/25-algoritma/alg_a_yildiz.py [H]
  H: varsayılan S..#....|.#.#.##.|.#...#..|.####.#.|......#G
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import heapq
H = A(1, "S..#....|.#.#.##.|.#...#..|.####.#.|......#G").split("|"); b, g = [next((y, x) for y, s in enumerate(H) for x, c in enumerate(s) if c == h) for h in "SG"]; q = [(0, 0, b, None)]; G = {}
while q:
    _, u, n, o = heapq.heappop(q)
    if n in G: continue
    G[n] = o
    if n == g: break
    for d in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        k = (n[0] + d[0], n[1] + d[1])
        if 0 <= k[0] < len(H) and 0 <= k[1] < len(H[0]) and H[k[0]][k[1]] != "#" and k not in G: heapq.heappush(q, (u + 1 + abs(k[0] - g[0]) + abs(k[1] - g[1]), u + 1, k, n))
Y = set(); n = g if g in G else None
while n: Y.add(n); n = G[n]
print("\n".join("".join("*" if (y, x) in Y and c == "." else c for x, c in enumerate(s)) for y, s in enumerate(H)), f"\nAdım: {len(Y) - 1}")
