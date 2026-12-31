"""ArUco işareti üretir ve resimde bulur

Kullanım: python kodlar/07-takip/takip_aruco.py [resim]
  resim: varsayılan (boş)
Kurulum: pip install opencv-contrib-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2
resim = A(1, ""); S = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
if not resim: resim = "cikti/aruco.png"; cv2.imwrite(resim, cv2.copyMakeBorder(cv2.aruco.generateImageMarker(S, 7, 300), 60, 60, 60, 60, 0, value=255))
print("Bulunan işaretler:", cv2.aruco.ArucoDetector(S).detectMarkers(cv2.imread(resim))[1].ravel().tolist())
