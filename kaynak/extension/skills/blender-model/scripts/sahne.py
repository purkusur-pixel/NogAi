"""Birden çok kişinin olduğu sahne: oturma, ayakta durma, zıplama, el hareketleri ve mekân. Blender'ın içinde çalışır.

Her kişinin hareketi bir zaman çizelgesidir: [(saniye, hareket), ...]. Kişinin kendi yerinde -Y öndür;
kişi, ayaklarının bastığı noktaya konur, sandalye arkasına gelir.
"""
import math
import random

import bpy
from mathutils import Matrix, Vector

import insan as ins
import mekan
import motor as mt

FPS = ins.FPS
G = 9.81
OTURAK = 0.45                                               # sandalye oturma yüksekliği (m)
BEDEN = ("otur", "dur", "zipla")
KOL = ("alkisla", "el_salla", "cay_ic")


def yum(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def rot(a, e):
    return Matrix.Rotation(math.radians(a), 3, e)


def cerceve(u, v):
    """u ekseni kesin, v yaklaşık olan dik çerçeve."""
    u = u.normalized()
    v = (v - u * v.dot(u)).normalized()
    return Matrix((u, v, u.cross(v))).transposed()


class Oyuncu:
    """Bir Kisi'yi zaman çizelgesine göre oynatır."""

    def __init__(self, k, akis, rnd, bakis=None, cay=False, sandalye_y=None):
        self.k, self.akis, self.rnd, self.bakis, self.cay = k, akis, rnd, bakis, cay
        K, s = k.K, k.o
        self.K = {a: (Vector(b), Vector(c)) for a, (b, c) in K.items()}
        self.kalca = self.K["LeftUpLeg"][0]
        self.faz = rnd.random() * 6
        self.otur_y = 0.40 * s if sandalye_y is None else sandalye_y
        self.otur_z = OTURAK + 0.088 * s - k.taban - self.kalca.z
        self.sag_cay = cay
        self.l1 = (self.K["LeftForeArm"][0] - self.K["LeftArm"][0]).length
        self.l2 = (self.K["LeftForeArm"][1] - self.K["LeftForeArm"][0]).length
        self.duz = {}
        for y, x in (("Left", 1), ("Right", -1)):
            e = self.K[y + "ForeArm"][0] - self.K[y + "Arm"][0]
            H = rot(x * math.degrees(math.atan2(e.x * x, -e.z)), "Y")
            self.duz[y] = (e, self.K[y + "ForeArm"][1] - self.K[y + "ForeArm"][0], H.transposed() @ Vector((1, 0, 0)), *k.el_eksen(y)[:2])

    # ---------------------------------------------------------- beden durumları
    def otur(self, t):
        s, f = self.k.o, self.faz
        nef = math.sin(t * 1.5 + f)
        sal = math.sin(t * 0.55 + f * 2)
        return {"kalca": Vector((0, self.otur_y, self.otur_z)), "h_egim": -9 + 0.4 * sal, "g_egim": 17 + 1.2 * sal - 0.7 * nef, "g_don": 3 * sal,
                "bas_e": -5 + 1.5 * math.sin(t * 0.9 + f), "bas_d": 9 * math.sin(t * 0.42 + f * 3), "zemin": 0.0, "ayak_e": 0.0, "ayak_x": 0.135 * s, "ayak_ileri": 0.03 * s,
                "diz_x": 0.23 * s, "kol": "diz"}

    def dur(self, t):
        s, f = self.k.o, self.faz
        nef = math.sin(t * 1.6 + f)
        return {"kalca": Vector((0.006 * s * math.sin(t * 0.7 + f), 0, -0.006 * s)), "h_egim": 0.0, "g_egim": 1 - 0.8 * nef, "g_don": 0.0, "bas_e": 0.6 * nef,
                "bas_d": 5 * math.sin(t * 0.5 + f), "zemin": 0.0, "ayak_e": 0.0, "ayak_x": 0.105 * s, "ayak_ileri": 0.0, "diz_x": 0.13 * s, "kol": "yan"}

    def zipla(self, t):
        """t = 0 anında ayakta; yarım saniye sonra ilk kez havalanır."""
        s = self.k.o
        h = 0.27 * s
        v, ucus = math.sqrt(2 * G * h), 2 * math.sqrt(2 * h / G)
        yer, ilk, z0 = 0.40, 0.50, 0.045 * s                # z0: parmak ucunda yükselme
        d = self.dur(t)
        if t < ilk:
            u, T = max(0.0, t / ilk), ilk
            z = z0 * (3 * u * u - 2 * u ** 3) + v * T * (u ** 3 - u * u)
            hava, a = 0.0, 32 * yum((u - 0.72) / 0.28)
            kol = yum((u - 0.55) / 0.6)
            geri = math.sin(math.pi * min(1, u / 0.8)) if u < 0.8 else 0
        else:
            q = (t - ilk) % (yer + ucus)
            if q < ucus:
                hava = v * q - G * q * q / 2
                z, a = z0 + hava, 32.0
                kol, geri = yum(0.65 + q / ucus * 2) if q < ucus * 0.6 else 1 - 0.35 * yum((q / ucus - 0.6) / 0.4), 0
            else:
                u, T = (q - ucus) / yer, yer
                z = z0 + -v * T * (u ** 3 - 2 * u * u + u) + v * T * (u ** 3 - u * u)
                hava, a = 0.0, 32 * max(1 - yum(u / 0.28), yum((u - 0.74) / 0.26))
                kol, geri = 0.65 - 0.45 * math.sin(math.pi * u), 0.3 * math.sin(math.pi * u)
        com = max(0.0, (z0 - z) / (0.25 * s))                # çömelme payı
        bacak = 0.05 * s * math.sin(math.pi * min(1, hava / h)) if hava else 0
        d.update({"kalca": Vector((0, 0.13 * s * com, z)), "h_egim": 24 * com, "g_egim": 12 * com - 5 * (hava > 0), "bas_e": -22 * com - 4 * (hava > 0), "bas_d": 0.0,
                  "zemin": hava + bacak, "ayak_e": a, "kol": ("sevin", kol, geri)})
        return d

    def durum(self, ad, t):
        return {"otur": self.otur, "dur": self.dur, "zipla": self.zipla}[ad](t)

    # ---------------------------------------------------------- iskelet hesabı
    def govde(self, d):
        """Gövde kemiklerinin yerel dönmeleri ve dünya matrisleri (kişinin kendi yerinde)."""
        D = {"Hips": rot(d["h_egim"], "X")}
        for b, w in (("Spine", 0.4), ("Spine1", 0.35), ("Spine2", 0.25)):
            D[b] = rot(d["g_don"] * w, "Z") @ rot(d["g_egim"] * w, "X")
        for b, w in (("Neck", 0.4), ("Head", 0.6)):
            D[b] = rot(d["bas_d"] * w, "Z") @ rot(d["bas_e"] * w - (d["h_egim"] + d["g_egim"]) * w * 0.75, "X")
        M = {"Hips": Matrix.Translation(self.K["Hips"][0] + d["_kalca"]) @ D["Hips"].to_4x4() @ Matrix.Translation(-self.K["Hips"][0])}
        for b, u in (("Spine", "Hips"), ("Spine1", "Spine"), ("Spine2", "Spine1"), ("Neck", "Spine2"), ("Head", "Neck")):
            p = self.K[b][0]
            M[b] = M[u] @ Matrix.Translation(p) @ D[b].to_4x4() @ Matrix.Translation(-p)
        return D, M

    def kalca_yer(self, d):
        """Kalça ekleminin istenen yerini kemik kökünün kaymasına çevirir (eğim eklemi oynatır)."""
        o, r = self.K["Hips"][0], self.kalca
        q = Vector((0, r.y, r.z)) - o
        return d["kalca"] - (rot(d["h_egim"], "X") @ q - q)

    def eller(self, d, t, M, x):
        """(bilek yeri, parmak yönü, avuç yönü, dirsek yönü)"""
        s, y = self.k.o, "Left" if x > 0 else "Right"
        omuz = M["Spine2"] @ self.K[y + "Arm"][0]
        kol = d["kol"]
        boy = self.l1 + self.l2
        if kol == "diz":
            kal = M["Hips"] @ self.K[y + "UpLeg"][0]
            diz = Vector((x * d["diz_x"] * 0.93, -0.03 * s, self.K[y + "Leg"][0].z + 0.02 * s))
            return kal.lerp(diz, 0.60) + Vector((-x * 0.005, 0, 0.088)) * s, Vector((-x * 0.25, -1, -0.12)), Vector((0, -0.1, -1)), Vector((x * 0.75, 0.75, -0.3))
        if kol == "yan":
            sal = 0.012 * math.sin(t * 1.1 + self.faz)
            return omuz + Vector((x * 0.10, sal - 0.05, -0.978)) * boy, Vector((0, -0.12, -1)), Vector((-x, 0.1, 0)), Vector((x * 0.3, 1, 0))
        if isinstance(kol, tuple):                          # sevinç: kollar aşağıdan yukarı savrulur
            _, w, geri = kol
            a = math.radians(-35 * geri + 158 * w)           # 0 aşağı, 180 yukarı
            yon = Vector((x * (0.12 + 0.25 * math.sin(math.pi * min(1, w)) + 0.12 * w), -math.sin(a), -math.cos(a))).normalized()
            return omuz + yon * boy * (0.93 - 0.12 * math.sin(math.pi * min(1, w))), yon + Vector((0, 0, 0.3 * w)), Vector((-x, -0.4 * w, 0)), Vector((x, 0.6, -0.4))
        raise ValueError(kol)

    def ozel_el(self, ad, t, M, x, temel):
        """Beden duruşunun üstüne binen kol hareketi."""
        s = self.k.o
        gog = M["Spine2"] @ (self.K["Spine2"][0] + Vector((0, -0.02 * s, 0.06 * s)))
        Y = M["Spine2"].to_3x3()
        if ad == "alkisla":
            a = 0.5 - 0.5 * math.cos(t * math.tau * 2.6)
            return gog + Y @ (Vector((x * (0.062 + 0.10 * a), -0.32, 0.0)) * s), Y @ Vector((-x * 0.25, -0.6, 0.75)), Y @ Vector((-x, 0, 0)), Vector((x, 0.3, -0.8))
        if ad == "el_salla" and x < 0:
            a = math.sin(t * math.tau * 1.5)
            omuz = M["Spine2"] @ self.K["RightArm"][0]
            return omuz + Vector((-0.20 - 0.07 * a, -0.16, 0.27)) * s, Vector((-0.45 * a, 0, 1)), Vector((0, -1, 0)), Vector((-1, 0.2, -0.8))
        if ad == "cay" and x < 0:
            # Bardak göğüs önünde bekler, ara ara ağza gider
            u = ((t + self.faz * 0.9) % 5.2) / 5.2
            w = yum(u / 0.18) - yum((u - 0.42) / 0.2)
            if self.bakis:                                  # şaşırınca bardak elde kalır
                w *= 1 - yum((t - self.bakis[0] + 0.1) / 0.35)
            w *= 1 - min([yum((t - a) / 0.4) for a, h in self.akis if h in BEDEN and a > 0] or [0])
            el, av = Y @ Vector((0.78, -0.62, 0.05)), Y @ Vector((0.62, 0.78, 0))
            bek = gog + Y @ (Vector((-0.17, -0.27, -0.12)) * s)
            goz = self.K["Head"][0]
            agiz = M["Head"] @ Vector((0, self.agiz.y, self.agiz.z))
            bas = M["Head"].to_3x3()
            ic = agiz + bas @ (Vector((0, -0.020, -0.045)) * s) - el.normalized() * 0.085 * s - av.normalized() * 0.032 * s
            return bek.lerp(ic, w), el, av, Vector((-1, 0.1, -0.9))
        return temel

    def kol_coz(self, M, y, hedef):
        """İki kemikli kol: omuzdan bileğe ulaşan yerel dönmeler."""
        W, el, avuc, ipucu = hedef
        e1, e2, n0, r_el, r_av = self.duz[y]
        Go = M["Spine2"].to_3x3()
        S = M["Spine2"] @ self.K[y + "Arm"][0]
        d = W - S
        L = min(max(d.length, abs(self.l1 - self.l2) + 0.02), (self.l1 + self.l2) * 0.995)
        u = d.normalized()
        W = S + u * L
        a = (self.l1 ** 2 - self.l2 ** 2 + L * L) / (2 * L)
        h = math.sqrt(max(1e-8, self.l1 ** 2 - a * a))
        ip = (ipucu - u * ipucu.dot(u)).normalized()
        E = S + u * a + ip * h
        ust, on = E - S, W - E
        n = on.cross(ust).normalized()
        T1 = cerceve(ust, n) @ cerceve(e1, n0).transposed()
        T2 = cerceve(on, n) @ cerceve(e2, n0).transposed()
        Th = cerceve(el, avuc) @ cerceve(r_el, r_av).transposed()
        # Bilek dönüşünün bir bölümünü önkola ver: bilekte burulma olmasın
        q = (T2.transposed() @ Th).to_quaternion()
        e = e2.normalized()
        bur = 2 * math.atan2(Vector((q.x, q.y, q.z)).dot(e), q.w)
        bur = (bur + math.pi) % math.tau - math.pi
        T2 = T2 @ Matrix.Rotation(bur * 0.6, 3, e)
        return Go.transposed() @ T1, T1.transposed() @ T2, T2.transposed() @ Th

    # ---------------------------------------------------------- zaman çizelgesi
    def an(self, t):
        """t saniyesindeki bütün duruş."""
        beden = [(a, h) for a, h in self.akis if h in BEDEN] or [(0, "dur")]
        i = max((j for j, (a, _) in enumerate(beden) if a <= t), default=0)
        a, ad = beden[i]
        d = self.durum(ad, t - a if ad == "zipla" else t)
        sure = 0.0
        if i and beden[i - 1][1] != ad:
            on = beden[i - 1][1]
            sure = 0.45 if ad == "zipla" else 0.9
            u = (t - a) / sure
            if u < 1:
                e = self.durum(on, t - beden[i - 1][0] if on == "zipla" else t)
                w, wy = yum(u), yum(u * 1.25)
                kalk = on == "otur" or ad == "otur"
                yeni = {}
                for k in d:
                    if k == "kol":
                        continue
                    yeni[k] = e[k] * (1 - w) + d[k] * w
                yeni["kalca"].y = e["kalca"].y * (1 - wy) + d["kalca"].y * wy
                if kalk:                                    # kalkarken gövde öne eğilir
                    yeni["g_egim"] += 20 * math.sin(math.pi * min(1, u))
                    yeni["bas_e"] -= 14 * math.sin(math.pi * min(1, u))
                yeni["_kol"] = (e, d, w)
                d = yeni
        if self.bakis:
            t0, aci = self.bakis
            w = yum((t - t0) / 0.35)
            hed = max(-72, min(72, aci))
            d["bas_d"] = d["bas_d"] * (1 - w) + hed * 0.8 * w
            d["g_don"] = d["g_don"] * (1 - w) + hed * 0.25 * w
            d["g_egim"] -= 7 * w * math.exp(-max(0, t - t0) * 0.8)      # irkilip geri çekilme
            d["bas_e"] -= 7 * w
        d["_kalca"] = self.kalca_yer(d)
        D, M = self.govde(d)
        for y, x in (("Left", 1), ("Right", -1)):
            if "_kol" in d:
                e, g, w = d["_kol"]
                p, q = (self.eller({**d, "kol": z["kol"]}, t, M, x) for z in (e, g))
                h = tuple(m.lerp(n, w) for m, n in zip(p, q))
            else:
                h = self.eller(d, t, M, x)
            for ad_, bas, son in self.kol_araliklari(x):
                w = yum((t - bas) / 0.4) * (1 - yum((t - son) / 0.4))
                if w > 0:
                    o = self.ozel_el(ad_, t, M, x, h)
                    h = tuple(m.lerp(n, w) for m, n in zip(h, o))
            D[y + "Arm"], D[y + "ForeArm"], D[y + "Hand"] = self.kol_coz(M, y, h)
        return d, D

    def kol_araliklari(self, x):
        out = []
        if self.cay and x < 0:
            kalk = 1e9
            out.append(("cay", -9, kalk))
        for i, (a, h) in enumerate(self.akis):
            if h in KOL and h != "cay_ic":
                out.append((h, a - (9 if a <= 0 else 0), next((b for b, _ in self.akis[i + 1:]), 1e9)))
        return out

    def ayaklar(self, d):
        """Ayak denetim kemiklerinin kayması; parmak ucuna basınca parmak eklemi yerinde kalır."""
        out = {}
        for y, x in (("Left", 1), ("Right", -1)):
            b, p = self.K[y + "Foot"][0], self.K[y + "ToeBase"][0]
            r = rot(d["ayak_e"], "X") @ Vector((0, b.y - p.y, b.z - p.z))
            out[y] = Vector((x * d["ayak_x"] - b.x, p.y + r.y - b.y - d["ayak_ileri"], p.z + r.z - b.z + d["zemin"]))
        return out

    def oynat(self, sure):
        k = self.k
        pb, son = k.isk.pose.bones, {}
        hizli = any(h in ("zipla", "alkisla", "el_salla") for _, h in self.akis)
        goz = self.K["Head"][0]
        dd = k.D["dudak"][:13380]
        ag = k.v[:13380][dd > 0.35]
        self.agiz = Vector((0, ag[:, 1].min(), ag[:, 2].mean()))

        def yaz(b, kare, D=None, yer=None):
            if D is not None:
                q = k._don(b, D)
                if b.name in son and son[b.name].dot(q) < 0:
                    q = -q
                son[b.name] = q.copy()
                b.rotation_quaternion = q
                b.keyframe_insert("rotation_quaternion", frame=kare, group=b.name)
            if yer is not None:
                b.location = k.R[b.name].transposed() @ yer
                b.keyframe_insert("location", frame=kare, group=b.name)
        n = round(sure * FPS)
        for i in range(0, n + 1):
            if i % (1 if hizli else 3) and i != n:
                continue
            d, D = self.an(i / FPS)
            kare = i + 1
            yaz(pb["Hips"], kare, D.pop("Hips"), d["_kalca"])
            for b, m in D.items():
                yaz(pb[b], kare, m)
            for (y, yer), x in zip(self.ayaklar(d).items(), (1, -1)):
                yaz(pb[y + "FootIK"], kare, rot(d["ayak_e"], "X"), yer)
                yaz(pb[y + "ToeBase"], kare, rot(-d["ayak_e"], "X"))
                h = pb[y + "KneeHedef"]
                yaz(h, kare, None, Vector((x * d["diz_x"] - self.K[y + "Leg"][0].x, 0, d["zemin"])))
        k.isk.animation_data.action.name = " + ".join(dict.fromkeys(h for _, h in self.akis)) + k.p.get("ek", "")
        k.parmak({"Left": 0.8, "Right": 1.9 if self.cay else 0.8})

    def bardak(self):
        """Sağ avuçta ince belli çay bardağı; el kemiğine bağlıdır."""
        k, s = self.k, self.k.o
        el, av, en = k.el_eksen("Right")
        c = self.K["RightHand"][0] + el.normalized() * 0.085 * s + av * 0.032 * s
        T = Matrix.Translation(c) @ cerceve(en, av).to_4x4() @ Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 0, 1)))
        i = next(i for i, b in enumerate(k.kemik) if b["ad"] == "RightHand")
        bm, mal = mekan.bardak_agi(T)
        dl = bm.verts.layers.deform.verify()
        for x in bm.verts:
            x[dl][i] = 1.0
        k.nesne("Çay bardağı", bm, *mal, alt=1)


def yerlesim(kisiler, mekan_adi):
    """Yeri verilmeyen kişileri masanın çevresine veya yan yana dizer; (x, y, bakış derecesi)."""
    oturan = [p for p in kisiler if p["akis"][0][1] == "otur" and p.get("konum") is None]
    masalar = []
    for m in range(0, len(oturan), 4):
        gr = oturan[m:m + 4]
        mx, my = (m // 4) * 3.0, 0.0
        masalar.append((mx, my))
        acilar = {1: [90], 2: [35, 145], 3: [15, 90, 165], 4: [52, 128, 194, -14]}[len(gr)]
        for p, a in zip(gr, acilar):
            r = 0.64
            x, y = mx + r * math.cos(math.radians(a)), my + r * math.sin(math.radians(a))
            p["yer"] = (x, y, a - 90)                       # -Y masaya dönük
    kalan = [p for p in kisiler if "yer" not in p]
    bos = [p for p in kalan if p.get("konum") is None]
    for i, p in enumerate(bos):
        if masalar:                                         # ayaktakiler masaların iki yanında durur
            yan = 1 if i % 2 else -1
            kenar = min(m[0] for m in masalar) if yan < 0 else max(m[0] for m in masalar)
            p["yer"] = (kenar + yan * (1.65 + 0.35 * (i // 2)), 0.25 + 0.75 * (i // 2), yan * -25)
        else:
            p["yer"] = ((i - (len(bos) - 1) / 2) * 1.1, 0, 0)
    for p in kalan:
        if p.get("konum") is not None:
            x, y = p["konum"]
            p["yer"] = (float(x), float(y), float(p.get("yon") or 0))
    return masalar


def kur(sahne):
    mt.temiz_sahne()
    kisiler, sure = sahne["kisiler"], float(sahne["sure"])
    sc = bpy.context.scene
    masalar = yerlesim(kisiler, sahne["mekan"])
    rnd = random.Random(7)
    zipla = next(((min(a for a, h in p["akis"] if h == "zipla"), p) for p in kisiler if any(h == "zipla" for _, h in p["akis"])), None)
    hepsi, bilgi = [], []
    sandalye = []
    for no, p in enumerate(kisiler):
        p["ek"] = f" ({p['ad']})"
        k = ins.kisi_kur({**p, "sure": sure, "hareket": p["akis"][0][1] if p["akis"][0][1] in ("yuru", "kos") else "dur"})
        x, y, yon = p["yer"]
        k.isk.location.x, k.isk.location.y = x, y
        k.isk.rotation_euler.z = math.radians(yon)
        if p["akis"][0][1] in ("yuru", "kos"):
            k.hareket()
        else:
            bakis = None
            if zipla and zipla[1] is not p and sahne.get("tepki", True) and zipla[0] > 0:
                zx, zy, _ = zipla[1]["yer"]
                a = math.degrees(math.atan2(zx - x, -(zy - y))) - yon   # -Y'den saat yönü tersine
                bakis = (zipla[0] + 0.25 + 0.2 * rnd.random(), (a + 180) % 360 - 180)
            o = Oyuncu(k, p["akis"], rnd, bakis, bool(p.get("cay")))
            if p.get("cay"):
                o.bardak()
            o.oynat(sure)
            if any(h == "otur" for _, h in p["akis"]):
                sandalye.append(k.isk.matrix_basis.to_3x3() @ Vector((0, o.otur_y, 0)) + Vector((x, y, 0)))
                sandalye[-1] = (*sandalye[-1][:2], yon)
        hepsi.append(k)
        bilgi.append({"ad": p["ad"], "boy_cm": round(k.boy * 100), "yer": [round(x, 2), round(y, 2)], "akis": p["akis"]})
        print(f"{p['ad']} hazır", flush=True)
    sc.render.fps, sc.frame_start, sc.frame_end = FPS, 1, round(sure * FPS)
    mekan.kur(sahne["mekan"], masalar, sandalye)
    bpy.context.view_layer.update()
    mekan.kamera(sahne["mekan"], masalar, [p["yer"] for p in kisiler], max(k.boy for k in hepsi), bool(zipla))
    return hepsi, bilgi
