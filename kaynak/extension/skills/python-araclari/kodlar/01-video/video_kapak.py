"""En net kareyi kapak resmi olarak kaydeder

Kullanım: python kodlar/01-video/video_kapak.py [video]
  video: varsayılan ornek/video.mp4
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2
video = A(1, "ornek/video.mp4"); v = cv2.VideoCapture(video); en = (-1, None)
while True:
    ok, k = v.read()
    if not ok: break
    n = cv2.Laplacian(cv2.cvtColor(k, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
    if n > en[0]: en = (n, k)
cv2.imwrite("cikti/kapak.jpg", en[1])
