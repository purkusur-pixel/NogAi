"""Videoda yüzü bulup kesintisiz takip eder

Kullanım: python kodlar/06-yuz-vucut/yuz_takip.py [video]
  video: varsayılan ornek/video.mp4
Kurulum: pip install opencv-contrib-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2
video = A(1, "ornek/video.mp4"); v = cv2.VideoCapture(video); c = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml"); t = None; i = tutan = 0; w = None
while True:
    ok, k = v.read()
    if not ok: break
    if w is None: w = cv2.VideoWriter("cikti/yuz_takip.mp4", cv2.VideoWriter_fourcc(*"mp4v"), v.get(5) or 25, k.shape[1::-1])
    if t is None or i % 25 == 0:
        y = c.detectMultiScale(cv2.cvtColor(k, cv2.COLOR_BGR2GRAY), 1.1, 5)
        if len(y): t = cv2.TrackerKCF_create(); t.init(k, tuple(int(n) for n in max(y, key=lambda r: r[2])))
    if t:
        var, r = t.update(k)
        if var: tutan += 1; x, y0, g, h = map(int, r); cv2.rectangle(k, (x, y0), (x + g, y0 + h), (0, 255, 0), 3)
        else: t = None
    w.write(k); i += 1
w.release(); print(f"{i} karenin {tutan} tanesinde yüz takip edildi")
