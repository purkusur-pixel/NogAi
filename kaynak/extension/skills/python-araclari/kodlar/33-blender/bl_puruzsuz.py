"""Kaba modeli yumuşatır, kenarlarını yuvarlar ve STL yapar

Kullanım: python kodlar/33-blender/bl_puruzsuz.py [dosya] [yuvarla]
  dosya: varsayılan ornek/kup.stl
  yuvarla: varsayılan 2
Kurulum: pip install bpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import bpy
dosya = A(1, "ornek/kup.stl"); yuvarla = float(A(2, "2")); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=os.path.abspath(dosya)); n = bpy.context.object; bpy.context.view_layer.objects.active = n; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.remove_doubles(threshold=.001); bpy.ops.mesh.tris_convert_to_quads(); bpy.ops.object.mode_set(mode="OBJECT"); m = n.modifiers.new("yuvarla", "BEVEL"); m.width = yuvarla; m.segments = 6; m.limit_method = "ANGLE"; bpy.ops.wm.stl_export(filepath=os.path.abspath("cikti/yuvarlak.stl"), apply_modifiers=True); print("cikti/yuvarlak.stl")
