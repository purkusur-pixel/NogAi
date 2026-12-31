"""Konuşmadaki sessiz yerleri videodan atar

Kullanım: python kodlar/01-video/video_sessizleri_kes.py [video] [esik]
  video: varsayılan ornek/video.mp4
  esik: varsayılan -30
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


import re, subprocess
video = A(1, "ornek/video.mp4"); esik = A(2, "-30")
c = subprocess.run(["ffmpeg", "-i", video, "-af", f"silencedetect=n={esik}dB:d=0.4", "-f", "null", "-"], capture_output=True, text=True).stderr
bas = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", c)]; son = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", c)]
sessiz = "+".join(f"between(t,{b},{s})" for b, s in zip(bas, son)) or "0"
ff("-i", video, "-vf", f"select='not({sessiz})',setpts=N/FRAME_RATE/TB", "-af", f"aselect='not({sessiz})',asetpts=N/SR/TB", "cikti/sessizsiz.mp4")
print(len(son), "sessiz bölüm atıldı")
