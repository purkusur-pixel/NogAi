"""Resmin piksellerine mesaj gizler ve geri okur

Kullanım: python kodlar/05-resim/resim_gizli_mesaj.py [resim] [mesaj]
  resim: varsayılan ornek/manzara.jpg
  mesaj: varsayılan Gizli not
Kurulum: pip install pillow numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import numpy as np
from PIL import Image
resim = A(1, "ornek/manzara.jpg"); mesaj = A(2, "Gizli not"); p = np.asarray(Image.open(resim).convert("RGB")).copy().ravel(); b = np.unpackbits(np.frombuffer(mesaj.encode() + b"\0", np.uint8)); p[:len(b)] = p[:len(b)] & 254 | b
Image.fromarray(p.reshape(np.asarray(Image.open(resim)).shape)).save("cikti/gizli.png"); o = np.packbits(np.asarray(Image.open("cikti/gizli.png")).ravel()[:8000] & 1).tobytes(); print("Okunan:", o.split(b"\0")[0].decode())
