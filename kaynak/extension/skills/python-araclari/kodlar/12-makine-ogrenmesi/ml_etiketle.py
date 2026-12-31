"""Resimleri klavyeyle etiketler (1-9)

Kullanım: python kodlar/12-makine-ogrenmesi/ml_etiketle.py [klasor] [S]
  klasor: varsayılan ornek/fotolar
  S: varsayılan insan,yemek,diger
Kurulum: pip install opencv-python
Gerekir: ekran
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import csv, cv2, glob
klasor = A(1, "ornek/fotolar"); S = A(2, "insan,yemek,diger").split(",")
with open("cikti/etiket.csv", "a", newline="", encoding="utf-8") as f:
    for p in sorted(glob.glob(klasor + "/*.*")):
        k = cv2.imread(p); cv2.putText(k, " ".join(f"{i + 1}:{s}" for i, s in enumerate(S)), (10, 30), 0, .8, (0, 255, 255), 2); cv2.imshow("Etiketle", k); t = cv2.waitKey(0) - ord("1")
        if 0 <= t < len(S): csv.writer(f).writerow([p, S[t]])
