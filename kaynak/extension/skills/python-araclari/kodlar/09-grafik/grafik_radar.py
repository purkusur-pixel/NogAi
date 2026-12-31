"""Yetenek karşılaştırma radar grafiği

Kullanım: python kodlar/09-grafik/grafik_radar.py
Kurulum: pip install matplotlib numpy
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, numpy as np
B = ["Hız", "Güç", "Teknik", "Dayanıklılık", "Zekâ"]; V = {"A": [8, 6, 7, 9, 5], "B": [5, 9, 6, 6, 8]}; t = np.linspace(0, 2 * np.pi, len(B), endpoint=False); a = plt.subplot(polar=True)
for ad, v in V.items(): a.plot(np.r_[t, t[0]], v + v[:1], label=ad); a.fill(t, v, alpha=.2)
a.set_xticks(t, B); a.set_ylim(0, 10); plt.legend(); plt.savefig("cikti/radar.png", dpi=150)
