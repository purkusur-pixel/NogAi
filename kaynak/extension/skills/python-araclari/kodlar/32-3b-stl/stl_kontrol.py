"""Modelin baskıya uygunluğunu denetler, hacim ve ağırlık hesaplar

Kullanım: python kodlar/32-3b-stl/stl_kontrol.py [dosya]
  dosya: varsayılan ornek/kup.stl
Kurulum: pip install trimesh numpy opencv-contrib-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import numpy as np, trimesh as t
dosya = A(1, "ornek/kup.stl"); m = t.load_mesh(dosya); print("Ölçü (mm):", np.ptp(m.bounds, axis=0).round(2), "| Üçgen:", len(m.faces)); print("Su geçirmez:", m.is_watertight, "| Parça sayısı:", m.body_count); 
if not m.is_watertight: m.merge_vertices(); t.repair.fill_holes(m); t.repair.fix_normals(m); print("Onarımdan sonra su geçirmez:", m.is_watertight); m.export("cikti/onarilmis.stl")
print(f"Hacim {abs(m.volume) / 1000:.2f} cm³, tam dolu PLA ağırlığı ~{abs(m.volume) / 1000 * 1.24:.1f} g"); a = m.face_normals[:, 2]; print(f"Destek isteyebilecek yüzey: %{m.area_faces[(a < -.71) & (m.triangles_center[:, 2] > m.bounds[0, 2] + .3)].sum() / m.area * 100:.0f}")
