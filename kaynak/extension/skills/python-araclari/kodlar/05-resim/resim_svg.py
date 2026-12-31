"""Resimdeki şekilleri SVG çizimine dönüştürür

Kullanım: python kodlar/05-resim/resim_svg.py [resim]
  resim: varsayılan ornek/sekiller.png
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2
resim = A(1, "ornek/sekiller.png"); g = cv2.imread(resim, 0); m = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]; h, w = g.shape; s = ""
for c in cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)[-2]: s += "M" + " ".join(f"{x},{y}" for x, y in cv2.approxPolyDP(c, 1, True).reshape(-1, 2)) + "Z"
open("cikti/cizim.svg", "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}"><path fill-rule="evenodd" d="{s}"/></svg>')
