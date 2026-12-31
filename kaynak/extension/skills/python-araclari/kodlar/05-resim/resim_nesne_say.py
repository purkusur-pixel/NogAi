"""Ayrı duran nesneleri sayar

Kullanım: python kodlar/05-resim/resim_nesne_say.py [resim]
  resim: varsayılan ornek/nesne.png
Kurulum: pip install opencv-python scipy numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import cv2, numpy as np
from scipy import ndimage as nd
resim = A(1, "ornek/nesne.png"); g = cv2.GaussianBlur(cv2.imread(resim, 0), (7, 7), 0); m = cv2.adaptiveThreshold(g, 255, 1, 0, 101, -8); m = nd.binary_fill_holes(cv2.morphologyEx(m, 2, np.ones((5, 5)))); e, n = nd.label(m)
b = nd.sum(m, e, range(1, n + 1)); print("Nesne sayısı:", int((b > b.max() * .15).sum()))
