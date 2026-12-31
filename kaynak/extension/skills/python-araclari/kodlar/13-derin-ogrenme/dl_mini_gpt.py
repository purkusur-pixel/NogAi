"""Kendi metninle harf üreten mini GPT eğitir

Kullanım: python kodlar/13-derin-ogrenme/dl_mini_gpt.py [m] [adim]
  m: varsayılan ornek/metin.txt
  adim: varsayılan 300
Kurulum: pip install torch
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import torch, torch.nn as nn, torch.nn.functional as F
torch.manual_seed(0); m = open(A(1, "ornek/metin.txt"), encoding="utf-8").read(); adim = int(A(2, "300")); S = sorted(set(m)); v = torch.tensor([S.index(c) for c in m]); B, E = 32, 64
class GPT(nn.Module):
    def __init__(s): super().__init__(); s.t = nn.Embedding(len(S), E); s.p = nn.Embedding(B, E); s.b = nn.TransformerEncoder(nn.TransformerEncoderLayer(E, 4, 256, 0.1, batch_first=True, norm_first=True), 2, enable_nested_tensor=False); s.c = nn.Linear(E, len(S))
    def forward(s, x): n = x.shape[1]; return s.c(s.b(s.t(x) + s.p(torch.arange(n)), mask=nn.Transformer.generate_square_subsequent_mask(n), is_causal=True))
g = GPT(); o = torch.optim.AdamW(g.parameters(), 3e-3)
for i in range(adim): k = torch.randint(len(v) - B - 1, (16,)); x = torch.stack([v[j:j + B] for j in k]); y = torch.stack([v[j + 1:j + B + 1] for j in k]); h = F.cross_entropy(g(x).transpose(1, 2), y); o.zero_grad(); h.backward(); o.step()
g.eval(); c = v[None, :8]
with torch.no_grad():
    for _ in range(150): c = torch.cat([c, torch.multinomial(F.softmax(g(c[:, -B:])[:, -1] / .7, -1), 1)], 1)
print("Hata:", round(h.item(), 2)); print("".join(S[i] for i in c[0]))
