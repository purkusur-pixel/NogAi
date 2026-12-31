"""Uzun videodan altyazılı dikey kısa video keser

Kullanım: python kodlar/18-sunum/anlatim_kisa_video.py [video] [bas] [sure] [srt]
  video: varsayılan ornek/video.mp4
  bas: varsayılan 0
  sure: varsayılan 5
  srt: varsayılan ornek/altyazi.srt
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


video = A(1, "ornek/video.mp4"); bas = A(2, "0"); sure = A(3, "5"); srt = A(4, "ornek/altyazi.srt"); ff("-i", video, "-vf", f"subtitles={srt}:force_style='FontSize=16,Bold=1,Outline=2,Alignment=2,MarginV=60',crop=ih*9/16:ih,scale=720:1280,trim={bas}:{float(bas) + float(sure)},setpts=PTS-STARTPTS", "-af", f"atrim={bas}:{float(bas) + float(sure)},asetpts=PTS-STARTPTS", "cikti/kisa.mp4")
