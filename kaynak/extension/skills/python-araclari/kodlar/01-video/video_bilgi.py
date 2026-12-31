"""Süre, çözünürlük ve codec bilgisini yazar

Kullanım: python kodlar/01-video/video_bilgi.py [video]
  video: varsayılan ornek/video.mp4
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import json, subprocess
video = A(1, "ornek/video.mp4")
b = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", video]))
print("Süre:", b["format"]["duration"], "sn")
for s in b["streams"]: print(s["codec_type"], s["codec_name"], s.get("width", ""), s.get("height", ""))
