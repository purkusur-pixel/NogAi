""".blend dosyasını STL, GLB, OBJ veya FBX yapar

Kullanım: python kodlar/33-blender/bl_disa_aktar.py [dosya] [tur]
  dosya: varsayılan (boş)
  tur: varsayılan stl
Kurulum: pip install bpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import bpy
dosya = A(1, ""); tur = A(2, "stl"); cik = os.path.abspath("cikti/disa." + tur)
if dosya: bpy.ops.wm.open_mainfile(filepath=os.path.abspath(dosya), use_scripts=False)
else: bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.mesh.primitive_monkey_add()
{"stl": lambda: bpy.ops.wm.stl_export(filepath=cik, global_scale=float(A(3, "10")), apply_modifiers=True), "glb": lambda: bpy.ops.export_scene.gltf(filepath=cik), "obj": lambda: bpy.ops.wm.obj_export(filepath=cik), "fbx": lambda: bpy.ops.export_scene.fbx(filepath=cik)}[tur](); print(cik, os.path.getsize(cik) // 1024, "KB")
