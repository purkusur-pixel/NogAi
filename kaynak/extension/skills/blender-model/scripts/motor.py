"""Blender'ın içinde çalışan ortak işler: malzeme, sahne, görüntü, video, kaydetme. Blender 4.0 ve sonrası."""
import math
import os
import time

import bpy
from mathutils import Vector

YENI = bpy.app.version >= (5, 0, 0)


def renk(s, bos=(0.5, 0.5, 0.5)):
    """'#rrggbb' yazısını Blender'ın doğrusal rengine çevirir."""
    s = str(s or "").strip().lstrip("#")
    try:
        h = [int(s[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    except ValueError:
        return (*bos, 1.0)
    return (*[c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in h], 1.0)


def malzeme(ad, taban, puruz=0.6, **ek):
    m = bpy.data.materials.new(ad)
    if not m.node_tree:
        m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = taban
    b.inputs["Roughness"].default_value = puruz
    for k, v in ek.items():
        if k in b.inputs:
            b.inputs[k].default_value = v
    m.diffuse_color = taban
    return m


def egriler(nesne):
    """Nesnenin animasyon eğrileri; Blender 5'te eylem katmanlı olduğu için yeri farklıdır."""
    ad = nesne.animation_data
    if not ad or not ad.action:
        return []
    if hasattr(ad.action, "fcurves"):
        return list(ad.action.fcurves)
    return [f for k in ad.action.layers for s in k.strips for c in s.channelbags for f in c.fcurves]


def temiz_sahne():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = "METRIC"
    return s


def kutu(nesneler):
    """Nesnelerin (değiştiriciler uygulanmış) dünya sınırları."""
    dg = bpy.context.evaluated_depsgraph_get()
    n = [o.evaluated_get(dg).matrix_world @ Vector(k) for o in nesneler for k in o.evaluated_get(dg).bound_box]
    if not n:
        return Vector((-1, -1, 0)), Vector((1, 1, 2))
    return Vector([min(p[i] for p in n) for i in range(3)]), Vector([max(p[i] for p in n) for i in range(3)])


def _koleksiyon(ad):
    k = bpy.data.collections.get(ad)
    if not k:
        k = bpy.data.collections.new(ad)
        bpy.context.scene.collection.children.link(k)
    return k


def studyo(alt, ust, takip=None, yon=(-0.62, -1.0, 0.16), zemin=True, uzunluk=0.0):
    """Zemin, ışık ve kamera kurar. takip: kameranın izleyeceği nesne."""
    s = bpy.context.scene
    k = _koleksiyon("Sahne")
    orta, boy = (alt + ust) / 2, max((ust - alt).length, 0.05)
    w = s.world or bpy.data.worlds.new("Dünya")
    s.world = w
    if not w.node_tree:
        w.use_nodes = True
    for n in w.node_tree.nodes:
        if n.type == "BACKGROUND":
            n.inputs["Color"].default_value = (0.72, 0.82, 0.95, 1)
            n.inputs["Strength"].default_value = 0.55
    if zemin:
        me = bpy.data.meshes.new("Zemin")
        r = max(40.0, boy * 25) + uzunluk
        me.from_pydata([(-r, -r, 0), (r, -r, 0), (r, r, 0), (-r, r, 0)], [], [(0, 1, 2, 3)])
        z = bpy.data.objects.new("Zemin", me)
        z.location = (orta.x, orta.y, alt.z)
        k.objects.link(z)
        m = malzeme("Zemin", renk("#b9bdc2"), 0.85)
        nt = m.node_tree
        t = nt.nodes.new("ShaderNodeTexBrick")
        t.offset = 0
        for g, d in (("Color1", renk("#c3c6ca")), ("Color2", renk("#b7bbc0")), ("Mortar", renk("#8d9298"))):
            t.inputs[g].default_value = d
        kare = max(boy * 0.3, 0.02)
        t.inputs["Scale"].default_value = 1
        for g, d in (("Brick Width", kare), ("Row Height", kare), ("Mortar Size", kare * 0.012)):
            t.inputs[g].default_value = d
        kn = nt.nodes.new("ShaderNodeTexCoord")
        nt.links.new(kn.outputs["Object"], t.inputs["Vector"])
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        me.materials.append(m)
    bag = bpy.data.objects.new("Kamera hedefi", None)
    bag.empty_display_size = boy * 0.05
    bag.location = orta
    k.objects.link(bag)
    if takip:
        c = bag.constraints.new("CHILD_OF")
        c.target = takip[0]
        if len(takip) > 1:
            c.subtarget = takip[1]
        c.inverse_matrix = (takip[0].matrix_world @ takip[0].data.bones[takip[1]].matrix_local).inverted() if len(takip) > 1 else takip[0].matrix_world.inverted()
        # Yalnızca yolu izle, dönmeyi izleme
        c.use_rotation_x = c.use_rotation_y = c.use_rotation_z = False
    kd = bpy.data.cameras.new("Kamera")
    kd.lens = 60
    kam = bpy.data.objects.new("Kamera", kd)
    kam.parent = bag
    kam.location = Vector(yon).normalized() * boy * 1.55
    kd.clip_end = max(200.0, boy * 60)
    kd.clip_start = min(0.05, boy * 0.02)
    t = kam.constraints.new("TRACK_TO")
    t.target, t.track_axis, t.up_axis = bag, "TRACK_NEGATIVE_Z", "UP_Y"
    k.objects.link(kam)
    s.camera = kam
    g = bpy.data.lights.new("Güneş", "SUN")
    g.energy, g.angle, g.color = 3.4, 0.12, (1, 0.95, 0.88)
    go = bpy.data.objects.new("Güneş", g)
    go.rotation_euler = (math.radians(48), 0, math.radians(-68))
    k.objects.link(go)
    return kam


def _renk_ayari(s):
    for v in ("AgX", "Filmic"):
        try:
            s.view_settings.view_transform = v
            break
        except TypeError:
            pass
    for g in ("AgX - Medium High Contrast", "Medium High Contrast"):
        try:
            s.view_settings.look = g
            break
        except TypeError:
            pass


def _giderici_var():
    """Bazı Linux derlemelerinde gürültü giderici yoktur; açık bırakılırsa görüntü siyah çıkar."""
    try:
        import _cycles
        return bool(getattr(_cycles, "with_openimagedenoise", True))
    except ImportError:
        return True


def _gpu(s):
    """Ekran kartını açar; uygun kart yoksa işlemciyle devam eder."""
    try:
        p = bpy.context.preferences.addons["cycles"].preferences
        for tur in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
            try:
                p.compute_device_type = tur
            except TypeError:
                continue
            p.get_devices()
            kart = [d for d in p.devices if d.type == tur]
            if kart:
                for d in p.devices:
                    d.use = d.type == tur
                s.cycles.device = "GPU"
                return
    except (KeyError, AttributeError, RuntimeError):
        pass


def cizim_ayari(en=720, boy=900, ornek=24, motor="CYCLES"):
    s = bpy.context.scene
    if motor == "EEVEE":
        for m in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
            try:
                s.render.engine = m
                break
            except TypeError:
                pass
    else:
        s.render.engine = "CYCLES"
        if motor == "GPU":
            _gpu(s)
        s.cycles.samples = ornek
        s.cycles.use_adaptive_sampling = True
        s.cycles.adaptive_threshold = 0.03
        s.cycles.max_bounces = 3
        for k, v in (("use_denoising", True), ("denoising_prefilter", "FAST"), ("denoising_quality", "BALANCED")):
            if hasattr(s.cycles, k):
                setattr(s.cycles, k, v)
        if not _giderici_var():
            s.cycles.use_denoising, s.cycles.samples = False, ornek * 3
    s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = en, boy, 100
    _renk_ayari(s)


def _tur(s, video):
    i = s.render.image_settings
    if hasattr(i, "media_type"):
        i.media_type = "VIDEO" if video else "IMAGE"
    if video:
        i.file_format = "FFMPEG"
        f = s.render.ffmpeg
        f.format, f.codec, f.constant_rate_factor, f.gopsize = "MPEG4", "H264", "HIGH", 12
    else:
        i.file_format = "PNG"


def resim(yol, kare=None):
    s = bpy.context.scene
    if kare is not None:
        s.frame_set(kare)
    _tur(s, False)
    s.render.filepath = yol
    t = time.time()
    bpy.ops.render.render(write_still=True)
    return time.time() - t


def video(yol, bas, son):
    s = bpy.context.scene
    eski = s.frame_start, s.frame_end
    s.frame_start, s.frame_end = bas, son
    _tur(s, True)
    s.render.use_file_extension = False
    s.render.filepath = yol
    bpy.ops.render.render(animation=True)
    s.render.use_file_extension = True
    s.frame_start, s.frame_end = eski
    _tur(s, False)
    s.render.filepath = "//"


def kaydet(yol):
    s = bpy.context.scene
    s.render.filepath = "//"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=yol, compress=True)


def glb(yol, nesneler, animasyon=True):
    import addon_utils
    addon_utils.enable("io_scene_gltf2")
    for o in bpy.context.view_layer.objects:
        o.select_set(o in nesneler)
    kw = dict(filepath=yol, export_format="GLB", use_selection=True, export_apply=True, export_animations=animasyon, export_yup=True)
    var = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
    if "export_def_bones" in var:
        kw["export_def_bones"] = True
    bpy.ops.export_scene.gltf(**kw)


def ozet():
    """Sahnedeki nesnelerin kısa listesi."""
    out = []
    for o in bpy.context.scene.objects:
        d = {"ad": o.name, "tur": o.type, "konum": [round(x, 3) for x in o.matrix_world.translation], "boyut": [round(x, 3) for x in o.dimensions]}
        if o.parent:
            d["bagli"] = o.parent.name
        if o.type == "MESH":
            d["yuz"] = len(o.data.polygons)
            d["malzeme"] = [m.name for m in o.data.materials if m]
        if o.modifiers:
            d["degistirici"] = [f"{m.name}:{m.type}" for m in o.modifiers]
        if o.type == "ARMATURE":
            d["kemik"] = [b.name for b in o.data.bones if not any(x in b.name for x in ("Thumb", "Index", "Middle", "Ring", "Pinky"))]
        if egriler(o):
            a, b = o.animation_data.action.frame_range
            d["animasyon"] = [round(a), round(b)]
        out.append(d)
    return out


def klasor_yolu(k, ad, uz):
    return os.path.join(k, ad + uz)
