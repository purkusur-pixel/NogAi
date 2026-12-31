"""Videoya kısık arka plan müziği ekler, konuşunca müziği kısar

Kullanım: python kodlar/01-video/video_arka_plan_muzigi.py [video] [muzik] [seviye]
  video: varsayılan ornek/video.mp4
  muzik: varsayılan ornek/muzik.wav
  seviye: varsayılan 0.25
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


video = A(1, "ornek/video.mp4"); muzik = A(2, "ornek/muzik.wav"); seviye = A(3, "0.25")
f = (f"[1:a]volume={seviye}[m];[0:a]asplit[k1][k2];[m][k1]sidechaincompress=threshold=0.03:ratio=8:release=400[mk];"
     "[k2][mk]amix=inputs=2:duration=first:normalize=0[a]")
ff("-i", video, "-stream_loop", "-1", "-i", muzik, "-filter_complex", f, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-shortest", "cikti/muzikli.mp4")
