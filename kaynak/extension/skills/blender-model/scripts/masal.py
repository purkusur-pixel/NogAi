"""Tüylü 3B hayvan masalı: kürklü hayvanlar, tüylü kuşlar, kar ve orman. Ölçü yaklaşık metre, ön yüz -Y."""
import math
import random

import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

import motor as mt
from cizgi import Cizer, Kayit, ton
from oyun import Oyun, kol_coz, yum

FPS = 24
# ana renk, açık renk, koyu ayrıntı, burun boyu, kulak, kuyruk
MEMELI = {"porsuk": ("#77706a", "#f1ece2", "#1d1a1a", 0.17, "yuvarlak", "kisa"), "tilki": ("#d4622a", "#f6efe4", "#2a1a14", 0.18, "sivri", "kabarik"), "ayi": ("#7a4e30", "#b98d63", "#2a1a12", 0.13, "yuvarlak", "ponpon"),
          "tavsan": ("#b9a48c", "#f4eee6", "#6a5544", 0.08, "uzun", "ponpon"), "kurt": ("#767b84", "#dfe0e2", "#2a2b30", 0.2, "sivri", "kabarik"), "sincap": ("#b5622c", "#f3e3cc", "#5a2c14", 0.08, "sivri", "kabarik"),
          "kedi": ("#d98b45", "#f7e8d2", "#7a4318", 0.06, "sivri", "uzun"), "kopek": ("#b07a48", "#f0dfc6", "#3a2416", 0.15, "sarkik", "uzun"), "fare": ("#9b9294", "#dccfca", "#5a5053", 0.11, "yuvarlak", "ince"),
          "kirpi": ("#6e5a48", "#e3cba8", "#2c221c", 0.13, "yuvarlak", "yok"), "aslan": ("#cf9a4e", "#f0dcb4", "#7a3f1a", 0.15, "yuvarlak", "ince"), "kuzu": ("#f1ebe0", "#cfae92", "#4a3a34", 0.12, "yan", "ponpon")}
KANATLI = {"karga": ("#17181f", "#23242e", "#1b1b20"), "serce": ("#8a5e3a", "#e2d0b4", "#c9993e"), "baykus": ("#80603f", "#dfc79c", "#c49a3a"), "guvercin": ("#8793a5", "#c5cedb", "#d9917a"), "kartal": ("#4a3220", "#efe9dc", "#e8b030"),
           "papagan": ("#c62f2c", "#f2c33c", "#efe2cc"), "tavuk": ("#efe6d4", "#ffffff", "#e8a030"), "bulbul": ("#7d6144", "#d9b98c", "#8a6a3a")}
TUR = (*MEMELI, *KANATLI)
MEKAN = ("orman", "orman_kar", "orman_sonbahar", "yuva", "inler", "cayir")
ESYA = ("tas", "mucevher", "yuva", "kutuk", "mantar", "fener", "peynir", "elma", "cam", "cicek", "altin")


class Dunya:
    def __init__(self, kol, zaman, hava, sis, tohum=1):
        self.kol, self.zaman, self.hava, self.sis = kol, zaman, hava, sis
        self.r = random.Random(tohum)
        self.n = np.random.default_rng(tohum)
        self.m = {}

    def bos(self, ad, ust=None, k=(0, 0, 0)):
        o = bpy.data.objects.new(ad, None)
        o.empty_display_size, o.parent, o.location = 0.1, ust, k
        self.kol.objects.link(o)
        return o

    def koy(self, ad, me, ust=None, k=(0, 0, 0), don=(0, 0, 0), olcek=(1, 1, 1)):
        o = bpy.data.objects.new(ad, me)
        o.parent, o.location, o.rotation_euler = ust, k, don
        o.scale = olcek if isinstance(olcek, (tuple, list)) else (olcek,) * 3
        self.kol.objects.link(o)
        return o

    def mat(self, ad, renk="#ffffff", puruz=0.6, tuylu=False, isik=0.0, metal=0.0, parlak=None, sisli=True):
        """tuylu: renk tel tel köşe renginden gelir. Uzaktaki yüzeyler sis rengine karışır."""
        ad = f"{ad} {renk} {self.sis[0]}"
        if m := bpy.data.materials.get(ad):
            return m
        m = mt.malzeme(ad, mt.renk(renk), puruz)
        nt = m.node_tree
        N, L = nt.nodes.new, nt.links.new
        if hasattr(m.cycles, "use_bump_map_correction"):
            m.cycles.use_bump_map_correction = False
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        cik = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        b.inputs["Metallic"].default_value = metal
        if parlak is not None and "Specular IOR Level" in b.inputs:
            b.inputs["Specular IOR Level"].default_value = parlak
        son = b.outputs[0]
        if tuylu:
            a = N("ShaderNodeAttribute")
            a.attribute_name = "renk"
            L(a.outputs["Color"], b.inputs["Base Color"])
            if tuylu == "kurk":                          # tel arkadan da görünse altındaki yüzeyin yönüyle aydınlanır
                e, c = N("ShaderNodeAttribute"), N("ShaderNodeVectorTransform")
                e.attribute_name = "yon"
                c.vector_type, c.convert_from, c.convert_to = "NORMAL", "OBJECT", "WORLD"
                L(e.outputs["Vector"], c.inputs[0])
                L(c.outputs[0], b.inputs["Normal"])
            if tuylu == "kurk":                          # arkadan gelen ışığı geçirir
                y, h, eks = N("ShaderNodeBsdfTranslucent"), N("ShaderNodeAddShader"), N("ShaderNodeVectorMath")
                eks.operation = "SCALE"
                eks.inputs["Scale"].default_value = -1.0
                L(a.outputs["Color"], y.inputs[0])
                L(c.outputs[0], eks.inputs[0])
                L(eks.outputs[0], y.inputs["Normal"])
                L(b.outputs[0], h.inputs[0])
                L(y.outputs[0], h.inputs[1])
                son = h.outputs[0]
        if isik:
            b.inputs["Emission Color"].default_value = mt.renk(renk)
            b.inputs["Emission Strength"].default_value = isik
        if sisli:
            k, r, e, q = N("ShaderNodeCameraData"), N("ShaderNodeMapRange"), N("ShaderNodeEmission"), N("ShaderNodeMixShader")
            r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = 7.0, self.sis[1]
            r.inputs["To Max"].default_value = 0.93
            e.inputs[0].default_value = mt.renk(self.sis[0])
            L(k.outputs["View Distance"], r.inputs["Value"])
            L(r.outputs["Result"], q.inputs[0])
            L(son, q.inputs[1])
            L(e.outputs[0], q.inputs[2])
            L(q.outputs[0], cik.inputs["Surface"])
        return m


# ------------------------------------------------------------------ geometri
def kure(k=(0, 0, 0), r=(1, 1, 1), don=(0, 0, 0), a=20, b=14):
    """Döndürülmüş elipsoit: (noktalar, yüzler)."""
    v = [(0, 0, 1)] + [(math.sin(t) * math.cos(f), math.sin(t) * math.sin(f), math.cos(t)) for t in (math.pi * i / b for i in range(1, b)) for f in (2 * math.pi * j / a for j in range(a))] + [(0, 0, -1)]
    y = [(0, 1 + j, 1 + (j + 1) % a) for j in range(a)]
    for i in range(b - 2):
        for j in range(a):
            p, q = 1 + i * a + j, 1 + i * a + (j + 1) % a
            y.append((p, p + a, q + a, q))
    s = len(v) - 1
    y += [(s, s - a + (j + 1) % a, s - a + j) for j in range(a)]
    m = np.array(Euler(don).to_matrix())
    r = (r,) * 3 if isinstance(r, (int, float)) else r
    return (np.array(v) * np.array(r)) @ m.T + np.array(k), y


def birles(l):
    v, y, s = [], [], 0
    for p, q in l:
        v.append(p)
        y += [tuple(i + s for i in f) for f in q]
        s += len(p)
    return np.concatenate(v), y


def ag(ad, vy, mat, duz=False):
    me = bpy.data.meshes.new(ad)
    me.from_pydata([tuple(map(float, p)) for p in vy[0]], [], vy[1])
    me.materials.append(mat)
    if not duz:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    return me


def tup(n, r, a=8):
    """Noktalar boyunca boru; r her noktada yarıçap."""
    v, y = [], []
    for i, p in enumerate(n):
        t = (Vector(n[min(i + 1, len(n) - 1)]) - Vector(n[max(i - 1, 0)])).normalized()
        q = t.to_track_quat("Z", "Y")
        v += [tuple(Vector(p) + q @ Vector((math.cos(2 * math.pi * j / a) * r[i], math.sin(2 * math.pi * j / a) * r[i], 0))) for j in range(a)]
    for i in range(len(n) - 1):
        y += [(i * a + j, i * a + (j + 1) % a, (i + 1) * a + (j + 1) % a, (i + 1) * a + j) for j in range(a)]
    y += [tuple(reversed(range(a))), tuple(range((len(n) - 1) * a, len(n) * a))]
    return np.array(v), y


def ornekle(d, vy, n):
    """Yüzey üzerinde rastgele nokta ve normal."""
    v, f = vy
    t = np.array([(q[0], q[i], q[i + 1]) for q in f for i in range(1, len(q) - 1)])
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    k = np.cross(b - a, c - a)
    al = np.linalg.norm(k, axis=1)
    i = d.n.choice(len(t), n, p=al / al.sum())
    u, w = d.n.random((2, n))
    e = u + w > 1
    u[e], w[e] = 1 - u[e], 1 - w[e]
    return a[i] + (b[i] - a[i]) * u[:, None] + (c[i] - a[i]) * w[:, None], k[i] / np.maximum(al[i], 1e-9)[:, None]


def tuy(d, ad, vy, n, boy, renk, tarak, ust, mat, en=0.0045, kabar=0.45, ic=None):
    """Kürk: yüzeyden çıkan ince, uca doğru sivrilen teller. renk(noktalar) -> doğrusal renkler; tarak: yatış yönü."""
    p, nr = ornekle(d, vy, n)
    if ic is not None:                                   # başka parçanın içinde kalan tel boşa gitmesin
        ok = np.ones(len(p), bool)
        for k, r in ic:
            ok &= (((p - np.array(k)) / (np.array(r) * 0.93)) ** 2).sum(1) > 1
        p, nr = p[ok], nr[ok]
    n = len(p)
    t = tarak(p) if callable(tarak) else np.tile(np.array(tarak, float), (n, 1))
    t = t + d.n.normal(0, 0.22, (n, 3))
    t -= nr * (t * nr).sum(1)[:, None]
    t /= np.maximum(np.linalg.norm(t, axis=1), 1e-6)[:, None]
    L = (boy(p) if callable(boy) else np.full(n, boy)) * d.n.uniform(0.7, 1.2, n)
    yan = np.cross(nr, t)
    yan += nr * d.n.normal(0, 0.4, n)[:, None]
    yan /= np.linalg.norm(yan, axis=1)[:, None]
    dir1 = nr * kabar + t * (1 - kabar)
    dir1 /= np.linalg.norm(dir1, axis=1)[:, None]
    dir2 = nr * kabar * (0.45 if kabar < 0.7 else 1.0) + t * (1 if kabar < 0.7 else 0.5)
    dir2 /= np.linalg.norm(dir2, axis=1)[:, None]
    kok = p - nr * 0.006
    orta = kok + dir1 * (L * 0.5)[:, None]
    uc = orta + dir2 * (L * 0.55)[:, None]
    w = yan * en
    v = np.stack([kok - w, kok + w, orta - w * 0.75, orta + w * 0.75, uc], 1).reshape(-1, 3)
    r = renk(p) * d.n.uniform(0.82, 1.18, n)[:, None]
    k = np.stack([r * 0.6, r * 0.6, r, r, r * 1.2], 1).reshape(-1, 3)
    i = np.arange(n) * 5
    me = bpy.data.meshes.new(ad)
    lo = np.stack([i, i + 1, i + 3, i + 2, i + 2, i + 3, i + 4], 1).reshape(-1)
    me.vertices.add(n * 5)
    me.loops.add(n * 7)
    me.polygons.add(n * 2)
    me.vertices.foreach_set("co", v.ravel())
    me.loops.foreach_set("vertex_index", lo)
    b = np.stack([np.arange(n) * 7, np.arange(n) * 7 + 4], 1).ravel()
    me.polygons.foreach_set("loop_start", b)
    try:
        me.polygons.foreach_set("loop_total", np.tile([4, 3], n))
    except AttributeError:                               # yeni sürümde başlangıçtan hesaplanır
        pass
    me.polygons.foreach_set("use_smooth", np.ones(n * 2, bool))
    a = me.color_attributes.new("renk", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.concatenate([np.clip(k, 0, 1), np.ones((n * 5, 1))], 1).ravel())
    me.materials.append(mat)
    me.update(calc_edges=True)
    # yumuşak görünsün diye teller altındaki yüzeyin normaliyle aydınlanır
    nn = np.repeat(nr * 0.8 + dir1 * 0.35, 5, 0)
    nn /= np.linalg.norm(nn, axis=1)[:, None]
    a = me.attributes.new("yon", "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", nn.ravel())
    return d.koy(ad, me, ust)


def rgb(h):
    return np.array(mt.renk(h)[:3])


def govde_parca(d, ad, l, ust, renk, n, boy, tarak=(0, 0.35, -1), ic=None, kabar=0.45, en=0.0045):
    """Elipsoitlerden bir parça ve üstündeki kürk."""
    vy = birles([kure(*q) for q in l])
    me = ag(ad, vy, d.mat("Deri", tuylu=True, puruz=0.9))
    a = me.color_attributes.new("renk", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.concatenate([np.clip(renk(vy[0]) * 0.75, 0, 1), np.ones((len(vy[0]), 1))], 1).ravel())
    o = d.koy(ad, me, ust)
    tuy(d, ad + " kürk", vy, n, boy, renk, tarak, ust, d.mat("Kürk", tuylu="kurk", puruz=0.65, parlak=0.25), kabar=kabar, ic=ic, en=en)
    return o


# ------------------------------------------------------------------ memeli
class Memeli:
    """Ayakta duran, elini kullanan kürklü hayvan."""

    def __init__(self, d, p, k, olcek, sure, tohum):
        self.d, self.p, self.k = d, p, Vector(k)
        self.oyun = Oyun(p, sure, tohum)
        self.s = olcek * {"fare": 0.55, "sincap": 0.62, "kirpi": 0.6, "tavsan": 0.78, "kedi": 0.8, "ayi": 1.3, "aslan": 1.25}.get(p["tur"], 1.0) * (0.7 if p.get("yas") in ("cocuk", "bebek") else 1)
        self.t = p["tur"]
        a, b, c, self.bur, self.kul, self.kuy = MEMELI[self.t]
        self.a, self.b, self.c = p.get("ust_renk") or a, p.get("alt_renk") or b, c
        self.kok = d.bos(p["ad"], None, k)
        self.kok.scale = (self.s,) * 3
        self._kur()

    def _renk(self, tur):
        a, b, c = rgb(self.a), rgb(self.b), rgb(self.c)
        t = self.t

        def govde(p):                                    # karın açık
            w = np.clip((-p[:, 1] - 0.13) / 0.06, 0, 1) * np.clip(1 - np.abs(p[:, 0]) / 0.2, 0, 1) ** 0.4
            if t == "porsuk":
                return a * (1 - w[:, None]) + c * 2.2 * w[:, None]
            return a * (1 - w[:, None]) + b * w[:, None]

        def kafa(p):
            x, y, z = p.T
            n = len(p)
            out = np.tile(a, (n, 1))
            if t == "porsuk":                            # beyaz yüz, gözden geçen iki kara şerit
                out[:] = b
                out[(np.abs(np.abs(x) - 0.105) < 0.05) & (y < 0.12) & (z > -0.07)] = c
                out[(z < -0.1) & (y > -0.12)] = c
                out[y > 0.1] = a
            elif t in ("tilki", "kurt", "kopek", "kedi", "sincap", "aslan", "ayi", "kirpi", "fare"):
                out[(z < -0.02 - 0.12 * np.clip(y + 0.2, 0, 1)) & (y < -0.02)] = b
                if t == "kedi":
                    out[(np.sin(x * 60) > 0.55) & (z > 0.1) & (y < 0.05)] = c
            elif t == "kuzu":
                out[(y < -0.1) & (z < 0.14)] = b
            elif t == "tavsan":
                out[(z < -0.06) & (y < 0)] = b
            return out

        def uc(p):                                       # el ve ayak
            return np.tile(c if t in ("porsuk", "tilki", "kurt", "kuzu") else a * 0.85, (len(p), 1))
        return {"govde": govde, "kafa": kafa, "kol": lambda p: np.tile(c * 1.6 if t == "porsuk" else a, (len(p), 1)), "uc": uc}[tur]

    def _kur(self):
        d, r, t = self.d, self._renk, self.t
        yun = t == "kuzu"
        B = {"tilki": 0.05, "kurt": 0.05, "porsuk": 0.05, "ayi": 0.055, "aslan": 0.045, "kuzu": 0.05, "tavsan": 0.045, "sincap": 0.045}.get(t, 0.038)
        self.gov = g = d.bos("Gövde", self.kok, (0, 0, 0.2))
        gl = [((0, 0, 0.27), (0.27, 0.235, 0.33)), ((0, 0.0, 0.52), (0.2, 0.18, 0.2))]
        diken = t == "kirpi"
        govde_parca(d, "Gövde", gl, g, r("govde"), 26000, B * 1.15 if not diken else 0.05, kabar=0.8 if yun else 0.4)
        if diken:
            vy = birles([kure(*q) for q in gl])
            tuy(d, "Dikenler", vy, 5200, lambda p: np.where(p[:, 1] > -0.02, 0.16, 0.0), lambda p: np.tile(rgb("#4a3a2c"), (len(p), 1)), (0, 0.8, 0.2), g, d.mat("Kürk", tuylu="kurk", puruz=0.65, parlak=0.25), en=0.007, kabar=0.75)
        # kafa
        self.kafa = h = d.bos("Kafa", g, (0, -0.02, 0.66))
        L = self.bur
        kl = [((0, 0, 0.2), (0.215, 0.205, 0.195)), ((0, -0.13 - L * 0.45, 0.125), (0.1 + 0.02 * (t in ("ayi", "aslan", "kuzu")), 0.09 + L * 0.55, 0.075)), ((0, -0.08, 0.1), (0.15, 0.14, 0.11))]

        def tarak(p):
            q = p - np.array([0, -0.32, 0.14])
            return q / np.linalg.norm(q, axis=1)[:, None] + np.array([0, 0.25, -0.15])
        govde_parca(d, "Kafa", kl, h, lambda p: r("kafa")(p - np.array([0, 0, 0.2])), 26000, lambda p: np.where(p[:, 1] < -0.18, B * 0.32, np.where(p[:, 1] < -0.08, B * 0.6, B)) * (1.3 if yun else 1), tarak, kabar=0.8 if yun else 0.35, en=0.0036)
        if t == "aslan":
            vy = kure((0, 0.06, 0.17), (0.25, 0.16, 0.26))
            tuy(d, "Yele", vy, 16000, 0.17, lambda p: np.tile(rgb("#7a3f1a"), (len(p), 1)), lambda p: (p - np.array([0, -0.2, 0.2])), h, d.mat("Kürk", tuylu="kurk", puruz=0.65, parlak=0.25), kabar=0.55)
        uy = -0.13 - L * 0.45 - (0.09 + L * 0.55)        # burun ucu
        d.koy("Burun", ag("Burun", kure((0, 0, 0), (0.042, 0.03, 0.03)), d.mat("Burun", "#1b1413" if t not in ("tavsan", "fare", "kedi") else "#c77f7f", 0.22)), h, (0, uy - 0.008, 0.15))
        self.cene = q = d.bos("Çene", h, (0, -0.1, 0.085))
        govde_parca(d, "Çene", [((0, -L * 0.62 - 0.035, -0.02), (0.07, 0.055 + L * 0.42, 0.03))], q, lambda p: np.tile(rgb(self.b), (len(p), 1)), 2600, 0.014, (0, 0.8, -0.3), en=0.003)
        d.koy("Ağız içi", ag("Ağız içi", kure((0, -L * 0.6 - 0.03, 0.0), (0.056, 0.045 + L * 0.4, 0.017)), d.mat("Ağız içi", "#7a2426", 0.4)), q)
        d.koy("Dil", ag("Dil", kure((0, -L * 0.62 - 0.03, 0.008), (0.032, 0.035 + L * 0.35, 0.012)), d.mat("Dil", "#d9737a", 0.35)), q)
        # gözler
        self.goz, self.kapak, self.kas = [], [], []
        gx, gy, gz = 0.1, -0.158, 0.232
        for s in (-1, 1):
            e = d.bos("Göz", h, (s * gx, gy, gz))
            r0 = 0.06 if t not in ("ayi", "porsuk") else 0.052
            d.koy("Göz küresi", ag("Göz küresi", kure((0, 0, 0), r0), d.mat("Göz", {"tilki": "#5a3010", "kurt": "#8a6a1c", "kedi": "#4f7a2a"}.get(t, "#1a0f0a"), 0.04, parlak=0.8, sisli=False)), e)
            b = d.bos("Bebek", e)
            d.koy("Göz bebeği", ag("Göz bebeği", kure((0, -r0 * 0.42, 0), (r0 * 0.62, r0 * 0.63, r0 * 0.62)), d.mat("Göz bebeği", "#050303", 0.03, parlak=0.8, sisli=False)), b)
            for x, z, w in ((-0.34, 0.42, 0.2), (0.3, -0.3, 0.09)):
                d.koy("Göz ışığı", ag("Göz ışığı", kure((0, 0, 0), r0 * w * 0.8, a=10, b=8), d.mat("Göz ışığı", "#ffffff", 0.3, isik=1.2, sisli=False)), e, tuple(Vector((x, -1, z)).normalized() * r0 * 1.0))
            k = d.bos("Göz kapağı", e)
            v, y = kure((0, 0, 0), r0 * 1.16)
            y = [f for f in y if np.mean([v[i][2] for i in f]) > 0]
            kr = self.c if t == "porsuk" else ton(self.a, 0.8)
            d.koy("Kapak", ag("Kapak", (v, y), d.mat("Kapak", kr, 0.7)), k)
            self.goz.append((e, b))
            self.kapak.append((k, s))
            q2 = d.bos("Kaş", h, (s * (gx + 0.002), gy + 0.022, gz + r0 + 0.014))
            tuy(d, "Kaş", kure((0, 0, 0), (0.05, 0.014, 0.012)), 700, 0.022, lambda p: np.tile(rgb(self.c if t != "porsuk" else self.b), (len(p), 1)), (s, 0.1, 0.1), q2, d.mat("Kürk", tuylu="kurk", puruz=0.65, parlak=0.25))
            self.kas.append((q2, s))
        # kulaklar
        self.kulak = []
        for s in (-1, 1):
            k = d.bos("Kulak", h, (s * 0.135, 0.03, 0.34))
            if self.kul == "sivri":
                l, ic, n = [((s * 0.015, 0, 0.07), (0.08, 0.026, 0.105), (0, s * 0.3, 0))], (0.048, 0.012, 0.074), 5000
            elif self.kul == "uzun":
                l, ic, n = [((s * 0.02, 0.02, 0.2), (0.055, 0.025, 0.24), (0.12, s * 0.14, 0))], (0.033, 0.012, 0.19), 8000
            elif self.kul == "sarkik":
                l, ic, n = [((s * 0.1, 0, -0.08), (0.035, 0.07, 0.14), (0, -s * 0.28, 0))], None, 6000
            elif self.kul == "yan":
                l, ic, n = [((s * 0.13, 0, -0.03), (0.11, 0.02, 0.045), (0, s * 0.25, 0))], None, 4000
            else:
                l, ic, n = [((s * 0.02, 0, 0.01), (0.07, 0.028, 0.068))], (0.04, 0.014, 0.04), 4000
            kr = rgb(self.a if t != "porsuk" else "#1d1a1a")
            govde_parca(d, "Kulak", l, k, lambda p, kr=kr: np.tile(kr, (len(p), 1)), n, B * 0.5, (0, 0.3, 1) if self.kul != "sarkik" else (0, 0, -1), kabar=0.3)
            if ic:
                (cx, cy, cz), _, *e = l[0]
                d.koy("Kulak içi", ag("Kulak içi", kure((0, 0, 0), ic), d.mat("Kulak içi", "#c98f82" if t != "porsuk" else "#e9e2d8", 0.7)), k, (cx, cy - 0.022, cz - 0.005), e[0] if e else (0, 0, 0))
            self.kulak.append((k, s))
        # kollar
        self.kol = {}
        self.boy = (0.17, 0.16)
        for s, ad in ((-1, "L"), (1, "R")):
            o = d.bos("Omuz " + ad, g, (s * 0.185, -0.06, 0.52))
            govde_parca(d, "Üst kol", [((0, 0, -0.075), (0.075, 0.075, 0.125))], o, r("kol"), 5200, B * 0.8)
            i = d.bos("Dirsek " + ad, o, (0, 0, -self.boy[0]))
            govde_parca(d, "Ön kol", [((0, 0, -0.06), (0.06, 0.06, 0.105))], i, r("kol"), 4200, B * 0.65)
            e = d.bos("El " + ad, i, (0, 0, -self.boy[1]))
            govde_parca(d, "El", [((0, 0, 0), (0.055, 0.045, 0.06))], e, r("uc"), 2400, B * 0.32)
            for x in (-0.03, 0, 0.03):
                d.koy("Pençe", ag("Pençe", tup([(x, -0.02, -0.045), (x, -0.03, -0.075), (x, -0.035, -0.092)], [0.011, 0.008, 0.001], 7), d.mat("Pençe", "#2a211d", 0.4)), e)
            self.kol[ad] = (o, i, e, s)
        # bacaklar
        self.bacak = {}
        for s, ad in ((-1, "L"), (1, "R")):
            h2 = d.bos("Kalça " + ad, self.kok, (s * 0.13, 0, 0.27))
            govde_parca(d, "Bacak", [((0, 0, -0.08), (0.095, 0.1, 0.16))], h2, r("kol"), 5200, B * 0.75)
            e = d.bos("Ayak " + ad, h2, (0, 0, -0.225))
            govde_parca(d, "Ayak", [((0, -0.065, 0.0), (0.075, 0.13, 0.05))], e, r("uc"), 3400, B * 0.35, (0, -0.6, -0.3))
            for x in (-0.04, 0, 0.04):
                d.koy("Pençe", ag("Pençe", tup([(x, -0.18, 0.0), (x, -0.205, -0.01), (x, -0.22, -0.03)], [0.012, 0.009, 0.001], 7), d.mat("Pençe", "#2a211d", 0.4)), e)
            self.bacak[ad] = (h2, e, s)
        # kuyruk: art arda parçalar
        self.kuyruk = []
        ust, k = g, (0, 0.2, 0.12)
        say, r0, L0 = {"kabarik": (5, 0.095, 0.15), "uzun": (7, 0.035, 0.1), "ince": (7, 0.018, 0.09), "kisa": (2, 0.06, 0.09), "ponpon": (1, 0.085, 0.05), "yok": (0, 0, 0)}[self.kuy]
        for i in range(say):
            o = d.bos(f"Kuyruk {i + 1}", ust, k)
            w = r0 * (1 + 0.35 * math.sin(math.pi * i / max(1, say - 1)) if self.kuy == "kabarik" else 1)
            son = self.kuy == "kabarik" and i == say - 1 and t in ("tilki", "kurt", "sincap")
            kr = rgb(self.b if son or (self.kuy == "ponpon" and t == "tavsan") else self.a)
            govde_parca(d, "Kuyruk", [((0, L0 * 0.5, 0), (w, L0 * 0.75, w))], o, lambda p, kr=kr: np.tile(kr, (len(p), 1)), 4200 if self.kuy == "kabarik" else 1600, B * (1.6 if self.kuy == "kabarik" else 0.5), (0, 1, 0), kabar=0.4)
            self.kuyruk.append(o)
            ust, k = o, (0, L0, 0)

    def oynat(self, kayit, n, W):
        o = self.oyun
        for i in range(n + 1):
            t, f = i / FPS, i + 1
            d = o.durum(t)
            y = lambda ob, yol, j, v: kayit.yaz(ob, yol, j, f, v)  # noqa: E731
            y(self.kok, "location", 0, self.k.x + (d["x"] - o.x0) * W / 2 + d.get("x_ek", 0) * 0.12)
            y(self.kok, "location", 2, self.k.z + d["y"] * 0.16 * self.s)
            y(self.kok, "rotation_euler", 2, 0.85 * d["bak"] * (1.15 if d["adim"] else 0.75))
            y(self.kok, "rotation_euler", 1, math.radians(d["don"]))
            y(self.gov, "rotation_euler", 0, math.radians(3 + abs(d["egim"]) * 0.8))
            salla = 5 * math.sin(d["adim"][0]) * d["adim"][1] if d["adim"] else 0
            y(self.gov, "rotation_euler", 1, math.radians(salla))
            y(self.gov, "scale", 2, d["ez"])
            for j in (0, 1):
                y(self.gov, "scale", j, 1 + (1 - d["ez"]) * 0.7)
            y(self.kafa, "rotation_euler", 0, math.radians(-60 * d["kafay"] - 6 * d["baky"]))
            y(self.kafa, "rotation_euler", 1, math.radians(d["kafa"] * 1.1 - salla * 0.7))
            y(self.kafa, "rotation_euler", 2, 0.28 * d["bak"])
            top = sum(self.boy)
            for a in "LR":
                om, di, el, s = self.kol[a]
                hx, hy = d["el" + a]
                q = max(1 - yum((hy + 0.55) / 0.3), 1 - yum((hx + 0.15) / 0.2))
                (A1, B1), (A2, B2) = (kol_coz(hx * top * s, hy * top, *self.boy, ters=k * s) for k in (1, -1))
                A2 += round((A1 - A2) / (2 * math.pi)) * 2 * math.pi
                A, B = A2 + (A1 - A2) * q, B2 + (B1 - B2) * q
                y(om, "rotation_euler", 1, A)
                y(om, "rotation_euler", 0, -0.35 - 0.55 * yum((hy + 0.9) / 0.8))      # kol gövdenin önüne gelir
                y(di, "rotation_euler", 1, B)
                y(di, "rotation_euler", 0, -0.35)
            for a in "LR":
                h, e, s = self.bacak[a]
                ax, az = d["ayak" + a]
                y(h, "rotation_euler", 0, -0.75 * abs(ax) * (1 if ax * (1 if d["bak"] >= 0 else -1) > 0 else -1))
                y(h, "location", 2, 0.27 + 0.1 * az)
                y(e, "rotation_euler", 0, 0.6 * abs(ax) * (1 if ax * (1 if d["bak"] >= 0 else -1) > 0 else -1))
            dg, ag_ = d["duygu"], d["agiz"]
            ac = ag_ if ag_ is not None else {"mutlu": 0.35, "saskin": 0.65, "korkmus": 0.25}.get(dg, 0.0)
            y(self.cene, "rotation_euler", 0, 0.42 * ac)
            for e, b in self.goz:
                y(b, "rotation_euler", 2, 0.3 * d["bak"])
                y(b, "rotation_euler", 0, 0.35 * d["baky"])
                v = {"saskin": 1.15, "korkmus": 1.12}.get(dg, 1.0)
                for j in range(3):
                    y(e, "scale", j, v)
            kp = {"uzgun": 28, "kizgin": 30, "dusunceli": 24, "uykulu": 62, "mutlu": 2}.get(dg, 0)
            for k, s in self.kapak:                      # 90 derece geride açık, öne dönünce kapanır
                y(k, "rotation_euler", 0, math.radians(-44 + kp + (1 - d["goz"]) * (100 - kp)))
                y(k, "rotation_euler", 1, math.radians({"uzgun": 16, "kizgin": -18, "korkmus": 12}.get(dg, 0) * s))
            ks = {"mutlu": (0.012, 0), "uzgun": (0.004, 22), "kizgin": (-0.016, -24), "saskin": (0.03, 4), "korkmus": (0.02, 22)}.get(dg, (0, 0))
            for k, s in self.kas:
                y(k, "location", 2, 0.232 + (0.066 if self.t in ("ayi", "porsuk") else 0.074) + ks[0])
                y(k, "rotation_euler", 1, math.radians(ks[1] * s))
            for k, s in self.kulak:
                y(k, "rotation_euler", 0, math.radians({"uzgun": -22, "korkmus": -35, "kizgin": -28}.get(dg, 0) + 3 * math.sin(t * 2.1 + o.faz + s)))
            for j, k in enumerate(self.kuyruk):
                yuk = {"kabarik": 0.34, "uzun": 0.3, "ince": 0.22}.get(self.kuy, 0.1)
                y(k, "rotation_euler", 0, (0.1 if j == 0 else yuk))
                y(k, "rotation_euler", 2, 0.16 * math.sin(t * 2.6 - j * 0.6 + o.faz))


# ------------------------------------------------------------------ kuş
def tuy_yaprak(boy, en, egri=0.12, n=7):
    """Tek kuş tüyü: +Y yönünde uzanan, ortası sırtlı yaprak."""
    v, y = [], []
    for i in range(n + 1):
        t = i / n
        w = en * (0.35 + 0.65 * math.sin(math.pi * min(1, t * 0.8 + 0.18))) * (1 if t < 0.8 else math.sqrt(max(0, 1 - ((t - 0.8) / 0.2) ** 2)))
        z = -egri * boy * t * t
        v += [(-w, boy * t, z - 0.12 * w), (0, boy * t, z), (w, boy * t, z - 0.12 * w)]
    for i in range(n):
        for j in (0, 1):
            a = i * 3 + j
            y.append((a, a + 1, a + 4, a + 3))
    return np.array(v), y


class Kus:
    def __init__(self, d, p, k, olcek, sure, tohum):
        self.d, self.p, self.k, self.t = d, p, Vector(k), p["tur"]
        self.oyun = Oyun(p, sure, tohum)
        self.s = olcek * {"serce": 0.5, "bulbul": 0.5, "guvercin": 0.8, "kartal": 1.35}.get(self.t, 1.0) * 1.15
        a, b, g = KANATLI[self.t]
        self.a, self.b, self.g = p.get("ust_renk") or a, p.get("alt_renk") or b, g
        self.kok = d.bos(p["ad"], None, k)
        self.kok.scale = (self.s,) * 3
        self._kur()

    def _tuyler(self, ad, vy, n, boy, renk, tarak, ust, kat=0.02):
        """Gövdeyi kiremit gibi örten küçük tüyler (tek ağ)."""
        d = self.d
        p, nr = ornekle(d, vy, n)
        t = tarak(p) if callable(tarak) else np.tile(np.array(tarak, float), (n, 1))
        t = t + d.n.normal(0, 0.1, (n, 3))
        t -= nr * (t * nr).sum(1)[:, None]
        t /= np.maximum(np.linalg.norm(t, axis=1), 1e-6)[:, None]
        yan = np.cross(t, nr)
        L = (boy(p) if callable(boy) else np.full(n, boy)) * d.n.uniform(0.8, 1.2, n)
        s, yz = tuy_yaprak(1.0, 0.3, 0.1, 4)
        m = len(s)
        v = p[:, None] + (s[None, :, 0, None] * yan[:, None] + s[None, :, 1, None] * (t * 0.97 + nr * 0.16)[:, None] + s[None, :, 2, None] * nr[:, None]) * L[:, None, None]
        r = renk(p) * d.n.uniform(0.75, 1.25, n)[:, None]
        k = r[:, None] * (0.7 + 0.55 * s[None, :, 1, None])
        me = bpy.data.meshes.new(ad)
        me.from_pydata([tuple(q) for q in v.reshape(-1, 3)], [], [tuple(i * m + j for j in f) for i in range(n) for f in yz])
        at = me.color_attributes.new("renk", "FLOAT_COLOR", "POINT")
        at.data.foreach_set("color", np.concatenate([np.clip(k.reshape(-1, 3), 0, 1), np.ones((n * m, 1))], 1).ravel())
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.materials.append(d.mat("Tüy", tuylu=True, puruz=0.38 if self.t == "karga" else 0.55, parlak=0.55))
        me.update()
        return d.koy(ad, me, ust)

    def _kur(self):
        d, t = self.d, self.t
        a, b = rgb(self.a), rgb(self.b)
        self.gov = g = d.bos("Gövde", self.kok, (0, 0, 0.3))
        gl = [((0, 0.02, 0.02), (0.165, 0.27, 0.175), (0.75, 0, 0)), ((0, -0.1, 0.12), (0.145, 0.15, 0.16))]
        vy = birles([kure(*q) for q in gl])
        d.koy("Gövde", ag("Gövde", vy, d.mat("Kuş derisi", self.a, 0.8)), g)

        def gr(p):
            w = np.clip((-p[:, 1] - 0.05 - 0.4 * p[:, 2]) / 0.1, 0, 1)[:, None]
            return a * (1 - w) + b * w
        asagi = lambda p: np.stack([p[:, 0] * 0.6, np.full(len(p), 0.75), np.full(len(p), -0.85)], 1)  # noqa: E731
        self._tuyler("Gövde tüyü", vy, 2600, 0.085, gr, asagi, g)
        # kuyruk
        self.kuy = q = d.bos("Kuyruk", g, (0, 0.2, -0.12))
        me = ag("Kuyruk tüyü", tuy_yaprak(0.36, 0.04, 0.05), d.mat("Telek", ton(self.a, 0.85), 0.42, parlak=0.5))
        for i in range(9):
            f = (i - 4) / 4
            d.koy("Kuyruk tüyü", me, q, (f * 0.035, 0, -0.006 * abs(i - 4)), (-0.75, 0, -f * 0.3))
        # kafa
        self.kafa = h = d.bos("Kafa", g, (0, -0.15, 0.24))
        kr = 0.135 if t != "baykus" else 0.17
        kv = birles([kure((0, 0, 0.08), (kr, kr * 1.05, kr * 0.97))])
        d.koy("Kafa", ag("Kafa", kv, d.mat("Kuş derisi", self.a, 0.8)), h)

        def kr_(p):
            out = np.tile(a, (len(p), 1))
            if t in ("baykus", "papagan", "kartal", "serce"):
                out[(p[:, 1] < -0.02) if t != "kartal" else np.ones(len(p), bool)] = b
            return out
        self._tuyler("Kafa tüyü", kv, 1500, 0.05, kr_, lambda p: np.stack([p[:, 0] * 2, p[:, 1] + 0.16, (p[:, 2] - 0.08) * 1.2 - 0.05], 1), h)
        if t == "tavuk":
            for i in range(4):
                d.koy("İbik", ag("İbik", kure((0, -0.07 + i * 0.045, 0.23 - 0.008 * i * i), (0.014, 0.032, 0.045)), d.mat("İbik", "#c4231f", 0.45)), h)
        gm = d.mat("Gaga", self.g, 0.3, parlak=0.6)
        kan = {"karga": (0.2, 0.05), "kartal": (0.13, 0.05), "baykus": (0.08, 0.035), "papagan": (0.11, 0.055)}.get(t, (0.09, 0.032))
        gy = -kr * 0.86
        n = 8
        ust_ = [(0, gy - kan[0] * i / n, 0.075 + kan[1] * 0.35 * math.sin(math.pi * 0.5 * (1 - i / n)) - kan[1] * 0.75 * (i / n) ** 2.4) for i in range(n + 1)]
        v, y = tup(ust_, [kan[1] * (1 - (i / n) ** 1.4) + 0.002 for i in range(n + 1)], 12)
        d.koy("Üst gaga", ag("Üst gaga", (v, y), gm), h)
        self.gaga = q = d.bos("Alt gaga", h, (0, gy, 0.058))
        v, y = tup([(0, -kan[0] * 0.85 * i / n, -0.004 - 0.01 * (i / n) ** 2) for i in range(n + 1)], [kan[1] * 0.62 * (1 - (i / n) ** 1.5) + 0.002 for i in range(n + 1)], 12)
        d.koy("Alt gaga", ag("Alt gaga", (v * np.array([1, 1, 0.7]), y), gm), q)
        d.koy("Dil", ag("Dil", kure((0, -kan[0] * 0.35, 0.012), (kan[1] * 0.35, kan[0] * 0.3, 0.006)), d.mat("Dil", "#b0484c", 0.4)), q)
        self.agiz_yer = (0, gy - kan[0] * 0.8, 0.04)
        # göz
        self.goz, self.kapak, self.kas = [], [], []
        gx, gyy, r0 = (kr * 0.76, -kr * 0.66, 0.036) if t != "baykus" else (0.075, -0.135, 0.05)
        for s in (-1, 1):
            e = d.bos("Göz", h, (s * gx, gyy, 0.115))
            d.koy("Göz küresi", ag("Göz küresi", kure((0, 0, 0), r0), d.mat("Göz", {"baykus": "#e8a51f", "kartal": "#d9a21f"}.get(t, "#2a1609"), 0.04, parlak=0.8, sisli=False)), e)
            yn = Vector((s * 0.72, -1, 0.1)).normalized() if t != "baykus" else Vector((s * 0.15, -1, 0))
            b2 = d.bos("Bebek", e)
            d.koy("Göz bebeği", ag("Göz bebeği", kure(tuple(yn * r0 * 0.42), r0 * 0.63), d.mat("Göz bebeği", "#050303", 0.03, parlak=0.8, sisli=False)), b2)
            d.koy("Göz ışığı", ag("Göz ışığı", kure((0, 0, 0), r0 * 0.17, a=10, b=8), d.mat("Göz ışığı", "#ffffff", 0.3, isik=1.2, sisli=False)), e, tuple((yn + Vector((0, 0, 0.4))).normalized() * r0))
            k = d.bos("Göz kapağı", e)
            v, y = kure((0, 0, 0), r0 * 1.15)
            y = [f for f in y if np.mean([v[i][2] for i in f]) > 0]
            d.koy("Kapak", ag("Kapak", (v, y), d.mat("Kapak", ton(self.a, 1.08), 0.6)), k)
            self.goz.append((e, b2))
            self.kapak.append((k, s))
        # bacak
        self.bacak = []
        bm = d.mat("Ayak", {"karga": "#26242a"}.get(t, self.g), 0.5)
        for s in (-1, 1):
            b3 = d.bos("Bacak", self.kok, (s * 0.075, 0.02, 0.2))
            l = [tup([(0, 0, 0.02), (0, 0.01, -0.09), (0, -0.005, -0.19)], [0.022, 0.013, 0.013])]
            for f in (-0.5, 0, 0.5):
                l.append(tup([(0, 0, -0.188), (math.sin(f) * 0.06, -math.cos(f) * 0.06, -0.182), (math.sin(f) * 0.11, -math.cos(f) * 0.11, -0.198)], [0.013, 0.011, 0.003]))
            l.append(tup([(0, 0, -0.188), (0, 0.05, -0.185), (0, 0.08, -0.198)], [0.013, 0.01, 0.003]))
            d.koy("Bacak", ag("Bacak", birles(l), bm), b3)
            self.bacak.append((b3, s))
        # kanat: her telek kapalı ve açık yeri arasında gezer
        self.kanat = []
        tm = [ag(f"Telek {i}", tuy_yaprak(L, w, 0.06), d.mat("Telek", ton(self.a, k), 0.42, parlak=0.5)) for i, (L, w, k) in enumerate(((0.42, 0.043, 0.8), (0.27, 0.046, 0.95), (0.15, 0.045, 1.12 if self.t != "karga" else 1.05)))]
        for s in (-1, 1):
            om = d.bos("Kanat", g, (s * 0.15, -0.09, 0.15))
            l = []
            for kat, (say, me) in enumerate(((11, tm[0]), (11, tm[1]), (10, tm[2]), (14, tm[2]))):
                for i in range(say):
                    u = i / (say - 1)
                    # kapalı: gövdenin yanında geriye yatar
                    kp = Vector((s * (0.022 + 0.012 * kat + 0.006 * (1 - u)), 0.02 + 0.13 * u * (1 - 0.2 * kat), 0.035 - 0.11 * (1 - u) + 0.02 * kat))
                    ky = (Vector((-s * 0.05, 0.5, -0.27)) - kp).normalized()
                    kz = Vector((s, 0.1, 0.1))
                    # açık: yana uzanır, uçta yelpaze
                    aci = math.radians(-88 + 100 * u ** 1.6) if kat < 3 else math.radians(-32 + 40 * u)   # son sıra kanadın ön kenarını örter
                    ap = Vector((s * (0.03 + 0.5 * u), 0.01 + 0.004 * i - 0.012 * kat, 0.13 * math.sin(math.pi * min(1, u * 0.75)) - 0.012 * kat))
                    ay = Vector((s * math.cos(aci), 0.12, math.sin(aci))).normalized()
                    az = Vector((0, -1, 0.05))
                    q = []
                    for y_, z_ in ((ky, kz), (ay, az)):
                        x_ = y_.cross(z_).normalized()
                        q.append(Matrix((x_, y_, x_.cross(y_))).transposed().to_quaternion())
                    if q[0].dot(q[1]) < 0:
                        q[1].negate()
                    o = d.koy("Telek", me, om, kp)
                    o.rotation_mode = "QUATERNION"
                    l.append((o, kp, ap, q[0], q[1]))
            self.kanat.append((om, l, s))

    def oynat(self, kayit, n, W):
        o, d_ = self.oyun, self.d
        for i in range(n + 1):
            t, f = i / FPS, i + 1
            d = o.durum(t)
            y = lambda ob, yol, j, v: kayit.yaz(ob, yol, j, f, v)  # noqa: E731
            y(self.kok, "location", 0, self.k.x + (d["x"] - o.x0) * W / 2 + d.get("x_ek", 0) * 0.1)
            hop = 0.09 * abs(math.sin(d["adim"][0])) * d["adim"][1] if d["adim"] else 0
            y(self.kok, "location", 2, self.k.z + d["y"] * 0.22 * self.s + hop)
            y(self.kok, "rotation_euler", 2, 1.0 * d["bak"] * 0.85)
            y(self.kok, "rotation_euler", 1, math.radians(d["don"]))
            y(self.gov, "rotation_euler", 0, math.radians(abs(d["egim"]) * 1.4 - 10 * d["kanat"]))
            y(self.gov, "scale", 2, d["ez"])
            y(self.kafa, "rotation_euler", 0, math.radians(-75 * d["kafay"] - 8 * d["baky"]))
            y(self.kafa, "rotation_euler", 1, math.radians(d["kafa"] * 1.6))
            y(self.kafa, "rotation_euler", 2, 0.35 * d["bak"] + 0.12 * math.sin(t * 1.1 + o.faz))
            y(self.kuy, "rotation_euler", 0, 0.08 * math.sin(t * 3 + o.faz))
            ag_ = d["agiz"]
            y(self.gaga, "rotation_euler", 0, 0.5 * (ag_ if ag_ is not None else {"saskin": 0.6, "mutlu": 0.2}.get(d["duygu"], 0)))
            for e, b in self.goz:
                v = 1.18 if d["duygu"] in ("saskin", "korkmus") else 1
                for j in range(3):
                    y(e, "scale", j, v)
            kp = {"uzgun": 26, "kizgin": 34, "dusunceli": 20, "uykulu": 62}.get(d["duygu"], 0)
            for k, s in self.kapak:
                y(k, "rotation_euler", 0, math.radians(-42 + kp + (1 - d["goz"]) * (100 - kp)))
                y(k, "rotation_euler", 1, math.radians({"uzgun": 14, "kizgin": -20}.get(d["duygu"], 0) * s))
            # kanat açıklığı: uçuş, kanat çırpma veya el hareketinden
            for om, l, s in self.kanat:
                hx, hy = d["elR" if s > 0 else "elL"]
                ac = max(d["kanat"], yum((hy + 0.75) / 0.7) * yum((hx + 0.1) / 0.5))
                cirp = d["kanat"] * 0.75 * math.sin(t * 17) + 0.5 * max(0, hy) * (1 - d["kanat"]) * ac
                y(om, "rotation_euler", 1, -s * cirp)
                y(om, "rotation_euler", 2, -s * 0.12 * ac)
                for q, kp_, ap, k0, k1 in l:
                    p = kp_.lerp(ap, ac)
                    r = k0.slerp(k1, ac)
                    for j in range(3):
                        y(q, "location", j, p[j])
                    for j in range(4):
                        y(q, "rotation_quaternion", j, r[j])
            for b, s in self.bacak:
                y(b, "rotation_euler", 0, -0.9 * min(1, d["y"] / 1.5) if d["kanat"] else 0)


# ------------------------------------------------------------------ doğa
def gurultu(x, y, r=0.0):
    return math.sin(x * 0.7 + r) * math.cos(y * 0.6 - r) * 0.5 + 0.3 * math.sin(x * 1.7 + y * 1.3 + r * 2) + 0.12 * math.sin(x * 4.1 - y * 3.3)


def cam_agi(d, k, kar, renk):
    r = random.Random(k)
    v, y = tup([(0, 0, 0), (0.02, 0, 1.5), (0, 0, 4.4)], [0.13, 0.09, 0.01])
    yer, ya = [], []
    kr, ky = [], []
    for i in range(14):
        z = 0.7 + i * 0.27
        R = 1.25 * (1 - i / 15) ** 0.85 + 0.08
        m = 18 - i // 2
        for j in range(m):
            a = 2 * math.pi * (j + r.random() * 0.6) / m + i
            L = R * r.uniform(0.82, 1.12)
            c, s = math.cos(a), math.sin(a)
            w = 0.17 * L + 0.045
            b = len(yer)
            n = [(0.05, 0, 0.1), (0.5 * L, w, -0.03 * L), (0.5 * L, 0, 0.1 * L), (0.5 * L, -w, -0.03 * L), (0.8 * L, w * 0.62, -0.18 * L), (0.8 * L, 0, -0.08 * L), (0.8 * L, -w * 0.62, -0.18 * L), (L, 0, -0.3 * L)]
            yer += [(c * p - s * q, s * p + c * q, z + h) for p, q, h in n]
            ya += [tuple(b + e for e in f) for f in ((0, 2, 1), (0, 3, 2), (1, 2, 5, 4), (2, 3, 6, 5), (4, 5, 7), (5, 6, 7))]
            if kar and r.random() < 0.85:
                b = len(kr)
                kr += [(c * p * 0.97 - s * q * 0.8, s * p * 0.97 + c * q * 0.8, z + h + 0.035 + (0.03 if q == 0 else 0)) for p, q, h in n]
                ky += [tuple(b + e for e in f) for f in ((0, 2, 1), (0, 3, 2), (1, 2, 5, 4), (2, 3, 6, 5), (4, 5, 7), (5, 6, 7))]
    me = bpy.data.meshes.new(f"Çam {k}")
    n1, n2 = len(v), len(v) + len(yer)
    me.from_pydata([tuple(p) for p in v] + yer + kr, [], y + [tuple(n1 + e for e in f) for f in ya] + [tuple(n2 + e for e in f) for f in ky])
    for q in (d.mat("Kabuk", "#4a3526", 0.9), d.mat("İğne yaprak", renk, 0.75), d.mat("Kar", "#eef4fb", 0.6)):
        me.materials.append(q)
    me.polygons.foreach_set("material_index", [0] * len(y) + [1] * len(ya) + [2] * len(ky))
    me.update()
    return me


def yaprakli_agi(d, k, renk):
    r = random.Random(k)
    dal = [tup([(0, 0, 0), (0.05, 0, 1.2), (-0.03, 0.02, 2.4), (0, 0, 3.4)], [0.2, 0.14, 0.1, 0.03])]
    for i in range(6):
        a, z = i * 1.1, 1.6 + 0.25 * i
        dal.append(tup([(0, 0, z), (0.5 * math.cos(a), 0.5 * math.sin(a), z + 0.5), (1.0 * math.cos(a), 1.0 * math.sin(a), z + 0.9)], [0.07, 0.045, 0.012], 6))
    v, y = birles(dal)
    top = birles([kure((r.uniform(-0.8, 0.8), r.uniform(-0.8, 0.8), r.uniform(2.3, 3.9)), r.uniform(0.55, 0.85), a=10, b=8) for _ in range(9)])
    p, nr = ornekle(d, top, 3600)
    p = p + d.n.normal(0, 0.09, p.shape)
    t = np.cross(nr, d.n.normal(0, 1, p.shape))
    t /= np.linalg.norm(t, axis=1)[:, None]
    q = np.cross(nr + d.n.normal(0, 0.5, p.shape), t)
    q /= np.linalg.norm(q, axis=1)[:, None]
    b = 0.085
    lv = np.stack([p - t * b, p + q * b * 0.55, p + t * b, p - q * b * 0.55], 1).reshape(-1, 3)
    me = bpy.data.meshes.new(f"Ağaç {k}")
    n1 = len(v)
    me.from_pydata([tuple(e) for e in v] + [tuple(e) for e in lv], [], y + [(n1 + i * 4, n1 + i * 4 + 1, n1 + i * 4 + 2, n1 + i * 4 + 3) for i in range(len(p))])
    ms = [d.mat("Kabuk", "#5a4030", 0.9)] + [d.mat("Yaprak", ton(renk, e), 0.6) for e in (0.75, 1.0, 1.15)]
    for e in ms:
        me.materials.append(e)
    me.polygons.foreach_set("material_index", [0] * len(y) + [1 + int(e) for e in d.n.integers(0, 3, len(p))])
    me.update()
    return me


def tas_agi(d, k, renk="#7d7a76", kose=1.0):
    v, y = kure((0, 0, 0), 1, a=16, b=11)
    v = np.sign(v) * np.abs(v) ** kose * np.array([1, 0.85, 0.65])
    v = np.array([p * (1 + 0.16 * gurultu(p[0] * 3 + k, p[1] * 3 + p[2] * 2, k)) for p in v])
    return ag(f"Taş {k}", (v, y), d.mat("Taş", renk, 0.85))


def mucevher_agi(d, renk):
    n = 8
    v = [(0, 0, -0.75)] + [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n), 0) for i in range(n)] + [(0.6 * math.cos(2 * math.pi * (i + 0.5) / n), 0.6 * math.sin(2 * math.pi * (i + 0.5) / n), 0.38) for i in range(n)]
    y = [(0, 1 + (i + 1) % n, 1 + i) for i in range(n)] + [(1 + i, 1 + (i + 1) % n, 1 + n + i) for i in range(n)] + [(1 + (i + 1) % n, 1 + n + (i + 1) % n, 1 + n + i) for i in range(n)] + [tuple(range(1 + n, 1 + 2 * n))]
    return ag(f"Mücevher {renk}", (np.array(v), y), d.mat("Mücevher", renk, 0.06, isik=0.22, parlak=1.0), True)


def esya(d, tur, ust, k, b, p):
    """Masal eşyaları; taban noktası k."""
    u = d.bos(p.get("ad") or tur, ust, k)
    u.scale = (b,) * 3
    if tur == "tas":
        d.koy("Taş", tas_agi(d, d.r.randint(1, 99), p.get("renk") or "#7d7a76"), u, (0, 0, 0.1), (0, 0, d.r.random() * 6), 0.24)
    elif tur in ("mucevher", "altin"):
        r = p.get("renk") or ("#e8b32a" if tur == "altin" else "#d92a4a")
        if tur == "altin":
            for i in range(9):
                d.koy("Altın", ag("Altın", tup([(0, 0, 0), (0, 0, 0.018)], [0.06, 0.06], 20), d.mat("Altın", r, 0.22, metal=1.0), True), u, (d.r.uniform(-0.1, 0.1), d.r.uniform(-0.08, 0.08), 0.012 * i), (d.r.uniform(-0.3, 0.3), d.r.uniform(-0.3, 0.3), 0))
        else:
            d.koy("Mücevher", mucevher_agi(d, r), u, (0, 0, 0.06), (0.25, 0.1, 0.3), 0.08)
    elif tur == "yuva":
        l = []
        for i in range(210):
            a, z = d.r.random() * 6.283, d.r.random()
            R = 0.2 + 0.1 * z + d.r.uniform(-0.03, 0.03)
            e, h = d.r.uniform(0.35, 0.9), 0.15 * z + d.r.uniform(-0.01, 0.02)
            l.append(tup([(R * math.cos(a), R * math.sin(a), h), ((R + 0.02) * math.cos(a + e / 2), (R + 0.02) * math.sin(a + e / 2), h + d.r.uniform(-0.02, 0.03)), (R * math.cos(a + e), R * math.sin(a + e), h + d.r.uniform(-0.03, 0.03))], [0.008, 0.007, 0.004], 5))
        d.koy("Yuva", ag("Yuva", birles(l), d.mat("Dal", "#6e4d30", 0.85)), u)
        d.koy("Yuva içi", ag("Yuva içi", kure((0, 0, 0.03), (0.23, 0.23, 0.07)), d.mat("Yuva içi", "#4a3320", 0.95)), u)
        for i, r in enumerate(p.get("renkler") or (["#d92a4a", "#2f7de0", "#27b06a", "#f0b32a", "#a34be0"] if p.get("icinde") != "yumurta" else [])):
            a = i * 1.257
            d.koy("Mücevher", mucevher_agi(d, r), u, (0.1 * math.cos(a), 0.1 * math.sin(a), 0.13), (d.r.uniform(-0.5, 0.5), d.r.uniform(-0.5, 0.5), a), 0.06)
        if p.get("icinde") == "yumurta":
            for i in range(3):
                d.koy("Yumurta", ag("Yumurta", kure((0, 0, 0), (0.06, 0.06, 0.08)), d.mat("Yumurta", "#cfe3e6", 0.4)), u, (0.09 * math.cos(i * 2.1), 0.09 * math.sin(i * 2.1), 0.14), (0.5, 0.3 * i, 0))
    elif tur == "kutuk":
        d.koy("Kütük", ag("Kütük", tup([(0, 0, 0), (0, 0, 0.08), (0, 0, 0.42)], [0.33, 0.27, 0.26], 22), d.mat("Kabuk", "#5a4030", 0.9)), u)
        d.koy("Kesit", ag("Kesit", tup([(0, 0, 0.415), (0, 0, 0.43)], [0.25, 0.245], 22), d.mat("Kesit", "#c79a63", 0.7), True), u)
    elif tur == "mantar":
        d.koy("Sap", ag("Sap", tup([(0, 0, 0), (0.01, 0, 0.12), (0, 0, 0.2)], [0.05, 0.035, 0.03], 14), d.mat("Mantar sapı", "#efe4cf", 0.7)), u)
        v, y = kure((0, 0, 0.19), (0.14, 0.14, 0.11))
        d.koy("Şapka", ag("Şapka", (np.where(v[:, 2:3] < 0.19, v * [1, 1, 0] + [0, 0, 0.18], v), y), d.mat("Mantar", p.get("renk") or "#c22a20", 0.35)), u)
        for i in range(9):
            a, t = i * 2.4, 0.25 + 0.1 * (i % 4)
            d.koy("Benek", ag("Benek", kure((0, 0, 0), (0.018, 0.018, 0.008)), d.mat("Benek", "#fbf6ea", 0.7)), u, (0.14 * math.sin(t * 2.2) * math.cos(a), 0.14 * math.sin(t * 2.2) * math.sin(a), 0.19 + 0.11 * math.cos(t * 2.2)))
    elif tur == "fener":
        d.koy("Fener", ag("Fener", birles([tup([(0, 0, 0), (0, 0, 0.03)], [0.08, 0.08], 14), tup([(0, 0, 0.2), (0, 0, 0.27)], [0.085, 0.02], 14)] + [tup([(0.07 * math.cos(i * 1.571), 0.07 * math.sin(i * 1.571), 0.02), (0.07 * math.cos(i * 1.571), 0.07 * math.sin(i * 1.571), 0.21)], [0.006, 0.006], 5) for i in range(4)]), d.mat("Demir", "#2a2622", 0.5, metal=0.8)), u)
        d.koy("Alev", ag("Alev", kure((0, 0, 0.11), (0.032, 0.032, 0.055)), d.mat("Alev", "#ffb04a", 0.5, isik=9.0)), u)
        l = bpy.data.lights.new("Fener ışığı", "POINT")
        l.energy, l.color, l.shadow_soft_size = 14 * b, (1, 0.62, 0.28), 0.06
        q = bpy.data.objects.new("Fener ışığı", l)
        q.parent, q.location = u, (0, -0.02, 0.12)
        d.kol.objects.link(q)
    elif tur == "peynir":
        v = [(0, 0, 0), (0.16, -0.06, 0), (0.16, 0.06, 0), (0, 0, 0.08), (0.16, -0.06, 0.08), (0.16, 0.06, 0.08)]
        d.koy("Peynir", ag("Peynir", (np.array(v) - [0.08, 0, 0], [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)]), d.mat("Peynir", "#f2c14a", 0.45), True), u)
        for x, z, r in ((-0.0, 0.045, 0.014), (0.04, 0.03, 0.011), (0.05, 0.06, 0.009)):
            d.koy("Delik", ag("Delik", kure((0, 0, 0), (r, 0.006, r), a=12, b=8), d.mat("Peynir deliği", "#b98422", 0.6)), u, (x, -0.0375 * (x + 0.08) / 0.1 * 0.62 - 0.012, z))
    elif tur == "elma":
        d.koy("Elma", ag("Elma", kure((0, 0, 0.07), (0.075, 0.075, 0.07)), d.mat("Elma", p.get("renk") or "#c4211f", 0.25)), u)
        d.koy("Sap", ag("Sap", tup([(0, 0, 0.13), (0.01, 0, 0.175)], [0.006, 0.004], 6), d.mat("Dal", "#4a3320", 0.8)), u)
    elif tur == "cicek":
        d.koy("Sap", ag("Sap", tup([(0, 0, 0), (0.01, 0, 0.14), (0, -0.01, 0.26)], [0.007, 0.006, 0.005], 6), d.mat("Sap", "#3f7a34", 0.7)), u)
        for i in range(7):
            a = i * 0.898
            d.koy("Taç yaprak", ag("Taç yaprak", kure((0.045, 0, 0), (0.042, 0.02, 0.008)), d.mat("Çiçek", p.get("renk") or "#e06aa0", 0.5)), u, (0, -0.015, 0.265), (0.9, 0, 0)).rotation_euler = (Matrix.Rotation(0.9, 3, "X") @ Matrix.Rotation(a, 3, "Z")).to_euler()
        d.koy("Göbek", ag("Göbek", kure((0, -0.02, 0.27), 0.02), d.mat("Göbek", "#f2c02e", 0.6)), u)
    elif tur == "cam":
        d.koy("Çam", cam_agi(d, d.r.randint(1, 50), d.hava == "kar", p.get("renk") or "#2f5a3c"), u, (0, 0, 0), (0, 0, d.r.random() * 6), 0.7)
    return u


def in_kapisi(d, x, y, kar, ot):
    """Tepeciğin içinde, taş kemerli yuvarlak yeşil ahşap kapı."""
    u = d.bos("İn", None, (x, y, 0))
    v, f = kure((0, 1.05, -0.1), (2.1, 1.35, 1.75), a=48, b=30)
    v = np.array([p + np.array([0, 0, 0.06 * gurultu(p[0] * 2, p[1] * 2)]) for p in v])
    d.koy("Tepecik", ag("Tepecik", (v, f), d.mat("Kar" if kar else "Toprak", "#eef4fb" if kar else "#4d5a2c", 0.8)), u)
    if not kar:
        tuy(d, "Tepecik otu", (v, [q for q in f if v[q[0]][2] > 0.02]), 26000, 0.11, lambda p: np.tile(rgb(ot), (len(p), 1)), (0, -0.2, -0.3), u, d.mat("Ot", tuylu="kurk", puruz=0.7), en=0.008, kabar=0.75)
    R, z0, yk = 0.62, 0.66, -0.42
    d.koy("Eşik karanlığı", ag("Eşik karanlığı", tup([(0, yk + 0.02, z0), (0, yk + 0.9, z0)], [R * 1.12, R * 1.12], 32), d.mat("Karanlık", "#0f0a08", 0.9)), u)
    for i in range(20):
        a = 2 * math.pi * i / 20
        if math.sin(a) < -0.86:
            continue
        d.koy("Kemer taşı", tas_agi(d, i + 3, ("#8a857e", "#77726c", "#98928a")[i % 3], 0.45), u, ((R + 0.13) * math.cos(a), yk - 0.03, z0 + (R + 0.13) * math.sin(a)), (0, -a, 0), (0.13, 0.15, 0.135))
    kp = d.bos("Kapı", u, (-R, yk - 0.05, z0))
    renk = "#2f6a3f"
    for i in range(7):
        q = -R + (i + 0.5) * 2 * R / 7
        h = math.sqrt(max(0.02, R * R - q * q))
        w = R / 7 - 0.006
        vv = [(q + a * w, b * 0.035, c * h * (1 if a * q < 0 else 1)) for c in (-1, 1) for b in (-1, 1) for a in (-1, 1)]
        for j, (a, b, c) in enumerate([(a, b, c) for c in (-1, 1) for b in (-1, 1) for a in (-1, 1)]):
            vv[j] = (vv[j][0], vv[j][1], c * math.sqrt(max(0.015, R * R - vv[j][0] ** 2)))
        o = d.koy("Kapı tahtası", ag("Kapı tahtası", (np.array(vv), [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]), d.mat("Kapı", ton(renk, 0.85 + 0.06 * (i % 3)), 0.55), True), kp, (R, 0, 0))
        b = o.modifiers.new("Pah", "BEVEL")
        b.width, b.segments = 0.01, 2
    demir = d.mat("Demir", "#2a2622", 0.45, metal=0.8)
    for z in (-0.26, 0.26):
        d.koy("Menteşe", ag("Menteşe", tup([(0.1, -0.045, z), (0.75, -0.045, z), (0.95, -0.045, z)], [0.028, 0.022, 0.004], 8), demir), kp)
    d.koy("Tokmak", ag("Tokmak", kure((R * 1.6, -0.075, 0), 0.045), d.mat("Pirinç", "#c9982e", 0.25, metal=1.0)), kp)
    esya(d, "fener", u, (R + 0.42, yk - 0.22, 1.0), 1.0, {})
    d.koy("Fener kolu", ag("Fener kolu", tup([(R + 0.3, yk + 0.25, 1.38), (R + 0.42, yk - 0.2, 1.38), (R + 0.42, yk - 0.22, 1.26)], [0.018, 0.016, 0.01], 8), demir), u)
    return kp


HAVA_RENK = {  # sis rengi, sis uzaklığı, gök, zemin, ot, çam
    "kar": ("#cbd8e6", 26, "#b8cbe0", "#eef4fb", "#cfd8c8", "#3a5a4a"), "yesil": ("#cfe2cf", 34, "#a9d0ea", "#5a7a34", "#5f8f2f", "#2f5f36"),
    "sonbahar": ("#ead2b0", 30, "#e6c9a4", "#7a5a30", "#a8842f", "#5a6a34")}


def kur(sc, kol, f, s, sira):
    import film as fl
    mek = s.get("mekan") or "orman"
    s["mekan"] = mek
    hava, zaman = s.get("hava"), s.get("zaman") or f.get("zaman") or "gunduz"
    tur = "kar" if hava == "kar" or mek == "orman_kar" else "sonbahar" if mek == "orman_sonbahar" else "yesil"
    if mek == "orman_kar" and not hava:
        hava = s["hava"] = "kar"
    if mek == "orman_sonbahar" and not hava:
        hava = "yaprak"
    sis, uz, gok, zem, ot, cam_ = HAVA_RENK[tur]
    if zaman == "gece":
        sis, gok = "#1c2a4a", "#22345e"
    elif zaman == "aksam":
        sis, gok = "#e8a878", "#d88a6a"
    d = Dunya(kol, zaman, "kar" if tur == "kar" else hava, (sis, uz), sira * 17 + 3)
    en = fl.BICIM[f["bicim"]][0] / 16
    # ışık
    w = bpy.data.worlds.new(f"Gök {sira + 1}")
    if not w.node_tree:
        w.use_nodes = True
    sc.world = w
    nt = w.node_tree
    b = next(n for n in nt.nodes if n.type == "BACKGROUND")
    lp, k1, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeMixShader")
    b.inputs[0].default_value, b.inputs[1].default_value = mt.renk(gok), {"gece": 0.5, "aksam": 0.5}.get(zaman, 0.55)
    k1.inputs[0].default_value = mt.renk(sis)
    cik = next(n for n in nt.nodes if n.type == "OUTPUT_WORLD")
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
    nt.links.new(b.outputs[0], mx.inputs[1])
    nt.links.new(k1.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], cik.inputs[0])
    for ad, e, renk, don, aci in (("Güneş", {"gece": 1.1, "aksam": 2.4}.get(zaman, 2.5), {"gece": (0.55, 0.7, 1), "aksam": (1, 0.6, 0.35)}.get(zaman, (1, 0.9, 0.76)), (50, 0, -42), 0.09),
                                  ("Arka ışık", {"gece": 1.2, "aksam": 1.5}.get(zaman, 1.2), {"gece": (0.5, 0.65, 1)}.get(zaman, (1, 0.93, 0.85)), (-58, 0, 24), 0.2)):
        l = bpy.data.lights.new(ad, "SUN")
        l.energy, l.color, l.angle = e, renk, aci
        o = bpy.data.objects.new(ad, l)
        o.rotation_euler = [math.radians(q) for q in don]
        kol.objects.link(o)
    # zemin
    dalda = mek == "yuva"
    z0 = -2.6 if dalda else 0.0
    nx, ny = 70, 60
    v, y = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, q = -22 + 44 * i / nx, -4 + 40 * (j / ny) ** 1.6
            duz = min(1, max(0, (math.hypot(x * 0.8, q) - 1.6) / 4))
            v.append((x, q, z0 + 0.38 * duz * gurultu(x, q, sira) + 0.02 * q * duz + 0.015 * gurultu(x * 4, q * 4)))
    y = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    d.koy("Zemin", ag("Zemin", (np.array(v), y), d.mat("Kar" if tur == "kar" else "Zemin", zem, 0.75)))
    if tur != "kar" and not dalda:
        yk = [q for q in y if abs(v[q[0]][0]) < 5 and v[q[0]][1] < 7]
        tuy(d, "Çimen", (np.array(v), yk), 60000, lambda p: 0.1 + 0.05 * np.sin(p[:, 0] * 3) * np.cos(p[:, 1] * 2), lambda p: np.tile(rgb(ot), (len(p), 1)) * (0.85 + 0.3 * np.sin(p[:, 0] * 1.3 + p[:, 1])[:, None]), (0.2, -0.3, 0), None,
            d.mat("Ot", tuylu="kurk", puruz=0.7), en=0.007, kabar=0.85)
    # ağaçlar
    if mek != "cayir":
        if tur == "sonbahar" :
            t = [yaprakli_agi(d, i, r) for i, r in enumerate(("#c8641f", "#d99a26", "#a8371f"))]
        else:
            t = [cam_agi(d, i, tur == "kar", ton(cam_, 0.85 + 0.15 * i)) for i in range(3)]
        for i in range(34):
            q = 3.6 + 20 * (i / 34) ** 1.1
            x = d.r.uniform(-1, 1) * (3.5 + q * 0.75)
            if q < 6.5 and abs(x) < 1.7:
                x = math.copysign(1.7 + d.r.random(), x)
            if mek == "inler" and q < 5.5:
                x = math.copysign(max(abs(x), 2.9), x)
            d.koy("Ağaç", t[i % 3], None, (x, q, z0 + 0.38 * gurultu(x, q, sira) * min(1, q / 4) - 0.05), (0, 0, d.r.random() * 6), d.r.uniform(0.8, 1.35))
        for i in range(8):
            d.koy("Taş", tas_agi(d, i), None, ((-1) ** i * d.r.uniform(1.0, 2.6), d.r.uniform(0.4, 3), z0), (0, 0, d.r.random() * 6), d.r.uniform(0.1, 0.24))
    if mek == "inler":
        in_kapisi(d, float(s.get("kapi_x", 0.35)) * 1.2, 1.35, tur == "kar", ot)
    taban, yuks = 0.0, None
    if dalda:
        n = [(-3 + 6 * i / 12, 0.12 * math.sin(i * 0.8), -0.12 + 0.05 * math.sin(i * 0.9 + 1)) for i in range(13)]
        l = [tup(n, [0.17 - 0.006 * i for i in range(13)], 14)]
        for x, yon in ((-1.5, 1), (0.95, 1), (1.9, -1)):
            l.append(tup([(x, 0, -0.05), (x + 0.3, 0.1, 0.25 * yon), (x + 0.75, 0.15, 0.42 * yon), (x + 1.2, 0.1, 0.75 * yon)], [0.06, 0.045, 0.03, 0.008], 8))
        d.koy("Dal", ag("Dal", birles(l), d.mat("Kabuk", "#5a4030", 0.9)))
        if tur == "kar":
            d.koy("Daldaki kar", ag("Daldaki kar", tup([(a, b_, c + 0.075) for a, b_, c in n], [0.125 - 0.004 * i for i in range(13)], 12), d.mat("Kar", "#eef4fb", 0.6)))
        taban = 0.02
        yuks = lambda x: float(np.interp(x, [q[0] for q in n], [q[2] + (0.17 - 0.006 * i if tur != "kar" else 0.195 - 0.004 * i) for i, q in enumerate(n)])) - 0.03  # noqa: E731
    # oyuncular
    ks = s.get("karakterler") or []
    W = (1.55 if len(ks) <= 1 else 2.0) * (1 if en < 0.7 else 1.9 if en > 1.2 else 1.3)
    kayit, oy, tip = Kayit(), {}, []
    for i, k in enumerate(ks):
        x = float(k.get("x") or 0)
        if not k.get("bakis"):
            ort = sum(float(q.get("x") or 0) for q in ks) / len(ks)
            k["bakis"] = "on" if len(ks) == 1 else "sag" if x < ort else "sol"
        yer = (x * W / 2, float(k.get("derinlik") or 0), (yuks(x * W / 2) if yuks else taban) + float(k.get("yukseklik") or 0))
        c = (Kus if k["tur"] in KANATLI else Memeli)(d, k, yer, float(k.get("boyut") or 1), s["T"], sira * 10 + i)
        oy[k["ad"]] = c.oyun
        tip.append(c)
        if e := k.get("elde"):
            e = {"tur": e} if isinstance(e, str) else e
            if isinstance(c, Kus):
                esya(d, e["tur"], c.kafa, (0, c.agiz_yer[1], c.agiz_yer[2] - 0.05), 0.85, e)
            else:
                esya(d, e["tur"], c.kol["L" if k["bakis"] == "sol" else "R"][2], (0, -0.05, -0.06), 1.0, e)
    fl.basla_konusma(s, oy)
    n = s["kare"]
    for c in tip:
        c.oynat(kayit, n, W)
    for i, p in enumerate(s.get("nesneler") or []):
        taban = yuks(float(p.get("x") or 0) * W / 2) if yuks else 0.0
        dis = d.bos("Yer " + (p.get("ad") or p["tur"]), None, (float(p.get("x") or 0) * W / 2, float(p.get("derinlik", -0.15 if p["tur"] != "cam" else 1)), taban + float(p.get("yukseklik") or 0)))
        esya(d, p["tur"], dis, (0, 0, 0), float(p.get("boyut") or 1), p)
        a, g = float(p.get("saniye") or 0), p.get("git") or {}
        for k in range(n + 1):
            t = k / FPS
            u = max(0, (t - a) / 0.35)
            e = (1 - math.exp(-5 * u) * math.cos(u * 7)) if a > 0 else 1
            for j in range(3):
                kayit.yaz(dis, "scale", j, k + 1, max(e if t >= a else 0, 1e-4))
            if g:
                q = yum((t - float(g.get("saniye") or 0)) / float(g.get("sure") or 1))
                x0 = float(p.get("x") or 0)
                kayit.yaz(dis, "location", 0, k + 1, (x0 + (float(g.get("x", x0)) - x0) * q) * W / 2)
                h0 = float(p.get("yukseklik") or 0)
                kayit.yaz(dis, "location", 2, k + 1, taban + h0 + (float(g.get("yukseklik", h0)) - h0) * q + float(g.get("yay") or 0) * math.sin(math.pi * q))
    # hava
    if hava in ("kar", "yaprak", "yagmur"):
        me = ag("Kar tanesi", kure((0, 0, 0), 0.011, a=6, b=4), d.mat("Kar tanesi", "#ffffff", 0.5, isik=0.5)) if hava == "kar" else None
        ym = [ag(f"Düşen yaprak {i}", tuy_yaprak(0.09, 0.026, 0.3), d.mat("Yaprak", r, 0.6)) for i, r in enumerate(("#c8641f", "#d99a26", "#a8371f"))] if hava == "yaprak" else None
        dm = ag("Damla", tup([(0, 0, 0), (0.01, 0, 0.16)], [0.002, 0.002], 4), d.mat("Damla", "#cfe0f2", 0.2, isik=0.3)) if hava == "yagmur" else None
        for i in range({"kar": 230, "yaprak": 34, "yagmur": 200}[hava]):
            x, q, h0 = d.r.uniform(-1.8, 1.8), d.r.uniform(-2.2, 4), d.r.uniform(0, 4.5)
            hiz = {"kar": d.r.uniform(0.35, 0.7), "yaprak": d.r.uniform(0.35, 0.6), "yagmur": d.r.uniform(6, 8)}[hava]
            o = d.koy(hava.capitalize(), me or dm or ym[i % 3], None, (x, q, 0), (d.r.random() * 3, 0, d.r.random() * 6), d.r.uniform(0.6, 1.5) if hava == "kar" else 1.0)
            for k in range(0, n + 1, 2 if hava != "yagmur" else 1):
                t = k / FPS
                kayit.yaz(o, "location", 2, k + 1, 3.6 - (h0 + hiz * t) % 4.5)
                if hava != "yagmur":
                    kayit.yaz(o, "location", 0, k + 1, x + 0.12 * math.sin(t * 1.4 + i))
                if hava == "yaprak":
                    kayit.yaz(o, "rotation_euler", 0, k + 1, 1.2 * math.sin(t * 2 + i))
    # kamera
    kd = bpy.data.cameras.new("Kamera")
    kd.sensor_fit, kd.sensor_height, kd.lens, kd.clip_end, kd.clip_start = "VERTICAL", 24, 32, 120, 0.05
    kam = bpy.data.objects.new("Kamera", kd)
    kol.objects.link(kam)
    sc.camera = kam
    yari = math.atan(12 / 32)
    km = s.get("kamera") or {}
    km = {"hareket": km} if isinstance(km, str) else km
    od = next((c for c in tip if c.p["ad"] == km.get("odak")), tip[0] if tip else None)
    boy = max([c.s * (1.15 if isinstance(c, Memeli) else 0.78) for c in tip] or [1.0])
    gen = max(W * 1.12 / en if en < 1.2 else boy * 2.0, boy * 1.9)
    D = gen / 2 / math.tan(yari)
    hd = Vector((0, 0, taban + boy * 0.62 - gen * 0.03))
    oy_ = Vector((od.k.x, 0, od.k.z + od.s * (0.92 if isinstance(od, Memeli) else 0.6) - gen * 0.03)) if od else hd
    for k in range(n + 1):
        z, o, dx, dy = fl.kamera_yolu(km.get("hareket"), k / FPS, s["T"])
        h = hd.lerp(oy_, o)
        yer = h + Vector((dx * W * 0.5 + 0.12 * gen * (1 if sira % 2 else -1), -D / z, gen * 0.1 + dy * 0.2))
        q = (h + Vector((dx * W * 0.4, 0, dy * 0.2)) - yer).to_track_quat("-Z", "Y").to_euler()
        for j in range(3):
            kayit.yaz(kam, "location", j, k + 1, yer[j])
            kayit.yaz(kam, "rotation_euler", j, k + 1, q[j])
    if f.get("altyazi", True) and s.get("metin"):
        c = Cizer("masal", kol, "gunduz", fl.BICIM[f["bicim"]][0])
        a = fl.altyazi(c, s, kayit, "masal", s.get("altyazi_yeri") or f.get("altyazi_yeri"))
        a.parent, a.location, a.rotation_euler = kam, (0, 0, -1.5), (-math.pi / 2, 0, 0)
        o = 2 * math.tan(yari) * 1.5 / 16
        a.scale = (o, o, o)
        for e in kol.objects:                            # altyazı sahneye gölge ve ışık vermesin
            if e.type == "FONT":
                e.visible_shadow = e.visible_diffuse = e.visible_glossy = False
    kayit.bitir()
