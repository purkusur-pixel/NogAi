"""Arduino'dan veri okuyup CSV'ye yazar

Kullanım: python kodlar/29-donanim/don_arduino_oku.py [port] [sure]
  port: varsayılan COM3
  sure: varsayılan 30
Kurulum: pip install pyserial
Gerekir: Arduino
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import csv, serial, time
port = A(1, "COM3"); sure = float(A(2, "30"))
with serial.Serial(port, 9600, timeout=2) as s, open("cikti/sensor.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["zaman", "deger"]); t = time.time()
    while time.time() - t < sure:
        if (d := s.readline().decode(errors="ignore").strip()): w.writerow([round(time.time() - t, 2), d]); print(d)
