"""Büyük resimde küçük resmin yerini bulur

Kullanım: python kodlar/02-ekran/resim_ara.py [kucuk]
  kucuk: varsayılan (boş)
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import cv2
buyuk = cv2.imread(A(1, "ornek/ekran.png")); kucuk = A(2, ""); k = cv2.imread(kucuk) if kucuk else buyuk[200:255, 40:260]
_, puan, _, yer = cv2.minMaxLoc(cv2.matchTemplate(buyuk, k, cv2.TM_CCOEFF_NORMED)); print("Bulundu:" if puan > .85 else "Emin değil:", yer, round(puan, 3))
