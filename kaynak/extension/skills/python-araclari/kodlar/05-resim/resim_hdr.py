"""Farklı pozlamaları tek karede birleştirir

Kullanım: python kodlar/05-resim/resim_hdr.py
Kurulum: pip install opencv-python numpy
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import cv2, numpy as np
r = [cv2.imread(p) for p in sys.argv[1:]]
if not r: m = cv2.imread("ornek/manzara.jpg"); r = [np.clip(m * o, 0, 255).astype(np.uint8) for o in (.4, 1.0, 1.8)]
cv2.imwrite("cikti/hdr.jpg", np.clip(cv2.createMergeMertens().process(r) * 255, 0, 255).astype(np.uint8))
