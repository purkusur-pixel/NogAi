"""Evolvent dişli çark

Kullanım: python kodlar/32-3b-stl/stl_disli.py [dis] [modul] [kalin] [mil]
  dis: varsayılan 20
  modul: varsayılan 2
  kalin: varsayılan 8
  mil: varsayılan 5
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
from shapely.geometry import Point, Polygon
dis = int(A(1, "20")); modul = float(A(2, "2")); kalin = float(A(3, "8")); mil = float(A(4, "5")); al = np.radians(20); r = modul * dis / 2; rb = r * np.cos(al); ra = r + modul; rf = r - 1.25 * modul; inv = lambda a: np.tan(a) - a; R = np.linspace(max(rb, rf), ra, 12); f = np.pi / (2 * dis) + inv(al) - inv(np.arccos(np.clip(rb / R, -1, 1))); P = []
for i in range(dis): c = 2 * np.pi * i / dis; P += [(rf * np.cos(c - f[0]), rf * np.sin(c - f[0]))] + [(q * np.cos(c - w), q * np.sin(c - w)) for q, w in zip(R, f)] + [(q * np.cos(c + w), q * np.sin(c + w)) for q, w in zip(R[::-1], f[::-1])] + [(rf * np.cos(c + f[0]), rf * np.sin(c + f[0]))]
stl_yaz(yukselt(Polygon(P).buffer(0).difference(Point(0, 0).buffer(mil / 2, 48)), kalin), "disli"); print(f"Aynı modüldeki dişliyle eksen aralığı: modül x (diş1 + diş2) / 2")
