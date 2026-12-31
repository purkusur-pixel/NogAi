"""Ağaçlı, düşük poligonlu doğa sahnesi

Kullanım: python kodlar/33-blender/bl_dusuk_poli.py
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


import bpy, random
from mathutils import noise
random.seed(int(A(1, "4"))); sahne_kur(int(A(2, "24"))); bpy.ops.mesh.primitive_grid_add(x_subdivisions=28, y_subdivisions=28, size=12); z = bpy.context.object; h = lambda x, y: 1.1 * noise.noise((x * .28, y * .28, 3)) + .1 * noise.noise((x, y, 1))
for v in z.data.vertices: v.co.z = h(v.co.x, v.co.y)
z.data.materials.append(malzeme("cim", "#6aa84f", puruz=.9)); Y, G, T = malzeme("yaprak", "#2f7d4a", puruz=.8), malzeme("govde", "#6b4423", puruz=.9), malzeme("tas", "#8b8f96", puruz=.9)
for _ in range(45):
    x, y = random.uniform(-5.4, 5.4), random.uniform(-5.4, 5.4); s = random.uniform(.6, 1.2); k = h(x, y)
    if random.random() < .2: bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=.25 * s, location=(x, y, k)); bpy.context.object.data.materials.append(T); continue
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=.06 * s, depth=.5 * s, location=(x, y, k + .2 * s)); bpy.context.object.data.materials.append(G)
    for i in range(3): bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=(.45 - i * .1) * s, depth=.55 * s, location=(x, y, k + (.6 + i * .32) * s), rotation=(0, 0, random.random() * 6)); bpy.context.object.data.materials.append(Y)
isiklar(1.2); kamera((9, -11, 7.5), (0, 0, .2)); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("cikti/doga.blend")); cizdir("cikti/doga.png")
