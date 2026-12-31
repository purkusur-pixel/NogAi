"""Sensör verisini canlı çizer

Kullanım: python kodlar/29-donanim/don_sensor_grafik.py
Kurulum: pip install pyserial matplotlib
Gerekir: Arduino, ekran
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import matplotlib.pyplot as plt, serial
from collections import deque
from matplotlib.animation import FuncAnimation
s = serial.Serial(A(1, "COM3"), 9600, timeout=1); v = deque(maxlen=200); f, a = plt.subplots(); c, = a.plot([])
def g(_):
    try: v.append(float(s.readline()))
    except ValueError: return
    c.set_data(range(len(v)), v); a.relim(); a.autoscale_view()
an = FuncAnimation(f, g, interval=20, cache_frame_data=False); plt.show()
