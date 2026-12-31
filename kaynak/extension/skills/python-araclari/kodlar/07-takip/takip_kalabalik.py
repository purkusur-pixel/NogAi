"""Bölgedeki insanları sayar (HOG)

Kullanım: python kodlar/07-takip/takip_kalabalik.py [resim]
  resim: varsayılan ornek/yuz.jpg
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2
resim = A(1, "ornek/yuz.jpg"); k = cv2.imread(resim); h = cv2.HOGDescriptor(); h.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector()); r = h.detectMultiScale(k, winStride=(8, 8), scale=1.05)[0]
for x, y, g, b in r: cv2.rectangle(k, (x, y), (x + g, y + b), (0, 255, 0), 2)
print("İnsan:", len(r)); cv2.imwrite("cikti/insanlar.jpg", k)
