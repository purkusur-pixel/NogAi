"""Molekülün baskıya hazır top-çubuk modeli

Kullanım: python kodlar/32-3b-stl/stl_molekul.py
Kurulum: pip install trimesh manifold3d numpy opencv-contrib-python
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


import numpy as np, trimesh as t
M = {"su": ([(0, 0, 0, 7), (9.6, 0, 0, 5), (-2.4, 9.3, 0, 5)], [(0, 1), (0, 2)]), "metan": ([(0, 0, 0, 7)] + [(x * 9, y * 9, z * 9, 5) for x, y, z in ((1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1))], [(0, i) for i in range(1, 5)])}; a, b = M[A(1, "metan")]; P = []
for x, y, z, r in a: k = t.creation.icosphere(3, r); k.apply_translation((x * 1.4, y * 1.4, z * 1.4)); P.append(k)
P += [t.creation.cylinder(2, segment=[np.array(a[i][:3]) * 1.4, np.array(a[j][:3]) * 1.4]) for i, j in b]; stl_yaz(t.boolean.union(P), "molekul")
