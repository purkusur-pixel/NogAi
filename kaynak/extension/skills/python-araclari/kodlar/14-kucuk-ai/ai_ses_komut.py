"""Kısa ses kayıtlarını örnekle eşleyip komut tanır

Kullanım: python kodlar/14-kucuk-ai/ai_ses_komut.py [ses]
  ses: varsayılan ornek/tus.wav
Kurulum: pip install librosa
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import librosa
ornek = dict(x.split("=") for x in A(2, "melodi=ornek/muzik.wav,konusma=ornek/konusma.wav,tus=ornek/tus.wav").split(",")); ses = A(1, "ornek/tus.wav"); M = lambda p: librosa.feature.mfcc(y=librosa.load(p, sr=16000, duration=3)[0], sr=16000, n_mfcc=13); q = M(ses)
print("Komut:", min(ornek, key=lambda k: librosa.sequence.dtw(q, M(ornek[k]))[0][-1, -1]))
