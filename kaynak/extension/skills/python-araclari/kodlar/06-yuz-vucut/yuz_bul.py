"""Resimdeki yüzleri bulup işaretler

Kullanım: python kodlar/06-yuz-vucut/yuz_bul.py [resim]
  resim: varsayılan ornek/yuz.jpg
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2
resim = A(1, "ornek/yuz.jpg"); k = cv2.imread(resim); y = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml").detectMultiScale(cv2.cvtColor(k, cv2.COLOR_BGR2GRAY), 1.1, 6)
for x, t, g, h in y: cv2.rectangle(k, (x, t), (x + g, t + h), (0, 200, 0), 3)
print("Yüz sayısı:", len(y)); cv2.imwrite("cikti/yuzler.jpg", k)
