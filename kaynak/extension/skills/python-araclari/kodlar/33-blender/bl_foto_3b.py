"""Seçilen nesneyi fotoğraftan 3B kabartma yapıp çizer

Kullanım: python kodlar/33-blender/bl_foto_3b.py [resim] [secim]
  resim: varsayılan ornek/manzara.jpg
  secim: varsayılan 170,10,420,330
Kurulum: pip install torch torchvision timm git+https://github.com/ChaoningZhang/MobileSAM.git bpy opencv-contrib-python numpy trimesh scipy
Gerekir: MobileSAM
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def sam_yukle():
    """MobileSAM modelini açar; yoksa resmî GitHub deposundan bir kez indirir (40 MB)"""
    import pathlib, urllib.request, warnings
    warnings.filterwarnings("ignore")
    from mobile_sam import sam_model_registry
    y = pathlib.Path(os.getenv("SAM_MODEL") or pathlib.Path.home() / ".cache" / "python-araclari" / "mobile_sam.pt")
    if not y.exists():
        y.parent.mkdir(parents=True, exist_ok=True); g = y.with_suffix(".indiriliyor"); print("Model indiriliyor (40 MB)...")
        urllib.request.urlretrieve("https://github.com/ChaoningZhang/MobileSAM/raw/master/weights/mobile_sam.pt", g); g.replace(y)
    return sam_model_registry["vit_t"](checkpoint=str(y)).eval()


_SAM = {}


def sec(k, secim, boy="oto"):
    """BGR resimde seçim yapar, 0-255 maske döndürür. boy: oto, kucuk, orta, buyuk"""
    import cv2, numpy as np
    if os.path.exists(secim):
        return cv2.resize(cv2.imread(secim, 0), k.shape[1::-1])
    if "tahmin" not in _SAM:
        m = sam_yukle(); from mobile_sam import SamPredictor; _SAM["tahmin"] = SamPredictor(m)
    t = _SAM["tahmin"]; iz = hash(k.tobytes())
    if _SAM.get("iz") != iz:  # aynı resimde yeniden hesaplama
        t.set_image(k[..., ::-1].copy()); _SAM["iz"] = iz
    P = [[float(v) for v in s.lstrip("!").split(",")] for s in secim.split(";")]
    if len(P[0]) == 4:
        M, puan, _ = t.predict(box=np.array(P[0]))
    else:
        M, puan, _ = t.predict(np.array(P), np.array([0 if s.startswith("!") else 1 for s in secim.split(";")]))
    i = int(puan.argmax()) if boy == "oto" else int(M.sum((1, 2)).argsort()[{"kucuk": 0, "orta": 1, "buyuk": 2}[boy]])
    m = (M[i] * 255).astype(np.uint8); c = np.ones((5, 5), np.uint8); m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, c), cv2.MORPH_CLOSE, c); n, e, s, _ = cv2.connectedComponentsWithStats(m)
    if n > 2: m[np.isin(e, [j for j in range(1, n) if s[j, 4] < .02 * s[1:, 4].max()])] = 0  # küçük lekeleri at
    return m


def stl_yaz(m, ad):
    """Modeli tablaya oturtur, STL ve önizleme kaydeder"""
    import numpy as np
    b = m.bounds; m.apply_translation((-b[:, 0].mean(), -b[:, 1].mean(), -b[0, 2])); m.export(f"cikti/{ad}.stl")
    print(f"cikti/{ad}.stl  ölçü (mm): {np.ptp(m.bounds, axis=0).round(1).tolist()}  su geçirmez: {m.is_watertight}"); resimle(m, f"cikti/{ad}_onizleme.png")


def resimle(m, yol, yan=35, yukari=28, en=760):
    """Gölgeli önizleme resmi (yüzeyden nokta örnekleyip derinliğe göre boyar)"""
    import cv2, numpy as np, trimesh
    P, y = trimesh.sample.sample_surface(m, 900000, seed=0); a, b = np.radians(yan), np.radians(yukari); sag = np.array([np.cos(a), np.sin(a), 0]); bak = np.array([-np.sin(a) * np.cos(b), np.cos(a) * np.cos(b), -np.sin(b)]); ust = np.cross(sag, bak)
    N = m.face_normals[y]; g = .3 + .7 * np.clip(N @ (-bak * .55 + ust * .7 + sag * .45), 0, 1); Q = np.c_[P @ sag, P @ ust]; o = en * .86 / np.ptp(Q, axis=0).max(); Q = ((Q - (Q.max(0) + Q.min(0)) / 2) * [o, -o] + en / 2).astype(int); s = np.argsort(-(P @ bak)); r = np.full((en, en, 3), 255, np.uint8); r[Q[s, 1], Q[s, 0]] = (g[s, None] * [235, 150, 90]).astype(np.uint8)
    cv2.imwrite(yol, cv2.resize(cv2.medianBlur(r, 5), None, fx=.8, fy=.8, interpolation=cv2.INTER_AREA))


def kabart(z, adim):
    """Yükseklik haritasından (mm) kapalı katı model"""
    import numpy as np, trimesh
    h, g = z.shape; Y, X = np.mgrid[:h, :g]; n = h * g; V = np.r_[np.c_[X.ravel() * adim, Y.ravel() * adim, z.ravel()], np.c_[X.ravel() * adim, Y.ravel() * adim, np.zeros(n)]]; i = np.arange(n).reshape(h, g)
    a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel(); K = np.r_[i[0], i[1:, -1], i[-1, -2::-1], i[-2:0:-1, 0]]; L = np.roll(K, -1)
    return trimesh.Trimesh(V, np.r_[np.c_[a, b, c], np.c_[a, c, d], np.c_[a, c, b] + n, np.c_[a, d, c] + n, np.c_[K, K + n, L + n], np.c_[K, L + n, L]], process=False)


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


# Tek fotoğraftan gerçek derinlik çıkmaz; kenardan içe şişen kabartma üretir
import bpy, cv2, numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter
resim = A(1, "ornek/manzara.jpg"); secim = A(2, "170,10,420,330"); k = cv2.imread(resim); m = sec(k, secim) > 127; y, x = np.where(m); s = np.s_[max(y.min() - 3, 0):y.max() + 4, max(x.min() - 3, 0):x.max() + 4]; o = 200 / max(m[s].shape); m = cv2.resize(m[s].astype(np.uint8), None, fx=o, fy=o) > 0; d = distance_transform_edt(m); u = np.sqrt(np.maximum(1 - (1 - np.minimum(d / 26, 1)) ** 2, 0)) * 16; g = cv2.resize(cv2.cvtColor(k, 6)[s], m.shape[::-1]) / 255; z = 2 + np.where(m, gaussian_filter(u + (g - .5) * 4, 1), 0)
b = kabart(np.maximum(z, 2)[::-1], .4); stl_yaz(b, "foto_kabartma"); sahne_kur(int(A(3, "24"))); bpy.ops.wm.stl_import(filepath=os.path.abspath("cikti/foto_kabartma.stl")); n = list(bpy.context.selected_objects); sigdir(n, 3); n[0].data.materials.append(malzeme("alci", "#e9e2d3", puruz=.8)); zemin("#6b7280"); isiklar(); kamera((1.5, -3.2, 4.6), (0, 0, .2)); cizdir("cikti/foto_kabartma.png")
