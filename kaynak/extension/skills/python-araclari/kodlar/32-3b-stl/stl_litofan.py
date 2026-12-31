"""Fotoğraftan ışığa tutulunca görünen litofan

Kullanım: python kodlar/32-3b-stl/stl_litofan.py [resim] [en]
  resim: varsayılan ornek/yuz.jpg
  en: varsayılan 80
Kurulum: pip install trimesh pillow numpy opencv-contrib-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

def stl_yaz(m, ad):
    """Modeli tablaya oturtur, STL ve önizleme kaydeder"""
    import numpy as np
    b = m.bounds; m.apply_translation((-b[:, 0].mean(), -b[:, 1].mean(), -b[0, 2])); m.export(f"cikti/{ad}.stl")
    print(f"cikti/{ad}.stl  ölçü (mm): {np.ptp(m.bounds, axis=0).round(1).tolist()}  su geçirmez: {m.is_watertight}"); resimle(m, f"cikti/{ad}_onizleme.png")


def resimle(m, yol, yan=35, yukari=28, en=760):
    """Gölgeli önizleme resmi (yüzeyden nokta örnekleyip derinliğe göre boyar)"""
    import cv2, numpy as np, trimesh
    P, y = trimesh.sample.sample_surface(m, 900000, seed=0); a, b = np.radians(yan), np.radians(yukari); sag = np.array([np.cos(a), np.sin(a), 0]); bak = np.array([-np.sin(a) * np.cos(b), np.cos(a) * np.cos(b), -np.sin(b)]); ust = np.cross(sag, bak)
    N = m.face_normals[y]; g = .3 + .7 * np.clip(N @ (-bak * .55 + ust * .7 + sag * .45), 0, 1); Q = np.c_[P @ sag, P @ ust]; o = en * .86 / np.ptp(Q, axis=0).max(); Q = ((Q - (Q.max(0) + Q.min(0)) / 2) * [o, -o] + en / 2).astype(int); s = np.argsort(-(P @ bak)); r = np.full((en, en, 3), 255, np.uint8); r[Q[s, 1], Q[s, 0]] = (g[s, None] * [235, 150, 90]).astype(np.uint8)
    cv2.imwrite(yol, cv2.resize(cv2.medianBlur(r, 5), None, fx=.8, fy=.8, interpolation=cv2.INTER_AREA))


def kabart(z, adim):
    """Yükseklik haritasından (mm) kapalı katı model"""
    import numpy as np, trimesh
    h, g = z.shape; Y, X = np.mgrid[:h, :g]; n = h * g; V = np.r_[np.c_[X.ravel() * adim, Y.ravel() * adim, z.ravel()], np.c_[X.ravel() * adim, Y.ravel() * adim, np.zeros(n)]]; i = np.arange(n).reshape(h, g)
    a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel(); K = np.r_[i[0], i[1:, -1], i[-1, -2::-1], i[-2:0:-1, 0]]; L = np.roll(K, -1)
    return trimesh.Trimesh(V, np.r_[np.c_[a, b, c], np.c_[a, c, d], np.c_[a, c, b] + n, np.c_[a, d, c] + n, np.c_[K, K + n, L + n], np.c_[K, L + n, L]], process=False)


import numpy as np
from PIL import Image, ImageOps
resim = A(1, "ornek/yuz.jpg"); en = float(A(2, "80")); im = ImageOps.autocontrast(Image.open(resim).convert("L")); im = im.resize((240, int(240 * im.height / im.width))); z = .8 + (1 - np.asarray(im)[::-1] / 255) * 2.2; z[:4] = z[-4:] = 3; z[:, :4] = z[:, -4:] = 3; stl_yaz(kabart(z, en / 239), "litofan"); print("Beyaz filament, %100 dolgu ve dik baskı önerilir")
