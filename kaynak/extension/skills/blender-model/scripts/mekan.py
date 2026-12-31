"""Mekân ve eşya: köy kahvesi, masa, sandalye, çay takımı, soba. Blender'ın içinde çalışır."""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

import motor as mt

_mal = {}


def mal(ad, renk, puruz=0.6, **ek):
    m = _mal.get(ad)
    if m is None or ad not in bpy.data.materials:
        m = _mal[ad] = mt.malzeme(ad, mt.renk(renk), puruz, **ek)
    return m


def tahta(ad, renk, eksen="x", olcek=1.0):
    """Damarlı ahşap."""
    if ad in bpy.data.materials:
        return bpy.data.materials[ad]
    m = mt.malzeme(ad, mt.renk(renk), 0.55)
    nt = m.node_tree
    kn, bo, gu, ra = (nt.nodes.new("ShaderNode" + a) for a in ("TexCoord", "Mapping", "TexNoise", "ValToRGB"))
    bo.inputs["Scale"].default_value = {"x": (3, 40, 40), "y": (40, 3, 40), "z": (40, 40, 3)}[eksen]
    gu.inputs["Scale"].default_value, gu.inputs["Detail"].default_value = olcek, 4
    c = mt.renk(renk)
    ra.color_ramp.elements[0].position, ra.color_ramp.elements[1].position = 0.3, 0.7
    ra.color_ramp.elements[0].color = (*[x * 0.55 for x in c[:3]], 1)
    ra.color_ramp.elements[1].color = (*[min(1, x * 1.2) for x in c[:3]], 1)
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    for a, d in ((kn.outputs["Object"], bo.inputs["Vector"]), (bo.outputs["Vector"], gu.inputs["Vector"]), (gu.outputs[0], ra.inputs["Fac"]), (ra.outputs["Color"], b.inputs["Base Color"])):
        nt.links.new(a, d)
    return m


def _ekle(ad, bm, mlar, ust=None, yer=(0, 0, 0), don=0.0, pah=0.0):
    me = bpy.data.meshes.new(ad)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(ad, me)
    mt._koleksiyon("Mekân").objects.link(o)
    for m in mlar:
        me.materials.append(m)
    o.location, o.rotation_euler.z = yer, don
    if ust:
        o.parent = ust
    if pah:
        b = o.modifiers.new("Pah", "BEVEL")
        b.width, b.segments, b.limit_method = pah, 2, "ANGLE"
    return o


def _kutu(bm, boy, yer, mi=0, R=None):
    M = Matrix.Translation(yer) @ (R or Matrix()) @ Matrix.Diagonal((*boy, 1))
    for f in {f for v in bmesh.ops.create_cube(bm, size=1, matrix=M)["verts"] for f in v.link_faces}:
        f.material_index = mi


def _boru(bm, a, b, r1, r2=None, mi=0, n=16):
    a, b = Vector(a), Vector(b)
    d = b - a
    M = Matrix.Translation((a + b) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    for f in {f for v in bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r1, radius2=r1 if r2 is None else r2, depth=d.length, matrix=M)["verts"] for f in v.link_faces}:
        f.material_index, f.smooth = mi, len(f.verts) == 4


def torna(bm, prof, M=None, mi=0, n=24):
    """(yarıçap, yükseklik) çizgisini z ekseninde döndürür."""
    M = M or Matrix()
    h = [[bm.verts.new(M @ Vector((r * math.cos(math.tau * i / n), r * math.sin(math.tau * i / n), z))) for i in range(n)] for r, z in prof]
    for a, b in zip(h, h[1:]):
        for i in range(n):
            f = bm.faces.new([a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]])
            f.smooth, f.material_index = True, mi
    for q in (h[0], h[-1]):
        bm.faces.new(q).material_index = mi


def bardak_agi(M):
    """İnce belli bardak ve çay; ortası başlangıç noktasında, z yukarı."""
    bm = bmesh.new()
    torna(bm, [(0.0185, -0.043), (0.021, -0.036), (0.0215, -0.024), (0.0165, 0.004), (0.0185, 0.022), (0.0195, 0.027)], M, 0, 20)
    torna(bm, [(0.0198, 0.0275), (0.0225, 0.043)], M, 1, 20)
    return bm, [mal("Çay", "#8e1f0a", 0.06, **{"Coat Weight": 0.6}), mal("Cam", "#dfeaea", 0.05, **{"Alpha": 0.45})]


def sandalye(x, y, don, no):
    a = tahta("Sandalye ahşabı", "#8a5a30", "z")
    h = mal("Hasır", "#c9a765", 0.95)
    bm = bmesh.new()
    g, d = 0.20, 0.45                                       # yarı genişlik, oturma yüksekliği
    for sx in (-1, 1):
        _boru(bm, (sx * g, -g, 0), (sx * g, -g, d), 0.017)
        _boru(bm, (sx * g, g, 0), (sx * g * 0.96, g + 0.075, 0.90), 0.017)
        for z in (0.16, 0.27):
            _boru(bm, (sx * g, -g, z), (sx * g, g + 0.02, z), 0.010)
    for z in (0.20, 0.31):
        _boru(bm, (-g, -g, z), (g, -g, z), 0.010)
        _boru(bm, (-g, g + 0.02, z), (g, g + 0.02, z), 0.010)
    for z in (0.60, 0.72, 0.84):
        yy = g + 0.075 * z / 0.90
        _kutu(bm, (2 * g * 0.97, 0.014, 0.055), (0, yy, z))
    for i in range(14):                                     # hasır örgü
        t = (i + 0.5) / 14 * 2 - 1
        _boru(bm, (-g, t * g, d - 0.006), (g, t * g, d - 0.006), 0.0155, mi=1, n=8)
    return _ekle(f"Sandalye {no}", bm, [a, h], yer=(x, y, 0), don=don)


def masa(x, y, no, don=0.0):
    a = tahta("Masa ahşabı", "#6f4422", "x")
    ortu = mal("Masa üstü", "#3f6f63", 0.75)
    bm = bmesh.new()
    y0, h = 0.36, 0.72
    _kutu(bm, (2 * y0, 2 * y0, 0.03), (0, 0, h - 0.015))
    _kutu(bm, (2 * y0 - 0.07, 2 * y0 - 0.07, 0.004), (0, 0, h + 0.001), 1)
    for s in (-1, 1):
        _kutu(bm, (2 * y0 - 0.1, 0.02, 0.07), (0, s * (y0 - 0.05), h - 0.065))
        _kutu(bm, (0.02, 2 * y0 - 0.1, 0.07), (s * (y0 - 0.05), 0, h - 0.065))
        for q in (-1, 1):
            _kutu(bm, (0.045, 0.045, h - 0.03), (s * (y0 - 0.05), q * (y0 - 0.05), (h - 0.03) / 2))
    return _ekle(f"Masa {no}", bm, [a, ortu], yer=(x, y, 0), don=don, pah=0.004)


def masa_ustu(x, y, no):
    """Tavla, çay tabakları ve bardaklar, şekerlik."""
    h = 0.724
    bm = bmesh.new()
    _kutu(bm, (0.36, 0.44, 0.022), (0, 0, h + 0.011))
    _kutu(bm, (0.158, 0.40, 0.003), (-0.086, 0, h + 0.0225), 1)
    _kutu(bm, (0.158, 0.40, 0.003), (0.086, 0, h + 0.0225), 1)
    for yan in (-1, 1):
        for i in range(12):
            yy = -0.183 + i * 0.0333
            v = [bm.verts.new((sx, sy, h + 0.0247)) for sx, sy in ((yan * 0.163, yy - 0.014), (yan * 0.163, yy + 0.014), (yan * 0.075, yy))]
            bm.faces.new(v).material_index = 2 + i % 2
    R = random.Random(no)
    for i in range(18):
        yan, sut = R.choice((-1, 1)), R.randrange(12)
        _boru(bm, (yan * (0.150 - 0.024 * (i % 3)), -0.183 + sut * 0.0333, h + 0.0245), (yan * (0.150 - 0.024 * (i % 3)), -0.183 + sut * 0.0333, h + 0.0325), 0.0135, mi=4 + i % 2, n=16)
    for i in (0, 1):
        _kutu(bm, (0.012, 0.012, 0.012), (0.02 * i - 0.01, 0.05 - 0.03 * i, h + 0.031), 4, Matrix.Rotation(0.5 + i, 4, "Z"))
    _ekle(f"Tavla {no}", bm, [mal("Tavla ahşabı", "#4a2a14", 0.4), mal("Tavla içi", "#c79a5c", 0.5), mal("Tavla koyu", "#3a1d10", 0.5), mal("Tavla açık", "#e9d3a4", 0.5),
                              mal("Pul beyaz", "#efe7d6", 0.35), mal("Pul siyah", "#1b1714", 0.35)], yer=(x, y, 0), don=0.12)
    for i, (dx, dy) in enumerate(((0.27, 0.22), (-0.27, 0.20), (-0.27, -0.22), (0.26, -0.24))):
        bm = bmesh.new()
        torna(bm, [(0.018, 0), (0.030, 0.003), (0.052, 0.011), (0.050, 0.012), (0.026, 0.005)], None, 0)
        _ekle(f"Tabak {no}.{i + 1}", bm, [mal("Tabak", "#f3ece4", 0.2)], yer=(x + dx, y + dy, h))
        if i in (1, 3):
            bm, m = bardak_agi(Matrix.Translation((0, 0, 0.050)))
            _ekle(f"Masadaki bardak {no}.{i + 1}", bm, m, yer=(x + dx, y + dy, h))


def soba(x, y):
    bm = bmesh.new()
    torna(bm, [(0.17, 0.16), (0.20, 0.18), (0.20, 0.24), (0.185, 0.26), (0.185, 0.72), (0.21, 0.74), (0.21, 0.77), (0.05, 0.78)], None, 0, 28)
    for i in range(3):
        a = math.tau * i / 3 + 0.5
        _boru(bm, (0.19 * math.cos(a), 0.19 * math.sin(a), 0), (0.14 * math.cos(a), 0.14 * math.sin(a), 0.18), 0.014)
    _boru(bm, (0, 0.06, 0.77), (0, 0.06, 2.35), 0.055, mi=1)
    _boru(bm, (0, 0.05, 2.35), (0, 0.75, 2.35), 0.055, mi=1)
    _kutu(bm, (0.17, 0.03, 0.15), (0, -0.182, 0.42), 1)
    _kutu(bm, (0.13, 0.03, 0.07), (0, -0.185, 0.29), 1)
    _ekle("Soba", bm, [mal("Döküm", "#23211f", 0.5, **{"Metallic": 0.5}), mal("Soba borusu", "#6d6a66", 0.4, **{"Metallic": 0.8})], yer=(x, y, 0))
    bm = bmesh.new()                                        # çaydanlık
    torna(bm, [(0.075, 0), (0.095, 0.02), (0.095, 0.07), (0.06, 0.115), (0.062, 0.12), (0.070, 0.135), (0.066, 0.175), (0.040, 0.20), (0.012, 0.207), (0.013, 0.225), (0.004, 0.23)], None, 0, 28)
    _boru(bm, (0.085, 0, 0.05), (0.155, 0, 0.115), 0.014, 0.008)
    _boru(bm, (0.060, 0, 0.150), (0.115, 0, 0.195), 0.010, 0.006)
    for z, r in ((0.03, 0.09), (0.145, 0.066)):
        _boru(bm, (-r, 0, z + 0.045), (-r - 0.05, 0, z + 0.045), 0.007, mi=1)
        _boru(bm, (-r - 0.05, 0, z + 0.05), (-r - 0.05, 0, z - 0.01), 0.008, mi=1)
    _ekle("Çaydanlık", bm, [mal("Çelik", "#c9ccd0", 0.18, **{"Metallic": 1.0}), mal("Kulp", "#17130f", 0.5)], yer=(x, y - 0.06, 0.78), don=-0.6)


def koy_kahvesi(masalar, sandalyeler):
    x0, x1 = min(m[0] for m in masalar) - 2.7, max(m[0] for m in masalar) + 2.7
    ya, yo, h = 2.45, -6.0, 3.5
    en, ort = x1 - x0, (x0 + x1) / 2
    # Zemin: enine döşenmiş tahtalar
    bm = bmesh.new()
    _kutu(bm, (en, ya - yo, 0.05), (ort, (ya + yo) / 2, -0.025))
    m = tahta("Döşeme", "#80603f", "x", 1.0)
    if not any(n.type == "TEX_BRICK" for n in m.node_tree.nodes):
        nt = m.node_tree
        t, kn, ka = (nt.nodes.new("ShaderNode" + a) for a in ("TexBrick", "TexCoord", "Mix"))
        for g, d in (("Scale", 1), ("Brick Width", 1.9), ("Row Height", 0.14), ("Mortar Size", 0.0035)):
            t.inputs[g].default_value = d
        t.inputs["Color1"].default_value, t.inputs["Color2"].default_value, t.inputs["Mortar"].default_value = (1, 1, 1, 1), (0.72, 0.70, 0.68, 1), (0.10, 0.08, 0.06, 1)
        ka.data_type, ka.blend_type = "RGBA", "MULTIPLY"
        g = [i for i in ka.inputs if i.type == "RGBA"]
        next(i for i in ka.inputs if i.name == "Factor" and i.type == "VALUE").default_value = 1.0
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        esk = b.inputs["Base Color"].links[0].from_socket
        nt.links.new(kn.outputs["Object"], t.inputs["Vector"])
        nt.links.new(esk, g[0])
        nt.links.new(t.outputs["Color"], g[1])
        nt.links.new(next(o for o in ka.outputs if o.type == "RGBA"), b.inputs["Base Color"])
    _ekle("Döşeme", bm, [m])
    # Duvarlar: üstü badana, altı yağlıboya
    bad, boya, cita = mal("Badana", "#e9e1cf", 0.95), mal("Yağlıboya", "#5f9a92", 0.55), tahta("Çıta", "#5b3a20", "x")
    px, pz, pw, ph = ort - 0.75, 1.62, 1.15, 1.05             # pencere
    bm = bmesh.new()
    for a, b, z0, z1 in ((x0, px - pw / 2, 1.0, h), (px + pw / 2, x1, 1.0, h), (px - pw / 2, px + pw / 2, 1.0, pz - ph / 2), (px - pw / 2, px + pw / 2, pz + ph / 2, h)):
        _kutu(bm, (b - a, 0.12, z1 - z0), ((a + b) / 2, ya + 0.06, (z0 + z1) / 2), 0)
    _kutu(bm, (en, 0.12, 1.0), (ort, ya + 0.06, 0.5), 1)
    _kutu(bm, (en, 0.02, 0.05), (ort, ya - 0.008, 1.0), 2)
    _kutu(bm, (en, 0.02, 0.10), (ort, ya - 0.008, 0.05), 2)
    for x, s in ((x0, -1), (x1, 1)):
        _kutu(bm, (0.12, 4.4, h - 1.0), (x + s * 0.06, ya - 2.2, (h + 1.0) / 2), 0)
        _kutu(bm, (0.12, 4.4, 1.0), (x + s * 0.06, ya - 2.2, 0.5), 1)
        _kutu(bm, (0.02, 4.4, 0.05), (x - s * 0.008, ya - 2.2, 1.0), 2)
        _kutu(bm, (0.02, 4.4, 0.10), (x - s * 0.008, ya - 2.2, 0.05), 2)
    _ekle("Duvarlar", bm, [bad, boya, cita])
    bm = bmesh.new()                                        # pencere kasası ve dışarısı
    for a, b in (((pw + 0.12, 0.11, 0.06), (0, 0, ph / 2)), ((pw + 0.20, 0.18, 0.05), (0, -0.03, -ph / 2)), ((0.06, 0.10, ph - 0.05), (-pw / 2, 0, 0)), ((0.06, 0.10, ph - 0.05), (pw / 2, 0, 0)),
                 ((0.045, 0.05, ph), (0, 0, 0)), ((pw, 0.04, 0.04), (0, 0, 0.18))):
        _kutu(bm, a, b)
    _ekle("Pencere", bm, [mal("Pencere boyası", "#f1ede2", 0.5)], yer=(px, ya + 0.03, pz))
    bm = bmesh.new()
    _kutu(bm, (6, 0.02, 4), (px, ya + 1.6, 2.4), 0)
    _kutu(bm, (6, 0.02, 1.1), (px, ya + 1.5, 0.95), 1)
    for i in range(5):
        torna(bm, [(0.02, -0.4), (0.45, -0.1), (0.5, 0.2), (0.3, 0.5), (0.02, 0.62)], Matrix.Translation((px - 1.4 + i * 0.75, ya + 1.45, 1.55 + 0.16 * (i % 2))) @ Matrix.Diagonal((0.8, 0.1, 0.9, 1)), 1, 14)
    _ekle("Dışarısı", bm, [mal("Gökyüzü", "#a9cdea", 1.0, **{"Emission Color": mt.renk("#bfdcf2"), "Emission Strength": 1.1}),
                           mal("Ağaçlar", "#6d8f4a", 1.0, **{"Emission Color": mt.renk("#6d8f4a"), "Emission Strength": 0.35})])
    # Çay ocağı
    ox = x1 - 0.95
    bm = bmesh.new()
    _kutu(bm, (1.5, 0.5, 0.95), (0, 0, 0.475), 0)
    _kutu(bm, (1.6, 0.58, 0.04), (0, 0, 0.97), 1)
    for z in (1.55, 1.88):
        _kutu(bm, (1.4, 0.2, 0.025), (0, 0.17, z), 1)
    _ekle("Çay ocağı", bm, [tahta("Ocak ahşabı", "#7c5330", "z"), cita], yer=(ox, ya - 0.28, 0), pah=0.004)
    bm = bmesh.new()                                        # semaver
    torna(bm, [(0.10, 0), (0.10, 0.02), (0.05, 0.05), (0.05, 0.08), (0.115, 0.13), (0.135, 0.22), (0.13, 0.33), (0.09, 0.37), (0.09, 0.39), (0.05, 0.41), (0.05, 0.47), (0.065, 0.48)], None, 0, 28)
    _boru(bm, (0, -0.12, 0.17), (0, -0.19, 0.16), 0.010)
    for s in (-1, 1):
        _boru(bm, (s * 0.13, 0, 0.29), (s * 0.18, 0, 0.29), 0.009)
        _boru(bm, (s * 0.18, 0, 0.24), (s * 0.18, 0, 0.32), 0.010)
    torna(bm, [(0.04, 0.48), (0.06, 0.50), (0.055, 0.55), (0.02, 0.575), (0.008, 0.59)], None, 1, 24)
    _ekle("Semaver", bm, [mal("Pirinç", "#c79a3e", 0.22, **{"Metallic": 1.0}), mal("Demlik", "#f4f0ea", 0.2)], yer=(ox - 0.35, ya - 0.30, 0.99))
    bm = bmesh.new()
    for z in (1.5625, 1.8925):
        for i in range(9):
            torna(bm, [(0.017, 0), (0.021, 0.02), (0.016, 0.045), (0.022, 0.085)] if z < 1.7 else [(0.022, 0), (0.05, 0.012), (0.05, 0.05), (0.02, 0.055)],
                  Matrix.Translation((-0.60 + i * 0.15, 0.17, z)), int(z > 1.7), 14)
    _ekle("Raftaki takım", bm, [mal("Raf camı", "#cfe0de", 0.08, **{"Alpha": 0.55}), mal("Porselen", "#efe9df", 0.25)], yer=(ox, ya - 0.28, 0))
    soba(x0 + 0.75, ya - 0.75)
    # Duvar saati ve kilim deseni
    bm = bmesh.new()
    M = Matrix.Translation((ort + 0.55, ya - 0.03, 2.05)) @ Matrix.Rotation(math.pi / 2, 4, "X")
    torna(bm, [(0.17, -0.03), (0.17, 0.02), (0.15, 0.025)], M, 0, 32)
    torna(bm, [(0.143, 0.026), (0.01, 0.0275)], M, 1, 32)
    for a, u in ((-0.9, 0.085), (1.0, 0.12)):
        _kutu(bm, (0.012, 0.004, u), Vector((ort + 0.55, ya - 0.060, 2.05)) + Vector((math.sin(a), 0, math.cos(a))) * u / 2, 0, Matrix.Rotation(a, 4, "Y"))
    _ekle("Duvar saati", bm, [cita, mal("Saat yüzü", "#f5f0e2", 0.6)])
    bm = bmesh.new()
    _kutu(bm, (0.02, 0.95, 0.62), (0, 0, 0), 0)
    for i in range(3):
        for k, r in enumerate((0.13, 0.09, 0.045)):
            v = [bm.verts.new((0.011 + 0.002 * k, -0.3 + 0.3 * i + a * r, b * r * 1.7)) for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1))]
            bm.faces.new(v).material_index = 1 + k
    _ekle("Kilim", bm, [mal("Kilim kırmızı", "#8f2a22", 0.98), mal("Kilim krem", "#e6d6b0", 0.98), mal("Kilim lacivert", "#22385a", 0.98), mal("Kilim sarı", "#d29a34", 0.98)], yer=(x0 + 0.012, ya - 1.75, 1.75))
    for i, (mx, my) in enumerate(masalar):
        bm = bmesh.new()                                    # sarkıt lamba
        _boru(bm, (0, 0, 2.30), (0, 0, 3.6), 0.006)
        torna(bm, [(0.03, 2.33), (0.05, 2.30), (0.19, 2.19), (0.185, 2.19), (0.045, 2.29)], None, 0, 28)
        torna(bm, [(0.01, 2.27), (0.035, 2.24), (0.035, 2.21), (0.01, 2.18)], None, 1, 16)
        _ekle(f"Lamba {i + 1}", bm, [mal("Lamba", "#2e5a50", 0.4), mal("Ampul", "#ffe2a8", 0.5, **{"Emission Color": mt.renk("#ffd796"), "Emission Strength": 12.0})], yer=(mx, my + 0.25, 0.42))


def kur(ad, masalar, sandalyeler):
    _mal.clear()
    for i, (x, y) in enumerate(masalar):
        masa(x, y, i + 1)
        masa_ustu(x, y, i + 1) if ad == "koy_kahvesi" else None
    for i, (x, y, d) in enumerate(sandalyeler):
        sandalye(x, y, math.radians(d), i + 1)
    if ad == "koy_kahvesi":
        koy_kahvesi(masalar or [(0, 0)], sandalyeler)


def _isik(ad, tur, yer, hedef, enerji, renk, boy=1.0):
    d = bpy.data.lights.new(ad, tur)
    d.energy, d.color = enerji, renk
    if tur == "AREA":
        d.size = boy
    elif tur == "POINT":
        d.shadow_soft_size = boy
    o = bpy.data.objects.new(ad, d)
    o.location = yer
    if hedef is not None:
        o.rotation_euler = (Vector(hedef) - Vector(yer)).to_track_quat("-Z", "Y").to_euler()
    mt._koleksiyon("Sahne").objects.link(o)


def kamera(ad, masalar, yerler, boy, zipla):
    xs, ys = [p[0] for p in yerler], [p[1] for p in yerler]
    ust = boy * (1.55 if zipla else 1.05)
    ic = ad == "koy_kahvesi"
    kam = mt.studyo(Vector((min(xs) - 0.6, min(ys) - 0.4, 0)), Vector((max(xs) + 0.6, max(ys) + 0.4, ust)), zemin=not ic, yon=(-0.18, -1.0, 0.20))
    hed = kam.parent
    hed.location = ((min(xs) + max(xs)) / 2, 0.1, ust * 0.47)
    kam.data.lens = 40
    u = max((max(xs) - min(xs) + 1.9) * 40 / 36, ust * 1.04 * 40 / 20.25)
    kam.location = Vector((-0.16, -1.0, 0.13)).normalized() * (u + (max(ys) - min(ys)) * 0.3)
    if ic:
        g = bpy.data.objects["Güneş"]
        g.data.energy, g.data.angle = 1.5, 0.25
        g.rotation_euler = (math.radians(50), 0, math.radians(-32))
        o = Vector((sum(xs) / len(xs), 0, 0.9))
        _isik("Ön ışık", "AREA", (o.x + 1.6, -3.4, 2.9), o, 95, (1, 0.93, 0.84), 2.2)
        _isik("Pencere ışığı", "AREA", (o.x - 0.75, 2.3, 1.75), (o.x - 0.3, 0, 0.8), 45, (0.82, 0.91, 1.0), 1.0)
        for i, (mx, my) in enumerate(masalar):
            _isik(f"Lamba ışığı {i + 1}", "POINT", (mx, my + 0.25, 2.55), None, 28, (1, 0.8, 0.55), 0.05)
