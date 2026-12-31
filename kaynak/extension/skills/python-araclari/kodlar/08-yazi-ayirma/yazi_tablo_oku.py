"""Resimdeki tabloyu hücre hücre okuyup CSV yapar

Kullanım: python kodlar/08-yazi-ayirma/yazi_tablo_oku.py [resim]
  resim: varsayılan ornek/belge.png
Kurulum: pip install opencv-python pytesseract numpy
Gerekir: Tesseract
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import csv, cv2, numpy as np, pytesseract
resim = A(1, "ornek/belge.png"); g = cv2.imread(resim, 0); m = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]; o = lambda b: cv2.dilate(cv2.erode(m, np.ones(b)), np.ones(b))
i = o((1, 120)) | o((50, 1)); n, _, s, _ = cv2.connectedComponentsWithStats(cv2.bitwise_not(cv2.dilate(i, np.ones((3, 3)))), connectivity=4)
H = sorted((y, x, w, h) for x, y, w, h, a in s[1:].tolist() if 60 < w < g.shape[1] * .5 and 25 < h < 120 and a > .9 * w * h); satir = []
for y, x, w, h in H:
    if not satir or abs(satir[-1][0][0] - y) > 15: satir.append([])
    satir[-1].append((y, x, w, h))
T = [[pytesseract.image_to_string(cv2.copyMakeBorder(cv2.resize(g[y + 4:y + h - 4, x + 4:x + w - 4], None, fx=2, fy=2), 20, 20, 20, 20, 0, value=255), lang="tur", config="--psm 7").strip() for y, x, w, h in sorted(r, key=lambda c: c[1])] for r in satir]
csv.writer(open("cikti/tablo.csv", "w", newline="", encoding="utf-8-sig")).writerows(T); print(*T, sep="\n")
