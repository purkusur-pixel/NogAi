"""İki resmin farkını kırmızı gösterir

Kullanım: python kodlar/05-resim/resim_fark.py [y]
  y: varsayılan (boş)
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2
bir = cv2.imread(A(1, "ornek/manzara.jpg")); y = A(2, ""); iki = cv2.imread(y) if y else cv2.circle(bir.copy(), (200, 200), 30, (0, 0, 0), -1)
f = cv2.cvtColor(cv2.absdiff(bir, cv2.resize(iki, bir.shape[1::-1])), cv2.COLOR_BGR2GRAY) > 30; print(f"Farklı piksel: %{f.mean() * 100:.2f}"); bir[f] = (0, 0, 255); cv2.imwrite("cikti/fark.png", bir)
