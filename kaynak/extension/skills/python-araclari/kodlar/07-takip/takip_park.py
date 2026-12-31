"""Belirtilen park yerlerinin boş mu dolu mu olduğunu söyler

Kullanım: python kodlar/07-takip/takip_park.py [resim] [yer]
  resim: varsayılan ornek/manzara.jpg
  yer: varsayılan 20,20,100,80;250,150,120,100
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import cv2
resim = A(1, "ornek/manzara.jpg"); yer = A(2, "20,20,100,80;250,150,120,100"); e = cv2.Canny(cv2.imread(resim, 0), 80, 160)
for i, y in enumerate(yer.split(";"), 1): x, t, g, h = map(int, y.split(",")); print(f"Yer {i}:", "DOLU" if (e[t:t + h, x:x + g] > 0).mean() > .06 else "BOŞ")
