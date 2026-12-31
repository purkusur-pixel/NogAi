"""Evrişimli ağla rakam tanıma

Kullanım: python kodlar/13-derin-ogrenme/dl_cnn.py
Kurulum: pip install torch scikit-learn
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import torch, torch.nn as nn
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
torch.manual_seed(0); d = load_digits(); a, b, c, e = map(torch.tensor, train_test_split(d.images[:, None].astype("float32") / 16, d.target, random_state=0)); m = nn.Sequential(nn.Conv2d(1, 16, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2), nn.Conv2d(16, 32, 3, padding=1), nn.ReLU(), nn.Flatten(), nn.Linear(512, 10)); o = torch.optim.Adam(m.parameters(), 3e-3)
for i in range(25):
    for p in torch.randperm(len(a)).split(64): o.zero_grad(); nn.functional.cross_entropy(m(a[p]), c[p]).backward(); o.step()
print("Doğruluk:", (m(b).argmax(1) == e).float().mean().item()); torch.save(m.state_dict(), "cikti/cnn.pt")
