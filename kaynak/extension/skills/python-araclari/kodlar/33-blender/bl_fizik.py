"""Duvara çarpan top: fizik simülasyonu videosu

Kullanım: python kodlar/33-blender/bl_fizik.py [kare]
  kare: varsayılan 40
Kurulum: pip install bpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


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
kare = int(A(1, "40")); s = sahne_kur(6, 480, 270); K, T = malzeme("tugla", "#c8643c", puruz=.8), malzeme("top", "#30343b", metal=.7, puruz=.3); zemin("#b9bec7"); bpy.context.view_layer.objects.active = bpy.data.objects["Zemin"]; bpy.ops.rigidbody.object_add(type="PASSIVE")
for z in range(7):
    for x in range(6): bpy.ops.mesh.primitive_cube_add(size=1, location=((x - 2.5) * .82 + (z % 2) * .4 - .2, 0, z * .41 + .205), scale=(.8, .4, .4)); n = bpy.context.object; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); n.data.materials.append(K); bpy.ops.rigidbody.object_add(type="ACTIVE"); n.rigid_body.mass = .5; n.rigid_body.friction = .7
bpy.ops.mesh.primitive_uv_sphere_add(radius=.55, location=(0, -6, 1.3)); t = bpy.context.object; t.data.materials.append(T); bpy.ops.rigidbody.object_add(type="ACTIVE"); t.rigid_body.mass = 12; t.rigid_body.kinematic = True; t.keyframe_insert("location", frame=1); t.keyframe_insert("rigid_body.kinematic", frame=1); t.location.y = -2.2; t.keyframe_insert("location", frame=9); t.rigid_body.kinematic = False; t.keyframe_insert("rigid_body.kinematic", frame=9)
isiklar(); kamera((6.5, -8, 4), (0, 0, 1.2)); os.makedirs("cikti/_fizik", exist_ok=True)
for i in range(1, kare + 1): s.frame_set(i); cizdir(f"cikti/_fizik/{i:04d}.png", sessiz=True)
ff("-framerate", "24", "-i", "cikti/_fizik/%04d.png", "-frames:v", kare, "-pix_fmt", "yuv420p", "cikti/fizik.mp4")
