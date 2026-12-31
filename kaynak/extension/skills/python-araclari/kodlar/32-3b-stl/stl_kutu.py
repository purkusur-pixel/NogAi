"""Kapaklı saklama kutusu (iç ölçüye göre)

Kullanım: python kodlar/32-3b-stl/stl_kutu.py
Kurulum: pip install trimesh shapely mapbox-earcut manifold3d numpy opencv-contrib-python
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


import trimesh as t
from shapely.geometry import box
g, d, h, k = (float(A(i, v)) for i, v in enumerate(("60", "40", "25", "2"), 1)); o = lambda e: box(3 - g / 2, 3 - d / 2, g / 2 - 3, d / 2 - 3).buffer(3 + e)
ic = yukselt(o(0), h + 9); ic.apply_translation((0, 0, k)); stl_yaz(t.boolean.difference([yukselt(o(k), h + k), ic]), "kutu"); dudak = yukselt(o(-.3).difference(o(-.3 - k)), 5); dudak.apply_translation((0, 0, k - .2)); stl_yaz(t.boolean.union([yukselt(o(k), k), dudak]), "kapak")
