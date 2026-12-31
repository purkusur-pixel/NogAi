"""Yeni rakam resimleri üreten GAN

Kullanım: python kodlar/13-derin-ogrenme/dl_gan.py
Kurulum: pip install torch scikit-learn matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, torch, torch.nn as nn
from sklearn.datasets import load_digits
torch.manual_seed(1); d = load_digits(); X = torch.tensor(d.data[d.target == int(A(1, "3"))].astype("float32") / 8 - 1); G = nn.Sequential(nn.Linear(16, 128), nn.ReLU(), nn.Linear(128, 64), nn.Tanh()); D = nn.Sequential(nn.Linear(64, 128), nn.LeakyReLU(.2), nn.Dropout(.3), nn.Linear(128, 1)); g, k = torch.optim.Adam(G.parameters(), 1e-3, (.5, .9)), torch.optim.Adam(D.parameters(), 5e-4, (.5, .9)); L = nn.BCEWithLogitsLoss(); n = len(X); b, s = torch.full((n, 1), .9), torch.zeros(n, 1)
for _ in range(2500): f = G(torch.randn(n, 16)); k.zero_grad(); (L(D(X), b) + L(D(f.detach()), s)).backward(); k.step(); g.zero_grad(); L(D(f), b).backward(); g.step()
f, a = plt.subplots(2, 8, figsize=(10, 3))
for e, r in zip(a.ravel(), G(torch.randn(16, 16)).detach()): e.imshow(r.reshape(8, 8), cmap="gray"); e.axis("off")
f.savefig("cikti/gan.png")
