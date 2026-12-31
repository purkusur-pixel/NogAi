"""Boyu bilinen nesneye göre diğerlerini ölçer

Kullanım: python kodlar/05-resim/resim_olc.py [resim] [mm]
  resim: varsayılan ornek/sekiller.png
  mm: varsayılan 50
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import cv2
resim = A(1, "ornek/sekiller.png"); mm = float(A(2, "50")); m = cv2.threshold(cv2.imread(resim, 0), 240, 255, cv2.THRESH_BINARY_INV)[1]
k = sorted(cv2.boundingRect(c) for c in cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[-2]); o = mm / k[0][2]; print(f"En soldaki nesne {mm} mm kabul edildi")
for x, y, g, h in k[1:]: print(f"{g * o:.1f} x {h * o:.1f} mm")
