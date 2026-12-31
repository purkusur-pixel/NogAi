"""Çizim ögelerinden PDF, DXF ve görüntü dosyaları yazar."""
from __future__ import annotations

import math
import os
import re
from pathlib import Path

KALEM = {"gorunen": (0.5, None), "gizli": (0.25, (3, 1.5)), "eksen": (0.18, (8, 1.5, 1, 1.5)), "olcu": (0.18, None), "tarama": (0.13, None),
         "cerceve": (0.7, None), "antet": (0.25, None), "yazi": (0.18, None), "kesit": (0.5, (8, 1.5, 1, 1.5))}
MM = 72 / 25.4


def _yazi_tipi() -> tuple[str, str]:
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    win = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    for k, a, b in ((win, "arial.ttf", "arialbd.ttf"), (win, "segoeui.ttf", "segoeuib.ttf"),
                    (Path("/usr/share/fonts/truetype/liberation"), "LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf"),
                    (Path("/usr/share/fonts/truetype/dejavu"), "DejaVuSans.ttf", "DejaVuSans-Bold.ttf"),
                    (Path("/System/Library/Fonts/Supplemental"), "Arial.ttf", "Arial Bold.ttf")):
        if (k / a).exists() and (k / b).exists():
            pdfmetrics.registerFont(TTFont("Cizim", str(k / a)))
            pdfmetrics.registerFont(TTFont("Cizim-B", str(k / b)))
            return "Cizim", "Cizim-B"
    raise RuntimeError("Türkçe karakter içeren yazı tipi bulunamadı (Arial, Segoe UI, Liberation Sans veya DejaVu Sans).")


def pdf(s: dict, hedef: Path) -> None:
    from reportlab.lib.colors import HexColor, black
    from reportlab.pdfgen.canvas import Canvas
    normal, kalin = _yazi_tipi()
    sf = s["sayfa"]
    c = Canvas(str(hedef), pagesize=(sf["g"] * MM, sf["y"] * MM))
    c.setTitle(str(s["bilgi"].get("baslik") or s["ad"]))
    c.setSubject("Taslak teknik resim, üretimden önce mühendis kontrolü gerekir")
    c.scale(MM, MM)
    c.setLineJoin(1)
    for o in s["ogeler"]:
        w, tire = KALEM[o["k"]]
        c.setLineWidth(w)
        c.setLineCap(0 if tire else 1)
        c.setDash(*([list(tire), 0] if tire else []))
        c.setStrokeColor(black)
        if o["t"] in ("cizgi", "dolu"):
            p = c.beginPath()
            p.moveTo(*o["p"][0])
            for q in o["p"][1:]:
                p.lineTo(*q)
            if o["t"] == "dolu":
                p.close()
            c.setFillColor(black)
            c.drawPath(p, stroke=o["t"] == "cizgi", fill=o["t"] == "dolu")
        elif o["t"] == "yay":
            (x, y), r = o["c"], o["r"]
            if o["a1"] - o["a0"] > 359.9:
                c.circle(x, y, r)
            else:
                c.arc(x - r, y - r, x + r, y + r, o["a0"], o["a1"] - o["a0"])
        else:
            c.saveState()
            c.translate(o["x"], o["y"])
            c.rotate(o["aci"])
            c.setFillColor(HexColor(o["renk"]) if o["renk"] else black)
            c.setFont(kalin if o["kalin"] else normal, o["h"] * 1.35)
            {"sol": c.drawString, "orta": c.drawCentredString, "sag": c.drawRightString}[o["hiza"]](0, 0, o["s"])
            c.restoreState()
    c.save()


def dxf(s: dict, hedef: Path) -> None:
    """DXF 1:1'dir: görünüşler gerçek boyutta, kâğıt ve yazılar ölçek kadar büyütülür."""
    import ezdxf
    from ezdxf.enums import TextEntityAlignment as Hz
    k = 1 / s["sayfa"]["olcek"]
    d = ezdxf.new("R2010", setup=False)
    d.units = ezdxf.units.MM
    d.header["$LTSCALE"] = k
    d.linetypes.add("GIZLI", [4.5, 3.0, -1.5], description="Gizli __ __ __")
    d.linetypes.add("EKSEN", [12.0, 8.0, -1.5, 1.0, -1.5], description="Eksen ____ _ ____")
    d.styles.add("CIZIM", font="arial.ttf")
    for ad, (w, tire) in KALEM.items():
        renk = {"gorunen": 7, "gizli": 8, "eksen": 1, "olcu": 5, "tarama": 9, "kesit": 1}.get(ad, 7)
        tip = "GIZLI" if ad == "gizli" else "EKSEN" if tire else "Continuous"
        d.layers.add(ad.upper(), color=renk, linetype=tip, lineweight=min((13, 18, 25, 35, 50, 70), key=lambda x: abs(x - w * 100)))
    st = d.dimstyles.new("CIZIM", dxfattribs=dict(dimtxt=3.5, dimasz=3, dimexe=2, dimexo=1, dimgap=1, dimtad=1, dimscale=k, dimdec=2, dimzin=8,
                                                  dimdsep=44, dimtih=0, dimtoh=0, dimtxsty="CIZIM", dimlfac=1, dimclrd=5, dimclre=5, dimclrt=7))
    assert st
    ms = d.modelspace()
    n = lambda p: (p[0] * k, p[1] * k)
    olculu = {o["kimlik"]: o for o in s["dogrusal"]}
    for o in s["ogeler"]:
        if o.get("id") in olculu:
            continue                                   # gerçek DIMENSION nesnesi olarak aşağıda
        a = {"layer": o["k"].upper()}
        if o["t"] == "cizgi":
            if len(o["p"]) == 2:
                ms.add_line(n(o["p"][0]), n(o["p"][1]), dxfattribs=a)
            else:
                kapali = o["p"][0] == o["p"][-1]
                ms.add_lwpolyline([n(p) for p in (o["p"][:-1] if kapali else o["p"])], close=kapali, dxfattribs=a)
        elif o["t"] == "dolu":
            p = [n(q) for q in o["p"]]
            ms.add_solid([p[0], p[1], p[2], p[2]], dxfattribs=a)
        elif o["t"] == "yay":
            if o["a1"] - o["a0"] > 359.9:
                ms.add_circle(n(o["c"]), o["r"] * k, dxfattribs=a)
            else:
                ms.add_arc(n(o["c"]), o["r"] * k, o["a0"], o["a1"], dxfattribs=a)
        else:
            t = ms.add_text(o["s"], height=o["h"] * k, rotation=o["aci"], dxfattribs={**a, "style": "CIZIM", **({"color": 1} if o["renk"] else {})})
            t.set_placement(n((o["x"], o["y"])), align={"sol": Hz.LEFT, "orta": Hz.CENTER, "sag": Hz.RIGHT}[o["hiza"]])
    yazilar = {o["id"]: o for o in s["ogeler"] if o["t"] == "yazi" and o.get("id")}
    for o in s["dogrusal"]:
        dx, dy = s["sayfa"]["yerler"][o["g"]]
        a, b, p, q = [n((x + dx, y + dy)) for x, y in o["cizgi"]]
        metin = o["on_ek"] + "<>" + ("*" if o["varsayim"] else "")
        if o["yon"] == "hizali":
            ac = math.atan2(b[1] - a[1], b[0] - a[0])
            uz = (p[0] - a[0]) * -math.sin(ac) + (p[1] - a[1]) * math.cos(ac)
            e = ms.add_aligned_dim(a, b, distance=uz, dimstyle="CIZIM", text=metin, dxfattribs={"layer": "OLCU"})
        else:
            y = yazilar[o["kimlik"]]
            dar = math.dist(p, q) / k < len(y["s"]) * y["h"] * 0.62 + 1      # sığmayan yazı ölçünün yanında durur
            ac = math.radians(y["aci"])
            yer = n((y["x"] - math.sin(ac) * y["h"] / 2, y["y"] + math.cos(ac) * y["h"] / 2)) if dar else None
            e = ms.add_linear_dim(base=p, p1=a, p2=b, location=yer, angle=0 if o["yon"] == "yatay" else 90, dimstyle="CIZIM", text=metin, dxfattribs={"layer": "OLCU"})
        e.render()
    hata = d.audit().errors
    if hata:
        raise RuntimeError(f"DXF denetiminde {len(hata)} hata: {hata[0].message}")
    d.saveas(hedef)


def svg_oku(yol: Path) -> str:
    """svg_png mm birimli kök boyutu kabul etmiyor; boyutu birimsiz verir."""
    return re.sub(r'width="([\d.]+)mm" height="([\d.]+)mm"', r'width="\1" height="\2"', Path(yol).read_text(encoding="utf-8"), count=1)


def resim_png(svg: Path, hedef: Path, genislik: int = 2400) -> None:
    from evren_sdk import svg_png
    hedef.write_bytes(svg_png(svg_oku(svg), genislik))


def onizleme(ag: list, hedef: Path, boy: int = 1100) -> None:
    """Modelin gölgeli izometrik görüntüsü (ekran kartı gerekmez)."""
    import numpy as np
    from PIL import Image
    B = boy * 2
    dis, sag = np.array([1, -1, 1]) / 3**.5, np.array([1, 1, 0]) / 2**.5
    R = np.array([sag, np.cross(dis, sag), dis])
    isik = np.array([-0.35, 0.55, 0.76])
    butun = np.concatenate([np.array(a["n"], float) @ R.T for a in ag])
    lo, hi = butun.min(0), butun.max(0)
    olc = B * 0.86 / max(hi[0] - lo[0], hi[1] - lo[1])
    orta = (lo + hi) / 2
    derin, renk, yuz = np.full((B, B), -1e18), np.full((B, B, 3), 255, np.uint8), np.zeros((B, B, 3), np.float32)
    kimlik = np.full((B, B), -1, np.int16)
    for i, a in enumerate(ag):
        ham = np.array(a["n"], float) @ R.T
        p = (ham - orta) * [olc, -olc, olc] + [B / 2, B / 2, 0]
        t, h = p[np.array(a["u"], int)], ham[np.array(a["u"], int)]
        nrm = np.cross(h[:, 1] - h[:, 0], h[:, 2] - h[:, 0])
        nrm = np.nan_to_num(nrm / np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12))
        nrm[nrm[:, 2] < 0] *= -1
        ton = np.clip(np.outer(0.38 + 0.66 * np.clip(nrm @ isik, 0, 1), np.array(a["renk"][:3])) * 255, 0, 255).astype(np.uint8)
        for v, m, r in zip(t, nrm, ton):
            x0, y0 = np.maximum(np.floor(v[:, :2].min(0)).astype(int), 0)
            x1, y1 = np.minimum(np.ceil(v[:, :2].max(0)).astype(int) + 1, B)
            alan = (v[1, 0] - v[0, 0]) * (v[2, 1] - v[0, 1]) - (v[2, 0] - v[0, 0]) * (v[1, 1] - v[0, 1])
            if abs(alan) < 1e-9 or x1 <= x0 or y1 <= y0:
                continue
            X, Y = np.arange(x0, x1) + .5, (np.arange(y0, y1) + .5)[:, None]
            w1 = ((X - v[0, 0]) * (v[2, 1] - v[0, 1]) - (v[2, 0] - v[0, 0]) * (Y - v[0, 1])) / alan
            w2 = ((v[1, 0] - v[0, 0]) * (Y - v[0, 1]) - (X - v[0, 0]) * (v[1, 1] - v[0, 1])) / alan
            z = v[0, 2] + w1 * (v[1, 2] - v[0, 2]) + w2 * (v[2, 2] - v[0, 2])
            ic = (w1 >= -1e-6) & (w2 >= -1e-6) & (w1 + w2 <= 1 + 1e-6) & (z > derin[y0:y1, x0:x1])
            derin[y0:y1, x0:x1][ic], renk[y0:y1, x0:x1][ic] = z[ic], r
            yuz[y0:y1, x0:x1][ic], kimlik[y0:y1, x0:x1][ic] = m, i
    # kenar çizgileri: komşu pikselde parça, derinlik veya yüzey yönü birden değişiyorsa
    kenar = np.zeros((B, B), bool)
    for ek in (0, 1):
        f = lambda q: np.diff(q, axis=ek)
        d = (f(kimlik) != 0) | (np.abs(f(derin)) > 12) | ((np.take(yuz, range(B - 1), ek) * np.take(yuz, range(1, B), ek)).sum(2) < 0.85) & (np.take(kimlik, range(1, B), ek) >= 0)
        kenar[:B - 1 if ek == 0 else B, :B - 1 if ek == 1 else B] |= d
    kalin = kenar.copy()
    kalin[1:] |= kenar[:-1]
    kalin[:, 1:] |= kenar[:, :-1]
    renk[kalin] = (35, 40, 48)
    im = Image.fromarray(renk).resize((boy, boy), Image.LANCZOS)
    kutu = Image.fromarray(255 - np.asarray(im.convert("L"))).getbbox() or (0, 0, boy, boy)
    im.crop((max(0, kutu[0] - 40), max(0, kutu[1] - 40), min(boy, kutu[2] + 40), min(boy, kutu[3] + 40))).save(hedef)
