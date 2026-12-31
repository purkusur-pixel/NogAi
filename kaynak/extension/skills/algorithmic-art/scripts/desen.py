"""Tohumlu üretken desenler (NumPy ve Pillow). Aynı tohum ve ayar her zaman aynı görseli verir."""
from __future__ import annotations

import math
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from evren_sdk import cikti_yolu

PALETLER = {
    "gece": ["#0b1026", "#2b3a67", "#e0a458", "#ffdbb5", "#7fb7be"], "mercan": ["#fff4e9", "#e4572e", "#f3a712", "#29335c", "#669bbc"],
    "cini": ["#f7f5ef", "#0a4d8c", "#1b98a6", "#c8102e", "#0d2b45"], "orman": ["#f4f1e8", "#2d4a2b", "#7d8471", "#d9a441", "#a4531c"],
    "murekkep": ["#f8f6f1", "#1b1b1b", "#4a4a4a", "#8c8c8c", "#b3372f"], "bozkir": ["#2e1f27", "#dd7230", "#f4c95d", "#e7e393", "#854d27"],
}


def _rgb(h):
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(h)):
        raise ValueError(f"Renk #RRGGBB biçiminde olmalı: {h}")
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def _gurultu(r, en, boy, hucre):
    """Yumuşak değer gürültüsü, 0-1."""
    gx, gy = int(en / hucre) + 3, int(boy / hucre) + 3
    t = r.random((gy, gx))
    x, y = np.arange(en) / hucre, np.arange(boy) / hucre
    xi, yi = x.astype(int), y.astype(int)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), (fy * fy * (3 - 2 * fy))[:, None]
    ust = t[yi][:, xi] * (1 - fx) + t[yi][:, xi + 1] * fx
    alt = t[yi + 1][:, xi] * (1 - fx) + t[yi + 1][:, xi + 1] * fx
    return ust * (1 - fy) + alt * fy


def _akis(r, en, boy, p, yog, olc):
    """Akış alanını izleyen çizgiler."""
    im = Image.new("RGB", (en, boy), p[0])
    d, a = ImageDraw.Draw(im), min(en, boy)
    aci = (_gurultu(r, en, boy, a * .45 * olc) * 1.0 + _gurultu(r, en, boy, a * .16 * olc) * .35) * math.pi * 2.6
    n, adim = int(1500 * yog), a / 260
    bas = r.random((n, 2)) * (en, boy)
    renk = 1 + r.integers(0, len(p) - 1, n)
    kal, uz = r.choice([1, 1, 2, 3, 5], n), r.integers(50, 260, n)
    for (x, y), c, k, u in zip(bas, renk, kal, uz):
        yol = [(x, y)]
        for _ in range(u):
            if not (0 <= x < en and 0 <= y < boy):
                break
            t = aci[int(y), int(x)]
            x, y = x + math.cos(t) * adim, y + math.sin(t) * adim
            yol.append((x, y))
        if len(yol) > 8:
            d.line(yol, fill=p[c], width=max(1, round(k * a / 1400)), joint="curve")
    return im


def _daireler(r, en, boy, p, yog, olc):
    """Birbirine değmeden yerleşen daireler."""
    im = Image.new("RGB", (en, boy), p[0])
    d, a = ImageDraw.Draw(im), min(en, boy)
    buyuk, kucuk = a * .13 * olc, a * .004
    m = np.empty((0, 3))
    for _ in range(int(9000 * yog)):
        x, y = r.random() * en, r.random() * boy
        q = min(buyuk * r.random() ** 2 + kucuk, x - a * .03, y - a * .03, en - x - a * .03, boy - y - a * .03)
        if len(m):
            q = min(q, float((np.hypot(m[:, 0] - x, m[:, 1] - y) - m[:, 2]).min()) - a * .003)
        if q < kucuk:
            continue
        m = np.vstack([m, (x, y, q)])
        c = p[1 + int(r.integers(0, len(p) - 1))]
        kut = (x - q, y - q, x + q, y + q)
        s = r.random()
        if s < .55 or q < a * .012:
            d.ellipse(kut, fill=c)
        else:
            for k in np.arange(q, a * .003, -max(a * .008, q / 6)):
                d.ellipse((x - k, y - k, x + k, y + k), outline=c, width=max(1, round(a / 500)))
    return im


def _hucreler(r, en, boy, p, yog, olc):
    """Gevşetilmiş Voronoi hücreleri."""
    n = max(8, int(110 * yog / olc))
    s = r.random((n, 2))
    for tur in range(4):
        k = 3 if tur == 3 else 12  # gevşetme kaba, son çizim ince ızgarada
        g, y = en // k, boy // k
        yy, xx = np.mgrid[0:y, 0:g]
        en1 = np.full((y, g), np.inf, np.float32)
        en2, kim = en1.copy(), np.zeros((y, g), np.int32)
        for i, (a, b) in enumerate(s * (g, y)):
            u = np.hypot(xx - a, yy - b).astype(np.float32)
            yakin = u < en1
            en2 = np.where(yakin, en1, np.minimum(en2, u))
            en1, kim = np.where(yakin, u, en1), np.where(yakin, i, kim)
        if tur < 3:
            say = np.maximum(np.bincount(kim.ravel(), minlength=n), 1)
            s = np.c_[np.bincount(kim.ravel(), xx.ravel(), n) / say / g, np.bincount(kim.ravel(), yy.ravel(), n) / say / y]
    pal = np.array([_rgb(c) for c in p], float)
    renk = pal[1 + r.integers(0, len(p) - 1, n)] * (.82 + .18 * r.random((n, 1)))
    im = renk[kim]
    kenar = np.clip((en2 - en1 - min(g, y) * .006) / 1.5, 0, 1)[..., None]
    im = im * kenar + pal[0] * (1 - kenar)
    return Image.fromarray(im.astype(np.uint8)).resize((en, boy), Image.LANCZOS)


def _dalgalar(r, en, boy, p, yog, olc):
    """Birkaç kaynağın dalga girişimi, eş yükselti bantlarıyla."""
    k = 2
    g, y = en // k, boy // k
    yy, xx = np.mgrid[0:y, 0:g] / min(g, y)
    t = np.zeros((y, g))
    n = max(2, round(4 * yog))
    for _ in range(n):
        t += np.sin(np.hypot(xx - r.uniform(-.2, 1.2), yy - r.uniform(-.2, 1.2) * boy / en) * r.uniform(14, 30) / olc + r.uniform(0, 6.28))
    t = (t - t.min()) / (t.max() - t.min()) * (len(p) * 2 - 1)
    pal = np.array([_rgb(c) for c in p])
    im = pal[t.astype(int) % len(p)]
    return Image.fromarray(im.astype(np.uint8)).filter(ImageFilter.GaussianBlur(.6)).resize((en, boy), Image.LANCZOS)


def _agac(r, en, boy, p, yog, olc):
    """Her dalda bölünen ağaçlar."""
    im = Image.new("RGB", (en, boy), p[0])
    d = ImageDraw.Draw(im)
    dal, yaprak, derin = [], [], max(7, min(12, round(9 + math.log2(max(yog, .25)))))
    yigin = [(0.0, 0.0, -math.pi / 2, 1.0, 1.0, 0)]
    while yigin:
        x, y, t, u, k, s = yigin.pop()
        x2, y2 = x + math.cos(t) * u, y + math.sin(t) * u
        dal.append((x, y, x2, y2, k))
        if s >= derin:
            yaprak.append((x2, y2))
            continue
        for yon in ((-1, 1) if r.random() > .12 else (-1, 0, 1)):
            yigin.append((x2, y2, t + yon * r.uniform(.22, .55) + r.normal(0, .06), u * r.uniform(.7, .86), k * .7, s + 1))
    a, u = min(en, boy), np.array(dal)[:, 2:4]
    # ağacı kenarlarda boşluk kalacak biçimde ortala ve ölçekle
    q0 = min(en * .88 / np.ptp(u[:, 0]), boy * .88 / -u[:, 1].min()) * min(olc, 1)
    kx, ky = en / 2 - q0 * (u[:, 0].min() + u[:, 0].max()) / 2, boy * .94
    for x, y, x2, y2, k in dal:
        k *= a * .028
        x2, y2 = x2 * q0 + kx, y2 * q0 + ky
        d.line((x * q0 + kx, y * q0 + ky, x2, y2), fill=p[1], width=max(1, round(k)))
        d.ellipse((x2 - k / 2, y2 - k / 2, x2 + k / 2, y2 + k / 2), fill=p[1])
    for x, y in yaprak:
        x, y = x * q0 + kx, y * q0 + ky
        q = a * r.uniform(.002, .008)
        d.ellipse((x - q, y - q, x + q, y + q), fill=p[2 + int(r.integers(0, len(p) - 2))] if len(p) > 2 else p[1])
    return im


def _cekici(r, en, boy, p, yog, olc):
    """De Jong çekicisi: milyonlarca noktanın yoğunluğu."""
    for _ in range(40):  # noktaya veya ince çizgiye çöken katsayıları ele
        k = r.uniform(-2.6, 2.6, 4)
        x, y = r.uniform(-1, 1, 20000), r.uniform(-1, 1, 20000)
        for _ in range(25):
            x, y = np.sin(k[0] * y) - np.cos(k[1] * x), np.sin(k[2] * x) - np.cos(k[3] * y)
        if (np.histogram2d(x, y, 50, [[-2, 2], [-2, 2]])[0] > 0).mean() > .3:
            break
    ox, oy = (x.min() + x.max()) / 2, (y.min() + y.max()) / 2
    q = min(en * .86 / np.ptp(x), boy * .86 / np.ptp(y)) * olc
    h = np.zeros((boy, en))
    for _ in range(int(160 * yog)):
        x, y = np.sin(k[0] * y) - np.cos(k[1] * x), np.sin(k[2] * x) - np.cos(k[3] * y)
        i, j = ((x - ox) * q + en / 2).astype(int), ((y - oy) * q + boy / 2).astype(int)
        ic = (i >= 0) & (i < en) & (j >= 0) & (j < boy)
        np.add.at(h, (j[ic], i[ic]), 1)
    h = np.log1p(h)
    h = np.clip(h / np.percentile(h[h > .01], 99.5), 0, 1) ** .8
    pal = np.array([_rgb(c) for c in p], float)
    im = np.stack([np.interp(h, np.linspace(0, 1, len(p)), pal[:, c]) for c in range(3)], -1)
    return Image.fromarray(im.astype(np.uint8))


def _dokuma(r, en, boy, p, yog, olc):
    """Çeyrek yaylı Truchet karoları."""
    im = Image.new("RGB", (en, boy), p[0])
    d = ImageDraw.Draw(im)
    k = min(en, boy) / max(4, round(12 * math.sqrt(yog) / olc))
    bolge = _gurultu(r, en, boy, min(en, boy) * .4)
    for j in range(math.ceil(boy / k)):
        for i in range(math.ceil(en / k)):
            x, y = i * k, j * k
            c = p[1 + int(bolge[min(boy - 1, int(y)), min(en - 1, int(x))] * .999 * (len(p) - 1))]
            for (mx, my, b) in (((x, y, 0), (x + k, y + k, 180)) if r.random() < .5 else ((x + k, y, 90), (x, y + k, 270))):
                for q in (.25, .5, .75):
                    w = k * .11
                    e = k * q + w / 2
                    d.arc((mx - e, my - e, mx + e, my + e), b, b + 90, fill=c, width=max(1, round(w)))
    return im


TURLER = {"akis": _akis, "daireler": _daireler, "hucreler": _hucreler, "dalgalar": _dalgalar, "agac": _agac, "cekici": _cekici, "dokuma": _dokuma}


def desen_uret(tur: str, tohum: int = 1, palet: str | list[str] = "gece", genislik: int = 1600, yukseklik: int = 1600,
               yogunluk: float = 1.0, olcek: float = 1.0, varyasyon: int = 1, dosya_adi: str = "desen") -> str:
    """Deseni çizer. varyasyon 1'den büyükse art arda tohumları numaralı tek sayfada gösterir."""
    if tur not in TURLER:
        raise ValueError(f"'{tur}' yok. Seçenekler: " + ", ".join(f"{k} ({f.__doc__.strip()})" for k, f in TURLER.items()))
    if isinstance(palet, str) and palet not in PALETLER:
        renkler = re.findall(r"#[0-9a-fA-F]{6}", palet)
        if not renkler:
            raise ValueError(f"Palet: {', '.join(PALETLER)} veya #RRGGBB listesi.")
    else:
        renkler = PALETLER[palet] if isinstance(palet, str) else palet
    if not 3 <= len(renkler) <= 8:
        raise ValueError("Palet 3 ile 8 renk içermeli; ilk renk zemindir.")
    [_rgb(c) for c in renkler]
    en, boy = max(200, min(int(genislik), 5000)), max(200, min(int(yukseklik), 5000))
    yog, olc, tohum = max(.2, min(float(yogunluk), 4)), max(.3, min(float(olcek), 3)), abs(int(tohum))

    def ciz(t, g, y):
        kat = 2 if max(g, y) <= 2500 else 1  # kenar yumuşatma için iki kat büyük çizilir
        return TURLER[tur](np.random.default_rng(t), g * kat, y * kat, renkler, yog, olc).resize((g, y), Image.LANCZOS)

    n = max(1, min(int(varyasyon), 16))
    if n > 1:
        s, g = math.ceil(math.sqrt(n)), 480
        y = round(g * boy / en)
        im = Image.new("RGB", (s * (g + 20) + 20, math.ceil(n / s) * (y + 50) + 20), "#ffffff")
        d, f = ImageDraw.Draw(im), ImageFont.load_default(24)
        for i in range(n):
            x0, y0 = 20 + i % s * (g + 20), 20 + i // s * (y + 50)
            im.paste(ciz(tohum + i, g, y), (x0, y0))
            d.text((x0, y0 + y + 6), f"tohum {tohum + i}", font=f, fill="#222222")
        dosya_adi += "-varyasyonlar"
    else:
        im = ciz(tohum, en, boy)
    hedef = cikti_yolu(dosya_adi, "png")
    im.save(hedef)
    return f"Kaydedildi: {hedef.name} | {tur}, tohum {tohum}" + (f"-{tohum + n - 1}" if n > 1 else "") + f", yogunluk {yog:g}, olcek {olc:g}, renkler {', '.join(renkler)}"
