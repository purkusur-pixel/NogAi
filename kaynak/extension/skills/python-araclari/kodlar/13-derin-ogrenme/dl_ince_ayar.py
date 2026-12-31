"""Hazır ResNet'i kendi resim klasörünle eğitir

Kullanım: python kodlar/13-derin-ogrenme/dl_ince_ayar.py [klasor] [tur]
  klasor: varsayılan resimler
  tur: varsayılan 3
Kurulum: pip install torch torchvision
Gerekir: model indirme (internet), resim klasörü
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

# klasor/sinif_adi/*.jpg
import torch, torch.nn as nn
from torchvision import datasets, models
klasor = A(1, "resimler"); tur = int(A(2, "3")); w = models.ResNet18_Weights.DEFAULT; v = datasets.ImageFolder(klasor, w.transforms()); m = models.resnet18(weights=w)
for p in m.parameters(): p.requires_grad = False
m.fc = nn.Linear(512, len(v.classes)); o = torch.optim.Adam(m.fc.parameters(), 1e-3)
for t in range(tur):
    for x, y in torch.utils.data.DataLoader(v, 16, shuffle=True): o.zero_grad(); k = nn.functional.cross_entropy(m(x), y); k.backward(); o.step()
    print(t + 1, k.item())
torch.save({"siniflar": v.classes, "agirlik": m.state_dict()}, "cikti/resnet.pt")
