"""Konuşmayı yazıya döker, SRT de üretir

Kullanım: python kodlar/04-ses/ses_yaziya.py [ses] [model]
  ses: varsayılan ornek/konusma.wav
  model: varsayılan small
Kurulum: pip install faster-whisper
Gerekir: ilk çalıştırmada model indirme
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

from faster_whisper import WhisperModel
ses = A(1, "ornek/konusma.wav"); model = A(2, "small"); z = lambda t: f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{int(t % 60):02d},{int(t % 1 * 1000):03d}"
with open("cikti/yazi.srt", "w", encoding="utf-8") as f:
    for i, p in enumerate(WhisperModel(model, compute_type="int8").transcribe(ses, language="tr")[0], 1): print(p.text); f.write(f"{i}\n{z(p.start)} --> {z(p.end)}\n{p.text.strip()}\n\n")
