"""Mikrofondaki sesin frekansını canlı gösterir (akort)

Kullanım: python kodlar/04-ses/ses_canli_frekans.py
Kurulum: pip install sounddevice numpy
Gerekir: mikrofon
"""
import os, sys


import numpy as np, sounddevice as sd
N = "C C# D D# E F F# G G# A A# B".split()
def g(v, *_):
    f = np.abs(np.fft.rfft(v[:, 0] * np.hanning(len(v)))); hz = f.argmax() * 44100 / len(v)
    if f.max() > 5 and hz > 30: n = round(12 * np.log2(hz / 440)) + 69; print(f"\r{hz:7.1f} Hz  {N[n % 12]}{n // 12 - 1}   ", end="")
with sd.InputStream(callback=g, channels=1, samplerate=44100, blocksize=8192): input("Durdurmak için Enter\n")
