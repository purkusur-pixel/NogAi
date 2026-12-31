"""Üst üste binen fotoğrafları panorama yapar

Kullanım: python kodlar/05-resim/resim_panorama.py
Kurulum: pip install opencv-python
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import cv2
r = [cv2.imread(p) for p in sys.argv[1:]]
if not r: m = cv2.imread("ornek/manzara.jpg"); r = [m[:, :380], m[:, 200:]]
durum, p = cv2.Stitcher_create().stitch(r)
if durum == 0: cv2.imwrite("cikti/panorama.jpg", p)
else: print("Birleştirilemedi: fotoğraflar en az %30 örtüşmeli")
