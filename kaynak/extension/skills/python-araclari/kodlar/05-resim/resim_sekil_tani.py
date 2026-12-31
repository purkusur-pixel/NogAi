"""Üçgen, dörtgen ve daireyi adlandırır

Kullanım: python kodlar/05-resim/resim_sekil_tani.py [resim]
  resim: varsayılan ornek/sekiller.png
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import cv2
resim = A(1, "ornek/sekiller.png"); m = cv2.threshold(cv2.imread(resim, 0), 240, 255, cv2.THRESH_BINARY_INV)[1]
for c in cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[-2]:
    n = len(cv2.approxPolyDP(c, .04 * cv2.arcLength(c, True), True)); y = 12.57 * cv2.contourArea(c) / cv2.arcLength(c, True) ** 2
    print("Daire" if y > .85 else {3: "Üçgen", 4: "Dörtgen", 5: "Beşgen"}.get(n, f"{n} köşeli"), cv2.boundingRect(c))
