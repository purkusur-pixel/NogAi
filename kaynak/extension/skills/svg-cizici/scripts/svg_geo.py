"""SVG geometrisi: dönüşüm matrisleri, yol çözümleme, kapladığı alan ve yerleşim denetimi."""
from __future__ import annotations

import math
import re

import svg_yazi as yz
from svg_temizle import _yerel, boyut, sayi

BIRIM = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
SAYI = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?", re.I)
MIRAS = ("fill", "stroke", "stroke-width", "stroke-dasharray", "stroke-linecap", "stroke-linejoin", "fill-rule", "fill-opacity", "stroke-opacity",
         "font-family", "font-size", "font-weight", "font-style", "text-anchor", "dominant-baseline", "visibility", "letter-spacing", "color")
GIZLI = {"defs", "symbol", "clipPath", "mask", "pattern", "marker", "linearGradient", "radialGradient", "filter", "title", "desc", "metadata", "style"}


def carp(m, n):
    a, b, c, d, e, f = m
    g, h, i, j, k, l = n
    return a * g + c * h, b * g + d * h, a * i + c * j, b * i + d * j, a * k + c * l + e, b * k + d * l + f


def uygula(m, x, y):
    return m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]


def ters(m):
    a, b, c, d, e, f = m
    k = a * d - b * c
    if abs(k) < 1e-12:
        return BIRIM
    return d / k, -b / k, -c / k, a / k, (c * f - d * e) / k, (b * e - a * f) / k


def donusum(metin):
    m = BIRIM
    for ad, ic in re.findall(r"(\w+)\s*\(([^)]*)\)", metin or ""):
        s = [float(x) for x in SAYI.findall(ic)]
        if ad == "translate" and s:
            n = (1, 0, 0, 1, s[0], s[1] if len(s) > 1 else 0)
        elif ad == "scale" and s:
            n = (s[0], 0, 0, s[1] if len(s) > 1 else s[0], 0, 0)
        elif ad == "rotate" and s:
            c, i = math.cos(math.radians(s[0])), math.sin(math.radians(s[0]))
            n = (c, i, -i, c, 0, 0)
            if len(s) > 2:
                n = carp(carp((1, 0, 0, 1, s[1], s[2]), n), (1, 0, 0, 1, -s[1], -s[2]))
        elif ad == "skewX" and s:
            n = (1, 0, math.tan(math.radians(s[0])), 1, 0, 0)
        elif ad == "skewY" and s:
            n = (1, math.tan(math.radians(s[0])), 0, 1, 0, 0)
        elif ad == "matrix" and len(s) == 6:
            n = tuple(s)
        else:
            continue
        m = carp(m, n)
    return m


def nitelik(e, ust: dict) -> dict:
    """Miras alınan sunum niteliklerini ve satır içi stili birleştirir."""
    o = {k: v for k, v in ust.items() if k in MIRAS}
    o.update({_yerel(k)[1]: v for k, v in e.attrib.items()})
    for b in (e.get("style") or "").split(";"):
        a, _, d = b.partition(":")
        if d:
            o[a.strip()] = d.replace("!important", "").strip()
    for k in MIRAS:
        if o.get(k) == "inherit":
            o[k] = ust.get(k, "")
    if o.get("fill") == "currentColor":
        o["fill"] = o.get("color") or "#000000"
    if o.get("stroke") == "currentColor":
        o["stroke"] = o.get("color") or "#000000"
    return o


def _yay_egri(x1, y1, rx, ry, aci, buyuk, yon, x2, y2):
    if not rx or not ry or (x1 == x2 and y1 == y2):
        return [("C", x1, y1, x2, y2, x2, y2)]
    rx, ry, f = abs(rx), abs(ry), math.radians(aci)
    c, s = math.cos(f), math.sin(f)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    xp, yp = c * dx + s * dy, -s * dx + c * dy
    l = xp * xp / rx / rx + yp * yp / ry / ry
    if l > 1:
        rx, ry = rx * math.sqrt(l), ry * math.sqrt(l)
    pay = max(0, rx * rx * ry * ry - rx * rx * yp * yp - ry * ry * xp * xp)
    k = math.sqrt(pay / (rx * rx * yp * yp + ry * ry * xp * xp or 1)) * (-1 if buyuk == yon else 1)
    cxp, cyp = k * rx * yp / ry, -k * ry * xp / rx
    cx, cy = c * cxp - s * cyp + (x1 + x2) / 2, s * cxp + c * cyp + (y1 + y2) / 2
    t1 = math.atan2((yp - cyp) / ry, (xp - cxp) / rx)
    dt = math.atan2((-yp - cyp) / ry, (-xp - cxp) / rx) - t1
    if yon and dt < 0:
        dt += 2 * math.pi
    if not yon and dt > 0:
        dt -= 2 * math.pi
    n = max(1, math.ceil(abs(dt) / (math.pi / 2) - 1e-6))
    d, out = dt / n, []
    q = 4 / 3 * math.tan(d / 4)
    n_ = lambda t: (cx + rx * math.cos(t) * c - ry * math.sin(t) * s, cy + rx * math.cos(t) * s + ry * math.sin(t) * c)
    u_ = lambda t: (-rx * math.sin(t) * c - ry * math.cos(t) * s, -rx * math.sin(t) * s + ry * math.cos(t) * c)
    for i in range(n):
        a, b = t1 + i * d, t1 + (i + 1) * d
        p, r, ta, tb = n_(a), n_(b), u_(a), u_(b)
        out.append(("C", p[0] + q * ta[0], p[1] + q * ta[1], r[0] - q * tb[0], r[1] - q * tb[1], *r))
    return out


def yol_coz(d):
    """Yolu mutlak M, L, C, Z parçalarına çevirir."""
    out, x, y, bx, by, son, kx, ky = [], 0.0, 0.0, 0.0, 0.0, "", 0.0, 0.0
    for k, ic in re.findall(r"([MmLlHhVvCcSsQqTtAaZz])([^MmLlHhVvCcSsQqTtAaZz]*)", d or ""):
        K, r = k.upper(), k.islower()
        if K == "A":
            s = []
            for m in re.finditer(r"\s*,?\s*({0})[\s,]*({0})[\s,]*({0})[\s,]*([01])[\s,]*([01])[\s,]*({0})[\s,]*({0})".format(SAYI.pattern), ic, re.I):
                s += [float(v) for v in m.groups()]
        else:
            s = [float(v) for v in SAYI.findall(ic)]
        if K == "Z":
            out.append(("Z",))
            x, y, son = bx, by, "Z"
            continue
        n = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7}[K]
        for i in range(0, len(s) - n + 1, n):
            p = s[i:i + n]
            if r:
                if K == "H":
                    p[0] += x
                elif K == "V":
                    p[0] += y
                elif K == "A":
                    p[5] += x; p[6] += y
                else:
                    p = [v + (x if j % 2 == 0 else y) for j, v in enumerate(p)]
            if K == "M":
                x, y = p
                if i == 0:
                    out.append(("M", x, y)); bx, by = x, y
                else:
                    out.append(("L", x, y))
            elif K in "LHV":
                x, y = (p if K == "L" else (p[0], y) if K == "H" else (x, p[0]))
                out.append(("L", x, y))
            elif K in "CS":
                if K == "S":
                    p = [2 * x - kx if son in "CS" and son else x, 2 * y - ky if son in "CS" and son else y] + p
                out.append(("C", *p)); kx, ky, x, y = p[2], p[3], p[4], p[5]
            elif K in "QT":
                if K == "T":
                    p = [2 * x - kx if son in "QT" and son else x, 2 * y - ky if son in "QT" and son else y] + p
                q = p
                out.append(("C", x + 2 / 3 * (q[0] - x), y + 2 / 3 * (q[1] - y), q[2] + 2 / 3 * (q[0] - q[2]), q[3] + 2 / 3 * (q[1] - q[3]), q[2], q[3]))
                kx, ky, x, y = q
            elif K == "A":
                out += _yay_egri(x, y, p[0], p[1], p[2], p[3] == 1, p[4] == 1, p[5], p[6]); x, y = p[5], p[6]
            son = K
    return out


def sekil_yolu(ad, o):
    """Temel şekilleri yol parçalarına çevirir; şekil değilse None."""
    s = lambda k, v=0.0: sayi(o.get(k), v)
    if ad == "path":
        return yol_coz(o.get("d"))
    if ad == "line":
        return [("M", s("x1"), s("y1")), ("L", s("x2"), s("y2"))]
    if ad in ("polyline", "polygon"):
        p = [float(v) for v in SAYI.findall(o.get("points") or "")]
        n = [("L" if i else "M", p[i], p[i + 1]) for i in range(0, len(p) - 1, 2)]
        return n + ([("Z",)] if ad == "polygon" and n else [])
    if ad in ("circle", "ellipse"):
        rx, ry = (s("r"), s("r")) if ad == "circle" else (s("rx"), s("ry"))
        x, y, k = s("cx"), s("cy"), 0.5522847498
        return [("M", x + rx, y), ("C", x + rx, y + ry * k, x + rx * k, y + ry, x, y + ry), ("C", x - rx * k, y + ry, x - rx, y + ry * k, x - rx, y),
                ("C", x - rx, y - ry * k, x - rx * k, y - ry, x, y - ry), ("C", x + rx * k, y - ry, x + rx, y - ry * k, x + rx, y), ("Z",)]
    if ad == "rect":
        x, y, w, h = s("x"), s("y"), s("width"), s("height")
        rx, ry = o.get("rx"), o.get("ry")
        rx, ry = sayi(rx if rx is not None else ry), sayi(ry if ry is not None else rx)
        rx, ry, k = min(rx, w / 2), min(ry, h / 2), 0.4477152502
        if rx <= 0 or ry <= 0:
            return [("M", x, y), ("L", x + w, y), ("L", x + w, y + h), ("L", x, y + h), ("Z",)]
        return [("M", x + rx, y), ("L", x + w - rx, y), ("C", x + w - rx * k, y, x + w, y + ry * k, x + w, y + ry), ("L", x + w, y + h - ry),
                ("C", x + w, y + h - ry * k, x + w - rx * k, y + h, x + w - rx, y + h), ("L", x + rx, y + h), ("C", x + rx * k, y + h, x, y + h - ry * k, x, y + h - ry),
                ("L", x, y + ry), ("C", x, y + ry * k, x + rx * k, y, x + rx, y), ("Z",)]
    return None


def noktalar(yol):
    """Kapladığı alan için eğrileri örnekler."""
    x = y = 0.0
    for p in yol:
        if p[0] in "ML":
            x, y = p[1], p[2]
            yield x, y
        elif p[0] == "C":
            for i in range(1, 9):
                t, u = i / 8, 1 - i / 8
                yield (u ** 3 * x + 3 * u * u * t * p[1] + 3 * u * t * t * p[3] + t ** 3 * p[5], u ** 3 * y + 3 * u * u * t * p[2] + 3 * u * t * t * p[4] + t ** 3 * p[6])
            x, y = p[5], p[6]


def yazi_parcalari(e, o):
    """<text> içindeki parçalar: (metin, x, y, boy, nitelik, genişlik, sol kaydırma). Yatay hizalama satır bütününe uygulanır."""
    ilk = lambda v, d: float(SAYI.findall(v)[0]) if v and SAYI.findall(v) else d
    ham: list = []

    def boy(o):
        return sayi((o.get("font-size") or "16").replace("em", ""), 16)

    def gez(e, o, x, y, bas):
        x, y = ilk(e.get("x"), x), ilk(e.get("y"), y)
        yeni = e.get("x") is not None or e.get("y") is not None or bas
        em = lambda v: ilk(v, 0) * (boy(o) if v and v.strip().endswith("em") else 1)
        dx, dy = em(e.get("dx")), em(e.get("dy"))
        x, y = x + dx, y + dy

        def ekle(m):
            nonlocal x, yeni
            if m is None:
                return
            m = re.sub(r"[ \t\r\n]+", " ", m)
            if yeni:
                m = m.lstrip(" ")
            if m:
                kalin = str(o.get("font-weight", "")) in ("bold", "bolder", "600", "700", "800", "900")
                w = yz.genislik(m, boy(o), yz.tur(o.get("font-family", "")), kalin, o.get("font-style") in ("italic", "oblique"))
                ham.append([m, x, y, boy(o), o, w, yeni])
                x, yeni = x + w, False
        ekle(e.text)
        for c in e:
            if _yerel(c.tag)[1] == "tspan":
                x, y2 = gez(c, nitelik(c, o), x, y, False)
                y = y2 if c.get("y") or c.get("dy") else y
            ekle(c.tail)
        return x, y
    gez(e, o, 0.0, 0.0, True)
    out, satir = [], []

    def bosalt():
        if satir:
            t = sum(p[5] for p in satir)
            k = {"middle": t / 2, "end": t}.get(satir[0][4].get("text-anchor", ""), 0)
            for p in satir:
                m, x, y, b, o_, w, _ = p
                y += {"middle": 0.33, "central": 0.35, "hanging": 0.8, "text-before-edge": 0.9}.get(o_.get("dominant-baseline", ""), 0) * b
                out.append((m, x - k, y, b, o_, w))
            satir.clear()
    for p in ham:
        if p[6]:
            bosalt()
        satir.append(p)
    bosalt()
    return out


def gez(kok):
    """Çizilen her yaprak öğe: (öğe, ad, nitelik, matris, üst öğeler). defs içi atlanır."""
    def ic(e, o, m, ust):
        ad = _yerel(e.tag)[1]
        if ad in GIZLI:
            return
        o = nitelik(e, o)
        if o.get("display") == "none" or o.get("visibility") == "hidden":
            return
        m = carp(m, donusum(e.get("transform")))
        if ad in ("svg", "g", "switch"):
            for c in e:
                yield from ic(c, o, m, ust + [e])
        else:
            yield e, ad, o, m, ust
    yield from ic(kok, {"fill": "#000000", "stroke": "none"}, BIRIM, [])


def alan(e, ad, o, m):
    if ad == "text":
        p = []
        for t, x, y, b, _, w in yazi_parcalari(e, o):
            p += [uygula(m, x + i, y + j) for i in (0, w) for j in (-0.76 * b, 0.22 * b)]
    elif ad == "image":
        x, y, w, h = (sayi(o.get(k)) for k in ("x", "y", "width", "height"))
        p = [uygula(m, a, c) for a in (x, x + w) for c in (y, y + h)]
    else:
        y = sekil_yolu(ad, o)
        p = [uygula(m, *q) for q in noktalar(y)] if y else []
    if not p:
        return None
    return min(q[0] for q in p), min(q[1] for q in p), max(q[0] for q in p), max(q[1] for q in p)


def renk_coz(r):
    r = (r or "").strip().lower()
    ad = {"white": "#ffffff", "black": "#000000", "red": "#ff0000", "gray": "#808080", "grey": "#808080", "blue": "#0000ff", "green": "#008000", "yellow": "#ffff00", "orange": "#ffa500"}
    r = ad.get(r, r)
    m = re.fullmatch(r"#([0-9a-f]{3,8})", r)
    if m:
        h = m[1]
        h = "".join(c * 2 for c in h) if len(h) in (3, 4) else h
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) if len(h) in (6, 8) else None
    m = re.fullmatch(r"rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+).*\)", r)
    return tuple(min(255, int(v)) for v in m.groups()) if m else None


def _parlak(c):
    k = [v / 255 / 12.92 if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * k[0] + 0.7152 * k[1] + 0.0722 * k[2]


def denetle(kok) -> list[str]:
    """Modele gösterilmeden bulunabilen yerleşim sorunları: taşan, çakışan, okunmayan yazılar."""
    vx, vy, vw, vh = boyut(kok)
    sorun, yazilar, sekiller = [], [], []
    for e, ad, o, m, ust in gez(kok):
        a = alan(e, ad, o, m)
        if not a:
            continue
        if ad != "text":
            if ad != "image" and o.get("fill") not in ("none", "transparent") and sayi(o.get("fill-opacity"), 1) * sayi(o.get("opacity"), 1) > 0.5:
                sekiller.append((a, renk_coz(o.get("fill"))))
            elif ad == "image":
                sekiller.append((a, None))
            continue
        metin = " ".join(" ".join(e.itertext()).split())
        kisa = f"'{metin[:40]}'"
        if a[0] < vx - 1 or a[1] < vy - 1 or a[2] > vx + vw + 1 or a[3] > vy + vh + 1:
            sorun.append(f"{kisa} yazısı tuvalin dışına taşıyor.")
        mx, my = (a[0] + a[2]) / 2, (a[1] + a[3]) / 2
        alt = next(((s, r) for s, r in reversed(sekiller) if s[0] <= mx <= s[2] and s[1] <= my <= s[3]), None)
        if alt:
            f, z = renk_coz(o.get("fill")), alt[1]
            if f and z:
                p, q = sorted((_parlak(f), _parlak(z)))
                if (q + 0.05) / (p + 0.05) < 3:
                    sorun.append(f"{kisa} yazısı arka planından zor ayrılıyor.")
        d = next((u for u in reversed(ust) if u.get("data-kutu")), None)
        if d is not None and d.get("data-sekil") != "serbest":
            x, y, w, h = (float(v) for v in d.get("data-kutu").split())
            if a[2] - a[0] > w + 2 or a[3] - a[1] > h + 2:
                sorun.append(f"{kisa} yazısı kutusuna sığmıyor.")
        for b, k2 in yazilar:
            i, j = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
            if i > 3 and j > 3 and i * j > 0.12 * min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1])):
                sorun.append(f"{kisa} ile {k2} yazıları üst üste biniyor.")
        yazilar.append((a, kisa))
    return list(dict.fromkeys(sorun))[:20]
