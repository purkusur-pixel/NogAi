"""Resimdeki yazıyı silip arka planı doldurur

Kullanım: python kodlar/08-yazi-ayirma/yazi_sil.py [resim]
  resim: varsayılan ornek/ekran.png
Kurulum: pip install pytesseract opencv-python numpy
Gerekir: Tesseract
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2, numpy as np, pytesseract
resim = A(1, "ornek/ekran.png"); k = cv2.imread(resim); m = np.zeros(k.shape[:2], np.uint8); v = pytesseract.image_to_data(k, lang="tur", output_type=pytesseract.Output.DICT)
for i, t in enumerate(v["text"]):
    if t.strip() and float(v["conf"][i]) > 30: x, y = v["left"][i], v["top"][i]; m[max(y - 4, 0):y + v["height"][i] + 4, max(x - 4, 0):x + v["width"][i] + 4] = 255
cv2.imwrite("cikti/yazisiz.png", cv2.inpaint(k, m, 5, cv2.INPAINT_TELEA))
