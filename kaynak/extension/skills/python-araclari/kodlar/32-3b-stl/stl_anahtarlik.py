"""İsimli, delikli anahtarlık

Kullanım: python kodlar/32-3b-stl/stl_anahtarlik.py [metin] [boy]
  metin: varsayılan Ali
  boy: varsayılan 16
Kurulum: pip install trimesh shapely matplotlib mapbox-earcut manifold3d numpy opencv-contrib-python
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


def yazi_sekli(metin, boy):
    """Yazıyı mm ölçülü çokgene çevirir"""
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    from shapely.geometry import Polygon
    r = Polygon()
    for p in TextPath((0, 0), metin, size=boy, prop=FontProperties(family="DejaVu Sans", weight="bold")).to_polygons(): r = r.symmetric_difference(Polygon(p).buffer(0))
    return r


def yukselt(s, h):
    """Düz şekli h mm yükseltip katı yapar"""
    import trimesh
    return trimesh.util.concatenate([trimesh.creation.extrude_polygon(g, h) for g in getattr(s, "geoms", [s])])


from shapely.geometry import Point
metin = A(1, "Ali"); boy = float(A(2, "16")); y = yazi_sekli(metin, boy); x0, y0, x1, y1 = y.bounds; h = Point(x0 - 5, (y0 + y1) / 2); govde = y.buffer(3).union(h.buffer(6)).buffer(4).buffer(-4).difference(h.buffer(2.6))
import trimesh as t
u = yukselt(y, 2); u.apply_translation((0, 0, 1.8)); stl_yaz(t.boolean.union([yukselt(govde, 2), u]), "anahtarlik")
