"""Metal veya cam 3B yazı çizer

Kullanım: python kodlar/33-blender/bl_yazi.py [metin] [tur] [renk]
  metin: varsayılan Merhaba
  tur: varsayılan metal
  renk: varsayılan #ffb52e
Kurulum: pip install bpy matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

if "--" in sys.argv: sys.argv = [sys.argv[0]] + sys.argv[sys.argv.index("--") + 1:]  # blender -b -P betik.py -- parametreler


def sahne_kur(ornek=32, en=960, boy=540):
    """Boş sahne ve Cycles ayarı. ornek: yükseldikçe kalite ve süre artar"""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.samples = ornek; s.cycles.use_denoising = True; s.render.use_persistent_data = True; s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = en, boy, 100
    w = bpy.data.worlds.new("Dunya"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.75, .82, .92, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .45; s.view_settings.view_transform = "Standard"
    return s


def malzeme(ad, renk, metal=0, puruz=.5, cam=0):
    import bpy
    m = bpy.data.materials.new(ad); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); d = [((int(renk[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (1, 3, 5)]
    for k, v in {"Base Color": (*d, 1), "Metallic": metal, "Roughness": puruz, "Transmission Weight": cam}.items(): b.inputs[k].default_value = v
    return m


def zemin(renk="#dfe3ea"):
    import bpy
    bpy.ops.mesh.primitive_plane_add(size=80); bpy.context.object.name = "Zemin"; bpy.context.object.data.materials.append(malzeme("Zemin", renk, puruz=.6))


def isiklar(guc=1):
    import bpy
    from mathutils import Vector
    for ad, yer, e, b in (("Ana", (5, -5, 7), 900, 3), ("Dolgu", (-7, -4, 4), 260, 5), ("Arka", (-2, 7, 6), 500, 3)):
        v = bpy.data.lights.new(ad, "AREA"); v.energy, v.size = e * guc, b; o = bpy.data.objects.new(ad, v); o.location = yer; o.rotation_euler = (-Vector(yer)).to_track_quat("-Z", "Y").to_euler(); bpy.context.collection.objects.link(o)


def kamera(yer, hedef, mm=45):
    import bpy
    from mathutils import Vector
    k = bpy.data.cameras.new("Kamera"); k.lens = mm; o = bpy.data.objects.new("Kamera", k); o.location = yer; o.rotation_euler = (Vector(hedef) - Vector(yer)).to_track_quat("-Z", "Y").to_euler(); bpy.context.collection.objects.link(o); bpy.context.scene.camera = o


def sigdir(N, boy):
    """Nesneleri ortalar, tabana oturtur ve istenen boya getirir"""
    import bpy
    from mathutils import Matrix, Vector
    bpy.context.view_layer.update(); P = [o.matrix_world @ Vector(c) for o in N for c in o.bound_box]; a, u = [Vector([f(p[i] for p in P) for i in range(3)]) for f in (min, max)]; s = boy / max(u - a); T = Matrix.Scale(s, 4) @ Matrix.Translation(-Vector(((a.x + u.x) / 2, (a.y + u.y) / 2, a.z)))
    for o in N:
        if o.parent is None or o.parent not in N: o.matrix_world = T @ o.matrix_world
    bpy.context.view_layer.update()


def cizdir(yol, sessiz=False):
    import bpy
    bpy.context.scene.render.filepath = os.path.abspath(yol); bpy.ops.render.render(write_still=True); sessiz or print(yol)


import bpy
from matplotlib import font_manager
metin = A(1, "Merhaba"); tur = A(2, "metal"); renk = A(3, "#ffb52e"); sahne_kur(int(A(4, "32"))); c = bpy.data.curves.new("yazi", "FONT"); c.body = metin; c.font = bpy.data.fonts.load(font_manager.findfont(font_manager.FontProperties(family="DejaVu Sans", weight="bold"))); c.extrude = .14; c.bevel_depth = .025; c.bevel_resolution = 4; c.align_x = "CENTER"; n = bpy.data.objects.new("yazi", c); bpy.context.collection.objects.link(n); n.rotation_euler = (1.5708, 0, 0); bpy.context.view_layer.update(); o = 5 / max(n.dimensions.x, 1); n.scale = (o,) * 3; n.location.z = .03
c.materials.append(malzeme("yazi", renk, metal=float(tur == "metal"), puruz=.18, cam=float(tur == "cam"))); zemin("#20242c"); isiklar(1.3); kamera((1.6, -8, 2.2), (0, 0, .7)); cizdir("cikti/yazi3b.png")
