"""Videodaki nesnelere kimlik verip takip eder (YOLO)

Kullanım: python kodlar/07-takip/takip_nesne_takip.py [video]
  video: varsayılan ornek/video.mp4
Kurulum: pip install ultralytics
Gerekir: model indirme (internet)
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from ultralytics import YOLO
video = A(1, "ornek/video.mp4"); g = set()
for r in YOLO("yolo11n.pt").track(video, stream=True, persist=True, save=True, verbose=False):
    if r.boxes.id is not None: g |= {(r.names[int(c)], int(i)) for c, i in zip(r.boxes.cls, r.boxes.id)}
print("Farklı nesne:", len(g), sorted(g))
