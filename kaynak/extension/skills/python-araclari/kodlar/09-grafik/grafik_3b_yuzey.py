"""Formülden döndürülebilir 3B yüzey

Kullanım: python kodlar/09-grafik/grafik_3b_yuzey.py
Kurulum: pip install plotly numpy
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import numpy as np, plotly.graph_objects as go
x, y = np.meshgrid(*[np.linspace(-6, 6, 90)] * 2); r = np.hypot(x, y) + 1e-9; go.Figure(go.Surface(x=x, y=y, z=np.sin(r) / r)).write_html("cikti/yuzey.html", include_plotlyjs="cdn")
