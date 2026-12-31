"""Fareyle çizdiğin rakamı tahmin eder (kara tahta)

Kullanım: python kodlar/14-kucuk-ai/ai_cizdigini_tani.py
Kurulum: pip install scikit-learn pillow numpy
Gerekir: ekran
"""
import os, sys


import numpy as np, tkinter as tk
from PIL import Image, ImageDraw
from sklearn.datasets import load_digits
from sklearn.svm import SVC
d = load_digits(); m = SVC(gamma=.001).fit(d.data, d.target); p = tk.Tk(); p.title("Rakam çiz"); t = tk.Canvas(p, width=280, height=280, bg="black"); t.pack(); e = tk.Label(p, font=("Arial", 28), text="?"); e.pack(); im = Image.new("L", (280, 280)); c = ImageDraw.Draw(im)
def ciz(o): k = (o.x - 12, o.y - 12, o.x + 12, o.y + 12); t.create_oval(k, fill="white", outline="white"); c.ellipse(k, fill=255)
def bul(_):
    b = im.getbbox(); k = im.crop(b); n = max(k.size); z = Image.new("L", (n, n)); z.paste(k, ((n - k.width) // 2, (n - k.height) // 2)); e["text"] = str(m.predict([np.asarray(z.resize((8, 8), Image.BOX)).ravel() / 16])[0])
def sil(): t.delete("all"); c.rectangle((0, 0, 280, 280), fill=0); e["text"] = "?"
t.bind("<B1-Motion>", ciz); t.bind("<ButtonRelease-1>", bul); tk.Button(p, text="Sil", command=sil).pack(); p.mainloop()
