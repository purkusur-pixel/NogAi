"""Kat planı ölçülerinden mobilyalı 3B oda

Kullanım: python kodlar/33-blender/bl_oda.py
Kurulum: pip install bpy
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
g, d, h = (float(A(i, v)) for i, v in enumerate(("5", "4", "2.6"), 1)); sahne_kur(int(A(4, "32")))
def kutu(ad, x, y, z, a, b, c, m): bpy.ops.mesh.primitive_cube_add(size=1, location=(x + a / 2, y + b / 2, z + c / 2), scale=(a, b, c)); n = bpy.context.object; n.name = ad; n.data.materials.append(m)
D, P, K, A_, B = malzeme("duvar", "#ece6da", puruz=.9), malzeme("parke", "#a9743f", puruz=.5), malzeme("kumas", "#4b6f8f", puruz=.95), malzeme("ahsap", "#6d4526", puruz=.6), malzeme("beyaz", "#ffffff", puruz=.5); kutu("Zemin", 0, 0, -.1, g, d, .1, P); kutu("Arka duvar", 0, d, 0, g, .1, h, D); kutu("Sol duvar", -.1, 0, 0, .1, d + .1, h, D)
kutu("Koltuk", .3, d - 1, .1, 2.1, .85, .35, K); kutu("Sırt", .3, d - .35, .4, 2.1, .25, .5, K); [kutu("Kol", x, d - 1, .1, .2, .85, .6, K) for x in (.15, 2.35)]; kutu("Sehpa", .8, d - 2.1, .38, 1.1, .6, .05, A_); [kutu("Ayak", x, y, 0, .05, .05, .38, A_) for x in (.85, 1.8) for y in (d - 2.05, d - 1.6)]
[kutu("Raf", g - 1.3, d - .35, .35 + i * .5, 1.1, .32, .04, A_) for i in range(4)]; [kutu("Kitap", g - 1.25 + j * .09, d - .3, .39 + i * .5, .07, .22, .2 + (i * j) % 3 * .05, (K, B, A_)[j % 3]) for i in range(3) for j in range(9)]; kutu("Halı", .3, d - 2.5, 0, 2.3, 1.4, .02, B)
isiklar(1.1); kamera((g * 1.9, -d * 1.5, h * 2.1), (g * .42, d * .5, .7), 38); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("cikti/oda.blend")); cizdir("cikti/oda.png")
