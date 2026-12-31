"""80 tür nesneyi tanır (YOLO)

Kullanım: python kodlar/07-takip/takip_nesne_tani.py [resim] [r]
  resim: varsayılan ornek/manzara.jpg
  r: varsayılan yolo11n.pt
Kurulum: pip install ultralytics
Gerekir: model indirme (internet)
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

from ultralytics import YOLO
resim = A(1, "ornek/manzara.jpg"); r = YOLO(A(2, "yolo11n.pt"))(resim)[0]; r.save("cikti/nesneler.jpg")
for b in r.boxes: print(r.names[int(b.cls)], f"%{float(b.conf) * 100:.0f}")
