"""Çok boyutlu veriyi 2B haritaya döker

Kullanım: python kodlar/12-makine-ogrenmesi/ml_boyut_indir.py
Kurulum: pip install scikit-learn matplotlib
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt
from sklearn.datasets import load_digits
from sklearn.manifold import TSNE
d = load_digits(); z = TSNE(random_state=0).fit_transform(d.data[:800]); plt.scatter(*z.T, c=d.target[:800], cmap="tab10", s=12); plt.colorbar(); plt.savefig("cikti/tsne.png", dpi=150)
