"""Uzun metni bölümlere ayırıp sesli kitap yapar

Kullanım: python kodlar/04-ses/ses_kitap.py [metin]
  metin: varsayılan ornek/metin.txt
Kurulum: pip install edge-tts
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


def seslendir(metin, dosya, erkek=False):
    """Metni sese çevirir: önce edge-tts (internet), olmazsa espeak-ng"""
    import subprocess
    try:
        import asyncio, edge_tts
        asyncio.run(edge_tts.Communicate(metin, "tr-TR-AhmetNeural" if erkek else "tr-TR-EmelNeural").save(dosya + ".mp3"))
        gecici = dosya + ".mp3"
    except Exception:
        gecici = dosya + ".tmp.wav"
        subprocess.run(["espeak-ng", "-v", "tr+m3" if erkek else "tr+f2", "-s", "150", "-w", gecici, metin], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", gecici, "-ar", "44100", "-ac", "2", dosya], check=True)
    os.remove(gecici)


import textwrap
metin = A(1, "ornek/metin.txt"); p = [x for x in open(metin, encoding="utf-8").read().split("\n\n") if x.strip()]
for i, x in enumerate(p): seslendir(x.strip(), f"cikti/bolum{i}.wav")
open("cikti/kitap.txt", "w").write("".join(f"file 'bolum{i}.wav'\n" for i in range(len(p)))); ff("-f", "concat", "-safe", "0", "-i", "cikti/kitap.txt", "-q:a", "3", "cikti/sesli_kitap.mp3")
