"""Ani yüksek sesleri (alkış, vuruş) bulur

Kullanım: python kodlar/04-ses/ses_alkis.py [ses]
  ses: varsayılan ornek/muzik.wav
Kurulum: pip install librosa
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import librosa
ses = A(1, "ornek/muzik.wav"); y, sr = librosa.load(ses); print("Anlar (sn):", librosa.onset.onset_detect(y=y, sr=sr, units="time").round(2).tolist())
