"""STL, OBJ, PLY, GLB ve 3MF arasında çevirir

Kullanım: python kodlar/32-3b-stl/stl_donustur.py [dosya] [cikis]
  dosya: varsayılan ornek/kup.stl
  cikis: varsayılan cikti/kup.glb
Kurulum: pip install trimesh lxml networkx opencv-contrib-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import trimesh as t
dosya = A(1, "ornek/kup.stl"); cikis = A(2, "cikti/kup.glb"); m = t.load(dosya); m.export(cikis); print(cikis, os.path.getsize(cikis) // 1024, "KB")
