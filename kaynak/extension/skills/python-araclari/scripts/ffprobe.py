"""ffprobe yerine geçer: süreyi ve akışları ffmpeg'in dosya bilgisinden okur. Araçların kullandığı iki biçimi bilir."""
import json
import os
import re
import subprocess
import sys

r = subprocess.run([os.environ["EVREN_FFMPEG"], "-hide_banner", "-i", sys.argv[-1]], stdin=subprocess.DEVNULL, capture_output=True)
t = r.stderr.decode("utf-8", "replace")
m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", t)
if not m:
    sys.exit(t.strip().splitlines()[-1] if t.strip() else "Dosya okunamadı")
sure = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
if "json" not in sys.argv:
    print(sure)
else:
    akis = []
    for tur, kodek, kalan in re.findall(r"Stream #\S+?.*?: (Video|Audio|Subtitle): (\w+)(.*)", t):
        b = re.search(r"\b(\d{2,5})x(\d{2,5})\b", kalan)
        akis.append({"codec_type": tur.lower(), "codec_name": kodek, **({"width": int(b[1]), "height": int(b[2])} if b else {})})
    print(json.dumps({"format": {"duration": f"{sure:.6f}"}, "streams": akis}))
