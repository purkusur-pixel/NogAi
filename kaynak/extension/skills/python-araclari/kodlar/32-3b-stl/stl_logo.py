"""Siyah beyaz logodan 3B kabartma

Kullanım: python kodlar/32-3b-stl/stl_logo.py [resim] [en] [h]
  resim: varsayılan ornek/sekiller.png
  en: varsayılan 80
  h: varsayılan 4
Kurulum: pip install trimesh shapely mapbox-earcut opencv-contrib-python numpy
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


def yukselt(s, h):
    """Düz şekli h mm yükseltip katı yapar"""
    import trimesh
    return trimesh.util.concatenate([trimesh.creation.extrude_polygon(g, h) for g in getattr(s, "geoms", [s])])


import cv2, numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union
resim = A(1, "ornek/sekiller.png"); en = float(A(2, "80")); h = float(A(3, "4")); g = cv2.imread(resim, 0); g = cv2.GaussianBlur(g, (3, 3), 0); m = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]; C, H = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)[-2:]; o = en / g.shape[1]; P = Polygon()
for c, q in zip(C, H[0]):
    if len(c) > 8: s = Polygon(c.reshape(-1, 2) * [o, -o]).simplify(.05).buffer(0); P = P.union(s) if q[3] < 0 else P.difference(s)
stl_yaz(yukselt(P, h), "logo")
