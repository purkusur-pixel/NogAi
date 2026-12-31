"""Ayarlanabilir telefon standı

Kullanım: python kodlar/32-3b-stl/stl_stand.py [en] [boy] [yuva]
  en: varsayılan 70
  boy: varsayılan 90
  yuva: varsayılan 13
Kurulum: pip install trimesh shapely mapbox-earcut numpy opencv-contrib-python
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


import numpy as np
from shapely.geometry import LineString
aci = np.radians(float(A(1, "65"))); en = float(A(2, "70")); boy = float(A(3, "90")); kalin = 4; yuva = float(A(4, "13")); L = np.array([np.cos(aci), np.sin(aci)]); n = np.array([-L[1], L[0]]); p = np.array([20., 6]); on = p + n * (yuva + kalin)
s = LineString([on + L * 14, on, p, p + L * boy]).buffer(kalin / 2).union(LineString([(on[0] - 4, 2), (boy * .85, 2)]).buffer(2)).union(LineString([p + L * boy * .6, (boy * .8, 2)]).buffer(2)).union(LineString([on, (on[0], 2)]).buffer(2)); m = yukselt(s, en); stl_yaz(m, "stand"); print("Yan yatırılmış hâlde, desteksiz basılır")
