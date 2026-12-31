"""Metni mors koduna ve sesine çevirir

Kullanım: python kodlar/04-ses/ses_mors.py [metin]
  metin: varsayılan SOS yardim
Kurulum: pip install numpy soundfile
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import numpy as np, soundfile as sf
M = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", ".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. --.- .-. ... - ..- ...- .-- -..- -.-- --.. ----- .---- ..--- ...-- ....- ..... -.... --... ---.. ----.".split()))
metin = A(1, "SOS yardim"); k = " ".join(M.get(c, "/") for c in metin.upper().translate(str.maketrans("ÇĞİÖŞÜ", "CGIOSU"))); print(k); b = lambda n, s: np.sin(2 * np.pi * 700 * np.arange(int(n * 3528)) / 44100) * s
sf.write("cikti/mors.wav", np.concatenate([np.r_[b({".": 1, "-": 3}.get(c, 2), c in ".-"), b(1, 0)] for c in k]) * .5, 44100)
