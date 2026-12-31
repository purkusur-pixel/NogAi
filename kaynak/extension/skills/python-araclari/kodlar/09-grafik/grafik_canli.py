"""Sürekli yenilenen canlı grafik

Kullanım: python kodlar/09-grafik/grafik_canli.py
Kurulum: pip install matplotlib
Gerekir: ekran
"""
import os, sys


import matplotlib.pyplot as plt, random
from collections import deque
from matplotlib.animation import FuncAnimation
v = deque([0] * 100, 100); f, a = plt.subplots(); c, = a.plot(v); a.set_ylim(-20, 20)
def y(_): v.append(v[-1] * .95 + random.gauss(0, 2)); c.set_ydata(v); return c,
an = FuncAnimation(f, y, interval=60, blit=True, cache_frame_data=False); plt.show()
