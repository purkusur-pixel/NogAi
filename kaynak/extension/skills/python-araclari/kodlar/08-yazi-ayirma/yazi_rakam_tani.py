"""El yazısı rakamı tanır

Kullanım: python kodlar/08-yazi-ayirma/yazi_rakam_tani.py [resim]
  resim: varsayılan ornek/rakam.png
Kurulum: pip install scikit-learn pillow numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import numpy as np
from PIL import Image
from sklearn.datasets import load_digits
from sklearn.svm import SVC
resim = A(1, "ornek/rakam.png"); d = load_digits(); m = SVC(gamma=.001).fit(d.data, d.target); im = Image.open(resim).convert("L"); a = np.asarray(im, float); a = 255 - a if a.mean() > 128 else a  # beyaz rakam, siyah zemin
y, x = np.where(a > 60); k = a[y.min():y.max() + 1, x.min():x.max() + 1]; n = max(k.shape); z = np.zeros((n, n)); z[(n - k.shape[0]) // 2:][:k.shape[0], (n - k.shape[1]) // 2:][:, :k.shape[1]] = k
print("Rakam:", m.predict([np.asarray(Image.fromarray(z.astype(np.uint8)).resize((8, 8), Image.BOX)).ravel() / 16])[0])
