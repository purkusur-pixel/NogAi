"""Podcast dosyasına bölüm işaretleri ekler

Kullanım: python kodlar/04-ses/podcast_bolumle.py [ses]
  ses: varsayılan ornek/konusma.wav
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


def sure_bul(dosya):
    """Ses/video süresi (saniye)"""
    import subprocess
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", dosya]))


ses = A(1, "ornek/konusma.wav"); B = [(float(x.split("=")[0]), x.split("=")[1]) for x in A(2, "0=Giriş;3=Konu").split(";")]; son = sure_bul(ses); m = ";FFMETADATA1\n"
for (b, ad), s in zip(B, [x[0] for x in B[1:]] + [son]): m += f"[CHAPTER]\nTIMEBASE=1/1000\nSTART={int(b * 1000)}\nEND={int(s * 1000)}\ntitle={ad}\n"
open("cikti/bolum.txt", "w", encoding="utf-8").write(m); ff("-i", ses, "-i", "cikti/bolum.txt", "-map", "0:a", "-map_metadata", "1", "-map_chapters", "1", "cikti/bolumlu.m4a")
