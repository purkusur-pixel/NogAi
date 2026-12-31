"""Kare dalganın Fourier ile kuruluşunu canlandırır

Kullanım: python kodlar/10-cizim/cizim_fourier_anim.py
Kurulum: pip install numpy matplotlib
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, numpy as np
from matplotlib.animation import FFMpegWriter, FuncAnimation
x = np.linspace(0, 4 * np.pi, 800); f, a = plt.subplots(figsize=(8, 4.5))
def c(i): a.clear(); a.plot(x, np.sign(np.sin(x)), color="#ccc"); a.plot(x, sum(4 / np.pi * np.sin((2 * k + 1) * x) / (2 * k + 1) for k in range(i + 1)), lw=2); a.set_ylim(-1.5, 1.5); a.set_title(f"{i + 1} sinüs dalgası")
FuncAnimation(f, c, 25).save("cikti/fourier.mp4", FFMpegWriter(5))
