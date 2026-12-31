"""Modeli 8 bite indirip küçültür

Kullanım: python kodlar/13-derin-ogrenme/dl_kucult.py
Kurulum: pip install torch
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import torch, torch.nn as nn
m = nn.Sequential(nn.Linear(512, 1024), nn.ReLU(), nn.Linear(1024, 10)); torch.save(m.state_dict(), "cikti/f32.pt"); q = {}
for ad, t in m.state_dict().items(): o = t.abs().max() / 127; q[ad] = ((t / o).round().to(torch.int8), o)
torch.save(q, "cikti/int8.pt"); print(*[f"{p}: {os.path.getsize('cikti/' + p) / 1e6:.2f} MB" for p in ("f32.pt", "int8.pt")], sep="\n"); hata = max((v[0] * v[1] - m.state_dict()[a]).abs().max().item() for a, v in q.items()); print("En büyük sapma:", round(hata, 5))
