"""Labirent resmini çözer

Kullanım: python kodlar/14-kucuk-ai/ai_labirent_coz.py [resim]
  resim: varsayılan (boş)
Kurulum: pip install opencv-python numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2, numpy as np
from collections import deque
resim = A(1, ""); g = cv2.imread(resim, 0) if resim else None
if g is None: g = np.full((200, 200), 255, np.uint8); [cv2.line(g, (x, 0 if i % 2 else 40), (x, 160 if i % 2 else 199), 0, 4) for i, x in enumerate(range(40, 200, 40))]
y = cv2.erode(g, np.ones((3, 3))) > 128; b = tuple(np.argwhere(y)[0]); s = tuple(np.argwhere(y)[-1]); O = {b: None}; q = deque([b])
while q and s not in O:
    a = q.popleft()
    for d in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        n = (a[0] + d[0], a[1] + d[1])
        if 0 <= n[0] < y.shape[0] and 0 <= n[1] < y.shape[1] and y[n] and n not in O: O[n] = a; q.append(n)
k = cv2.cvtColor(g, cv2.COLOR_GRAY2BGR); n = s if s in O else None; print("Çözüldü" if n else "Yol yok")
while n: cv2.circle(k, (int(n[1]), int(n[0])), 1, (0, 0, 255), -1); n = O[n]
cv2.imwrite("cikti/cozum.png", k)
