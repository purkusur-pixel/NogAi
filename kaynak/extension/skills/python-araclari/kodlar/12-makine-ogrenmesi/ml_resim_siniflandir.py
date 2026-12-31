"""Klasörlere ayrılmış resimleri öğrenir (HOG + SVM)

Kullanım: python kodlar/12-makine-ogrenmesi/ml_resim_siniflandir.py [klasor]
  klasor: varsayılan (boş)
Kurulum: pip install scikit-image scikit-learn numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

# klasor/sinif_adi/*.jpg düzeni beklenir
import glob, numpy as np
from skimage import color, draw, feature, io, transform
from sklearn.model_selection import cross_val_score
from sklearn.svm import LinearSVC
klasor = A(1, ""); H = lambda im: feature.hog(transform.resize(color.rgb2gray(im[..., :3]) if im.ndim == 3 else im, (64, 64)), pixels_per_cell=(16, 16)); X, y = [], []
for p in glob.glob(klasor + "/*/*.*") if klasor else []: X.append(H(io.imread(p))); y.append(os.path.basename(os.path.dirname(p)))
if not X:
    r = np.random.default_rng(0)
    for i in range(60): z = np.zeros((64, 64)); q = r.integers(20, 44, 2); z[draw.disk(q, 14) if i % 2 else draw.rectangle(q - 12, q + 12)] = 1; X.append(H(z + r.normal(0, .1, z.shape))); y.append("daire" if i % 2 else "kare")
print("Doğruluk:", cross_val_score(LinearSVC(), X, y, cv=3).mean().round(3))
