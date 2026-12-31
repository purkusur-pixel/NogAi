"""Tarif değerlerinden giyimli, iskeletli ve hareketli insan kurar. Blender'ın içinde çalışır.

Gövde, MakeHuman topluluğunun CC0 lisanslı ağından ve biçim hedeflerinden gelir (veri/insan.npz).
Yüz -Y yönüne bakar, sol taraf +X'tir, ölçü birimi metredir.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

import motor as mt

VERI = Path(__file__).resolve().parent.parent / "veri"
FPS = 30


# ------------------------------------------------------------------ gövde biçimi
def _yas_payi(yas):
    """MakeHuman yaş ölçeği: 1 bebek, 10 çocuk, 25 genç, 90 yaşlı."""
    n = [(1, "baby"), (10, "child"), (25, "young"), (90, "old")]
    yas = min(max(float(yas), 1), 90)
    for (a, x), (b, y) in zip(n, n[1:]):
        if yas <= b:
            t = (yas - a) / (b - a)
            return {x: 1 - t, y: t}


def _uclu(d):
    d = min(max(float(d), 0), 1)
    return {"min": max(0, 1 - 2 * d), "average": 1 - abs(2 * d - 1), "max": max(0, 2 * d - 1)}


def bicim(D, p):
    yer = {a: i for i, a in enumerate(D["hedef_ad"].tolist())}
    v = D["v"].astype(np.float64)
    e = p["erkeklik"]
    for c, wc in (("male", e), ("female", 1 - e)):
        for y, wy in _yas_payi(p["yas"]).items():
            if wc * wy < 1e-4:
                continue
            v += wc * wy * D["hedef"][yer[f"{c}-{y}"]] / 1000
            for m, wm in _uclu(p["kas"]).items():
                for k, wk in _uclu(p["kilo"]).items():
                    if (w := wc * wy * wm * wk) > 1e-4:
                        v += w * D["hedef"][yer[f"{c}-{y}-{m}-{k}"]] / 1000
    v = np.c_[v[:, 0], -v[:, 2], v[:, 1]] * 0.1
    g = v[:13380]
    v[:, 2] -= g[:, 2].min()
    boy = g[:, 2].max()
    o = (p["boy_cm"] / 100 / boy) if p.get("boy_cm") else 1.0
    return v * o, boy * o


# ------------------------------------------------------------------ ağ yardımcıları
class Kisi:
    def __init__(self, p):
        self.p = p
        self.D = D = dict(np.load(VERI / "insan.npz"))
        self.kemik = json.loads((VERI / "iskelet.json").read_text(encoding="utf-8"))
        self.v, self.boy = bicim(D, p)
        self.o = self.boy / 1.73                     # kumaş payı gibi uzunluklar boyla ölçeklenir
        self.A = np.zeros((len(self.v), len(self.kemik)))
        self.A[D["ag_v"], D["ag_k"]] = D["ag_w"]
        self.A /= np.maximum(self.A.sum(1, keepdims=True), 1e-6)
        self.K = {k["ad"]: (self.v[k["bas"]].mean(0), self.v[k["uc"]].mean(0)) for k in self.kemik}
        g = self.v[np.unique(D["f_l_eye"])].mean(0)
        self.bas = (self.v[:13380, 2].max() - g[2]) / 0.1155     # baş ölçeği: çocukta baş boya göre büyüktür
        self.kol = bpy.data.collections.new(p["ad"])
        bpy.context.scene.collection.children.link(self.kol)
        self.taban = 0.022 * self.o                  # ayakkabı tabanı kalınlığı
        self.nesneler = []

    def agirlik(self, bm, dl, vert, w):
        for i in np.nonzero(w > 1e-3)[0]:
            vert[dl][int(i)] = float(w[i])

    def ag(self, parca, v=None, uv=True):
        """Ana ağın bir parçasını ağırlıklarıyla birlikte bmesh yapar."""
        f, t = self.D["f_" + parca], self.D["t_" + parca]
        v = self.v if v is None else v
        bm = bmesh.new()
        dl = bm.verts.layers.deform.verify()
        no = bm.verts.layers.int.new("no")
        ul = bm.loops.layers.uv.new("UVMap") if uv else None
        esle = {}
        for i in np.unique(f):
            x = esle[int(i)] = bm.verts.new(v[i])
            x[no] = int(i)
            self.agirlik(bm, dl, x, self.A[i])
        for q, u in zip(f.tolist(), t.tolist()):
            try:
                y = bm.faces.new([esle[i] for i in q])
            except ValueError:
                continue
            y.smooth = True
            if ul:
                for l, j in zip(y.loops, u):
                    l[ul].uv = self.D["uv"][j]
        return bm

    def nesne(self, ad, bm, *mal, kalin=0.0, alt=1, kati=True):
        bm.normal_update()
        ad += self.p.get("ek", "")
        me = bpy.data.meshes.new(ad)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(ad, me)
        self.kol.objects.link(o)
        for m in mal:
            me.materials.append(m)
        for k in self.kemik:
            o.vertex_groups.new(name=k["ad"])
        a = o.modifiers.new("İskelet", "ARMATURE")
        a.object = self.isk
        o.parent = self.isk
        if kalin:
            s = o.modifiers.new("Kalınlık", "SOLIDIFY")
            s.thickness, s.offset = kalin, -1
        if alt:
            s = o.modifiers.new("Yumuşatma", "SUBSURF")
            s.levels = s.render_levels = alt
        self.nesneler.append(o)
        return o

    # -------------------------------------------------------------- iskelet
    def iskelet(self):
        a = bpy.data.armatures.new("İskelet")
        self.isk = o = bpy.data.objects.new(self.p["ad"] + " iskelet", a)
        self.kol.objects.link(o)
        o.show_in_front = True
        a.display_type = "STICK"
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        eb = a.edit_bones
        kok = eb.new("Yol")
        kok.head, kok.tail, kok.use_deform = (0, 0, 0), (0, -0.35 * self.o, 0), False
        for k in self.kemik:
            b = eb.new(k["ad"])
            b.head, b.tail = self.K[k["ad"]]
            if (b.tail - b.head).length < 1e-4:
                b.tail = b.head + Vector((0, 0, 0.02))
            b.roll = k["roll"]
        for k in self.kemik:
            eb[k["ad"]].parent = eb[k["ust"]] if k["ust"] else kok
        for y in ("Left", "Right"):
            b = eb.new(y + "FootIK")
            b.head, b.tail, b.roll = eb[y + "Foot"].head, eb[y + "Foot"].tail, eb[y + "Foot"].roll
            b.parent, b.use_deform = kok, False
            d = eb.new(y + "KneeHedef")
            d.head = eb[y + "Leg"].head + Vector((0, -1.0 * self.o, 0))
            d.tail = d.head + Vector((0, -0.1 * self.o, 0))
            d.parent, d.use_deform = kok, False
        bpy.ops.object.mode_set(mode="POSE")
        for y in ("Left", "Right"):
            bb, uy = a.bones, y + "UpLeg"
            ust, alt, hed = bb[uy], bb[y + "Leg"], bb[y + "KneeHedef"].head_local
            n = (alt.tail_local - ust.head_local).cross(hed - ust.head_local)
            e = ust.tail_local - ust.head_local
            iz = n.cross(e)
            aci = ust.x_axis.angle(iz)
            if ust.x_axis.cross(iz).angle(e) < 1:
                aci = -aci
            c = o.pose.bones[y + "Leg"].constraints.new("IK")
            c.target, c.subtarget, c.pole_target, c.pole_subtarget = o, y + "FootIK", o, y + "KneeHedef"
            c.chain_count, c.pole_angle, c.use_stretch = 2, aci, False
            c = o.pose.bones[y + "Foot"].constraints.new("COPY_ROTATION")
            c.target, c.subtarget = o, y + "FootIK"
        for b in o.pose.bones:
            b.rotation_mode = "QUATERNION"
        bpy.ops.object.mode_set(mode="OBJECT")
        self.R = {b.name: b.matrix_local.to_3x3() for b in a.bones}

    # -------------------------------------------------------------- deri, yüz
    def deri(self, gizle):
        p, D = self.p, self.D
        ten = mt.renk(p["ten"])
        m = mt.malzeme("Ten", ten, 0.52, **{"Subsurface Weight": 0.12, "Subsurface Scale": 0.02, "Specular IOR Level": 0.35})
        for g in m.node_tree.nodes:
            if g.type == "BSDF_PRINCIPLED":
                g.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
                r = m.node_tree.nodes.new("ShaderNodeVertexColor")
                r.layer_name = "Renk"
                m.node_tree.links.new(r.outputs["Color"], g.inputs["Base Color"])
        bm = self.ag("body")
        no = bm.verts.layers.int["no"]
        rl = bm.loops.layers.float_color.new("Renk")
        ten = np.array(ten[:3])
        dudak = ten * (0.80, 0.46, 0.46)
        goz = [self.v[np.unique(D[f"f_{y}_eye"])].mean(0) for y in "lr"]
        s = self.bas
        for f in bm.faces:
            for l in f.loops:
                i, q = l.vert[no], np.array(l.vert.co)
                r = ten + (dudak - ten) * min(1.0, float(D["dudak"][i]) * 1.8)
                for g, x in zip(goz, (1, -1)):           # yanaklara hafif kan rengi
                    d = np.linalg.norm((q - g - np.array([0.012 * x, 0, -0.038]) * s) * (1, 0.6, 1)) / (0.028 * s)
                    r = r * (1 - 0.14 * math.exp(-d * d) * np.array([0.1, 1, 1]))
                l[rl] = (*np.clip(r, 0, 1), 1)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(gizle(x[no], x.co) for x in f.verts)], context="FACES")
        self.nesne("Gövde", bm, m)

        # Gözler: iris ve gözbebeği ayrı malzemeli yüzlerdir, her programa aynen aktarılır
        ak = mt.malzeme("Göz akı", (0.80, 0.78, 0.75, 1), 0.12)
        ir = mt.malzeme("İris", mt.renk(p["goz"]), 0.10)
        beb = mt.malzeme("Gözbebeği", (0.004, 0.004, 0.004, 1), 0.05)
        kafa = next(i for i, k in enumerate(self.kemik) if k["ad"] == "Head")
        bm = bmesh.new()
        dl = bm.verts.layers.deform.verify()
        for y, g in zip("lr", goz):
            u = self.v[np.unique(D[f"f_{y}_eye"])]
            r = (u[:, 0].max() - u[:, 0].min()) / 2
            acilar = [0, 5, 10, 11.5, 17, 24, 26, 40, 60, 80, 100, 125, 150, 180]
            halka = []
            for a in acilar:
                c, h = math.cos(math.radians(a)), math.sin(math.radians(a))
                n = 1 if a in (0, 180) else 24
                halka.append([bm.verts.new(g + r * np.array([h * math.cos(j * math.tau / 24), -c, h * math.sin(j * math.tau / 24)])) for j in range(n)])
            for i, (a, b) in enumerate(zip(halka, halka[1:])):
                for j in range(24):
                    k = (j + 1) % 24
                    q = [a[0], b[j], b[k]] if len(a) == 1 else [a[j], b[0], a[k]] if len(b) == 1 else [a[j], b[j], b[k], a[k]]
                    f = bm.faces.new(q)
                    f.smooth, f.material_index = True, 2 if acilar[i + 1] <= 11.5 else 1 if acilar[i + 1] <= 26 else 0
        for x in bm.verts:
            x[dl][kafa] = 1.0
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self.nesne("Gözler", bm, ak, ir, beb, alt=0)
        sac = mt.renk(p["sac_rengi"])
        kil = mt.malzeme("Kaş ve kirpik", tuple(c * 0.55 for c in sac[:3]) + (1,), 0.8)
        self.nesne("Kirpikler", self.ag("kirpik"), kil, alt=0)

        bm = bmesh.new()
        dl = bm.verts.layers.deform.verify()
        kalin = (0.0036 if p["erkeklik"] > 0.5 else 0.0024) * s
        for g, x in zip(goz, (1, -1)):
            on = []
            for i in range(11):
                t = i / 10
                yx = g[0] + x * (-0.0135 + 0.036 * t) * s
                yz = g[2] + (0.0185 + 0.0065 * math.sin(math.pi * min(1, t * 1.05) * 0.72)) * s
                h = kalin * (0.75 + 0.5 * math.sin(math.pi * min(1, t + 0.15))) * (1 - max(0, t - 0.6) * 1.9)
                sut = []
                for dz in (h, 0, -h):
                    c = self.agac.ray_cast(Vector((yx, g[1] - 0.2, yz + dz)), Vector((0, 1, 0)))[0]
                    c = c or Vector((yx, g[1] - 0.02 * s, yz + dz))
                    w = bm.verts.new(c + Vector((0, (-0.0016 if dz == 0 else -0.0002) * s, 0)))
                    w[dl][kafa] = 1.0
                    sut.append(w)
                if on:
                    for a, b in ((0, 1), (1, 2)):
                        bm.faces.new([on[a], on[b], sut[b], sut[a]]).smooth = True
                on = sut
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self.nesne("Kaşlar", bm, kil)

    def sac(self):
        p, s = self.p, self.bas
        if p["sac"] == "kel":
            return
        m = mt.malzeme("Saç", mt.renk(p["sac_rengi"]), 0.6, **{"Specular IOR Level": 0.3})
        nt = m.node_tree                                          # tel tel görünüm: uzamış gürültüden kabartma
        kn, bo, gu, ka = (nt.nodes.new("ShaderNode" + a) for a in ("TexCoord", "Mapping", "TexNoise", "Bump"))
        bo.inputs["Scale"].default_value = (260 / s, 26 / s, 40 / s)
        gu.inputs["Scale"].default_value, gu.inputs["Detail"].default_value = 1.0, 3.0
        ka.inputs["Strength"].default_value, ka.inputs["Distance"].default_value = 0.7, 0.004 * s
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        for a, c in ((kn.outputs["Object"], bo.inputs["Vector"]), (bo.outputs["Vector"], gu.inputs["Vector"]), (gu.outputs[0], ka.inputs["Height"]), (ka.outputs["Normal"], b.inputs["Normal"])):
            nt.links.new(a, c)
        kafa = next(i for i, k in enumerate(self.kemik) if k["ad"] == "Head")
        g = self.v[np.unique(self.D["f_l_eye"])].mean(0)
        c = np.array([0, g[1] + 0.085 * s, g[2] + 0.02 * s])      # kafanın ortası
        tepe = self.v[:13380, 2].max()

        def cizgi(q):
            """Saç çizgisinin üstünde kalma payı (m); eksi ise saçsız deri."""
            on = (c[1] - q[1]) / (0.1 * s)                        # 1 alın, -1 ense
            sinir = float(np.interp(on, (-1.0, -0.15, 0.32, 0.62), (-0.075, -0.004, -0.004, 0.054)))
            sakak = max(0.0, abs(q[0]) / (0.07 * s) - 0.55) * 0.02 if on > 0.3 else 0
            return q[2] - g[2] - (sinir - sakak) * s
        bm = self.ag("body")
        no = bm.verts.layers.int["no"]
        kul = {i for i in range(13380) if abs(self.v[i][0]) > 0.0735 * s and abs(self.v[i][2] - g[2] + 0.014 * s) < 0.036 * s}
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if any(self.A[x[no]][kafa] < 0.3 or cizgi(x.co) < 0 or x[no] in kul for x in f.verts)], context="FACES")
        # En büyük bağlı parçayı bırak (göz çukuru gibi iç yüzeyler gitsin)
        kalan, grup = set(bm.faces), []
        while kalan:
            y = [kalan.pop()]
            for f in y:
                for e in f.edges:
                    for h in e.link_faces:
                        if h in kalan:
                            kalan.discard(h)
                            y.append(h)
            grup.append(y)
        grup.sort(key=len)
        bmesh.ops.delete(bm, geom=[f for y in grup[:-1] for f in y], context="FACES")
        for _ in range(12):                                       # saç çizgisindeki basamakları gider
            yeni = {}
            for x in bm.verts:
                k = [e.other_vert(x).co for e in x.link_edges if e.is_boundary]
                if len(k) == 2:
                    yeni[x] = x.co * 0.5 + (k[0] + k[1]) * 0.25
            for x, q in yeni.items():
                x.co = q
        bm.normal_update()
        kisa = p["sac"] == "kisa"
        for x in bm.verts:
            q = x.co
            d = min(1.0, max(0.0, cizgi(q)) / (0.03 * s))
            tel = noise.noise(Vector((q.x * 90, q.y * 22, q.z * 22)) / s) * 0.5 + noise.noise(Vector((q.x * 220, q.y * 40, q.z * 40)) / s) * 0.25
            us = max(0.0, (q.z - g[2]) / (tepe - g[2]))
            us = us * us * (3 - 2 * us)
            kab = 0.003 * s if p.get("sapka") else (0.0025 + (0.019 if kisa else 0.012) * d * (0.12 + 0.88 * us)) * s
            x.co = q + x.normal * (kab + tel * 0.006 * s * d * (0 if p.get("sapka") else 1))
        self.nesne("Saç", bm, m, kalin=0.004 * s, alt=2)
        if p["sac"] == "uzun":
            # Şakaktan enseye dolanan, omuza inen saç perdesi; yüzü kapatmaz, sırta girmez
            sb = bmesh.new()
            sb.from_mesh(self.nesneler[-1].data)
            kep = BVHTree.FromBMesh(sb)
            sb.free()
            boyun, om = self.K["Neck"][0][2], self.o
            bm = bmesh.new()
            dl = bm.verts.layers.deform.verify()
            n, kat = 56, 16
            yonler = [Vector((math.sin(a), math.cos(a), 0)) for a in (math.radians(-112 + 224 * i / n) for i in range(n + 1))]   # orta sütun ense
            zz = np.zeros((n + 1, kat + 1))
            rr = np.zeros((n + 1, kat + 1))
            for i, yon in enumerate(yonler):
                ust = g[2] + 0.058 * s
                uc = boyun + (0.022 - 0.085 * max(0, yon.y) ** 0.7) * om + 0.005 * s * math.sin(i * 2.4)
                for j in range(kat + 1):
                    zz[i, j] = z = ust + (uc - ust) * j / kat
                    m0 = Vector((0, c[1], z))
                    v = [a.ray_cast(m0 + yon * 0.4 * s, -yon)[0] for a in (kep, self.agac)]
                    rr[i, j] = max([(q - m0).length for q in v if q is not None and (q - m0).length < 0.16 * s] or [0.05 * s])
            rr = np.max([np.roll(np.pad(rr, ((2, 2), (0, 0)), "edge"), a, 0)[2:-2] for a in (-1, 0, 1)], 0)      # kulak delip çıkmasın
            onceki = None
            for i, yon in enumerate(yonler):
                sut, r_on = [], 0
                for j in range(kat + 1):
                    t = j / kat
                    pay = -0.004 + 0.010 * min(1, t / 0.2)          # üst kenar saçın içinde başlar
                    r_on = max(min(rr[i, j] + pay * s, r_on * 1.03 + (1 if j < 4 else 0)), r_on * 0.985)
                    dalga = 0.0035 * s * math.sin(i * 1.25 + 2.2 * t) * min(1, t * 2)
                    w = bm.verts.new(Vector((0, c[1], zz[i, j])) + yon * (r_on + dalga))
                    w[dl][kafa] = 1.0
                    sut.append(w)
                if onceki:
                    for x, y in zip(range(kat), range(1, kat + 1)):
                        bm.faces.new([onceki[x], onceki[y], sut[y], sut[x]]).smooth = True
                onceki = sut
            for _ in range(2):
                bmesh.ops.smooth_vert(bm, verts=bm.verts[:], factor=0.4, use_axis_x=True, use_axis_y=True, use_axis_z=False)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            self.nesne("Uzun saç", bm, m, kalin=0.007 * s, alt=2)
        elif p["sac"] == "topuz":
            bm = bmesh.new()
            bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=0.036 * s)
            dl = bm.verts.layers.deform.verify()
            for x in bm.verts:
                x.co *= 1 + 0.12 * noise.noise(x.co * 60 / s)
                x.co += Vector((0, c[1] + 0.105 * s, g[2] + 0.055 * s))
                x[dl][kafa] = 1.0
            for f in bm.faces:
                f.smooth = True
            self.nesne("Topuz", bm, m)

    # -------------------------------------------------------------- giysi
    def _kumas(self, bm, pay, yumusat, tekrar=3):
        """Yüzeyi vücuttan 'pay' kadar açar, kas ayrıntısını yumuşatır."""
        for _ in range(tekrar):
            bmesh.ops.smooth_vert(bm, verts=[x for x in bm.verts if not x.is_boundary], factor=yumusat, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        bm.normal_update()
        yeni = {x: x.co + x.normal * pay(x.co) for x in bm.verts}
        for x, c in yeni.items():
            x.co = c

    def _kes(self, bm, nokta, yon, secim=None):
        """Düzlemin 'yon' tarafında kalanı atar; secim verilirse yalnızca o yüzlerde."""
        yuz = [f for f in bm.faces if secim is None or secim(f.calc_center_median())]
        geo = {*yuz, *(e for f in yuz for e in f.edges), *(x for f in yuz for x in f.verts)}
        bmesh.ops.bisect_plane(bm, geom=list(geo), plane_co=nokta, plane_no=yon, clear_outer=True)

    def giysi(self):
        p, s, K = self.p, self.o, self.K
        bm = self.ag("body", uv=False)
        self.agac = BVHTree.FromBMesh(bm)
        bm.free()
        bel = K["Spine"][0][2] + 0.035 * s
        kasik = K["LeftUpLeg"][0][2]
        icte = p["alt"] == "etek"                    # üst giysi eteğin içine girer
        etek_ucu = bel - 0.045 * s if icte else kasik + 0.015 * s
        omuz, dirsek, bilek = (Vector(K["LeftArm"][0]), Vector(K["LeftForeArm"][0]), Vector(K["LeftForeArm"][1]))
        diz, ayak = K["LeftLeg"][0][2], K["LeftFoot"][0][2]
        self.sinir = {}

        # Üst
        bm = self.ag("tights")
        self._kes(bm, (0, 0, etek_ucu), (0, 0, -1), lambda c: c.z < etek_ucu + 0.2 * s and abs(c.x) < 0.3 * s)
        uz = p["ust"]
        kol_t = {"kolsuz": None, "tisort": omuz.lerp(dirsek, 0.72), "uzun_kollu": dirsek.lerp(bilek, 0.97)}[uz]
        yon = (dirsek - omuz).normalized() if uz != "uzun_kollu" else (bilek - dirsek).normalized()
        if kol_t is None:
            kol_t, yon = omuz + Vector((0.012 * s, 0, 0)), Vector((1, 0, -0.15)).normalized()
        for x in (1, -1):
            self._kes(bm, (kol_t.x * x, kol_t.y, kol_t.z), (yon.x * x, yon.y, yon.z), lambda c, x=x: c.x * x > abs(omuz.x) * 0.8 + max(0, omuz.z - c.z) * 0.6)
        boyun = Vector(K["Neck"][0])
        self._kes(bm, boyun + Vector((0, 0, 0.018 * s)), Vector((0, -0.45, 1)).normalized(), lambda c: abs(c.x) < 0.12 * s and c.z > boyun.z - 0.1 * s)
        self.kol_kes = (kol_t.copy(), yon.copy())
        bol = 0.002 if icte else 0.016 if p["erkeklik"] > 0.5 else 0.011

        def pay(c):
            kolda = max(0.0, min(1.0, (abs(c.x) - omuz.x) / (0.12 * s)))
            alt = max(0.0, min(1.0, (omuz.z - c.z) / (0.45 * s)))
            yaka = max(0.0, min(1.0, (boyun.z + 0.02 * s - c.z) / (0.09 * s)))
            d = (0.004 + yaka * 0.004 + bol * alt) * (1 - kolda) + (0.014 if uz == "tisort" else 0.009) * kolda
            kirisik = noise.noise(Vector((c.x * 7, c.y * 7, c.z * 16)) / s) * 0.005 * alt * (1 - kolda) + noise.noise(c * 24 / s) * 0.0025 * yaka
            return (d + kirisik) * s
        self._kumas(bm, pay, 0.5, 5)
        self.nesne("Üst giysi", bm, mt.malzeme("Üst kumaş", mt.renk(p["ust_renk"]), 0.88, **{"Sheen Weight": 0.15}), kalin=0.003 * s)

        # Alt
        kisa = p["alt"] in ("sort", "etek")
        paca = diz + 0.045 * s if p["alt"] == "sort" else kasik - 0.12 * s if kisa else ayak - 0.012 * s
        self.sinir["paca"] = paca
        bm = self.ag("tights")
        self._kes(bm, (0, 0, bel), (0, 0, 1), None)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.calc_center_median().x) > 0.3 * s and f.calc_center_median().z > kasik], context="FACES")
        self._kes(bm, (0, 0, paca), (0, 0, -1))

        def pay(c):
            t = max(0.0, min(1.0, (kasik - c.z) / (kasik - ayak)))
            bacak = 0.006 + 0.013 * min(1, t * 2.2)
            kirisik = noise.noise(Vector((c.x * 9, c.y * 9, c.z * 20)) / s) * 0.005 * min(1, t * 3)
            if t > 0.8:
                kirisik += math.sin((t - 0.8) * 95 + c.x * 20) * 0.0022
            return ((0.004 if t == 0 else bacak) + kirisik) * s
        self._kumas(bm, pay, 0.5, 5)
        kumas = mt.malzeme("Alt kumaş", mt.renk(p["alt_renk"]), 0.9, **{"Sheen Weight": 0.1})
        self.nesne("Alt giysi", bm, kumas, kalin=0.003 * s)
        if p["alt"] == "etek":
            bm = self.ag("skirt")
            uc = diz - 0.03 * s
            self._kes(bm, (0, 0, bel + 0.01 * s), (0, 0, 1))
            self._kes(bm, (0, 0, uc), (0, 0, -1))
            bm.normal_update()
            for x in bm.verts:
                t = max(0.0, (kasik - x.co.z) / (kasik - uc))
                x.co += x.normal * (0.013 + 0.02 * t + 0.010 * t * math.sin(math.atan2(x.co.y, x.co.x) * 14)) * s
                bw = max(0.0, min(1.0, (x.co.z - kasik) / (bel - kasik)))       # bele oturt
                e, en = self.agac.find_nearest(x.co)[:2]
                x.co = x.co.lerp(e + en * 0.013 * s, bw * bw * (3 - 2 * bw))
            self.nesne("Etek", bm, kumas, kalin=0.003 * s)

        # Ayakkabı
        bilek_z = ayak + 0.028 * s
        self.sinir["ayak"] = bilek_z
        kb = {k["ad"]: i for i, k in enumerate(self.kemik)}
        ust_m = mt.malzeme("Ayakkabı", mt.renk(p["ayakkabi_renk"]), 0.55)
        tab_m = mt.malzeme("Ayakkabı tabanı", mt.renk("#e8e6e1"), 0.7)
        self.ayak_sinir = {}
        for y, x in (("Left", 1), ("Right", -1)):
            bm = self.ag("tights")
            self._kes(bm, (0, 0, bilek_z), (0, 0, 1))
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().x * x < 0], context="FACES")
            nk = np.array([q.co[:] for q in bm.verts])
            if len(nk) < 20:
                raise RuntimeError("Ayak ağı bulunamadı.")
            for _ in range(4):
                bmesh.ops.smooth_vert(bm, verts=[q for q in bm.verts if not q.is_boundary], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
            bm.normal_update()
            uc_y = nk[:, 1].min()
            top_y = K[y + "ToeBase"][0][1]
            for q in bm.verts:
                on = max(0.0, min(1.0, (top_y - q.co.y) / max(1e-6, top_y - uc_y)))
                q.co += q.normal * (0.007 + 0.004 * on) * s
                q.co.z = max(q.co.z + 0.006 * s * on, 0.001 * s)
            self.nesne(f"Ayakkabı {'sol' if x > 0 else 'sağ'}", bm, ust_m, kalin=0.004 * s)
            # Taban: ayağın dış çizgisi, aşağı uzatılmış
            from mathutils.geometry import convex_hull_2d
            nk = [Vector((q[0], q[1])) for q in np.array([q.co[:] for q in self.nesneler[-1].data.vertices]) if q[2] < 0.045 * s]
            h = [nk[i] for i in convex_hull_2d(nk)]
            o = sum(h, Vector((0, 0))) / len(h)
            uz_t = sum((a - b).length for a, b in zip(h, h[1:] + h[:1]))
            c, n = [], 40
            for i in range(n):                         # çevreyi eşit aralıkla örnekle
                hed, t = uz_t * i / n, 0.0
                for a, b in zip(h, h[1:] + h[:1]):
                    d = (b - a).length
                    if t + d >= hed:
                        c.append(a.lerp(b, (hed - t) / d if d else 0))
                        break
                    t += d
            for _ in range(2):
                c = [(c[i - 1] + c[i] * 2 + c[(i + 1) % n]) / 4 for i in range(n)]
            arka, on = max(q.y for q in c), min(q.y for q in c)
            bm = bmesh.new()
            dl = bm.verts.layers.deform.verify()
            kat = []
            for z, k in ((0.012, 1.0), (0.010, 1.025), (-0.018, 1.025), (-0.022, 1.0)):
                kt = []
                for q in c:
                    r = o + (q - o) * k
                    burun = max(0.0, (top_y - 0.03 * s - r.y) / max(1e-6, top_y - on)) ** 2 * 0.012 if z < 0 else 0
                    w = bm.verts.new((r.x, r.y, (z + burun) * s))
                    t = max(0.0, min(1.0, (top_y + 0.012 * s - r.y) / (0.024 * s)))
                    w[dl][kb[y + "ToeBase"]], w[dl][kb[y + "Foot"]] = t, 1 - t
                    kt.append(w)
                kat.append(kt)
            for a, b in zip(kat, kat[1:]):
                for i in range(n):
                    bm.faces.new([a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]])
            for q in (kat[0], kat[-1]):                # kapaklar: karşılıklı noktalar arası şeritler
                for i in range(n // 2 - 1):
                    bm.faces.new([q[i], q[i + 1], q[n - 2 - i], q[n - 1 - i]])
            for f in bm.faces:
                f.smooth = True
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            self.nesne(f"Taban {'sol' if x > 0 else 'sağ'}", bm, tab_m)
            self.ayak_sinir[y] = (arka - 0.012 * s, top_y)

    def gizli(self):
        """Giysinin altında kalan deri yüzleri modele hiç konmaz."""
        K, s = self.K, self.o
        kn, yon = self.kol_kes
        bel, boyun = K["Spine"][0][2], K["Neck"][0][2]
        kk = {i for i, k in enumerate(self.kemik) if any(a in k["ad"] for a in ("Arm", "Hand"))}
        kol = self.A[:, sorted(kk)].sum(1)
        kol_x = K["LeftArm"][0][0]

        def f(i, c):
            if c.z < self.sinir["ayak"] - 0.03 * s:
                return True
            if kol[i] > 0.5 and abs(c.x) > kol_x * 0.85:
                d = Vector((abs(c.x), c.y, c.z)) - kn
                return d.dot(yon) < -0.03 * s
            if c.z > bel:
                return abs(c.x) > 0.08 * s or c.z < boyun - (0.065 if c.y < K["Neck"][0][1] else 0.01) * s
            return c.z > self.sinir["paca"] + 0.03 * s
        return f

    # -------------------------------------------------------------- hareket
    def _don(self, b, D):
        """D: duruş eksenlerinde (dünya) dönme; kemiğin kendi eksenine çevrilir."""
        R = self.R[b.name]
        return (R.transposed() @ D @ R).to_quaternion()

    def el_eksen(self, y):
        """Duruştaki el: parmak yönü, avuç yönü, serçeden işarete doğru en."""
        K = self.K
        el = Vector(K[y + "HandMiddle1"][0]) - Vector(K[y + "Hand"][0])
        en = Vector(K[y + "HandIndex1"][0]) - Vector(K[y + "HandPinky1"][0])
        avuc = el.cross(en).normalized()
        return el, -avuc if avuc.z > 0 else avuc, en.normalized()

    def parmak(self, kat):
        """Parmakları büker: 1 gevşek, 2 yumruğa yakın."""
        for y, g0 in kat.items():
            el, avuc, eks = self.el_eksen(y)
            isaret = 1 if (Matrix.Rotation(0.3, 3, eks) @ el).dot(avuc) > el.dot(avuc) else -1
            for ad, g in (("Index", 16), ("Middle", 20), ("Ring", 23), ("Pinky", 26)):
                for j in (1, 2, 3):
                    b = self.isk.pose.bones[f"{y}Hand{ad}{j}"]
                    b.rotation_quaternion = self._don(b, Matrix.Rotation(math.radians(isaret * g * g0 * (0.8 if j == 1 else 1.1)), 3, eks))

    def aksesuar(self):
        """Bıyık, kasket ve yelek."""
        p, s = self.p, self.bas
        kafa = next(i for i, k in enumerate(self.kemik) if k["ad"] == "Head")
        goz = self.v[np.unique(self.D["f_l_eye"])].mean(0)
        if p.get("biyik"):
            dd = self.D["dudak"][:13380]
            ag = self.v[:13380][dd > 0.35]
            z0, bm = ag[:, 2].max() + 0.004 * s, bmesh.new()
            dl = bm.verts.layers.deform.verify()
            onceki = None
            for i in range(25):
                t = i / 12 - 1
                yx, yz = 0.031 * t * s, z0 + (0.003 - 0.009 * abs(t) ** 1.6) * s
                h = 0.0058 * (1 - abs(t) ** 3) ** 0.6 * (1 - 0.35 * math.exp(-(t * 7) ** 2)) * s + 0.0004
                sut = []
                for dz, kab in ((h, 0.0), (h * 0.5, 0.0045), (-h * 0.5, 0.0055), (-h, 0.001)):
                    q = Vector((yx, goz[1] - 0.2 * s, yz + dz))
                    c = self.agac.ray_cast(q, Vector((0, 1, 0)))[0] or Vector((yx, goz[1], yz + dz))
                    w = bm.verts.new(c + Vector((0, -kab * s * (1 - abs(t) ** 4) - 0.0004, 0)))
                    w[dl][kafa] = 1.0
                    sut.append(w)
                if onceki:
                    for a in range(3):
                        bm.faces.new([onceki[a], onceki[a + 1], sut[a + 1], sut[a]]).smooth = True
                onceki = sut
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            self.nesne("Bıyık", bm, mt.malzeme("Bıyık", tuple(c * 0.7 for c in mt.renk(p["sac_rengi"])[:3]) + (1,), 0.8))
        if p.get("sapka") == "kasket":
            m = mt.malzeme("Kasket", mt.renk(p.get("sapka_renk") or "#5a5148"), 0.9)
            c = Vector((0, goz[1] + 0.085 * s, goz[2] + 0.052 * s))
            bm = bmesh.new()
            dl = bm.verts.layers.deform.verify()
            halka = []
            for z, k, on in ((0.0, 1.0, 0), (0.012, 1.03, 0), (0.034, 1.13, 0.006), (0.052, 1.14, 0.010), (0.068, 1.0, 0.010), (0.078, 0.6, 0.006), (0.080, 0.25, 0.003)):
                kt = []
                for i in range(40):
                    a = math.tau * i / 40
                    yon = Vector((math.sin(a), -math.cos(a), 0))
                    q = self.agac.ray_cast(c + yon * 0.4 * s, -yon)[0]
                    r0 = ((q - c).length if q else 0.09 * s) + 0.011 * s
                    w = bm.verts.new(c + yon * r0 * k + Vector((0, -on * s, (z - 0.010 * math.cos(a)) * s)))
                    w[dl][kafa] = 1.0
                    kt.append(w)
                halka.append(kt)
            for a, b in zip(halka, halka[1:]):
                for i in range(40):
                    bm.faces.new([a[i], a[(i + 1) % 40], b[(i + 1) % 40], b[i]]).smooth = True
            bm.faces.new(halka[-1]).smooth = True
            on = [halka[0][i % 40] for i in range(-8, 9)]
            dis = []
            for i, x in enumerate(on):
                t = i / 8 - 1
                w = bm.verts.new(x.co + Vector((t * 0.004, -0.052 * (1 - abs(t) ** 2.4), -0.016 * (1 - t * t))) * s)
                w[dl][kafa] = 1.0
                dis.append(w)
            for i in range(16):
                bm.faces.new([on[i], dis[i], dis[i + 1], on[i + 1]]).smooth = True
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            self.nesne("Kasket", bm, m, kalin=0.004 * s)
        if p.get("yelek"):
            o, K = self.o, self.K
            bm = self.ag("tights")
            alt = K["Spine"][0][2] - 0.02 * o
            self._kes(bm, (0, 0, alt), (0, 0, -1), lambda c: abs(c.x) < 0.3 * o and c.z < alt + 0.2 * o)
            om, dr = Vector(K["LeftArm"][0]), Vector(K["LeftForeArm"][0])
            for x in (1, -1):
                self._kes(bm, (om.x * x * 0.80, om.y, om.z), (x, 0, -0.22), lambda c, x=x: c.x * x > om.x * 0.6 + max(0, om.z - c.z) * 0.6)
            boy = Vector(K["Neck"][0])
            self._kes(bm, boy - Vector((0, 0, 0.012 * o)), (0, -0.3, 1), lambda c: abs(c.x) < 0.13 * o and c.z > boy.z - 0.1 * o)
            gog = om.z - 0.20 * o
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if (q := f.calc_center_median()).y < om.y - 0.02 * o and abs(q.x) < (0.012 + max(0, q.z - gog) * 0.38) * o], context="FACES")
            self._kumas(bm, lambda c: 0.0155 * o + 0.012 * o * max(0, min(1, (om.z - c.z) / (0.45 * o))), 0.5, 5)
            for _ in range(8):
                yeni = {}
                for x in bm.verts:
                    k = [e.other_vert(x).co for e in x.link_edges if e.is_boundary]
                    if len(k) == 2:
                        yeni[x] = x.co * 0.5 + (k[0] + k[1]) * 0.25
                for x, q in yeni.items():
                    x.co = q
            self.nesne("Yelek", bm, mt.malzeme("Yelek kumaşı", mt.renk(p.get("yelek_renk") or "#3b352f"), 0.92), kalin=0.004 * o)

    def hareket(self):
        p, s, K = self.p, self.o, self.K
        tur = p["hareket"]
        pb = self.isk.pose.bones
        X, Y, Z = (Matrix.Rotation, "X", "Y", "Z")[1:]
        rot = lambda a, e: Matrix.Rotation(math.radians(a), 3, e)
        kalca = Vector(K["LeftUpLeg"][0])
        bacak = (Vector(K["LeftLeg"][0]) - kalca).length + (Vector(K["LeftFoot"][0]) - Vector(K["LeftLeg"][0])).length
        kos, dur = tur == "kos", tur == "dur"
        hiz = 0.0 if dur else float(p["hiz"] or (3.0 if kos else 1.3) * math.sqrt(bacak / 0.85))
        fr = hiz / math.sqrt(9.81 * bacak)
        # Adım süresi hıza ve bacak boyuna göre; insanlarda doğal tempoya yakın bir bağıntı
        T = 4.0 if dur else (0.72 if kos else 1.10 * (0.42 / max(0.12, fr)) ** 0.42) * math.sqrt(bacak / 0.85)
        N = max(16, 2 * round(T * FPS / 2))
        T = N / FPS
        d = 1.0 if dur else 0.36 if kos else 0.62
        L = hiz * T * d                                # ayağın yerdeyken gövdeye göre aldığı yol
        guc = min(1.6, max(0.35, fr / 0.45)) if not kos else 1.0
        self.bilgi = {"hiz_m_s": round(hiz, 2), "adim_uzunlugu_m": round(hiz * T / 2, 2), "dongu_kare": N, "dongu_s": round(T, 2)}

        bilek = {y: Vector(K[y + "Foot"][0]) for y in ("Left", "Right")}
        # Duruş ağında ayaklar açıktır; yürürken orta çizgiye yaklaşır
        ara = (0.105 if dur else 0.045 if kos else 0.062) * s * (1 + 0.5 * max(0, p["kilo"] - 0.5))
        iceri = {y: (ara - abs(bilek[y].x)) * x for y, x in (("Left", 1), ("Right", -1))}
        for y in iceri:
            b = pb[y + "KneeHedef"]
            b.location = self.R[b.name].transposed() @ Vector((iceri[y] * 0.75, 0, 0))
        ip = lambda t: t * t * (3 - 2 * t)
        vur, kalk = (-6, 48) if kos else (-19 * min(1.15, guc), 42 * min(1.1, guc))   # + parmak ucu aşağı

        on_pay = [0.5]                                 # adımın ne kadarı gövdenin önünde

        Kz = K["LeftToeBase"][0][2]

        def basma(y, u):
            """Yerdeki ayak: topuk, düz taban, parmak ucu. (bilek kayması, ayak açısı, parmak açısı)"""
            arka, top = self.ayak_sinir[y]
            a = bilek[y]
            if u < 0.16:
                w, piv = vur * (1 - ip(u / 0.16)), arka
            elif u < 0.5:
                w, piv = 0.0, arka
            else:
                w, piv = kalk * ((u - 0.5) / 0.5) ** 1.7, top
            pz = Kz if piv == top else -self.taban      # parmak ucunda parmak eklemi, topukta tabanın arka kenarı sabit
            r = rot(w, X) @ Vector((0, a.y - piv, a.z - pz))
            kay = Vector((0, piv + r.y - a.y - L * on_pay[0] + L * u, r.z + pz - a.z))
            kay.x = iceri[y]
            return kay, w, (-w if w > 0 else 0.0)

        def ayak(y, f):
            f %= 1.0
            if dur:
                return Vector((iceri[y], 0, 0)), 0.0, 0.0
            if f < d:
                return basma(y, f / d)
            t = (f - d) / (1 - d)
            (k0, a0, t0), (k1, a1, _) = basma(y, 1.0), basma(y, 0.0)
            e = 0.02
            h = (1 - d) / d
            v0 = (k0 - basma(y, 1 - e)[0]) / e * h
            v1 = (basma(y, e)[0] - k1) / e * h
            k = k0 * (2 * t ** 3 - 3 * t * t + 1) + v0 * (t ** 3 - 2 * t * t + t) + k1 * (3 * t * t - 2 * t ** 3) + v1 * (t ** 3 - t * t)
            k.z = k0.z * (1 - ip(min(1, t * 1.25))) + k1.z * ip(t) + ((0.16 if kos else 0.018 * guc) * math.sin(math.pi * t) + 0.016 * math.sin(math.pi * min(1, t / 0.55)) ** 0.8) * s
            a = a0 + (a1 - a0) * ip(min(1, t * 1.15))
            return k, a, t0 * (1 - ip(min(1, t * 2.5)))

        # Kalça yüksekliği: basan bacak hiçbir karede boyundan uzun açılmasın
        zip_ = (0.035 if kos else 0.017 * guc) * s

        def kalca_yer(f):
            if dur:
                return Vector((0.006 * s * math.sin(math.tau * f), 0, -0.004 * s))
            orta = d / 2
            z = zip_ * math.cos(2 * math.tau * (f - orta)) * (-1 if kos else 1)
            return Vector((0.016 * s * math.cos(math.tau * (f - orta)) * (0.4 if kos else 1), 0, z))
        def dusus():
            """Basan bacağın her karede yetişmesi için kalçanın inmesi gereken miktar."""
            en = 0.0
            for i in range(N):
                for y, o in (("Left", 0), ("Right", 0.5)):
                    f = (i / N + o) % 1
                    if f < d:
                        h, b = Vector(K[y + "UpLeg"][0]) + kalca_yer(i / N), bilek[y] + ayak(y, f)[0]
                        yatay = (h.x - b.x) ** 2 + (h.y - b.y) ** 2
                        en = max(en, h.z - b.z - math.sqrt(max(1e-6, (0.993 * bacak) ** 2 - yatay)))
            return en
        dus = 0.0
        if not dur:                                    # gövde en dik kalacak biçimde adımı öne ve arkaya paylaştır
            dene = []
            for i in range(30, 61, 2):
                on_pay[0] = i / 100
                dene.append((dusus(), i / 100))
            dus, on_pay[0] = min(dene)
            dus += 0.012 * s if kos else 0
            self.bilgi["kalca_inisi_cm"] = round(dus * 100, 1)

        # Kolları A duruşundan yana indir
        kol = {}
        for y, x in (("Left", 1), ("Right", -1)):
            e = Vector(K[y + "ForeArm"][0]) - Vector(K[y + "Arm"][0])
            ac = math.degrees(math.atan2(e.x * x, -e.z))
            H = rot(x * (ac - (9 + 5 * p["kilo"])), Y)
            e2 = H @ (Vector(K[y + "ForeArm"][1]) - Vector(K[y + "ForeArm"][0]))
            kol[y] = (H, x, math.degrees(math.atan2(-e2.y, -e2.z)))

        def anahtar(b, kare, q=None, yer=None):
            if q is not None:
                if b.name in son and son[b.name].dot(q) < 0:
                    q = -q
                son[b.name] = q.copy()
                b.rotation_quaternion = q
                b.keyframe_insert("rotation_quaternion", frame=kare, group=b.name)
            if yer is not None:
                b.location = self.R[b.name].transposed() @ yer
                b.keyframe_insert("location", frame=kare, group=b.name)
        son = {}
        for i in range(N + 1):
            f, kare = i / N, i + 1
            c, c2 = math.cos(math.tau * f), math.cos(2 * math.tau * (f - d / 2))
            for y, o in (("Left", 0), ("Right", 0.5)):
                k, a, t = ayak(y, f + o)
                anahtar(pb[y + "FootIK"], kare, self._don(pb[y + "FootIK"], rot(a, X)), k)
                anahtar(pb[y + "ToeBase"], kare, self._don(pb[y + "ToeBase"], rot(t, X)))
            if i % 2:
                continue                                # gövde ve kollar iki karede bir: elle düzenlemesi kolay olsun
            if dur:
                n = math.sin(math.tau * f)
                anahtar(pb["Hips"], kare, self._don(pb["Hips"], rot(n * 0.5, Y)), kalca_yer(f))
                nef = math.sin(2 * math.tau * f)
                for a, g in (("Spine", 0.3), ("Spine1", 0.5), ("Spine2", 0.6)):
                    anahtar(pb[a], kare, self._don(pb[a], rot(-g * nef, X)))
                anahtar(pb["Neck"], kare, self._don(pb["Neck"], rot(nef * 0.6, X)))
                anahtar(pb["Head"], kare, self._don(pb["Head"], rot(n * 4, Z)))
            else:
                yaw, ega, egil = (7, 2, 9) if kos else (5.5 * guc, 2.6 * guc, 2.0 + guc)
                yana = math.cos(math.tau * (f - d * 0.35))
                yer = kalca_yer(f) - Vector((0, 0, dus))
                anahtar(pb["Hips"], kare, self._don(pb["Hips"], rot(-yaw * c, Z) @ rot(ega * yana, Y) @ rot(egil * 0.4, X)), yer)
                for a, g in (("Spine", 0.25), ("Spine1", 0.35), ("Spine2", 0.4)):
                    D = rot(yaw * 1.9 * g * c, Z) @ rot(-ega * 1.15 * g * yana, Y) @ rot(egil * 0.6 * g - 0.8 * g * c2, X)
                    anahtar(pb[a], kare, self._don(pb[a], D))
                anahtar(pb["Neck"], kare, self._don(pb["Neck"], rot(-yaw * 0.45 * c, Z) @ rot(-egil * 0.45, X)))
                anahtar(pb["Head"], kare, self._don(pb["Head"], rot(-yaw * 0.4 * c, Z) @ rot(-egil * 0.45 + 0.6 * c2, X)))
            for y, (H, x, one) in kol.items():
                fa = math.cos(math.tau * (f - 0.02)) * x
                fe = math.cos(math.tau * (f - 0.09)) * x
                if dur:
                    sal, dirsek = 0.6 * math.sin(math.tau * f), 10.0
                elif kos:
                    sal, dirsek = 32 * fa + 6, 88 - 14 * fe
                else:
                    sal, dirsek = 20 * guc * fa + 7, 12 + 6 * guc - 11 * guc * fe
                # sal > 0 kol geride
                D = rot(sal, X) @ (rot(-14 * x, Z) if kos else rot(0, Z)) @ H
                anahtar(pb[y + "Arm"], kare, self._don(pb[y + "Arm"], D))
                e = H.transposed() @ Vector((1, 0, 0))
                anahtar(pb[y + "ForeArm"], kare, self._don(pb[y + "ForeArm"], Matrix.Rotation(math.radians(-(dirsek - max(0, one) * 0.8)), 3, e)))
        self.parmak({y: 2.0 if kos else 1.0 for y in ("Left", "Right")})
        # Döngü sonsuz, yol düz çizgi
        yol = pb["Yol"]
        sn = max(1, round(p["sure"] * FPS))
        yol.location = (0, 0, 0)
        yol.keyframe_insert("location", frame=1, group="Yol")
        yol.location = self.R["Yol"].transposed() @ Vector((0, -hiz * T, 0))
        yol.keyframe_insert("location", frame=1 + N, group="Yol")
        for e in mt.egriler(self.isk):
            if '"Yol"' in e.data_path:
                e.extrapolation = "LINEAR"
                for k in e.keyframe_points:
                    k.interpolation = "LINEAR"
            else:
                e.modifiers.new("CYCLES")
        self.isk.animation_data.action.name = {"yuru": "Yürüyüş", "kos": "Koşu", "dur": "Duruş"}[tur]
        sc = bpy.context.scene
        sc.render.fps, sc.frame_start, sc.frame_end = FPS, 1, sn
        self.yol_m = hiz * sn / FPS
        self.N, self.d = N, d


def kisi_kur(p):
    """Bir insanı hareketsiz kurar."""
    k = Kisi(p)
    k.iskelet()
    k.giysi()
    k.deri(k.gizli())
    k.sac()
    k.aksesuar()
    k.isk.location.z = k.taban
    return k


def kur(p):
    """Tek kişilik sahneyi kurar, Kisi nesnesini döndürür."""
    mt.temiz_sahne()
    k = kisi_kur(p)
    k.hareket()
    bpy.context.view_layer.update()
    b = k.boy
    mt.studyo(Vector((-0.42 * b, -0.42 * b, 0)), Vector((0.42 * b, 0.42 * b, b * 1.02)), takip=(k.isk, "Yol"), uzunluk=k.yol_m)
    return k
