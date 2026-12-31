"""CSV'den 3B çubuk grafik resmi

Kullanım: python kodlar/33-blender/bl_grafik.py [dosya] [grup] [deger]
  dosya: varsayılan ornek/satis.csv
  grup: varsayılan urun
  deger: varsayılan tutar
Kurulum: pip install bpy pandas matplotlib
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


import bpy, pandas as pd
from matplotlib import font_manager
dosya = A(1, "ornek/satis.csv"); grup = A(2, "urun"); deger = A(3, "tutar"); d = pd.read_csv(dosya).groupby(grup)[deger].sum().sort_values(ascending=False)[:6]; sahne_kur(int(A(4, "32"))); f = bpy.data.fonts.load(font_manager.findfont("DejaVu Sans")); Y = malzeme("yazi", "#22262e", puruz=.8)
W = malzeme("beyaz", "#ffffff", puruz=.8)
def yaz(m, x, z, b, r=Y): c = bpy.data.curves.new(m, "FONT"); c.body = m; c.font = f; c.size = b; c.align_x = "CENTER"; c.materials.append(r); n = bpy.data.objects.new(m, c); n.location = (x, -.52, z); n.rotation_euler = (1.5708, 0, 0); bpy.context.collection.objects.link(n)
for i, (ad, v) in enumerate(d.items()): x = (i - (len(d) - 1) / 2) * 1.5; h = 3 * v / d.max(); bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 0, h / 2), scale=(1, 1, h)); n = bpy.context.object; n.data.materials.append(malzeme(str(ad), ("#1f5fd0", "#e4572e", "#2e9e6b", "#f2b134", "#7a5cc9", "#4aa8c0")[i], puruz=.4)); yaz(str(ad), x, .15, .26, W); yaz(f"{v:,.0f}".replace(",", "."), x, h + .12, .26)
zemin("#eef1f6"); isiklar(); kamera((2.2, -10, 3.4), (0, 0, 1.5)); cizdir("cikti/grafik3b.png")
