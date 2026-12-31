"""Diyaloğu iki ayrı sesle okuyup müzikli podcast yapar

Kullanım: python kodlar/04-ses/podcast_yap.py [dosya] [muzik]
  dosya: varsayılan ornek/diyalog.txt
  muzik: varsayılan ornek/muzik.wav
Kurulum: pip install edge-tts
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


import re
dosya = A(1, "ornek/diyalog.txt"); muzik = A(2, "ornek/muzik.wav"); L = []; kisiler = []
z = lambda t: f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{int(t % 60):02d},{int(t % 1 * 1000):03d}"; t = 0; srt = ""
for i, s in enumerate(x for x in open(dosya, encoding="utf-8").read().splitlines() if ":" in x):
    kisi, metin = s.split(":", 1); kisi in kisiler or kisiler.append(kisi); y = f"cikti/r{i:03d}.wav"
    seslendir(metin.strip(), y, erkek=kisiler.index(kisi) % 2 == 1); ff("-i", y, "-af", "apad=pad_dur=0.35", y + ".b.wav"); d = sure_bul(y + ".b.wav")
    srt += f"{i + 1}\n{z(t)} --> {z(t + d - .3)}\n{kisi}: {metin.strip()}\n\n"; t += d; L.append(f"file 'r{i:03d}.wav.b.wav'\n")
open("cikti/pod.txt", "w").write("".join(L)); open("cikti/podcast.srt", "w", encoding="utf-8").write(srt)
ff("-f", "concat", "-safe", "0", "-i", "cikti/pod.txt", "-stream_loop", "-1", "-i", muzik, "-filter_complex", "[1:a]volume=0.06[m];[0:a][m]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16[a]", "-map", "[a]", "-ar", "44100", "cikti/podcast.mp3"); print(round(t), "saniye")
