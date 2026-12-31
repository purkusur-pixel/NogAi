"""Uygun öğrenme hızını bulur

Kullanım: python kodlar/13-derin-ogrenme/dl_ogrenme_hizi.py
Kurulum: pip install torch scikit-learn matplotlib
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, torch, torch.nn as nn
from sklearn.datasets import load_digits
torch.manual_seed(0); d = load_digits(); X = torch.tensor(d.data.astype("float32") / 16); y = torch.tensor(d.target); m = nn.Sequential(nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 10)); o = torch.optim.SGD(m.parameters(), 1e-4); L, H = [], []
while o.param_groups[0]["lr"] < 50: p = torch.randint(len(X), (64,)); o.zero_grad(); h = nn.functional.cross_entropy(m(X[p]), y[p]); h.backward(); o.step(); L.append(o.param_groups[0]["lr"]); H.append(h.item()); o.param_groups[0]["lr"] *= 1.08
plt.semilogx(L, H); plt.xlabel("Öğrenme hızı"); plt.ylabel("Hata"); plt.savefig("cikti/hiz.png"); print("Öneri:", round(L[H.index(min(H))] / 10, 4))
