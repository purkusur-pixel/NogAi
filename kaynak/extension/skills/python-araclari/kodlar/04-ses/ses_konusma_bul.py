"""Konuşma olan aralıkları listeler

Kullanım: python kodlar/04-ses/ses_konusma_bul.py [ses]
  ses: varsayılan ornek/konusma.wav
Kurulum: pip install librosa
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import librosa
ses = A(1, "ornek/konusma.wav"); y, sr = librosa.load(ses)
for b, s in librosa.effects.split(y, top_db=30, frame_length=4096): print(f"{b / sr:.2f} - {s / sr:.2f} sn")
