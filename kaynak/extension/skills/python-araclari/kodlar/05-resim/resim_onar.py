"""Fotoğraftaki beyaz çizikleri onarır

Kullanım: python kodlar/05-resim/resim_onar.py [resim]
  resim: varsayılan (boş)
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2
resim = A(1, ""); k = cv2.imread(resim or "ornek/yuz.jpg")
if not resim: cv2.line(k, (50, 60), (460, 400), (255, 255, 255), 4)
m = cv2.dilate(cv2.inRange(k, (250, 250, 250), (255, 255, 255)), None); cv2.imwrite("cikti/onarilmis.jpg", cv2.inpaint(k, m, 5, cv2.INPAINT_TELEA))
