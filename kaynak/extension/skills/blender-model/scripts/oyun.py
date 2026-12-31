"""Karakterlerin zaman çizelgesi: tariften gelen hareketleri her an için duruşa çevirir. 2B ve 3B karakterler ortak kullanır."""
import math
import random

# Hareket adı: olağan süresi (saniye); 0 sahne sonuna kadar
HAREKET = {"konus": 2, "yuru": 2, "kos": 1.4, "zipla": 1.6, "el_salla": 1.8, "sasir": 1.4, "sevin": 2, "uzul": 2.5, "agla": 3, "dusun": 2.5, "isaret": 1.8,
           "goster": 2, "uzat": 2, "kork": 2, "kiz": 2, "bas_salla": 1.2, "hayir": 1.4, "ye": 2, "alkisla": 2, "uyu": 3, "egil": 1.6, "don": 0.5, "dus": 2,
           "yaz": 3, "dans": 3, "cik": 0.6, "uc": 2, "kanat": 1.6}
DUYGU = ("notr", "mutlu", "uzgun", "kizgin", "saskin", "korkmus", "dusunceli", "uykulu")
HAREKET_DUYGU = {"sasir": "saskin", "sevin": "mutlu", "uzul": "uzgun", "agla": "uzgun", "dusun": "dusunceli", "kork": "korkmus", "kiz": "kizgin", "uyu": "uykulu",
                 "dans": "mutlu", "alkisla": "mutlu", "dus": "saskin"}
YON = {"sol": -1.0, "sag": 1.0, "on": 0.0}


def yum(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


class Oyun:
    """durum(t) duruşu verir. El hedefleri omuza göredir, kol boyu 1 sayılır: [dışa, yukarı]."""

    def __init__(self, k, sahne_sure, tohum=0):
        self.k, self.T = k, sahne_sure
        self.r = random.Random(tohum)
        self.faz = self.r.random() * 6
        self.x0 = float(k.get("x", 0))
        self.bak0 = YON.get(k.get("bakis", "on"), 0.0)
        self.duygu0 = k.get("duygu", "notr")
        self.ol, x, bak = [], self.x0, self.bak0
        for h in sorted(k.get("hareketler") or [], key=lambda h: float(h.get("saniye") or 0)):
            a = float(h.get("saniye") or 0)
            s = float(h.get("sure") or HAREKET[h["ne"]])
            e = {"ne": h["ne"], "a": a, "b": min(a + s, sahne_sure + 1), "guc": float(h.get("guc", 1)), "duygu": h.get("duygu"), "x0": x, "bak0": bak}
            if h.get("bakis"):
                bak = YON.get(h["bakis"], 0.0)
            if h["ne"] in ("yuru", "kos", "uc") and h.get("x") is not None:
                e["x1"] = x = float(h["x"])
                if not h.get("bakis"):
                    bak = 1.0 if e["x1"] > e["x0"] else -1.0
            e["bak"] = bak
            self.ol.append(e)
        # göz kırpma anları
        self.kirp, t = [], self.r.uniform(0.6, 2)
        while t < sahne_sure:
            self.kirp.append(t)
            t += self.r.uniform(1.8, 4.2)
        self.konusma = []                                # [(baş, son, [açıklık])]

    def _agiz(self, t):
        for a, b, zarf in self.konusma:
            if a <= t <= b:
                if zarf:
                    return zarf[min(len(zarf) - 1, int((t - a) / (b - a) * len(zarf)))]
                u = (t - a) * 7.3
                return max(0.0, min(1.0, 0.5 + 0.5 * math.sin(u * 2.1 + self.faz) * math.cos(u * 0.77))) * min(1, (b - t) * 9)
        return None

    def durum(self, t):
        n = 0.5 + 0.5 * math.sin(t * 2.2 + self.faz)     # nefes
        d = {"x": self.x0, "y": 0.0, "egim": 0.0, "ez": 1 + 0.012 * n, "kafa": 1.5 * math.sin(t * 1.3 + self.faz), "kafay": 0.02 * n, "bak": self.bak0, "baky": 0.0,
             "elL": [0.28, -0.9 + 0.02 * n], "elR": [0.28, -0.9 + 0.02 * n], "ayakL": [0.0, 0.0], "ayakR": [0.0, 0.0], "duygu": self.duygu0, "goz": 1.0, "agiz": None,
             "kanat": 0.0, "titre": 0.0, "don": 0.0, "adim": None}
        for e in self.ol:
            if t < e["a"]:
                break
            u, s, ne, g = t - e["a"], e["b"] - e["a"], e["ne"], e["guc"]
            bitti = t > e["b"]
            w = min(yum(u / 0.22), 1 - yum((t - e["b"]) / 0.25))
            if "x1" in e:
                d["x"] = e["x0"] + (e["x1"] - e["x0"]) * (min(1.0, u / s) if ne != "uc" else yum(u / s))
            d["bak"] = d["bak"] + (e["bak"] - d["bak"]) * yum(u / 0.25)
            if e["duygu"]:
                d["duygu"] = e["duygu"]
            elif not bitti and ne in HAREKET_DUYGU:
                d["duygu"] = HAREKET_DUYGU[ne]
            if w <= 0:
                continue
            h, ek = {}, {}
            f = 2 * math.pi * u
            yon = 1 if e["bak"] >= 0 else -1
            on, arka = ("elR", "elL") if yon > 0 else ("elL", "elR")
            if ne in ("yuru", "kos"):
                q = f * (1.7 if ne == "yuru" else 2.8)
                b = (0.55 if ne == "yuru" else 0.85) * yon
                for a, p in (("ayakL", 0), ("ayakR", math.pi)):
                    h[a] = [b * math.sin(q + p), max(0, math.cos(q + p)) * (0.35 if ne == "yuru" else 0.6)]
                kol = 0.5 if ne == "yuru" else 0.7
                h["elL"], h["elR"] = [0.15 + kol * math.sin(q) * -yon, -0.82], [0.15 - kol * math.sin(q) * -yon, -0.82]
                if ne == "kos":
                    h["elL"][1] = h["elR"][1] = -0.4
                ek = {"y": abs(math.sin(q)) * (0.1 if ne == "yuru" else 0.25), "egim": yon * (3 if ne == "yuru" else 10)}
                d["adim"] = (q, w)
            elif ne == "zipla":
                q = (u % 0.8) / 0.8
                hav = max(0, math.sin(math.pi * (q - 0.2) / 0.62)) if 0.2 < q < 0.82 else 0
                ek = {"y": 1.7 * hav * g, "ez": -0.16 * math.sin(math.pi * q / 0.2) if q < 0.2 else -0.12 * math.sin(math.pi * (q - 0.82) / 0.18) if q > 0.82 else 0.06 * hav}
                h = {"elL": [0.65, -0.5 + 1.1 * hav], "elR": [0.65, -0.5 + 1.1 * hav]}
            elif ne == "sevin":
                q = abs(math.sin(f * 1.1))
                ek = {"y": 0.8 * q * g, "kafa": 5 * math.sin(f)}
                h = {"elL": [0.55 + 0.1 * math.sin(f * 2), 0.8], "elR": [0.55 - 0.1 * math.sin(f * 2), 0.8]}
            elif ne == "dans":
                ek = {"y": 0.25 * abs(math.sin(f)), "egim": 7 * math.sin(f), "kafa": -9 * math.sin(f)}
                h = {"elL": [0.7, 0.4 * math.sin(f)], "elR": [0.7, -0.4 * math.sin(f)]}
            elif ne == "el_salla":
                h = {on: [0.62 + 0.2 * math.sin(f * 2.2), 0.72]}
                ek = {"kafa": 4 * yon}
            elif ne == "sasir":
                h = {"elL": [0.62, 0.35], "elR": [0.62, 0.35]}
                ek = {"y": 0.55 * math.exp(-5 * u) * abs(math.sin(u * 14)), "ez": 0.06 * math.exp(-4 * u), "titre": 0.4 * math.exp(-2 * u)}
            elif ne == "uzul":
                ek = {"kafa": 9, "kafay": -0.28, "baky": -0.5, "ez": -0.03}
                h = {"elL": [0.12, -0.95], "elR": [0.12, -0.95]}
            elif ne == "agla":
                ek = {"kafay": -0.18 + 0.05 * math.sin(f * 2.6), "ez": 0.015 * math.sin(f * 2.6), "baky": -0.3}
                h = {on: [-0.2, 0.45 + 0.03 * math.sin(f * 2.6)]}
            elif ne == "dusun":
                h = {on: [-0.36, 0.22], arka: [-0.32, -0.35]}
                ek = {"kafa": 6 * yon, "baky": 0.7}
            elif ne == "isaret":
                h = {on: [0.95 + 0.04 * math.sin(f * 2), 0.18]}
                ek = {"egim": 3 * yon}
            elif ne == "goster":
                h = {"elL": [0.55, -0.12], "elR": [0.55, -0.12]}
            elif ne in ("uzat", "yaz"):
                h = {on: [0.8, -0.22]} if ne == "uzat" else {"elR": [-0.05 + 0.1 * math.sin(f * 1.4), -0.45 + 0.03 * math.sin(f * 5)], "elL": [-0.1, -0.45]}
                ek = {"baky": -0.6 if ne == "yaz" else 0, "egim": 3 * yon if ne == "uzat" else 0}
            elif ne == "kork":
                h = {"elL": [-0.12, 0.3], "elR": [-0.12, 0.3]}
                ek = {"titre": 1.0, "ez": -0.05, "kafay": -0.1}
            elif ne == "kiz":
                h = {"elL": [0.2, -0.52], "elR": [0.2, -0.52]}
                ek = {"titre": 0.35, "kafay": -0.05, "kafa": 3 * math.sin(f * 1.5)}
            elif ne == "bas_salla":
                ek = {"kafay": -0.16 * abs(math.sin(f * 1.3)), "baky": -0.4 * abs(math.sin(f * 1.3))}
            elif ne == "hayir":
                ek = {"bak": 0.75 * math.sin(f * 1.6)}
            elif ne == "ye":
                h = {on: [-0.32, 0.36 + 0.06 * math.sin(f * 2)]}
                if not bitti:
                    d["agiz"] = 0.35 + 0.35 * math.sin(f * 2.5)
            elif ne == "alkisla":
                a = 0.18 * abs(math.sin(f * 2.4))
                h = {"elL": [-0.42 + a, -0.2], "elR": [-0.42 + a, -0.2]}
            elif ne == "uyu":
                ek = {"kafa": 14, "kafay": -0.2 + 0.05 * math.sin(f * 0.4)}
                d["goz"] = min(d["goz"], 1 - w)
            elif ne == "egil":
                ek = {"egim": 24 * yon, "kafay": -0.1}
                h = {on: [0.35, -0.95]}
            elif ne == "dus":
                ek = {"don": 88 * yon * yum(u / 0.45), "y": 0.25 * yum(u / 0.45)}
                h = {"elL": [0.8, 0.3], "elR": [0.8, 0.3]}
            elif ne == "konus":
                h = {on: [0.42 + 0.1 * math.sin(f * 0.9), -0.3 + 0.16 * math.sin(f * 0.6)]}
                ek = {"kafa": 3 * math.sin(f * 0.8)}
            elif ne in ("uc", "kanat"):
                d["kanat"] = max(d["kanat"], w)
                if ne == "uc":
                    ek = {"y": (2.2 + 0.15 * math.sin(f * 2.5)) * g, "egim": 12 * yon}
                else:
                    ek = {"y": 0.12 * abs(math.sin(f * 2.5))}
            for a, v in h.items():
                d[a] = [d[a][i] + (v[i] - d[a][i]) * w for i in (0, 1)]
            for a, v in ek.items():
                d[a] += v * w
        if any(e["ne"] == "konus" and e["a"] <= t <= e["b"] for e in self.ol) and not self.konusma:
            d["agiz"] = 0.5 + 0.5 * math.sin(t * 15) * math.cos(t * 5.7)
        a = self._agiz(t)
        if a is not None:
            d["agiz"] = a
            d["kafay"] += 0.035 * a
            d["kafa"] += 2.0 * math.sin(t * 5 + self.faz)
        if d["titre"]:
            d["x_ek"] = 0.05 * d["titre"] * math.sin(t * 61)
        for k in self.kirp:
            if 0 <= t - k < 0.12:
                d["goz"] = min(d["goz"], 0.06)
        return d


def kol_coz(hx, hy, a, b, ters=1):
    """İki parçalı kol: omuz (0,0), hedef (hx,hy). Parçaların aşağıdan sapma açılarını verir (saat yönü artı)."""
    L = min(max(math.hypot(hx, hy), abs(a - b) + 1e-3), (a + b) * 0.999)
    m = math.hypot(hx, hy) or 1e-6
    hx, hy = hx / m * L, hy / m * L
    c = (a * a + L * L - b * b) / (2 * a * L)
    k = math.acos(max(-1, min(1, c))) * ters
    f = math.atan2(hy, hx) + k
    ex, ey = a * math.cos(f), a * math.sin(f)
    A = math.atan2(-ex, -ey)
    B = math.atan2(-(hx - ex), -(hy - ey))
    f = (B - A + math.pi) % (2 * math.pi) - math.pi
    return A, f
