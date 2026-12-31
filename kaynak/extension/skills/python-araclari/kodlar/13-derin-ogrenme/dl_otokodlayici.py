"""Resmi sıkıştırıp geri açmayı öğrenen ağ

Kullanım: python kodlar/13-derin-ogrenme/dl_otokodlayici.py
Kurulum: pip install torch scikit-learn matplotlib
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, torch, torch.nn as nn
from sklearn.datasets import load_digits
torch.manual_seed(0); X = torch.tensor(load_digits().data.astype("float32") / 16); m = nn.Sequential(nn.Linear(64, 48), nn.ReLU(), nn.Linear(48, 10), nn.Linear(10, 48), nn.ReLU(), nn.Linear(48, 64), nn.Sigmoid()); o = torch.optim.Adam(m.parameters(), 3e-3)
for _ in range(1500): o.zero_grad(); h = ((m(X) - X) ** 2).mean(); h.backward(); o.step()
f, a = plt.subplots(2, 8, figsize=(10, 3))
for i in range(8): a[0, i].imshow(X[i].reshape(8, 8), cmap="gray"); a[1, i].imshow(m(X[i]).detach().reshape(8, 8), cmap="gray"); a[0, i].axis("off"); a[1, i].axis("off")
f.savefig("cikti/otokodlayici.png"); print("64 sayı -> 10 sayı, hata:", round(h.item(), 4))
