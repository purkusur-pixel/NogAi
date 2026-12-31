"""Düz çizim eşyaları ve mekânları. Her eşya taban ortası (0, 0) olacak biçimde çizilir; dikey ekran 9 x 16 birimdir."""
import math

import bpy

from cizgi import dik, elips, karis, svg_yol, ton, yumusak

ESYA, MEKAN = {}, {}


def esya(*ad):
    def k(f):
        for a in ad:
            ESYA[a] = f
        return f
    return k


def mekan(*ad):
    def k(f):
        for a in ad:
            MEKAN[a] = f
        return f
    return k


def salla(c, o, eksen, genlik, hiz, faz=0.0, orta=0.0, yol="location"):
    """Sonsuz salınım: hareket listesine eklenir, film.py kare kare yazar."""
    c.salinim.append((o, yol, eksen, genlik, hiz, faz, orta))


# ------------------------------------------------------------------ doğa
@esya("agac")
def agac(c, u, p):
    y, g = p.get("renk") or "#5faa3c", "#8a5a34"
    c.sekil(yumusak([(-0.55, 0), (-0.32, 0.6), (-0.3, 2.6), (0.3, 2.6), (0.32, 0.6), (0.55, 0), (0, 0.12)]), g, u, 0, "Gövde")
    t = c.bos("Taç", u, 0, 2.4, 2)
    for i, (x, h, r) in enumerate(((-1.0, 0.6, 1.0), (1.0, 0.7, 1.0), (0, 0.4, 1.0), (-0.6, 1.7, 1.05), (0.7, 1.75, 0.95), (0, 2.5, 0.95))):
        c.sekil(elips(x, h, r, r * 0.92, 28), y, t, 1 + i * 0.05, "Yaprak", kz=0)
    if p.get("meyve"):
        for x, h in ((-1, 0.6), (0.9, 0.9), (0, 1.4), (-0.5, 2.3), (0.6, 2.4)):
            c.sekil(elips(x, h, 0.2), p["meyve"] if str(p["meyve"]).startswith("#") else "#e0403a", t, 3, "Meyve", w=c.w * 0.6)
    salla(c, t, 1, 0.02, 0.35, u.location.x, yol="rotation_euler")


@esya("cam")
def cam(c, u, p):
    y = p.get("renk") or "#2f7d4f"
    c.sekil(dik(0, 0, 0.5, 1.0, 0.05), "#6e452a", u, 0, "Gövde")
    t = c.bos("Dallar", u, 0, 0.7, 2)
    for i in range(3):
        a, b = 1.55 - i * 0.38, 1.0 * i
        n = [(-a, b), (-a * 0.45, b + 0.12), (0, b - 0.05), (a * 0.45, b + 0.12), (a, b), (0.1, b + 1.75), (-0.1, b + 1.75)]
        c.sekil(n, y, t, i, "Dal")
        if p.get("karli"):
            c.sekil(yumusak([(-0.12, b + 1.7), (0.12, b + 1.7), (a * 0.5, b + 0.85), (a * 0.2, b + 0.95), (0, b + 0.7), (-a * 0.25, b + 0.98), (-a * 0.5, b + 0.85)]), "#ffffff", t, i + 0.5, "Kar", kontur=False)
    salla(c, t, 1, 0.012, 0.3, u.location.x, yol="rotation_euler")


@esya("bulut")
def bulut(c, u, p):
    r = p.get("renk") or "#ffffff"
    for i, (x, y, a) in enumerate(((-1.1, 0.4, 0.55), (-0.45, 0.75, 0.75), (0.4, 0.8, 0.7), (1.1, 0.45, 0.58), (0, 0.35, 0.7))):
        c.sekil(elips(x, y, a * 1.1, a * 0.9, 26), r, u, 1 + i * 0.02, "Bulut", kz=0, w=c.w * 0.8)
    salla(c, u, 0, 0.35, 0.05, u.location.x)


@esya("gunes")
def gunes(c, u, p):
    c.hale(0, 1, 3.2, "#fff0a0", 0.55, u, 0)
    t = c.bos("Işınlar", u, 0, 1, 1)
    for i in range(12):
        a = math.radians(30 * i)
        b = 1.75 if i % 2 else 1.45
        c.sekil([(1.12 * math.cos(a - 0.11), 1.12 * math.sin(a - 0.11)), (b * math.cos(a), b * math.sin(a)), (1.12 * math.cos(a + 0.11), 1.12 * math.sin(a + 0.11))], "#ffc93c", t, 0, "Işın", w=c.w * 0.6)
    c.sekil(elips(0, 1, 0.95), "#ffd84a", u, 3, "Güneş")
    if p.get("yuz"):
        for s in (-1, 1):
            c.sekil(elips(s * 0.32, 1.12, 0.1, 0.15, 14), "#2a1d18", u, 4, "Göz", kontur=False)
        c.cizgi(yumusak([(-0.35, 0.82), (0, 0.66), (0.35, 0.82)], False), None, 0.05, u, 4, "Gülümseme")
    salla(c, t, 1, 0.35, 0.06, yol="rotation_euler")


@esya("ay")
def ay(c, u, p):
    c.isik = True
    c.hale(0, 1, 3.0, "#bcd0ff", 0.4, u, 0)
    if p.get("hilal"):
        c.sekil(elips(0, 1, 0.95, 0.95, 30, 50, 310) + elips(0.45, 1, 0.72, 0.8, 24, 290, 70), "#fdf3c8", u, 2, "Hilal", w=c.w * 0.6)
    else:
        c.sekil(elips(0, 1, 0.95), "#fdf3d4", u, 2, "Ay", w=c.w * 0.6)
        for x, y, r in ((-0.3, 1.25, 0.2), (0.35, 0.9, 0.26), (-0.2, 0.6, 0.13)):
            c.sekil(elips(x, y, r, n=18), "#e8d9ae", u, 3, "Krater", kontur=False)
    c.isik = False


@esya("yildiz")
def yildiz(c, u, p):
    r = p.get("renk") or "#ffd84a"
    n = [((0.8 if i % 2 == 0 else 0.36) * math.sin(math.pi * i / 5), 0.8 + (0.8 if i % 2 == 0 else 0.36) * math.cos(math.pi * i / 5)) for i in range(10)]
    c.isik = True
    c.hale(0, 0.8, 1.6, r, 0.5, u, 0)
    c.sekil(n, r, u, 1, "Yıldız")
    c.isik = False


@esya("ot")
def ot(c, u, p):
    r = p.get("renk") or "#4f9a35"
    for x, h, e in ((-0.32, 0.55, -0.25), (0, 0.8, 0.05), (0.3, 0.6, 0.28)):
        c.sekil(yumusak([(x - 0.13, 0), (x + e * 0.6 - 0.07, h * 0.6), (x + e, h), (x + e * 0.6 + 0.09, h * 0.55), (x + 0.13, 0)]), r, u, 1, "Ot", kz=0, w=c.w * 0.7)
    salla(c, u, 1, 0.05, 0.5, u.location.x * 3, yol="rotation_euler")


@esya("cali")
def cali(c, u, p):
    for i, (x, y, r) in enumerate(((-0.8, 0.45, 0.6), (0.8, 0.45, 0.6), (0, 0.7, 0.8), (-0.3, 0.3, 0.5), (0.4, 0.3, 0.5))):
        c.sekil(elips(x, y, r, r * 0.85, 24), p.get("renk") or "#4d9a3a", u, 1 + 0.05 * i, "Çalı", kz=0)


@esya("cicek")
def cicek(c, u, p):
    r = p.get("renk") or "#e8505b"
    c.cizgi(yumusak([(0, 0), (0.06, 0.5), (0, 1.0)], False), None, 0.05 + c.w * 0.6, u, 0, "Sap kontur")
    c.cizgi(yumusak([(0, 0), (0.06, 0.5), (0, 1.0)], False), c.pal("#3f8a34"), 0.05, u, 0.5, "Sap")
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.3
        c.sekil(elips(0.24 * math.cos(a), 1.05 + 0.24 * math.sin(a), 0.2, n=18), r, u, 2, "Taç yaprak", kz=1, w=c.w * 0.6)
    c.sekil(elips(0, 1.05, 0.15, n=16), "#ffd84a", u, 3, "Göbek", w=c.w * 0.4)
    salla(c, u, 1, 0.06, 0.45, u.location.x * 2, yol="rotation_euler")


@esya("tas")
def tas(c, u, p):
    c.sekil(yumusak([(-0.7, 0), (-0.75, 0.3), (-0.35, 0.62), (0.25, 0.6), (0.7, 0.3), (0.65, 0), (0, -0.05)]), p.get("renk") or "#9c9a98", u, 0, "Taş")


@esya("yaprak")
def yaprak(c, u, p):
    r = p.get("renk") or "#6abf3f"
    c.sekil(yumusak([(-0.7, 0.4), (-0.2, 0.75), (0.45, 0.65), (0.8, 0.45), (0.4, 0.2), (-0.2, 0.12)]), r, u, 0, "Yaprak")
    c.cizgi([(-0.95, 0.35), (0.5, 0.44)], c.pal(ton(r, 0.6)), 0.04, u, 1, "Damar", sivri=True)


@esya("mantar")
def mantar(c, u, p):
    c.sekil(yumusak([(-0.25, 0), (-0.2, 0.7), (0.2, 0.7), (0.25, 0), (0, -0.06)]), "#f6ead2", u, 0, "Sap")
    c.sekil(yumusak([(-0.8, 0.62), (-0.6, 1.15), (0, 1.4), (0.6, 1.15), (0.8, 0.62), (0, 0.5)]), p.get("renk") or "#d8362f", u, 1, "Şapka")
    for x, y, r in ((-0.35, 0.95, 0.12), (0.1, 1.12, 0.15), (0.45, 0.82, 0.1)):
        c.sekil(elips(x, y, r, n=14), "#ffffff", u, 2, "Benek", kontur=False)


@esya("dal", "tunek")
def dal(c, u, p):
    g = c.en * 0.62
    c.sekil(yumusak([(-g, -0.1), (-g * 0.3, -0.05), (g * 0.4, -0.12), (g, 0.05), (g, 0.42), (g * 0.4, 0.28), (-g * 0.3, 0.32), (-g, 0.38)]), "#8a5a34", u, 0, "Dal")
    for x in (-g * 0.6, -g * 0.1, g * 0.35, g * 0.7):
        c.cizgi(yumusak([(x, 0.16), (x + 0.5, 0.1), (x + 1.1, 0.14)], False), None, c.w * 0.45, u, 1, "Ağaç dokusu", sivri=True)


@esya("ates")
def ates(c, u, p):
    c.isik = True
    c.hale(0, 0.8, 2.6, "#ff9a3c", 0.7, u, -1)
    for i, (x, h, r, k) in enumerate(((-0.38, 1.1, 0.42, "#f25c1f"), (0.4, 1.2, 0.42, "#f25c1f"), (0, 1.7, 0.6, "#ff7a1f"), (0, 1.1, 0.36, "#ffcf3f"))):
        a = c.bos("Alev", u, x, 0, 1 + i)
        c.sekil(yumusak([(-r, 0.1), (-r * 0.9, h * 0.35), (-r * 0.2, h * 0.65), (0.08, h), (r * 0.45, h * 0.6), (r * 0.95, h * 0.3), (r, 0.1), (0, -0.08)]), k, a, 0, "Alev", kontur=i < 3)
        salla(c, a, 2, 0.13, 2.3 + i * 0.4, i * 1.7, 1.0, "scale")
        salla(c, a, 1, 0.08, 1.7 + i * 0.3, i, yol="rotation_euler")
    c.isik = False


# ------------------------------------------------------------------ yapı
def kiremit(c, u, n, renk, z):
    """Balık sırtı kiremitli çatı; n: sol alt, sağ alt, sağ üst, sol üst."""
    c.sekil(n, renk, u, z, "Çatı")
    (x0, y0), (x1, _), (x2, y2), (x3, _) = n
    s = max(3, round((y2 - y0) / 0.42))
    for i in range(s):
        t = i / s
        y, a, b = y0 + (y2 - y0) * t, x0 + (x3 - x0) * t, x1 + (x2 - x1) * t
        m = max(3, round((b - a) / 0.62))
        g = (b - a) / m
        for j in range(m):
            q = a + g * (j + (0.5 if i % 2 else 0))
            if q + g > b + 0.02:
                continue
            c.cizgi(elips(q + g / 2, y + 0.3, g / 2, 0.24, 8, 180, 360), None, c.w * 0.45, u, z + 0.5, "Kiremit")


@esya("ev")
def ev(c, u, p):
    d, ca, k = p.get("renk") or "#d98a52", p.get("cati") or "#c0432f", p.get("kapi") or "#4d8a3a"
    c.sekil(dik(0, 0, 5.0, 3.7, 0.05), d, u, 0, "Duvar")
    for i, (x, y) in enumerate(((-2.0, 0.5), (-1.9, 3.1), (0.1, 3.2), (2.0, 3.1), (0.2, 0.6), (-0.1, 1.9), (2.1, 0.4))):
        for a, b in ((0, 0), (0.24, 0.26)):
            c.cizgi(dik(x + a, y + b, 0.44, 0.22, 0.04), c.pal(ton(d, 0.66)), c.w * 0.45, u, 0.6, "Tuğla", True)
    c.sekil(dik(0, 0, 5.1, 0.35, 0.05), "#9a8f86", u, 1, "Temel")
    kiremit(c, u, [(-3.05, 3.55), (3.05, 3.55), (2.0, 5.7), (-2.0, 5.7)], ca, 8)
    c.sekil(dik(1.35, 5.1, 0.75, 1.3, 0.04), "#b5764a", u, 6, "Baca")
    c.sekil(dik(1.35, 6.3, 0.95, 0.24, 0.05), "#8a5a3a", u, 6.5, "Baca başı")
    # kapı
    c.sekil([(0.45, 0.3), (0.45, 2.1)] + elips(1.15, 2.1, 0.7, 0.62, 14, 180, 0) + [(1.85, 0.3)], k, u, 3, "Kapı")
    for x in (0.92, 1.38):
        c.cizgi([(x, 0.35), (x, 2.55)], None, c.w * 0.4, u, 3.5, "Kapı tahtası")
    c.sekil(elips(1.66, 1.35, 0.09, n=12), "#ffd84a", u, 4, "Tokmak", w=c.w * 0.4)
    c.sekil(dik(1.15, 0.0, 1.9, 0.3, 0.06), "#b8aea4", u, 4, "Basamak")
    pencere(c, c.bos("Pencere", u, -1.25, 1.15, 30), {"isik": p.get("isik", True), "cicek": True})


@esya("pencere")
def pencere(c, u, p):
    isik = p.get("isik", True)
    c.isik = bool(isik)
    if isik and c.zaman != "gunduz":
        c.hale(0, 0.8, 2.2, "#ffce6a", 0.55, u, -1)
    c.sekil(dik(0, 0, 1.5, 1.55, 0.06), "#ffd672" if isik else "#8fc6e8", u, 0, "Cam")
    c.isik = False
    c.cizgi([(0, 0.05), (0, 1.5)], None, 0.06, u, 1, "Çıta")
    c.cizgi([(-0.7, 0.82), (0.7, 0.82)], None, 0.06, u, 1, "Çıta")
    c.cizgi(dik(0, 0, 1.5, 1.55, 0.06), c.pal("#8a5a34"), 0.08, u, 1.2, "Çerçeve", True)
    if p.get("cicek"):
        for i, (x, r) in enumerate(((-0.55, "#e8505b"), (-0.2, "#ffd84a"), (0.18, "#e8505b"), (0.52, "#f28cb0"))):
            c.sekil(elips(x, 0.12, 0.25, 0.22, 16), "#4f9a35", u, 2, "Yeşillik", kz=1.6, w=c.w * 0.6)
            c.sekil(elips(x, 0.28, 0.15, n=14), r, u, 3, "Çiçek", w=c.w * 0.5)
        c.sekil(dik(0, -0.36, 1.7, 0.44, 0.06), "#a5622e", u, 4, "Saksı")


@esya("dukkan")
def dukkan(c, u, p):
    a, b = p.get("renk") or "#c0392b", "#fff3dc"
    c.sekil(dik(0, 0, 6.4, 7.0, 0.05), "#e6c08a", u, 0, "Duvar")
    c.isik = True
    c.sekil(dik(-0.9, 1.7, 3.9, 2.7, 0.05), "#ffdf9a", u, 1, "Vitrin")
    c.isik = False
    c.cizgi(dik(-0.9, 1.7, 3.9, 2.7, 0.05), c.pal("#7a4a2a"), 0.12, u, 2, "Vitrin çerçevesi", True)
    c.sekil(dik(2.1, 0, 1.6, 3.9, 0.05), "#7a4a2a", u, 1, "Kapı")
    c.sekil(dik(2.1, 1.5, 1.1, 2.0, 0.05), "#ffdf9a", u, 2, "Kapı camı")
    for i in range(8):
        x = -3.5 + i
        c.sekil([(x, 5.6), (x + 1, 5.6)] + elips(x + 0.5, 4.5, 0.5, 0.35, 10, 0, -180), a if i % 2 == 0 else b, u, 5, "Tente")
    c.sekil(dik(0, 5.75, 5.6, 1.15, 0.12), p.get("tabela_renk") or "#7a2a1e", u, 6, "Tabela")
    c.yazi(p.get("metin") or "DÜKKÂN", 0.85 if len(p.get("metin") or "") < 12 else 0.6, "#ffe9b0", None, ust=u, z=8, y=6.3)


@esya("firin")
def firin(c, u, p):
    d = p.get("renk") or "#c8784a"
    c.sekil([(-2.0, 0), (-2.0, 2.8)] + elips(0, 2.8, 2.0, 1.7, 20, 180, 0) + [(2.0, 0)], d, u, 0, "Fırın")
    for y in range(9):
        for x in range(-3, 4):
            q, h = x * 0.62 + (0.31 if y % 2 else 0), 0.2 + y * 0.46
            if abs(q) < 1.6 and (h < 2.6 or math.hypot(q / 1.75, (h - 2.6) / 1.5) < 0.95) and (x * 7 + y * 3) % 4 == 0:
                c.cizgi(dik(q, h, 0.5, 0.28, 0.05), c.pal(ton(d, 0.7)), c.w * 0.45, u, 0.6, "Tuğla", True)
    ag = [(-1.2, 1.0), (-1.2, 2.2)] + elips(0, 2.2, 1.2, 1.1, 18, 180, 0) + [(1.2, 1.0)]
    c.sekil(ag, "#2a1210", u, 2, "Ocak ağzı")
    a = c.bos("Ateş", u, 0, 1.0, 30)
    a.scale = (0.85,) * 3
    ates(c, a, p)
    c.sekil(dik(0, 0.72, 3.0, 0.34, 0.06), "#9a8f86", u, 6, "Ocak rafı")


@esya("doner")
def doner(c, u, p):
    c.sekil(dik(0, 0, 2.2, 0.35, 0.1), "#b9bec6", u, 0, "Tepsi")
    c.sekil(dik(0, 0.3, 0.14, 4.4, 0.05), "#d4d8de", u, 0, "Şiş")
    e = c.bos("Et", u, 0, 0.5, 2)
    sag = [(0.7 + 0.1 * i + (0.05 if i % 2 else -0.04), i * 0.3) for i in range(12)]
    c.sekil(yumusak([(-x, y) for x, y in reversed(sag)] + sag, adim=4), "#a8532a", e, 1, "Et")
    for i in range(1, 11):
        w = 0.62 + 0.1 * i
        c.cizgi(yumusak([(-w, i * 0.3 + 0.04), (0, i * 0.3 - 0.12), (w, i * 0.3 + 0.04)], False), c.pal(("#7a3a1c", "#d08a4a")[i % 2]), 0.05, e, 2, "Et katı", sivri=True)
    c.sekil(elips(0, 4.05, 0.5, 0.42), "#e0403a", u, 4, "Domates")
    c.sekil(yumusak([(-0.35, 4.42), (0, 4.75), (0.35, 4.42), (0, 4.36)]), "#4f9a35", u, 4.5, "Biber", w=c.w * 0.7)
    salla(c, e, 0, 0.03, 1.0, yol="scale", orta=1.0)


@esya("cit")
def cit(c, u, p):
    for y in (0.55, 1.15):
        c.sekil(dik(0, y, 4.6, 0.26, 0.05), p.get("renk") or "#b98550", u, 0, "Kuşak")
    for i in range(5):
        x = -1.9 + i * 0.95
        c.sekil([(x - 0.22, 0), (x - 0.22, 1.5), (x, 1.85), (x + 0.22, 1.5), (x + 0.22, 0)], p.get("renk") or "#c8935c", u, 1, "Kazık")


@esya("kuyu")
def kuyu(c, u, p):
    c.sekil(dik(-1.1, 1.0, 0.2, 2.4, 0.04), "#8a5a34", u, 0, "Direk")
    c.sekil(dik(1.1, 1.0, 0.2, 2.4, 0.04), "#8a5a34", u, 0, "Direk")
    kiremit(c, u, [(-1.7, 3.2), (1.7, 3.2), (0.7, 4.3), (-0.7, 4.3)], "#c0432f", 3)
    c.sekil(dik(0, 0, 2.7, 1.4, 0.2), "#a8a29c", u, 4, "Kuyu")
    for x, y in ((-0.8, 0.3), (0.1, 0.25), (0.8, 0.4), (-0.35, 0.8), (0.55, 0.85)):
        c.cizgi(dik(x, y, 0.65, 0.34, 0.12), c.pal("#6e6862"), c.w * 0.5, u, 5, "Taş", True)


# ------------------------------------------------------------------ ev içi
@esya("masa", "tezgah")
def masa(c, u, p):
    r = p.get("renk") or "#b07440"
    g = float(p.get("en") or 4.4)
    if p.get("ad") == "tezgah" or p.get("tur") == "tezgah":
        c.sekil(dik(0, 0, g, 2.0, 0.06), ton(r, 0.85), u, 0, "Tezgâh")
        for i in range(int(g / 0.9) + 1):
            x = -g / 2 + 0.45 + 0.9 * i
            if x < g / 2:
                c.cizgi([(x, 0.05), (x, 1.95)], None, c.w * 0.4, u, 0.5, "Tahta arası")
    else:
        for s in (-1, 1):
            c.sekil(dik(s * (g / 2 - 0.4), 0, 0.34, 2.0, 0.05), ton(r, 0.8), u, 0, "Ayak")
    c.sekil(dik(0, 1.85, g + 0.4, 0.42, 0.1), r, u, 2, "Tabla")
    c.cizgi(yumusak([(-g * 0.35, 2.08), (0, 2.02), (g * 0.3, 2.1)], False), c.pal(ton(r, 0.7)), c.w * 0.4, u, 3, "Damar", sivri=True)


@esya("sandalye")
def sandalye(c, u, p):
    r = p.get("renk") or "#a5622e"
    c.sekil(dik(0, 1.2, 1.7, 2.3, 0.2), r, u, 0, "Arkalık", delik=[dik(0, 1.9, 1.0, 1.2, 0.12)])
    for s in (-1, 1):
        c.sekil(dik(s * 0.7, 0, 0.26, 1.2, 0.04), ton(r, 0.85), u, 0, "Ayak")
    c.sekil(dik(0, 1.0, 1.95, 0.35, 0.1), r, u, 1, "Oturak")


@esya("laptop")
def laptop(c, u, p):
    c.isik = c.tarz == "koyu"
    if c.isik:
        c.hale(0, 1.0, 2.6, "#7fa8ff", 0.35, u, -1)
    c.sekil(dik(0, 0.15, 2.5, 1.65, 0.12), "#39435e", u, 0, "Ekran")
    c.sekil(dik(0, 0.3, 2.2, 1.35, 0.05), "#a9c8ff", u, 1, "Görüntü", kontur=False)
    for i, g in enumerate((1.5, 1.1, 1.7, 0.8)):
        c.sekil(dik(-0.95 + g / 2, 1.32 - i * 0.26, g, 0.1, 0.04), "#5f86d8", u, 2, "Satır", kontur=False)
    c.sekil([(-1.3, 0.15), (1.3, 0.15), (1.55, -0.12), (-1.55, -0.12)], "#59658a", u, 3, "Klavye")
    c.isik = False


@esya("defter", "kitap")
def defter(c, u, p):
    if p.get("tur") == "kitap" and not p.get("acik"):
        r = p.get("renk") or "#b03a2e"
        c.sekil(dik(0, 0, 1.6, 2.1, 0.08), r, u, 0, "Kitap")
        c.sekil(dik(0.72, 0.1, 0.16, 1.9, 0.02), "#fdf6e3", u, 0.5, "Sayfalar", w=c.w * 0.5)
        c.sekil(dik(-0.1, 1.2, 0.95, 0.5, 0.05), "#ffe2a0", u, 1, "Etiket", w=c.w * 0.5)
        return
    for s in (-1, 1):
        c.sekil([(0, 0), (s * 1.6, 0.12), (s * 1.6, 1.5), (0, 1.36)], "#fdf8ea", u, 0, "Sayfa")
        for i in range(4):
            c.cizgi([(s * 0.25, 1.1 - 0.25 * i), (s * 1.35, 1.2 - 0.25 * i)], c.pal("#a9b4c8"), 0.025, u, 1, "Satır")


@esya("mektup", "zarf")
def mektup(c, u, p):
    c.sekil(dik(0, 0, 1.9, 1.25, 0.08), p.get("renk") or "#fff3d6", u, 0, "Zarf")
    c.cizgi([(-0.9, 1.2), (0, 0.5), (0.9, 1.2)], None, c.w * 0.7, u, 1, "Kapak")
    c.sekil(elips(0, 0.52, 0.2, n=18), "#d8362f", u, 2, "Mühür", w=c.w * 0.5)


@esya("tabela", "levha")
def tabela(c, u, p):
    m = p.get("metin") or ""
    g = max(2.0, 0.55 * max(len(x) for x in m.split("\n")) + 0.7)
    h = 1.1 + 0.8 * m.count("\n")
    if not p.get("ayaksiz"):
        c.sekil(dik(0, -1.6, 0.26, 1.8, 0.04), "#8a5a34", u, -1, "Direk")
    c.sekil(dik(0, 0, g, h, 0.12), p.get("renk") or "#fbf3df", u, 0, "Tabela")
    c.yazi(m, 0.85, p.get("yazi_renk") or "#2a1712", None, ust=u, z=2, y=h / 2)


@esya("tahta")
def tahta(c, u, p):
    c.sekil(dik(0, 0, 4.2, 2.8, 0.1), "#a5703c", u, 0, "Çerçeve")
    c.sekil(dik(0, 0.2, 3.8, 2.4, 0.05), "#2f5a45", u, 1, "Kara tahta", w=c.w * 0.6)
    c.yazi(p.get("metin") or "", 0.62, "#f4f4ea", None, ust=u, z=3, y=1.4, font="PatrickHand.ttf")


@esya("lamba")
def lamba(c, u, p):
    c.isik = True
    c.hale(0, 1.9, 3.4, "#ffd27a", 0.6, u, -1)
    c.isik = False
    c.sekil(dik(0, 0, 1.1, 0.24, 0.1), "#4a4038", u, 0, "Taban")
    c.sekil(dik(0, 0.2, 0.14, 1.4, 0.04), "#8a7a5a", u, 0, "Gövde")
    c.isik = True
    c.sekil([(-0.85, 1.5), (0.85, 1.5), (0.5, 2.6), (-0.5, 2.6)], "#ffdf8f", u, 1, "Başlık")
    c.isik = False


@esya("ampul", "fikir")
def ampul(c, u, p):
    c.isik = True
    h = c.hale(0, 1.1, 2.4, "#ffe58a", 0.75, u, -1)
    salla(c, h, 0, 0.25, 0.8, yol="scale", orta=2.4)
    salla(c, h, 2, 0.25, 0.8, yol="scale", orta=2.4)
    c.sekil(yumusak([(-0.35, 0.35), (-0.45, 0.75), (-0.8, 1.2), (-0.6, 1.85), (0, 2.1), (0.6, 1.85), (0.8, 1.2), (0.45, 0.75), (0.35, 0.35)]), "#ffe58a", u, 0, "Ampul")
    c.cizgi(yumusak([(-0.2, 0.5), (-0.3, 1.2), (0, 1.0), (0.3, 1.2), (0.2, 0.5)], False), "#e08a1f", 0.05, u, 1, "Tel")
    c.sekil(dik(0, 0, 0.66, 0.42, 0.1), "#9aa0aa", u, 1, "Duy")
    c.isik = False


@esya("kart")
def kart(c, u, p):
    """Koyu tarzda parlayan bilgi kartı; içinde simge veya kısa yazı."""
    r = p.get("renk") or "#7fb0ff"
    c.isik = True
    c.hale(0, 1.3, 2.6, r, 0.35, u, -1)
    c.sekil(dik(0, 0, 2.1, 2.6, 0.2), karis(r, "#0c1430", 0.82) if c.tarz == "koyu" else "#fffaf0", u, 0, "Kart", kr=r if c.tarz == "koyu" else None)
    if s := p.get("simge"):
        i = c.bos("Simge", u, 0, 0.75 if p.get("metin") else 0.55, 20)
        i.scale = (0.62,) * 3
        ESYA[s](c, i, {"tur": s, "ad": s})
    c.isik = False
    if m := p.get("metin"):
        c.yazi(m, 0.42 if len(m) < 11 else 0.32, "#e8f0ff" if c.tarz == "koyu" else "#2a1712", None, ust=u, z=40, y=0.36)


@esya("terazi", "denge")
def terazi(c, u, p):
    r = p.get("renk") or "#ffd27a"
    c.sekil(dik(0, 0, 1.2, 0.22, 0.1), r, u, 0, "Taban", w=c.w * 0.6)
    c.sekil(dik(0, 0.15, 0.14, 1.9, 0.05), r, u, 0, "Direk", w=c.w * 0.6)
    k = c.bos("Kol", u, 0, 1.95, 2)
    c.sekil(dik(0, -0.07, 2.4, 0.14, 0.06), r, k, 0, "Kol", w=c.w * 0.6)
    for s in (-1, 1):
        c.cizgi([(s * 1.1, 0), (s * 1.1 - 0.35, -0.8), (s * 1.1 + 0.35, -0.8), (s * 1.1, 0)], c.pal(r), 0.03, k, 0.5, "Zincir")
        c.sekil(elips(s * 1.1, -0.8, 0.5, 0.35, 16, 180, 360), r, k, 1, "Kefe", w=c.w * 0.6)
    salla(c, k, 1, 0.14, 0.35, yol="rotation_euler")


@esya("kup", "kutu")
def kup(c, u, p):
    r = p.get("renk") or "#8fb8ff"
    c.sekil([(-0.8, 0.4), (0, 0), (0, 0.95), (-0.8, 1.35)], ton(r, 0.75), u, 0, "Yan")
    c.sekil([(0.8, 0.4), (0, 0), (0, 0.95), (0.8, 1.35)], ton(r, 0.9), u, 0, "Ön")
    c.sekil([(-0.8, 1.35), (0, 0.95), (0.8, 1.35), (0, 1.75)], ton(r, 1.25), u, 0, "Üst")


@esya("kalp")
def kalp(c, u, p):
    c.sekil(yumusak([(0, 0), (-0.75, 0.7), (-0.85, 1.25), (-0.45, 1.6), (0, 1.25), (0.45, 1.6), (0.85, 1.25), (0.75, 0.7)]), p.get("renk") or "#e8384f", u, 0, "Kalp")
    for e in (0, 2):
        salla(c, u, e, 0.06, 1.2, yol="scale", orta=None)


@esya("unlem", "soru")
def isaret(c, u, p):
    c.yazi("!" if p.get("tur") == "unlem" else "?", 2.6, p.get("renk") or "#ffd23f", "#1c1210", 0.12, u, 0, y=1.0)
    salla(c, u, 1, 0.12, 1.1, yol="rotation_euler")


@esya("yazi")
def yazi(c, u, p):
    b = 1.2 * float(p.get("punto") or 1)
    r = p.get("renk") or {"koyu": "#f2ead0", "parsomen": "#4a2f1c"}.get(c.tarz, "#ffffff")
    ko = None if c.tarz in ("koyu", "parsomen") else "#1c1210"
    c.yazi(p.get("metin") or "", b, r, ko, 0.1, u, 0, y=b / 2)


@esya("parsomen", "rulo")
def rulo(c, u, p):
    c.sekil(yumusak([(-1.5, 0.3), (-1.35, 1.3), (-1.5, 2.5), (0, 2.42), (1.5, 2.5), (1.35, 1.3), (1.5, 0.3), (0, 0.4)]), "#f0dcae", u, 0, "Parşömen")
    for y in (0.22, 2.5):
        c.sekil(dik(0, y - 0.2, 3.5, 0.42, 0.2), "#dcbf86", u, 1, "Rulo")
        for s in (-1, 1):
            c.sekil(elips(s * 1.75, y, 0.16, 0.24, 14), "#a5622e", u, 2, "Tokmak")
    if m := p.get("metin"):
        c.yazi(m, 0.62 if max(map(len, m.split("\n"))) < 10 else 0.45, "#5a3a20", None, ust=u, z=3, y=1.4, font="PatrickHand.ttf")
    else:
        for i in range(4):
            c.cizgi(yumusak([(-1.0, 1.95 - 0.35 * i), (-0.3, 2.0 - 0.35 * i), (0.4, 1.93 - 0.35 * i), (0.95 - 0.3 * (i == 3), 1.97 - 0.35 * i)], False), "#8a6a45", 0.03, u, 2, "Yazı")


@esya("tuy_kalem")
def kalem(c, u, p):
    c.sekil(yumusak([(0, 0.6), (0.25, 1.3), (0.9, 2.3), (1.25, 2.6), (1.15, 2.0), (0.65, 1.1)]), "#fbf6ea", u, 0, "Tüy")
    c.cizgi(yumusak([(-0.2, 0), (0.2, 0.9), (1.1, 2.4)], False), None, 0.04, u, 1, "Sap", sivri=True)


@esya("saat")
def saat(c, u, p):
    c.sekil(elips(0, 1.2, 1.2), "#fffaf0", u, 0, "Saat")
    for i in range(12):
        a = math.pi * i / 6
        c.cizgi([(0.95 * math.sin(a), 1.2 + 0.95 * math.cos(a)), (1.06 * math.sin(a), 1.2 + 1.06 * math.cos(a))], None, 0.035, u, 1, "Çizgi")
    for ad, b, h in (("Akrep", 0.55, 0.05), ("Yelkovan", 0.85, 0.35)):
        k = c.bos(ad, u, 0, 1.2, 2)
        c.cizgi([(0, 0), (0, b)], None, 0.055, k, 0, ad)
        c.salinim.append((k, "rotation_euler", 1, h * 2 * math.pi, "don", 0, 0))


@esya("para")
def para(c, u, p):
    for i, (x, y) in enumerate(((-0.5, 0), (0.5, 0), (0, 0), (-0.5, 0.3), (0.5, 0.3), (0, 0.6))):
        c.sekil(elips(x, 0.3 + y, 0.5, 0.26, 22), "#ffc93c", u, i * 0.8, "Para")


@esya("cay")
def cay(c, u, p):
    c.sekil(elips(0, 0.1, 0.75, 0.16, 24), "#fdf8ee", u, 0, "Tabak")
    c.sekil(yumusak([(-0.32, 0.15), (-0.42, 0.5), (-0.26, 0.85), (-0.4, 1.35), (0.4, 1.35), (0.26, 0.85), (0.42, 0.5), (0.32, 0.15)]), "#c0401f", u, 1, "Çay")
    for s in (-0.15, 0.18):
        b = c.bos("Buhar", u, s, 1.5, 3)
        c.cizgi(yumusak([(0, 0), (0.12, 0.25), (-0.08, 0.5), (0.06, 0.8)], False), "#ffffff", 0.05, b, 0, "Buhar", sivri=True)
        salla(c, b, 0, 0.06, 0.7, s * 9, s)


@esya("ekmek", "durum")
def durum(c, u, p):
    c.sekil(yumusak([(-0.35, 0), (-0.45, 1.0), (-0.38, 1.9), (0.38, 1.9), (0.45, 1.0), (0.35, 0)]), "#efc98a", u, 0, "Dürüm")
    c.sekil(yumusak([(-0.42, 1.75), (-0.2, 2.15), (0.1, 2.05), (0.4, 1.8), (0, 1.6)]), "#8f4423", u, -1, "Et")
    c.sekil(elips(0.2, 2.0, 0.22, n=14), "#e0403a", u, -1.5, "Domates")
    c.sekil(dik(0, -0.05, 0.86, 1.0, 0.08), "#fdf8ee", u, 1, "Kâğıt")


@esya("el")
def el(c, u, p):
    """Yazan veya uzanan el, kol yeniyle."""
    k, t = p.get("renk") or "#7b5ea7", "#f2c39b"
    c.sekil([(1.0, -0.6), (3.6, -1.9), (4.2, -0.6), (1.5, 0.55)], k, u, 2, "Yen")
    c.sekil(yumusak([(1.35, -0.55), (0.6, -0.5), (-0.2, -0.1), (-0.5, 0.2), (-0.2, 0.42), (0.4, 0.6), (1.1, 0.66), (1.5, 0.3)]), t, u, 1, "El")
    for y in (0.0, 0.22):
        c.cizgi(yumusak([(-0.3, 0.15 + y * 0.6), (0.2, 0.12 + y), (0.55, 0.2 + y)], False), None, c.w * 0.6, u, 1.5, "Parmak")
    c.sekil([(-0.95, -0.75), (-0.8, -0.72), (0.75, 1.5), (0.55, 1.62)], "#e0a030", u, 0.5, "Kalem")


@esya("inek_yan", "koyun_yan", "kopek_yan", "at_yan")
def hayvan_yan(c, u, p):
    """Dört ayaklı, yandan; arka planda otlayan hayvan."""
    t = p.get("tur", "koyun_yan").split("_")[0]
    r = p.get("renk") or {"inek": "#f6f1ea", "koyun": "#f7f2e8", "kopek": "#b9814e", "at": "#8a5230"}[t]
    y = {"koyun": "#4a3c38"}.get(t, r)
    for x in (-1.1, -0.65, 0.65, 1.1):
        c.sekil(dik(x, 0, 0.3, 1.2, 0.08), ton(y, 0.85), u, 0 if x in (-1.1, 0.65) else 3, "Bacak")
    if t == "koyun":
        for i in range(11):
            a = 2 * math.pi * i / 11
            c.sekil(elips(1.15 * math.cos(a), 1.75 + 0.62 * math.sin(a), 0.48, n=18), r, u, 5, "Yün", kz=4)
        c.sekil(elips(0, 1.75, 1.3, 0.8), r, u, 5.2, "Yün", kontur=False)
    else:
        c.sekil(yumusak([(-1.5, 1.2), (-1.45, 2.1), (-0.6, 2.35), (0.6, 2.25), (1.5, 2.3), (1.45, 1.3), (0.5, 0.9), (-0.7, 0.92)]), r, u, 5, "Gövde")
        if t == "inek":
            for q in ([(-1.0, 2.1), (-0.3, 2.2), (-0.2, 1.6), (-0.9, 1.5)], [(0.4, 1.7), (1.0, 1.9), (1.1, 1.3), (0.5, 1.2)]):
                c.sekil(yumusak(q), "#3a2a24", u, 5.5, "Leke", kontur=False)
    b = c.bos("Baş", u, 1.6, 2.1, 7)
    if t == "at":
        c.sekil(yumusak([(-0.4, -0.4), (0.0, 1.2), (0.5, 1.4), (0.5, 0.0)]), r, b, 0, "Boyun", kz=-1)
        c.sekil(yumusak([(-0.5, -0.1), (-0.35, 1.3), (0.1, 1.7), (0.0, 0.9), (-0.15, -0.1)]), "#2a1a14", b, 1, "Yele")
    dy = 1.3 if t == "at" else 0.2
    c.sekil(yumusak([(-0.35, dy - 0.2), (-0.2, dy + 0.4), (0.4, dy + 0.4), (1.1, dy - 0.1), (1.05, dy - 0.45), (0.3, dy - 0.45)]), y, b, 2, "Kafa")
    c.sekil(yumusak([(-0.2, dy + 0.3), (-0.55, dy + 0.55), (-0.5, dy + 0.15)]), ton(y, 0.8), b, 1.5, "Kulak")
    c.sekil(elips(0.3, dy + 0.12, 0.13, n=14), "#ffffff" if t == "koyun" else "#1a1210", b, 3, "Göz", kontur=False)
    c.sekil(elips(0.32, dy + 0.12, 0.07, n=12), "#1a1210", b, 3.5, "Göz bebeği", kontur=False)
    salla(c, b, 1, 0.12, 0.3, u.location.x, 0.05, "rotation_euler")


@esya("ciz")
def ciz(c, u, p):
    """Tarifte SVG yollarıyla verilen serbest çizim. Tuval 100 x 100, y aşağı; tabanın ortası (50, 100)."""
    k = float(p.get("en") or 3) / 100
    cev = lambda n: [((x - 50) * k, (100 - y) * k) for x, y in n]  # noqa: E731
    for i, q in enumerate(p.get("parcalar") or []):
        z, r, w = i * 1.2, q.get("renk") or "#888888", float(q.get("kalinlik") or 0) * k / 2
        if q.get("metin"):
            x, y = cev([q.get("yer") or (50, 50)])[0]
            c.yazi(q["metin"], float(q.get("punto") or 14) * k, r, None, ust=u, z=z, x=x, y=y)
            continue
        if "daire" in q:
            x, y, a, *b = [float(v) for v in q["daire"]]
            y = [(elips(x, y, a, b[0] if b else a), True)]
        elif "dik" in q:
            x, y, g, h, *r_ = [float(v) for v in q["dik"]]
            y = [(dik(x + g / 2, y, g, h, r_[0] if r_ else 0), True)]
        else:
            y = svg_yol(q.get("yol") or "")
        c.isik = bool(q.get("isik"))
        kap = [cev(n) for n, ka in y if ka and len(n) > 2]
        if kap and not q.get("cizgi"):
            dis = max(kap, key=lambda n: (max(a for a, _ in n) - min(a for a, _ in n)) * (max(b for _, b in n) - min(b for _, b in n)))
            if len(kap) > 1 and q.get("delikli"):
                c.sekil(dis, r, u, z, q.get("ad") or "Parça", q.get("kontur", True), delik=[n for n in kap if n is not dis])
            else:
                for n in kap:
                    c.sekil(n, r, u, z, q.get("ad") or "Parça", q.get("kontur", True))
        elif kap:
            for n in kap:
                c.cizgi(n, c.pal(r), w or None, u, z, q.get("ad") or "Çizgi", True)
        for n, ka in y:
            if not ka or len(n) < 3:
                c.cizgi(cev(n), c.pal(r), w or None, u, z, q.get("ad") or "Çizgi")
        c.isik = False


# ------------------------------------------------------------------ mekânlar
def koy_(c, tur, x, y, b=1.0, kat=0, **p):
    u = c.bos(tur, None, x, y, kat)
    u.scale = (b, b, b)
    ESYA[tur](c, u, {"tur": tur, "ad": tur, **p})
    return u


def gok(c, acik=("#5cc0f0", "#c9efff")):
    if c.tarz == "koyu":
        c.isik = True
        c.zemin_rengi("#060a1c", "#16224a", "#0d1638", z=-3000)
    elif c.zaman == "gece":
        c.isik = True
        c.zemin_rengi("#0c1240", "#4a4f96", "#252c6a", z=-3000)
    elif c.zaman == "aksam":
        c.isik = True
        c.zemin_rengi("#5a4a9a", "#ffb46a", "#f27a5a", z=-3000)
    else:
        c.zemin_rengi(*acik, z=-3000)
    if c.zaman == "gece" or c.tarz == "koyu":
        for i in range(46):
            x, y, r = c.rnd.uniform(-c.en / 2 - 1, c.en / 2 + 1), c.rnd.uniform(1, 8.6), c.rnd.uniform(0.025, 0.07)
            c.sekil(elips(x, y, r, n=8), "#fff8dc", None, -2950, "Yıldız", kontur=False, tur="duz")
    c.isik = False


def tepe(c, y, h, renk, z, f=0.0, dalga=1.0):
    g = c.en / 2 + 4
    n = [(-g + 2 * g * i / 40, y + h * (0.5 + 0.5 * math.sin(i * 0.33 * dalga + f)) + 0.2 * h * math.sin(i * 0.8 + f * 2)) for i in range(41)]
    c.sekil([(-g, -13), (g, -13), *reversed(n)], renk, None, z, "Tepe")


@mekan("koy", "bahce", "kir")
def koy(c, s):
    ad = s["mekan"]
    gok(c)
    if c.zaman == "gece":
        koy_(c, "ay", c.en * 0.27, 4.6, 0.95, -2900)
    else:
        koy_(c, "gunes", c.en * 0.3, 4.6, 0.85, -2900)
    for x, y, b in ((-c.en * 0.32, 5.6, 0.85), (c.en * 0.05, 6.4, 0.6), (c.en * 0.55, 3.4, 0.7)):
        koy_(c, "bulut", x, y, b, -2800)
    tepe(c, -0.6, 2.2, "#7cc07a", -2700, 1.0)
    tepe(c, -1.7, 1.7, "#6ab84e", -2600, 3.2, 0.8)
    for i, x in enumerate((-c.en * 0.52, -c.en * 0.36, c.en * 0.5)):
        koy_(c, "agac", x, -1.3 + 0.2 * (i % 2), 0.62, -2500 + i * 20)
    c.sekil([(-c.en, -13), (c.en, -13), (c.en, -3.1), (0, -2.75), (-c.en, -3.1)], "#7ec850", None, -2300, "Çimen")
    if ad == "koy":
        koy_(c, "ev", c.en * 0.2, -3.2, 0.98, -2200)
        c.sekil(yumusak([(c.en * 0.22, -3.1), (c.en * 0.42, -3.1), (c.en * 0.4, -5), (c.en * 0.3, -9), (-c.en * 0.4, -9), (-c.en * 0.1, -5.4)]), "#e6c48a", None, -2100, "Yol")
        koy_(c, "cit", -c.en * 0.38, -3.5, 0.72, -2050)
    elif ad == "bahce":
        for i in range(3):
            koy_(c, "cit", (i - 1) * 3.4, -3.3, 0.8, -2150 + i)
        for i in range(7):
            koy_(c, "cicek", -c.en * 0.5 + i * c.en / 6.2, -3.9 - 0.4 * (i % 2), 0.9, -2000 + i * 5, renk=("#e8505b", "#ffd84a", "#f28cb0", "#8f7be8")[i % 4])
    for i in range(9):
        koy_(c, "ot", (-1) ** i * c.rnd.uniform(0.3, 0.52) * c.en if i < 6 else c.rnd.uniform(-c.en / 2, c.en / 2), c.rnd.uniform(-7.4, -4.4) if i < 6 else c.rnd.uniform(-7.8, -6.9), c.rnd.uniform(0.7, 1.1), -1900 + i * 8)
    for x, y, b in ((-c.en * 0.4, -6.6, 0.9), (c.en * 0.38, -7.2, 0.7), (c.en * 0.28, -4.6, 0.5)):
        koy_(c, "tas", x, y, b, -1800)


@mekan("orman")
def orman(c, s):
    kar = s.get("hava") == "kar"
    gok(c, ("#8fd0e8", "#e6f5ea") if not kar else ("#b8cfe0", "#f2f7fb"))
    if c.zaman == "gece":
        koy_(c, "ay", -c.en * 0.25, 4.8, 0.9, -2900)
    for sira, (y, b, r) in enumerate(((-1.2, 0.8, "#a9cfc0"), (-2.0, 1.0, "#74b08c"), (-2.9, 1.25, "#3d8558"))):
        tepe(c, y - 0.5, 0.6, karis("#6ab04e", "#cfe6dc", 0.6 - 0.3 * sira) if not kar else ("#dfe9f1", "#ebf2f7", "#f7fafc")[sira], -2700 + sira * 200, sira * 1.4)
        w = c.w
        c.w = w * (0.45, 0.65, 0.9)[sira]                # uzaktaki ince çizgili
        for i in range(7 - sira * 2):
            koy_(c, "cam", -c.en * 0.56 + i * c.en * (0.19, 0.28, 0.56)[sira] + 0.4 * (sira % 2), y + c.rnd.uniform(-0.2, 0.3), b * c.rnd.uniform(0.85, 1.15), -2650 + sira * 200 + i * 12, renk=r, karli=kar)
        c.w = w
    c.sekil([(-c.en, -13), (c.en, -13), (c.en, -3.3), (0, -3.0), (-c.en, -3.3)], "#f8fbfd" if kar else "#6fb648", None, -2050, "Zemin")
    for i in range(6):
        koy_(c, "tas" if i % 3 == 0 or kar else "mantar" if i % 3 == 1 else "ot", (-1) ** i * c.rnd.uniform(0.34, 0.5) * c.en, c.rnd.uniform(-7.4, -4.4), 0.8, -1900 + i * 10)


@mekan("sokak")
def sokak(c, s):
    gok(c)
    koy_(c, "bulut", -c.en * 0.25, 6, 0.8, -2800)
    for i, (x, r, h) in enumerate(((-c.en * 0.42, "#e0a060", 7.4), (0, "#c98a8a", 8.6), (c.en * 0.42, "#8fb0c8", 7.0))):
        c.sekil(dik(x, -3.4, c.en * 0.44, h, 0.05), r, None, -2600 + i * 30, "Bina")
        c.sekil(dik(x, -3.4 + h, c.en * 0.48, 0.4, 0.08), ton(r, 0.75), None, -2595 + i * 30, "Saçak")
        for a in range(2):
            for b in range(3):
                koy_(c, "pencere", x + (a - 0.5) * c.en * 0.2, -1.2 + b * 2.1, 0.75, -2590 + i * 30 + a + b, isik=(a + b + i) % 2 == 0 or c.zaman == "gunduz" and False, cicek=(a + b) % 3 == 0)
    c.sekil([(-c.en, -13), (c.en, -13), (c.en, -3.3), (-c.en, -3.3)], "#cfc4b4", None, -2300, "Kaldırım")
    c.sekil([(-c.en, -13), (c.en, -13), (c.en, -6.2), (-c.en, -6.2)], "#6e6a72", None, -2250, "Yol")
    for i in range(6):
        c.cizgi([(-c.en + i * c.en * 0.36, -3.3), (-c.en * 1.05 + i * c.en * 0.38, -6.2)], None, c.w * 0.5, None, -2240, "Taş arası")


@mekan("oda", "mutfak", "dukkan_ici", "sinif")
def oda(c, s):
    ad = s["mekan"]
    d = s.get("renk") or {"oda": "#f0c890", "mutfak": "#f3dcb0", "dukkan_ici": "#efb070", "sinif": "#cfe3d4"}[ad]
    c.zemin_rengi(c.pal(ton(d, 0.92)), c.pal(d), z=-3000, ad="Duvar")
    g = c.en
    for i in range(12):
        x = -g * 0.7 + i * g * 0.13
        c.cizgi([(x, -3.0), (x, 9)], c.pal(ton(d, 0.93)), 0.05, None, -2990, "Duvar çizgisi")
    c.sekil([(-g, -3.4), (g, -3.4), (g, -2.4), (-g, -2.4)], ton(d, 0.7), None, -2900, "Süpürgelik")
    c.sekil([(-g, -13), (g, -13), (g, -3.4), (-g, -3.4)], "#b5793f", None, -2890, "Döşeme")
    for i in range(5):
        c.cizgi([(-g, -4.1 - i * 0.95), (g, -4.1 - i * 0.95)], None, c.w * 0.45, None, -2880, "Tahta arası")
    if ad == "oda":
        koy_(c, "pencere", -g * 0.25, 0.8, 1.7, -2700, isik=False)
        c.sekil(dik(g * 0.27, 1.4, 2.2, 1.7, 0.06), "#fffaf0", None, -2700, "Tablo")
        koy2 = c.bos("Tablo resmi", None, g * 0.27, 1.65, -2690)
        koy2.scale = (0.35,) * 3
        ESYA["agac"](c, koy2, {})
        c.sekil(elips(0, -5.6, g * 0.42, 1.0), "#b0413a", None, -2600, "Halı")
        c.sekil(elips(0, -5.6, g * 0.33, 0.74), "#e8c07a", None, -2595, "Halı deseni", w=c.w * 0.6)
    elif ad == "mutfak":
        koy_(c, "firin", g * 0.28, -3.4, 0.85, -2700)
        for i, y in enumerate((2.2, 4.0)):
            c.sekil(dik(-g * 0.25, y, 3.6, 0.22, 0.04), "#8a5a34", None, -2700, "Raf")
            for j in range(4):
                c.sekil(dik(-g * 0.25 - 1.3 + j * 0.85, y + 0.24, 0.55, 0.8 - 0.15 * ((i + j) % 2), 0.12), ("#d8604a", "#e8b84a", "#6aa3c8", "#7ab06a")[(i + j) % 4], None, -2690, "Kavanoz")
    elif ad == "dukkan_ici":
        koy_(c, "firin", -g * 0.27, -3.4, 0.95, -2700)
        koy_(c, "doner", g * 0.33, -1.3, 0.85, -2650)
        c.sekil(dik(g * 0.3, -3.4, 3.2, 2.2, 0.05), "#8a5a34", None, -2660, "Dolap")
        koy_(c, "tahta", g * 0.24, 3.6, 0.72, -2680, metin=s.get("tabela") or "MENÜ")
    else:
        koy_(c, "tahta", 0, 0.8, 1.5, -2700, metin=s.get("tabela") or "")


@mekan("gece_oda", "calisma_odasi")
def gece_oda(c, s):
    """Koyu anlatım tarzının odası: gece penceresi, ay, şehir ışıkları."""
    c.isik = True
    c.zemin_rengi("#070b1e", "#0d1430", "#0a1028", z=-3000)
    g = c.en
    x, y, w, h = -g * 0.14, 0.4, g * 0.6, 5.0
    c.sekil(dik(x, y, w, h, 0.05), "#142455", None, -2900, "Gece göğü", kr="#26345e")
    c.hale(x + w * 0.22, y + h * 0.74, 2.0, "#cfdcff", 0.5, None, -2880)
    c.sekil(elips(x + w * 0.22, y + h * 0.74, 0.5), "#f4f1dc", None, -2870, "Ay", kontur=False)
    for i in range(26):
        c.sekil(elips(x + c.rnd.uniform(-w * 0.47, w * 0.47), y + c.rnd.uniform(h * 0.45, h * 0.96), c.rnd.uniform(0.02, 0.045), n=8), "#dfe8ff", None, -2885, "Yıldız", kontur=False, tur="duz")
    q = x - w / 2 + 0.05
    while q < x + w / 2 - 0.5:
        b, k = c.rnd.uniform(0.45, 0.8), c.rnd.uniform(0.7, 2.0)
        b = min(b, x + w / 2 - q - 0.05)
        c.sekil(dik(q + b / 2, y + 0.05, b, k, 0), "#0b1433", None, -2860, "Bina", kontur=False)
        for i in range(int(k / 0.3)):
            for j in range(2):
                if c.rnd.random() < 0.5:
                    c.sekil(dik(q + b * (0.3 + 0.4 * j), y + 0.2 + i * 0.28, 0.1, 0.13, 0), "#ffc868", None, -2850, "Işık", kontur=False, tur="duz")
        q += b
    c.cizgi(dik(x, y, w, h, 0.05), "#2a375f", 0.12, None, -2840, "Pencere çerçevesi", True)
    c.cizgi([(x, y), (x, y + h)], "#2a375f", 0.08, None, -2840, "Pencere çıtası")
    c.sekil([(-g, -13), (g, -13), (g, -3.6), (-g, -3.6)], "#0a0f24", None, -2800, "Zemin", kr="#1a2446")
    c.isik = False


@mekan("koyu", "bos_koyu")
def koyu(c, s):
    c.isik = True
    c.zemin_rengi("#050817", "#0f1a40", "#0a112c", z=-3000)
    c.hale(0, 0.5, 8.5, s.get("renk") or "#3b5bd0", 0.3, None, -2950)
    for i in range(34):
        o = c.hale(c.rnd.uniform(-c.en / 2, c.en / 2), c.rnd.uniform(-8, 8), c.rnd.uniform(0.05, 0.16), "#a8c4ff", c.rnd.uniform(0.3, 0.8), None, -2900, "Toz")
        salla(c, o, 2, 0.35, c.rnd.uniform(0.05, 0.15), i, None)
    c.isik = False


@mekan("masa_ustu")
def masa_ustu(c, s):
    """Üstten bakılan çalışma masası."""
    gr = "#5a3a26" if c.tarz != "koyu" else "#3a2a30"
    c.zemin_rengi(c.pal(ton(gr, 1.05)), c.pal(ton(gr, 0.85)), z=-3000)
    for i in range(9):
        c.cizgi(yumusak([(-c.en, -7.5 + i * 1.9), (0, -7.3 + i * 1.9 + 0.2 * (i % 2)), (c.en, -7.5 + i * 1.9)], False), c.pal(ton(gr, 0.7)), 0.04, None, -2990, "Ağaç dokusu")
    c.isik = True
    c.hale(0, 1, 7.5, "#ffc878", 0.32, None, -2900)
    c.isik = False


@mekan("duvar")
def duvar(c, s):
    """Boy çizgili duvar: sorgu, tanıtım ve kimlik sahneleri."""
    r = s.get("renk") or "#f3cf57"
    c.zemin_rengi(c.pal(ton(r, 1.12)), c.pal(ton(r, 0.92)), z=-3000)
    for i in range(9):
        y = -6.5 + i * 1.7
        c.cizgi([(-c.en, y), (c.en, y)], c.pal(ton(r, 0.72)), 0.05 if i % 2 else 0.09, None, -2990, "Boy çizgisi")
        for q in (-1, 1):
            c.yazi(str(60 + i * 20), 0.55, c.pal(ton(r, 0.5)), None, z=-2980, x=q * c.en * 0.42, y=y + 0.42)


@mekan("parsomen")
def parsomen(c, s):
    c.kagit(z=-3000)


@mekan("bos", "duz")
def duz(c, s):
    r = s.get("renk") or {"koyu": "#0d1638", "parsomen": "#f3e6c6"}.get(c.tarz, "#9ed8f0")
    c.isik = c.tarz != "cizgi"
    c.zemin_rengi(c.pal(ton(r, 1.2)), c.pal(ton(r, 0.88)), z=-3000)
    c.isik = False


# ------------------------------------------------------------------ hava
def hava(c, tur, sure, kayit, kare0, fps):
    """Ekranda düşen yaprak, kar, yağmur."""
    n = {"yaprak": 16, "kar": 60, "yagmur": 60}[tur]
    r = c.rnd
    ag = {}
    for i in range(n):
        x, y0 = r.uniform(-c.en / 2 - 1, c.en / 2 + 1), r.uniform(0, 19)
        hiz = {"yaprak": r.uniform(1.0, 1.8), "kar": r.uniform(1.2, 2.4), "yagmur": r.uniform(17, 22)}[tur]
        b, on = r.uniform(0.6, 1.2), i % 2
        u = c.bos(tur.capitalize(), None, x, 0, 1200 if on else -1600)
        k = i % 4
        if k in ag:                                      # aynı ağ yeniden kullanılır
            for o in ag[k]:
                q = o.copy()
                q.parent = u
                c.kol.objects.link(q)
        else:
            if tur == "yaprak":
                ESYA["yaprak"](c, u, {"renk": ("#6abf3f", "#e8a02f", "#d8602f", "#9ac24a")[k]})
            elif tur == "kar":
                c.sekil(elips(0, 0, 0.11, n=10), "#ffffff", u, 0, "Kar", kontur=False, tur="duz")
            else:
                c.cizgi([(0, 0), (-0.12, 0.9)], "#cfe4ff", 0.022, u, 0, "Damla", sivri=True)
            ag[k] = list(u.children)
        u.scale = (b * (0.45 if tur == "yaprak" else 1),) * 3
        for j in range(0, round(sure * fps) + 1, 2):
            t = j / fps
            y = 9.5 - (y0 + hiz * t) % 19
            kayit.yaz(u, "location", 2, kare0 + j, y)
            if tur != "yagmur":
                kayit.yaz(u, "location", 0, kare0 + j, x + 0.5 * math.sin(t * 1.3 + i))
            if tur == "yaprak":
                kayit.yaz(u, "rotation_euler", 1, kare0 + j, 1.4 * math.sin(t * 1.7 + i))
