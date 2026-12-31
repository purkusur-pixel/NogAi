"""Modelin resimde nereye baktığını gösterir

Kullanım: python kodlar/13-derin-ogrenme/dl_isi_dikkat.py
Kurulum: pip install torch scikit-learn matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, torch, torch.nn as nn
from sklearn.datasets import load_digits
torch.manual_seed(0); d = load_digits(); X = torch.tensor(d.data.astype("float32") / 16); y = torch.tensor(d.target); m = nn.Sequential(nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 10)); o = torch.optim.Adam(m.parameters(), 5e-3)
for _ in range(200): o.zero_grad(); nn.functional.cross_entropy(m(X), y).backward(); o.step()
x = X[int(A(1, "3"))].clone().requires_grad_(); c = m(x); c.max().backward(); f, a = plt.subplots(1, 2); a[0].imshow(x.detach().reshape(8, 8), cmap="gray"); a[0].set_title(f"Tahmin: {c.argmax().item()}"); a[1].imshow((x.grad * x).abs().detach().reshape(8, 8), cmap="hot"); a[1].set_title("Etkili pikseller"); f.savefig("cikti/dikkat.png")
