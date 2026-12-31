"""Hareket yönlerini oklarla gösterir

Kullanım: python kodlar/07-takip/takip_optik_akis.py [video]
  video: varsayılan ornek/video.mp4
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2
video = A(1, "ornek/video.mp4"); v = cv2.VideoCapture(video); v.set(1, 20); a = v.read()[1]; b = v.read()[1]; f = cv2.calcOpticalFlowFarneback(cv2.cvtColor(a, 6), cv2.cvtColor(b, 6), None, .5, 3, 25, 3, 5, 1.2, 0)
for y in range(10, a.shape[0], 20):
    for x in range(10, a.shape[1], 20):
        if abs(f[y, x]).sum() > .5: cv2.arrowedLine(b, (x, y), (int(x + 5 * f[y, x, 0]), int(y + 5 * f[y, x, 1])), (0, 255, 255), 2, tipLength=.4)
cv2.imwrite("cikti/akis.png", b)
