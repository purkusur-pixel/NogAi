"""Resimdeki QR ve barkodları okur

Kullanım: python kodlar/19-web/web_qr_oku.py
Kurulum: pip install zxing-cpp opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import cv2, zxingcpp
for p in A(1, "ornek/qr.png,ornek/barkod.png").split(","):
    for k in zxingcpp.read_barcodes(cv2.imread(p)): print(p, k.format, k.text)
