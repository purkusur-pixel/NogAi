"""Düz (2B) çizim motoru: konturlu, gölgeli, parlayan veya mürekkep gibi çizilen şekiller. Ekran düzlemi XZ, kamera -Y'den bakar."""
import colorsys
import math
import random
import re
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

import motor as mt

VERI = Path(__file__).resolve().parents[1] / "veri"
KAT = 0.01                                               # iki katman arası derinlik

TARZ = {
    "cizgi": {"kontur": "#1c1210", "w": 0.085, "yazi": "Baloo2.ttf"},
    "koyu": {"kontur": "#05070f", "w": 0.05, "yazi": "Poppins.ttf"},
    "parsomen": {"kontur": "#4a2f1c", "w": 0.035, "yazi": "PatrickHand.ttf"},
    "masal": {"kontur": "#20140c", "w": 0.0, "yazi": "Baloo2.ttf"},
}


# ------------------------------------------------------------------ eğriler
def elips(x, y, rx, ry=None, n=48, a0=0.0, a1=360.0):
    ry = rx if ry is None else ry
    tam = abs(a1 - a0) >= 360
    k = n if tam else n + 1
    return [(x + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(k)]


def dik(x, y, w, h, r=0.12):
    """Merkezi x, tabanı y olan köşeleri yuvarlak dikdörtgen."""
    r = min(r, w / 2, h / 2)
    if r <= 0:
        return [(x - w / 2, y), (x + w / 2, y), (x + w / 2, y + h), (x - w / 2, y + h)]
    out = []
    for cx, cy, a in ((x + w / 2 - r, y + r, -90), (x + w / 2 - r, y + h - r, 0), (x - w / 2 + r, y + h - r, 90), (x - w / 2 + r, y + r, 180)):
        out += elips(cx, cy, r, r, 6, a, a + 90)
    return out


def yumusak(n, kapali=True, adim=8):
    """Noktalardan geçen yumuşak eğri (Catmull-Rom)."""
    m, out = len(n), []
    for i in range(m if kapali else m - 1):
        p = [n[(i + k) % m] if kapali else n[min(max(i + k, 0), m - 1)] for k in (-1, 0, 1, 2)]
        for j in range(adim):
            t = j / adim
            out.append(tuple(0.5 * (2 * p[1][e] + (p[2][e] - p[0][e]) * t + (2 * p[0][e] - 5 * p[1][e] + 4 * p[2][e] - p[3][e]) * t * t
                                    + (3 * p[1][e] - p[0][e] - 3 * p[2][e] + p[3][e]) * t ** 3) for e in (0, 1)))
    return out if kapali else out + [tuple(n[-1])]


def kapsul(x0, y0, r0, x1, y1, r1):
    """Ucu yuvarlak, incelen kol veya bacak parçası."""
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    return elips(x0, y0, r0, r0, 14, a + 90, a + 270) + elips(x1, y1, r1, r1, 14, a - 90, a + 90)


def svg_yol(d):
    """SVG yol yazısını çizgilere çevirir (y aşağı kalır): [(noktalar, kapalı)]. M L H V C S Q T A Z."""
    par = re.findall(r"[a-zA-Z]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", str(d))
    out, cur, i, k, x, y, bx, by, cx, cy, onceki = [], [], 0, "", 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, ""

    def al(n):
        nonlocal i
        v = [float(z) for z in par[i:i + n]]
        if len(v) < n:
            raise ValueError(f"SVG yolu eksik: {d[:60]}")
        i += n
        return v

    while i < len(par):
        if par[i].isalpha():
            k = par[i]
            i += 1
        g, b = k.islower(), k.upper()
        ox, oy = (x, y) if g else (0.0, 0.0)
        if b == "Z":
            if cur:
                out.append((cur, True))
            cur, x, y = [], bx, by
        elif b == "M":
            if len(cur) > 1:
                out.append((cur, False))
            a = al(2)
            x, y = bx, by = a[0] + ox, a[1] + oy
            cur, k = [(x, y)], "l" if g else "L"
        else:
            if b not in "LHVCSQTA":
                raise ValueError(f"SVG yolunda bilinmeyen komut: {k}")
            cur = cur or [(x, y)]
            if b == "L":
                a = al(2)
                x, y = a[0] + ox, a[1] + oy
                cur.append((x, y))
            elif b == "H":
                x = al(1)[0] + ox
                cur.append((x, y))
            elif b == "V":
                y = al(1)[0] + oy
                cur.append((x, y))
            elif b in "CSQT":
                a = al({"C": 6, "S": 4, "Q": 4, "T": 2}[b])
                p = [(a[j] + ox, a[j + 1] + oy) for j in range(0, len(a), 2)]
                if b in "ST":
                    p.insert(0, (2 * x - cx, 2 * y - cy) if onceki in ("CS" if b == "S" else "QT") and onceki else (x, y))
                q = [(x, y), *p]
                for j in range(1, 13):
                    t, u = j / 12, 1 - j / 12
                    w = (u ** 3, 3 * u * u * t, 3 * u * t * t, t ** 3) if len(q) == 4 else (u * u, 2 * u * t, t * t)
                    cur.append((sum(c * z[0] for c, z in zip(w, q)), sum(c * z[1] for c, z in zip(w, q))))
                (cx, cy), (x, y) = q[-2], q[-1]
            else:
                rx, ry, don, buyuk, yon, x1, y1 = al(7)
                x1, y1, rx, ry = x1 + ox, y1 + oy, abs(rx), abs(ry)
                f = math.radians(don)
                c, s_ = math.cos(f), math.sin(f)
                dx, dy = (x - x1) / 2, (y - y1) / 2
                xp, yp = c * dx + s_ * dy, -s_ * dx + c * dy
                if rx * ry == 0 or (xp == 0 and yp == 0):
                    cur.append((x1, y1))
                else:
                    o = math.sqrt(max(1.0, (xp / rx) ** 2 + (yp / ry) ** 2))
                    rx, ry = rx * o, ry * o
                    v = (rx * yp) ** 2 + (ry * xp) ** 2
                    m = math.sqrt(max(0.0, ((rx * ry) ** 2 - v) / v)) * (-1 if bool(buyuk) == bool(yon) else 1)
                    mx, my = m * rx * yp / ry, -m * ry * xp / rx
                    a0 = math.atan2((yp - my) / ry, (xp - mx) / rx)
                    a1 = math.atan2((-yp - my) / ry, (-xp - mx) / rx)
                    fark = (a1 - a0) % (2 * math.pi) if yon else -((a0 - a1) % (2 * math.pi))
                    for j in range(1, 17):
                        t = a0 + fark * j / 16
                        ex, ey = rx * math.cos(t), ry * math.sin(t)
                        cur.append((c * ex - s_ * ey + c * mx - s_ * my + (x + x1) / 2, s_ * ex + c * ey + s_ * mx + c * my + (y + y1) / 2))
                x, y = x1, y1
        onceki = b
    if len(cur) > 1:
        out.append((cur, False))
    return out


# ------------------------------------------------------------------ renk ve malzeme
def ton(h, k):
    """Rengi koyultur (k<1) veya açar (k>1)."""
    h = str(h).lstrip("#")
    r = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    r = [c * k for c in r] if k <= 1 else [c + (1 - c) * (k - 1) for c in r]
    return "#" + "".join(f"{round(min(1, max(0, c)) * 255):02x}" for c in r)


def karis(a, b, t):
    a, b = str(a).lstrip("#"), str(b).lstrip("#")
    return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02x}" for i in (0, 2, 4))


class Cizer:
    """Bir sahnenin çizim yüzeyi: şekilleri nesneye çevirir."""

    def __init__(self, tarz, kol, zaman="gunduz", en=9.0):
        self.tarz, self.kol, self.zaman, self.en = tarz, kol, zaman, en
        self.w = TARZ[tarz]["w"]
        self.rnd = random.Random(7)
        self.figur = False                               # karakterler gecede biraz daha aydınlık kalır
        self.isik = False                                # True iken renk geceye çevrilmez
        self.kok = self.bos("Dünya")
        self.salinim = []                                # sürekli hareketler (esya.salla)
        self.cizilen = []                                # parşömende sırayla çizilecek nesneler

    # -------- renk
    def pal(self, h):
        h = str(h)
        if self.isik:
            return h
        if self.tarz == "koyu":
            r = [int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
            t, l, d = colorsys.rgb_to_hls(*r)
            r = colorsys.hls_to_rgb(t, l * 0.9, d * 0.88)
            return karis("#" + "".join(f"{round(c * 255):02x}" for c in r), "#1f2c58", 0.17)
        if self.tarz == "parsomen":
            return karis(h, "#efe2c0", 0.35)
        if self.zaman == "gece":
            return karis(ton(h, 0.84), "#26306a", 0.2) if self.figur else karis(ton(h, 0.62), "#1a2350", 0.38)
        if self.zaman == "aksam":
            return karis(h, "#e0743a", 0.2)
        return h

    def mat(self, h, tur="golge"):
        """tur: golge (yumuşak iki ton), duz, isik (parlayan hale), kontur."""
        h = h if tur in ("kontur", "isik") else self.pal(h)
        ciz = self.tarz == "parsomen" and tur != "isik"
        ad = f"{'Kontur' if tur == 'kontur' else 'Boya'} {h} {tur}{' çizilen' if ciz else ''}"
        if m := bpy.data.materials.get(ad):
            return m
        m = bpy.data.materials.new(ad)
        if not m.node_tree:
            m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        N, L = nt.nodes.new, nt.links.new
        cik, em = N("ShaderNodeOutputMaterial"), N("ShaderNodeEmission")
        em.inputs["Color"].default_value = m.diffuse_color = mt.renk(h)
        son = em.outputs[0]
        if tur == "golge":
            k, a = N("ShaderNodeTexCoord"), N("ShaderNodeSeparateXYZ")
            L(k.outputs["Generated"], a.inputs[0])
            t = N("ShaderNodeMath")
            t.operation, t.inputs[1].default_value = "MULTIPLY_ADD", -0.3
            L(a.outputs["X"], t.inputs[0])
            L(a.outputs["Z"], t.inputs[2])
            r = N("ShaderNodeValToRGB")
            e = r.color_ramp.elements
            kuv = 0.5 if self.tarz == "parsomen" else 1.0
            r.color_ramp.interpolation = "EASE"
            e[0].position, e[0].color = 0.0, mt.renk(ton(h, 1 - 0.24 * kuv))
            e[1].position, e[1].color = 0.4, mt.renk(h)
            u = e.new(0.85)
            u.color = mt.renk(ton(h, 1 + 0.13 * kuv))
            L(t.outputs[0], r.inputs[0])
            L(r.outputs[0], em.inputs["Color"])
        if tur == "isik" or ciz:
            say, karis_ = N("ShaderNodeBsdfTransparent"), N("ShaderNodeMixShader")
            L(say.outputs[0], karis_.inputs[1])
            L(em.outputs[0], karis_.inputs[2])
            oz = N("ShaderNodeAttribute")
            oz.attribute_type = "OBJECT"
            if tur == "isik":                            # ortası parlak, kenarı sönen hale
                oz.attribute_name = "guc"
                k, u = N("ShaderNodeTexCoord"), N("ShaderNodeVectorMath")
                u.operation = "LENGTH"
                L(k.outputs["Object"], u.inputs[0])
                r = N("ShaderNodeMapRange")
                r.interpolation_type = "SMOOTHERSTEP"
                r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = 1.0, 0.0
                L(u.outputs["Value"], r.inputs["Value"])
                c = N("ShaderNodeMath")
                c.operation = "MULTIPLY"
                L(r.outputs["Result"], c.inputs[0])
                L(oz.outputs["Fac"], c.inputs[1])
                L(c.outputs[0], karis_.inputs[0])
            elif tur == "kontur":                        # kalem ucu "ciz" değerine kadar ilerler
                oz.attribute_name = "ciz"
                b, c = N("ShaderNodeAttribute"), N("ShaderNodeMath")
                b.attribute_name, c.operation = "boy", "LESS_THAN"
                L(b.outputs["Fac"], c.inputs[0])
                L(oz.outputs["Fac"], c.inputs[1])
                L(c.outputs[0], karis_.inputs[0])
            else:
                oz.attribute_name = "dolgu"
                L(oz.outputs["Fac"], karis_.inputs[0])
            son = karis_.outputs[0]
        L(son, cik.inputs["Surface"])
        return m

    # -------- nesne
    def bos(self, ad, ust=None, x=0.0, y=0.0, z=0.0):
        o = bpy.data.objects.new(ad, None)
        o.empty_display_size = 0.15
        o.parent = ust or getattr(self, "kok", None)
        o.location = (x, -z * KAT, y)
        self.kol.objects.link(o)
        return o

    def _ag(self, ad, v, f, m, ust, z, boy=None):
        me = bpy.data.meshes.new(ad)
        me.from_pydata([(p[0], 0.0, p[1]) for p in v], [], f)
        if boy is not None:
            a = me.attributes.new("boy", "FLOAT", "POINT")
            a.data.foreach_set("value", boy)
        me.materials.append(m)
        o = bpy.data.objects.new(ad, me)
        o.parent, o.location = ust or self.kok, (0, -z * KAT, 0)
        self.kol.objects.link(o)
        return o

    def cizgi(self, n, renk=None, w=None, ust=None, z=0.0, ad="Çizgi", kapali=False, sivri=False):
        """Kalınlığı olan çizgi; uçları yuvarlak, istenirse sivrilir."""
        w = (w or self.w)
        n = [n[0]] + [b for a, b in zip(n, n[1:]) if math.dist(a, b) > 1e-5]
        if kapali and math.dist(n[0], n[-1]) < 1e-5:
            n = n[:-1]
        m = len(n)
        if m < 2:
            n, m = [n[0], (n[0][0] + 1e-3, n[0][1])], 2
        if self.tarz == "parsomen":                      # elle çizilmiş gibi hafif titrek
            f = self.rnd.random() * 9
            t = min(0.02, 0.025 * max(max(q[e] for q in n) - min(q[e] for q in n) for e in (0, 1)))
            n = [(x + t * math.sin(i * 0.9 + f), y + t * math.cos(i * 0.7 + f)) for i, (x, y) in enumerate(n)]
        uz = [0.0]
        for i in range(m if kapali else m - 1):
            uz.append(uz[-1] + math.dist(n[i], n[(i + 1) % m]))
        top = uz[-1] or 1
        v, f, b = [], [], []

        def gen(i):
            t = uz[min(i, len(uz) - 1)] / top
            k = min(1.0, 4 * t + 0.25, 4 * (1 - t) + 0.25) if sivri and not kapali else 1.0
            return w * k

        for i in range(m if kapali else m - 1):
            p, q = n[i], n[(i + 1) % m]
            L = math.dist(p, q) or 1e-6
            nx, ny = -(q[1] - p[1]) / L, (q[0] - p[0]) / L
            a, c, s = gen(i), gen(i + 1), len(v)
            v += [(p[0] + nx * a, p[1] + ny * a), (p[0] - nx * a, p[1] - ny * a), (q[0] - nx * c, q[1] - ny * c), (q[0] + nx * c, q[1] + ny * c)]
            b += [uz[i] / top] * 2 + [uz[i + 1] / top] * 2
            f.append((s, s + 1, s + 2, s + 3))
        for i in range(m):                               # köşe ve uç yuvarlaklığı
            if (kapali or 0 < i < m - 1):
                p, q, r = n[i - 1], n[i], n[(i + 1) % m]
                a = math.atan2(q[1] - p[1], q[0] - p[0]) - math.atan2(r[1] - q[1], r[0] - q[0])
                kose = (14 if w > 0.14 and abs(a) > 1e-3 else 0) if abs(math.sin(a / 2)) < 0.02 else 5 if abs(math.sin(a / 2)) < 0.2 else 10
            else:
                kose = 12
            if kose:
                s, g = len(v), gen(i)
                v += elips(n[i][0], n[i][1], g, g, kose)
                b += [uz[i] / top] * kose
                f.append(tuple(range(s, s + kose)))
        o = self._ag(ad, v, f, self.mat(renk or TARZ[self.tarz]["kontur"], "kontur"), ust, z, b)
        if self.tarz == "parsomen":
            o["ciz"] = 1.1
            self.cizilen.append((o, "ciz", top))
        return o

    def sekil(self, n, renk, ust=None, z=0.0, ad="Şekil", kontur=True, tur="golge", delik=None, kz=None, w=None, kr=None):
        """Dolu şekil. kontur=False çizgisiz; kz konturu daha geriye alır (birleşen parçalar için)."""
        # aynı yerdeki komşu noktalar üçgenlemeyi bozar
        t = [[p for i, p in enumerate(h) if math.dist(p, h[i - 1]) > 1e-5] for h in [n, *(delik or [])]]
        v = [p for h in t for p in h]
        f = tessellate_polygon([[Vector((*p, 0)) for p in h] for h in t])
        o = self._ag(ad, v, f, self.mat(renk, tur), ust, z)
        if self.tarz == "parsomen" and tur != "isik":
            o["dolgu"] = 1.0
            self.cizilen.append((o, "dolgu", 0.0))
        if kontur:
            for h in t:
                self.cizgi(h, kr, w, ust, (z - 0.4) if kz is None else kz, ad + " kontur", True)
        return o

    def hale(self, x, y, r, renk="#ffd98a", guc=0.8, ust=None, z=0.0, ad="Işık"):
        """Yumuşak parlama."""
        o = self._ag(ad, elips(0, 0, 1, 1, 24), [tuple(range(24))], self.mat(renk, "isik"), ust, z)
        o.location.x, o.location.z, o.scale = x, y, (r, r, r)
        o["guc"] = float(guc)
        if self.tarz == "parsomen":
            self.cizilen.append((o, "guc", 0.0))
        return o

    def zemin_rengi(self, ust, alt, orta=None, ad="Gökyüzü", z=0.0):
        """Ekranı dolduran düşey renk geçişi."""
        g, o = self.en / 2 + 6, None
        v, f, me = [(-g, -14), (g, -14), (g, 14), (-g, 14)], [(0, 1, 2, 3)], f"Geçiş {ust} {orta} {alt}"
        m = bpy.data.materials.get(me)
        if not m:
            m = bpy.data.materials.new(me)
            if not m.node_tree:
                m.use_nodes = True
            nt = m.node_tree
            nt.nodes.clear()
            N, L = nt.nodes.new, nt.links.new
            cik, em, k, a, r = N("ShaderNodeOutputMaterial"), N("ShaderNodeEmission"), N("ShaderNodeTexCoord"), N("ShaderNodeSeparateXYZ"), N("ShaderNodeValToRGB")
            e = r.color_ramp.elements
            e[0].position, e[0].color, e[1].position, e[1].color = 0.2, mt.renk(alt), 0.82, mt.renk(ust)
            if orta:
                e.new(0.5).color = mt.renk(orta)
            L(k.outputs["Generated"], a.inputs[0])
            L(a.outputs["Z"], r.inputs[0])
            L(r.outputs[0], em.inputs[0])
            L(em.outputs[0], cik.inputs[0])
        o = self._ag(ad, v, f, m, None, z)
        return o

    def kagit(self, orta="#f7ecd0", kenar="#b38d58", z=0.0):
        """Eskimiş kâğıt: ortası açık, kenarı koyu, hafif lekeli tek yüzey."""
        m = bpy.data.materials.get("Kâğıt")
        x, y = self.en / 2, 8.0
        if not m:
            m = bpy.data.materials.new("Kâğıt")
            if not m.node_tree:
                m.use_nodes = True
            nt = m.node_tree
            nt.nodes.clear()
            N, L = nt.nodes.new, nt.links.new
            cik, em, k, o, u, g, t, r = [N("ShaderNode" + a) for a in ("OutputMaterial", "Emission", "TexCoord", "VectorMath", "VectorMath", "TexNoise", "Math", "ValToRGB")]
            o.operation, u.operation, t.operation = "MULTIPLY", "LENGTH", "MULTIPLY_ADD"
            o.inputs[1].default_value = (0.62 / x, 0.0, 0.62 / y)
            g.inputs["Scale"].default_value, g.inputs["Detail"].default_value = 0.55, 5.0
            t.inputs[1].default_value = 0.34
            L(k.outputs["Object"], o.inputs[0])
            L(o.outputs["Vector"], u.inputs[0])
            L(k.outputs["Object"], g.inputs["Vector"])
            L(g.outputs[0], t.inputs[0])
            L(u.outputs["Value"], t.inputs[2])
            r.color_ramp.interpolation = "EASE"
            e = r.color_ramp.elements
            e[0].position, e[0].color, e[1].position, e[1].color = 0.3, mt.renk(orta), 1.0, mt.renk(kenar)
            e.new(0.68).color = mt.renk(karis(orta, kenar, 0.3))
            L(t.outputs[0], r.inputs[0])
            L(r.outputs[0], em.inputs[0])
            L(em.outputs[0], cik.inputs[0])
        return self._ag("Kâğıt", [(-x - 6, -14), (x + 6, -14), (x + 6, 14), (-x - 6, 14)], [(0, 1, 2, 3)], m, None, z)

    # -------- yazı
    def yazi(self, metin, boy, renk="#ffffff", kontur=None, w=0.12, ust=None, z=0.0, ad=None, font=None, x=0.0, y=0.0, tur="kontur"):
        f = yazi_tipi(font or TARZ[self.tarz]["yazi"])
        out = []
        for i in range(2 if kontur else 1):
            c = bpy.data.curves.new(ad or metin[:30], "FONT")
            c.body, c.font, c.size, c.align_x, c.align_y = metin, f, boy, "CENTER", "CENTER"
            c.resolution_u = 4
            if i:                                        # arkadaki kalın kopya kontur olur
                c.bevel_depth, c.bevel_resolution = w, 3
            o = bpy.data.objects.new((ad or metin[:30]) + (" kontur" if i else ""), c)
            o.parent = ust or self.kok
            o.rotation_euler.x = math.pi / 2
            o.scale.z = 0.001
            o.location = (x, -(z - 1.5 * i) * KAT, y)
            m = "duz" if self.tarz == "parsomen" else tur
            c.materials.append(self.isikli(kontur if i else renk, m))
            self.kol.objects.link(o)
            out.append(o)
        return out[0] if len(out) == 1 else out

    def isikli(self, renk, tur="kontur"):
        """Gece ve tarz çevirisinden etkilenmeyen düz renk."""
        ad = f"Yazı {renk}"
        if m := bpy.data.materials.get(ad):
            return m
        m = bpy.data.materials.new(ad)
        if not m.node_tree:
            m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        cik, em = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission")
        em.inputs[0].default_value = m.diffuse_color = mt.renk(renk)
        nt.links.new(em.outputs[0], cik.inputs[0])
        return m


def yazi_tipi(ad):
    y = str(VERI / "yazi" / ad)
    for f in bpy.data.fonts:
        if f.get("evren") == ad:
            return f
    f = bpy.data.fonts.load(y)
    f["evren"] = ad
    f.pack()
    return f


# ------------------------------------------------------------------ hareket yazma
class Kayit:
    """Kare kare hesaplanan değerleri, düz giden yerleri ayıklayarak anahtar kareye çevirir."""

    def __init__(self):
        self.d = {}

    def yaz(self, o, yol, i, kare, v):
        self.d.setdefault((o, yol, i), []).append((kare, float(v)))

    def bitir(self, adimli=()):
        for (o, yol, i), k in self.d.items():
            if all(abs(v - k[0][1]) < 1e-5 for _, v in k):
                if yol.startswith("["):
                    o[yol[2:-2]] = k[0][1]
                elif i < 0:
                    setattr(o, yol, k[0][1])
                else:
                    getattr(o, yol)[i] = k[0][1]
                continue
            sab = yol in ("hide_render",) or (o, yol, i) in adimli
            t = [k[0]]
            for j in range(1, len(k) - 1):
                (a, x), (b, y), (c, z) = t[-1], k[j], k[j + 1]
                if (sab and y != x) or (not sab and abs(x + (z - x) * (b - a) / (c - a) - y) > 4e-4):
                    if not sab and k[j - 1][0] != a and abs(k[j - 1][1] - x) < 1e-6:
                        t.append(k[j - 1])               # durağan bölümün sonu
                    t.append(k[j])
            t.append(k[-1])
            o.animation_data_create()
            if not o.animation_data.action:
                o.animation_data.action = bpy.data.actions.new(o.name)
            if yol.startswith("["):
                o[yol[2:-2]] = t[0][1]
            # İlk anahtar kanalı oluşturur, gerisi toplu yazılır
            if i < 0:
                o.keyframe_insert(yol, frame=t[0][0])
            else:
                o.keyframe_insert(yol, index=i, frame=t[0][0])
            e = next(e for e in mt.egriler(o) if e.data_path == yol and (i < 0 or e.array_index == i))
            e.keyframe_points.add(len(t) - 1)
            e.keyframe_points.foreach_set("co", [c for p in t for c in p])
            for p in e.keyframe_points:
                p.interpolation = "CONSTANT" if sab else "LINEAR"
            e.update()
