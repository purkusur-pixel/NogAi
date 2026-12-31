"""Yazı ile şekilleri iki ayrı resme ayırır

Kullanım: python kodlar/08-yazi-ayirma/yazi_sekil_ayir.py [resim]
  resim: varsayılan ornek/belge.png
Kurulum: pip install opencv-python numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

# Harfler küçük ve sık, şekiller büyük bağlı parçalardır
import cv2, numpy as np
resim = A(1, "ornek/belge.png"); k = cv2.imread(resim); m = cv2.threshold(cv2.cvtColor(k, 6), 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]; n, e, s, _ = cv2.connectedComponentsWithStats(m)
h = s[1:, 3]; tipik = np.median(h[h > 5]); buyuk = np.isin(e, 1 + np.where((s[1:, 3] > 3.2 * tipik) | (s[1:, 2] > 8 * tipik))[0])
yazi, sekil = k.copy(), k.copy(); yazi[cv2.dilate(buyuk.astype(np.uint8), np.ones((5, 5))) > 0] = 255; sekil[cv2.dilate(((e > 0) & ~buyuk).astype(np.uint8), np.ones((5, 5))) > 0] = 255
cv2.imwrite("cikti/yalniz_yazi.png", yazi); cv2.imwrite("cikti/yalniz_sekil.png", sekil); print("Harf parçası:", n - 1 - len(np.unique(e[buyuk])), "| Şekil:", len(np.unique(e[buyuk])))
