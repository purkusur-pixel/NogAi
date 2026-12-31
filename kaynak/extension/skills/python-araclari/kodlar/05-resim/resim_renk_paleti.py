"""Resmin baskın renklerini bulur

Kullanım: python kodlar/05-resim/resim_renk_paleti.py [resim] [n]
  resim: varsayılan ornek/manzara.jpg
  n: varsayılan 5
Kurulum: pip install pillow scikit-learn numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import numpy as np
from PIL import Image
from sklearn.cluster import KMeans
resim = A(1, "ornek/manzara.jpg"); n = int(A(2, "5")); p = np.asarray(Image.open(resim).convert("RGB").resize((120, 120))).reshape(-1, 3); k = KMeans(n, n_init=3, random_state=0).fit(p)
for i in np.bincount(k.labels_).argsort()[::-1]: print("#%02x%02x%02x" % tuple(int(v) for v in k.cluster_centers_[i]), f"%{(k.labels_ == i).mean() * 100:.0f}")
