"""Bir resimden çok sayıda eğitim örneği üretir

Kullanım: python kodlar/13-derin-ogrenme/dl_veri_cogalt.py [resim] [n]
  resim: varsayılan ornek/yuz.jpg
  n: varsayılan 8
Kurulum: pip install torchvision torch pillow
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

from PIL import Image
from torchvision import transforms as T
resim = A(1, "ornek/yuz.jpg"); n = int(A(2, "8")); c = T.Compose([T.RandomResizedCrop(224, (.6, 1)), T.RandomHorizontalFlip(), T.RandomRotation(15), T.ColorJitter(.3, .3, .3)]); im = Image.open(resim).convert("RGB")
for i in range(n): c(im).save(f"cikti/cogalt_{i}.jpg")
