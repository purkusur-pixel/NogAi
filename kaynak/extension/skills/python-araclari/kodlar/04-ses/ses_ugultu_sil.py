"""50 Hz şebeke uğultusunu ve katlarını siler

Kullanım: python kodlar/04-ses/ses_ugultu_sil.py [ses]
  ses: varsayılan ornek/gurultulu.wav
Kurulum: pip install scipy soundfile
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import soundfile as sf
from scipy.signal import filtfilt, iirnotch
ses = A(1, "ornek/gurultulu.wav"); y, sr = sf.read(ses)
for f in (50, 100, 150): y = filtfilt(*iirnotch(f, 30, sr), y, axis=0)
sf.write("cikti/ugultusuz.wav", y, sr)
