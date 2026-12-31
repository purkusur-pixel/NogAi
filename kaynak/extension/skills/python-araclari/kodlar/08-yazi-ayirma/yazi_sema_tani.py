"""Şemadaki kutu ve daireleri listeler, içindeki yazıyı okur

Kullanım: python kodlar/08-yazi-ayirma/yazi_sema_tani.py [resim]
  resim: varsayılan ornek/belge.png
Kurulum: pip install opencv-python pytesseract
Gerekir: Tesseract
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import cv2, pytesseract
resim = A(1, "ornek/belge.png"); k = cv2.imread(resim); m = cv2.threshold(cv2.cvtColor(k, 6), 200, 255, cv2.THRESH_BINARY_INV)[1]; k_, h_ = cv2.findContours(m, cv2.RETR_CCOMP, 2)[-2:]
for c, h in zip(k_, h_[0]):
    x, y, g, b = cv2.boundingRect(c)
    if h[3] >= 0 and g > 100 and b > 100: n = len(cv2.approxPolyDP(c, .03 * cv2.arcLength(c, True), True)); print("Kutu" if n == 4 else "Daire", (x, y, g, b), repr(pytesseract.image_to_string(k[y + 5:y + b - 5, x + 5:x + g - 5], lang="tur").strip()))
