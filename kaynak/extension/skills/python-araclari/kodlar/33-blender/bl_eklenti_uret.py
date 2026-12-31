"""Blender'a kurulan, düğmeli panel eklentisi üretir

Kullanım: python kodlar/33-blender/bl_eklenti_uret.py
Kurulum: pip install bpy
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

kod = '''bl_info = {"name": "Hızlı Araçlar", "author": "Siz", "version": (1, 0, 0), "blender": (4, 2, 0), "location": "3B Görünüm > N paneli > Hızlı", "category": "Object"}
import bpy
from bpy.props import FloatProperty, StringProperty


class HIZLI_OT_vazo(bpy.types.Operator):
    """Parametreli vazo ekler"""
    bl_idname, bl_label, bl_options = "mesh.hizli_vazo", "Vazo ekle", {"REGISTER", "UNDO"}
    yukseklik: FloatProperty(name="Yükseklik", default=2, min=.1, max=20)
    dalga: FloatProperty(name="Dalga", default=.25, min=0, max=1)

    def execute(self, context):
        from math import cos, pi, sin
        n, k = 48, 40
        V = [((.6 + self.dalga * sin(j / k * 7)) * cos(2 * pi * i / n), (.6 + self.dalga * sin(j / k * 7)) * sin(2 * pi * i / n), j / k * self.yukseklik) for j in range(k + 1) for i in range(n)]
        F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(k) for i in range(n)] + [tuple(reversed(range(n)))]
        m = bpy.data.meshes.new("Vazo"); m.from_pydata(V, [], F); m.update()
        o = bpy.data.objects.new("Vazo", m); context.collection.objects.link(o)
        o.modifiers.new("Kalınlık", "SOLIDIFY").thickness = .06
        return {"FINISHED"}


class HIZLI_OT_isik(bpy.types.Operator):
    """Üç noktalı stüdyo ışığı kurar"""
    bl_idname, bl_label, bl_options = "object.hizli_isik", "Stüdyo ışığı kur", {"REGISTER", "UNDO"}

    def execute(self, context):
        for ad, yer, guc in (("Ana", (4, -4, 5), 600), ("Dolgu", (-5, -3, 3), 200), ("Arka", (0, 5, 4), 400)):
            v = bpy.data.lights.new(ad, "AREA"); v.energy, v.size = guc, 2
            o = bpy.data.objects.new(ad, v); o.location = yer; context.collection.objects.link(o)
            o.rotation_euler = (-o.location).to_track_quat("-Z", "Y").to_euler()
        return {"FINISHED"}


class HIZLI_OT_stl(bpy.types.Operator):
    """Seçili nesneleri STL olarak kaydeder"""
    bl_idname, bl_label = "export.hizli_stl", "Seçilileri STL kaydet"
    filepath: StringProperty(subtype="FILE_PATH", default="model.stl")

    @classmethod
    def poll(cls, context):
        return bool(context.selected_objects)

    def execute(self, context):
        bpy.ops.wm.stl_export(filepath=bpy.path.ensure_ext(self.filepath, ".stl"), export_selected_objects=True, apply_modifiers=True)
        return {"FINISHED"}

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}


class HIZLI_PT_panel(bpy.types.Panel):
    bl_idname, bl_label, bl_space_type, bl_region_type, bl_category = "HIZLI_PT_panel", "Hızlı Araçlar", "VIEW_3D", "UI", "Hızlı"

    def draw(self, context):
        for c, i in ((HIZLI_OT_vazo, "MESH_CYLINDER"), (HIZLI_OT_isik, "LIGHT_AREA"), (HIZLI_OT_stl, "EXPORT")):
            self.layout.operator(c.bl_idname, icon=i)


SINIFLAR = (HIZLI_OT_vazo, HIZLI_OT_isik, HIZLI_OT_stl, HIZLI_PT_panel)


def register():
    for s in SINIFLAR: bpy.utils.register_class(s)


def unregister():
    for s in reversed(SINIFLAR): bpy.utils.unregister_class(s)


if __name__ == "__main__": register()
'''
open("cikti/hizli_araclar.py", "w", encoding="utf-8").write(kod)
try:
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); d = {"__name__": "hizli_araclar"}; exec(compile(kod, "hizli_araclar.py", "exec"), d); d["register"](); bpy.ops.mesh.hizli_vazo(); bpy.ops.object.hizli_isik(); print("Eklenti sınandı, sahnedeki nesneler:", [o.name for o in bpy.data.objects]); d["unregister"]()
except ImportError: print("bpy kurulu değil, eklenti yalnızca yazıldı")
print("Blender > Düzenle > Tercihler > Eklentiler > Diskten kur: cikti/hizli_araclar.py")
