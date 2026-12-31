"""Gülümsemeyi algılar

Kullanım: python kodlar/06-yuz-vucut/yuz_gulumseme.py [resim]
  resim: varsayılan ornek/yuz.jpg
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import cv2
resim = A(1, "ornek/yuz.jpg"); g = cv2.imread(resim, 0); H = cv2.data.haarcascades
for x, y, w, h in cv2.CascadeClassifier(H + "haarcascade_frontalface_default.xml").detectMultiScale(g, 1.1, 6): print("Gülümsüyor" if len(cv2.CascadeClassifier(H + "haarcascade_smile.xml").detectMultiScale(g[y + h // 2:y + h, x:x + w], 1.5, 18)) else "Gülümsemiyor")
