"""Bir SVG dosyası üzerinde küçük, kimlikle hedeflenen düzeltmeler, geçmiş ve özet."""
from __future__ import annotations

import json
import math
import os
import re
import time
from pathlib import Path

import svg_geo as geo
import svg_graf
import svg_temizle as tz
from svg_temizle import SVG, _yerel
from svg_tuval import KOD, RENK, Tuval, _ES, _geri, _nk, s, yumusak

GECMIS, EN_COK_GECMIS = ".svg-gecmis", 40


def oku(yol: Path):
    return tz.temizle(Path(yol).read_bytes())


def kimlikle(kok) -> None:
    """Her çizim öğesine kısa ve benzersiz bir kimlik verir."""
    var, n = set(), 0
    for e in kok.iter():
        k = e.get("id")
        if k and (k in var or not re.fullmatch(r"[\w.:-]+", k)):
            del e.attrib["id"]
        elif k:
            var.add(k)

    def ver(e):
        nonlocal n
        for c in e:
            ad = _yerel(c.tag)[1]
            if ad in geo.GIZLI or ad == "tspan":
                continue
            if not c.get("id") and not c.get("data-rol") and not e.get("data-evren"):
                while (k := f"{'g' if ad == 'g' else 'y' if ad == 'text' else 'o'}{(n := n + 1)}") in var:
                    pass
                var.add(k)
                c.set("id", k)
            if ad == "g" and not c.get("data-evren"):
                ver(c)
    ver(kok)


def gecmise_al(yol: Path) -> None:
    if not yol.exists():
        return
    d = yol.parent / GECMIS
    d.mkdir(exist_ok=True)
    icerik = yol.read_bytes()
    eski = sorted(d.glob(yol.stem + ".[0-9]*.svg"))
    if eski and eski[-1].read_bytes() == icerik:
        return
    (d / f"{yol.stem}.{time.time_ns() // 1000}.svg").write_bytes(icerik)
    for f in eski[: max(0, len(eski) + 1 - EN_COK_GECMIS)]:
        f.unlink(missing_ok=True)


def yaz(yol: Path, kok) -> None:
    """Önceki hali geçmişe koyar, sonra dosyayı tek adımda değiştirir."""
    gecmise_al(yol)
    g = yol.with_name(f".{yol.stem}.{os.getpid()}.tmp")
    g.write_text(tz.metne(kok), encoding="utf-8", newline="\n")
    os.replace(g, yol)


def geri_al(yol: Path) -> bool:
    simdi = yol.read_bytes()
    for f in sorted((yol.parent / GECMIS).glob(yol.stem + ".[0-9]*.svg"), reverse=True):
        icerik = f.read_bytes()
        f.unlink()
        if icerik != simdi:
            yol.write_bytes(icerik)
            return True
    return False


def kaynak(kok) -> dict:
    m = kok.find(f"{{{SVG}}}metadata[@id='evren-kaynak']")
    try:
        k = json.loads(m.text or "") if m is not None else {}
        return k if isinstance(k, dict) and isinstance(k.get("tanim"), str) else {}
    except ValueError:
        return {}


def elle_konum(kok) -> dict:
    """Elle taşınan kutuların merkezleri."""
    out = {}
    for e in kok.iter(f"{{{SVG}}}g"):
        if e.get("data-elle") and e.get("data-kutu") and e.get("data-ad"):
            x, y, w, h = (float(v) for v in e.get("data-kutu").split())
            out[e.get("data-ad")] = (x + w / 2, y + h / 2)
    return out


def _alan(e, kok):
    """Bir öğenin (veya grubun) tuvaldeki kapladığı alan."""
    a = [geo.alan(y, ad, o, m) for y, ad, o, m, ust in geo.gez(kok) if y is e or any(u is e for u in ust)]
    a = [x for x in a if x]
    return (min(x[0] for x in a), min(x[1] for x in a), max(x[2] for x in a), max(x[3] for x in a)) if a else None


def _hedefler(kok):
    """Kullanıcının tek parça gördüğü öğeler: evren grupları bütün, diğer gruplar içleriyle."""
    def ic(e, derin):
        for c in e:
            ad = _yerel(c.tag)[1]
            if ad in geo.GIZLI or not c.get("id"):
                continue
            yield c, ad, derin
            if ad == "g" and not c.get("data-evren") and derin < 3:
                yield from ic(c, derin + 1)
    yield from ic(kok, 0)


def ozet(kok, sinir=120) -> str:
    x, y, w, h = tz.boyut(kok)
    out, n = [f"Tuval: {w:g}x{h:g}, sol üst {x:g},{y:g}"], 0
    alanlar: dict = {}
    for y_, ad, o, m, ust in geo.gez(kok):              # tek geçişte bütün kutular
        a = geo.alan(y_, ad, o, m)
        if a:
            for u in [y_, *ust]:
                b = alanlar.get(id(u))
                alanlar[id(u)] = (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])) if b else a
    for e, ad, derin in _hedefler(kok):
        n += 1
        if n > sinir:
            continue
        tur = e.get("data-evren") or {"g": "grup", "text": "yazı", "rect": "dikdörtgen", "circle": "daire", "ellipse": "elips", "line": "çizgi", "path": "yol", "image": "resim"}.get(ad, ad)
        metin = " ".join(" ".join(t.strip() for t in c.itertext() if t.strip()) for c in e.iter(f"{{{SVG}}}text"))
        a = alanlar.get(id(e))
        ek = f" {e.get('data-kaynak')}→{e.get('data-hedef') or '?'}" if tur == "baglanti" else ""
        o = geo.nitelik(e, {})
        r = " ".join(f"{k}={o[q]}" for k, q in (("dolgu", "fill"), ("çizgi", "stroke")) if o.get(q) and ad != "g")
        out.append("  " * derin + f"{e.get('id')} [{tur}{ek}]" + (f" \"{metin[:70]}\"" if metin else "") + (f" {r}" if r else "") + (f" @{a[0]:.0f},{a[1]:.0f} {a[2] - a[0]:.0f}x{a[3] - a[1]:.0f}" if a else ""))
    if n > sinir:
        out.append(f"... {n - sinir} öğe daha")
    return "\n".join(out)


# ---------------------------------------------------------------- düzeltmeler
def renk(d: str, hangi="dolgu") -> str:
    d = str(d).strip()
    ad = _ES.get(d.lower(), d.lower())
    if ad in RENK:
        return RENK[ad][{"dolgu": 0, "cizgi": 1, "yazi": 2}[hangi]]
    if ad in ("yok", "none", "şeffaf", "seffaf"):
        return "none"
    if geo.renk_coz(d):
        return d
    raise ValueError(f"Renk anlaşılmadı: '{d}'. #2a65ad gibi yazın veya şunlardan birini kullanın: {', '.join(RENK)}, yok")


def png_yolu(kok, yol):
    """Çizimin yanındaki PNG. Yalnızca bu skill'in açtığı ad kullanılır; kullanıcının aynı adlı resmi ezilmez."""
    ad = yol.stem + ".png"
    return yol.with_name(ad if kok.get("data-png") == ad else yol.stem + "-onizleme.png")


def _kutu(e):
    return [float(v) for v in e.get("data-kutu").split()]


def _dugum(e):
    x, y, w, h = _kutu(e)
    return {"x": x + w / 2, "y": y + h / 2, "w": w, "h": h, "sekil": e.get("data-sekil", "kutu")}


def _stil_sok(e, ad, deger):
    st = ";".join(b for b in (e.get("style") or "").split(";") if b.strip() and b.split(":")[0].strip() != ad)
    if st:
        e.set("style", st)
    else:
        e.attrib.pop("style", None)
    e.set(ad, deger)


def baglari_yenile(kok, adlar) -> None:
    """Taşınan kutuların bağlantılarını yeniden çizer. duzenleyici.js içindeki kuralın aynısı."""
    D = {g.get("data-ad"): _dugum(g) for g in kok.iter(f"{{{SVG}}}g") if g.get("data-kutu") and g.get("data-ad")}
    for g in kok.iter(f"{{{SVG}}}g"):
        if g.get("data-evren") != "baglanti" or not ({g.get("data-kaynak"), g.get("data-hedef")} & set(adlar)):
            continue
        a, b = D.get(g.get("data-kaynak")), D.get(g.get("data-hedef"))
        yol = next((c for c in g if c.get("data-rol") == "yol"), None)
        uclar = [c for c in g if c.get("data-rol") == "uc"]
        tur, uc = g.get("data-yol", "dik"), g.get("data-uc", "son")
        if a is None or yol is None:
            continue
        g.attrib.pop("transform", None)
        egri = None
        if b is None:                                       # boşa giden ok (moderatör): hedef ucu sabit kalır
            if not uclar:
                continue
            q = [float(v) for v in geo.SAYI.findall(uclar[0].get("points"))[:2]]
            p = [svg_graf.sinir(a, *q), tuple(q)]
        elif tur == "egri":
            i = 1 if b["x"] >= a["x"] else -1
            p0, p3 = (a["x"] + i * a["w"] / 2, a["y"]), (b["x"] - i * b["w"] / 2, b["y"])
            o = (p0[0] + p3[0]) / 2
            p = [p0, (o, p0[1]), (o, p3[1]), p3]
            egri = f"M{s(p0[0])} {s(p0[1])} C{s(o)} {s(p0[1])} {s(o)} {s(p3[1])} {s(p3[0])} {s(p3[1])}"
        else:
            p = svg_graf.basit_yol(a, b, tur == "dik")
        k = list(p)
        if not egri:
            if uc in ("son", "cift"):
                k[-1] = _geri(p[-2], p[-1], 7)
            if uc == "cift":
                k[0] = _geri(p[1], p[0], 7)
        yol.set("d", egri or yumusak(k, 5 if tur == "dik" else 0))
        for u, (m, n) in zip(uclar, ((p[-2], p[-1]), (p[1], p[0]))):
            t = math.atan2(n[1] - m[1], n[0] - m[0])
            u.set("points", _nk([n] + [(n[0] - 9 * math.cos(t) + i * 3.6 * math.sin(t), n[1] - 9 * math.sin(t) - i * 3.6 * math.cos(t)) for i in (1, -1)]))
        et = next((c for c in g if c.get("data-rol") == "etiket"), None)
        z = et.find(f"{{{SVG}}}rect") if et is not None else None
        if z is not None:
            m, n = max(zip(p, p[1:]), key=lambda c: math.dist(*c))
            cx, cy = (m[0] + n[0]) / 2, (m[1] + n[1]) / 2
            ex, ey = tz.sayi(z.get("x")) + tz.sayi(z.get("width")) / 2, tz.sayi(z.get("y")) + tz.sayi(z.get("height")) / 2
            et.set("transform", f"translate({s(cx - ex)} {s(cy - ey)})")


def tasi(e, dx, dy) -> None:
    e.set("transform", f"translate({s(dx)} {s(dy)}) {e.get('transform') or ''}".strip())
    m = re.fullmatch(r"translate\((\S+) (\S+)\) translate\((\S+) (\S+)\)(.*)", e.get("transform"))
    if m:
        e.set("transform", f"translate({s(float(m[1]) + float(m[3]))} {s(float(m[2]) + float(m[4]))}){m[5]}")
    if e.get("data-kutu"):
        x, y, w, h = _kutu(e)
        e.set("data-kutu", " ".join(map(s, (x + dx, y + dy, w, h))))
        e.set("data-elle", "1")


def boyutla(e, w, h) -> None:
    """Kutunun şeklini merkezini koruyarak büyütür; yazı ölçeklenmez."""
    x0, y0, w0, h0 = _kutu(e)
    cx, cy = x0 + w0 / 2, y0 + h0 / 2
    m = geo.donusum(e.get("transform"))                     # data-kutu tuvalde, şekil grubun içinde ölçülür
    lx, ly = geo.uygula(geo.ters(m), cx, cy)
    k = lambda x, y: (lx + (x - lx) * w / w0, ly + (y - ly) * h / h0)
    for c in (c for c in e if c.get("data-rol") == "sekil"):
        ad = _yerel(c.tag)[1]
        if ad == "rect":
            x, y = k(tz.sayi(c.get("x")), tz.sayi(c.get("y")))
            for n, v in (("x", x), ("y", y), ("width", tz.sayi(c.get("width")) * w / w0), ("height", tz.sayi(c.get("height")) * h / h0)):
                c.set(n, s(v))
        elif ad == "ellipse":
            c.set("rx", s(w / 2)); c.set("ry", s(h / 2))
        elif ad == "polygon":
            p = [float(v) for v in geo.SAYI.findall(c.get("points") or "")]
            c.set("points", _nk([k(p[i], p[i + 1]) for i in range(0, len(p) - 1, 2)]))
        elif ad == "path":
            c.set("d", " ".join(z[0] + " ".join(s(v) for i in range(1, len(z), 2) for v in k(z[i], z[i + 1])) for z in geo.yol_coz(c.get("d"))))
    e.set("data-kutu", " ".join(map(s, (cx - w / 2, cy - h / 2, w, h))))


def _metin(e, metin: str) -> None:
    yazi = [t for t in e.iter(f"{{{SVG}}}text")]
    if not yazi:
        raise ValueError(f"'{e.get('id')}' içinde yazı yok.")
    t = yazi[0]
    o = geo.nitelik(t, {})
    boy = tz.sayi(o.get("font-size"), 16)
    ts = [c for c in t if _yerel(c.tag)[1] == "tspan"]
    satir = str(metin).replace("\\n", "\n")
    kod = next((c for c in yazi if c.get("data-rol") == "kod"), None)
    if kod is not None and kod is not t:
        # Açıklama ile altındaki kod birlikte yeniden ortalanır, kutu gerekirse büyür.
        _, by, w0, h0 = _kutu(e)
        dar = e.get("data-sekil") in ("karar", "elips")
        satirlar = geo.yz.sar(satir, max(130 if dar else 190, w0 * (0.62 if dar else 1) - 26), boy)
        ks = [tz.sayi(c.get("y")) for c in kod if _yerel(c.tag)[1] == "tspan"]
        kb = tz.sayi(kod.get("font-size"), boy * KOD)
        toplam = len(satirlar) * boy * 1.3 + 6 + len(ks) * kb * 1.35 + 8
        w, h = svg_graf._kutu_boyu(e.get("data-sekil"), max(geo.yz.genislik(m, boy, geo.yz.tur(o.get("font-family", ""))) for m in satirlar), toplam)
        if w > w0 or h > h0:
            boyutla(e, max(w, w0), max(h, h0))
        ust = by + h0 / 2 - toplam / 2
        kay = ust + toplam - 4 - kb * 0.675 + kb * 0.35 - ks[-1]
        for c in e.iter():
            if c is kod or c.get("data-rol") == "kod-zemin" or c in list(kod):
                if c.get("y"):
                    c.set("y", s(tz.sayi(c.get("y")) + kay))
        kod_ilk = ust + boy * 0.65 + boy * 0.35
    elif e.get("data-kutu") and e.get("data-sekil") != "serbest":
        en = _kutu(e)[2] * (0.62 if e.get("data-sekil") in ("karar", "elips") else 1) - 18
        satirlar = geo.yz.sar(satir, max(110, en), boy)
        w, h = svg_graf._kutu_boyu(e.get("data-sekil"), max(geo.yz.genislik(m, boy, geo.yz.tur(o.get("font-family", ""))) for m in satirlar), len(satirlar) * boy * 1.3)
        _, _, w0, h0 = _kutu(e)
        if w > w0 or h > h0:
            boyutla(e, max(w, w0), max(h, h0))
    else:
        satirlar = satir.split("\n")
    x = (ts[0].get("x") if ts else None) or t.get("x") or "0"
    ys = [tz.sayi(c.get("y"), math.nan) for c in ts] if ts else [tz.sayi(t.get("y"))]
    if any(math.isnan(v) for v in ys):
        ys = [tz.sayi(t.get("y"))] if t.get("y") else [0]
    orta = (ys[0] + ys[-1]) / 2
    ilk = orta - (len(satirlar) - 1) * boy * 1.3 / 2 if e.get("data-evren") else ys[0]
    if kod is not None and kod is not t:
        ilk = kod_ilk
    elif kod is t:
        satirlar = [m.replace("  ", "\u00a0\u00a0") for m in satir.split("\n")]
    ozellik = {k: v for k, v in (ts[0].attrib.items() if ts else []) if k in ("font-weight", "fill", "style")}
    t.text = None
    t[:] = []
    for i, m in enumerate(satirlar):
        c = Tuval.o("tspan", t, m, x=x, y=ilk + i * boy * 1.3)
        c.attrib.update(ozellik)


def resim_ekle(kok, i) -> str:
    """Bilgisayardaki bir fotoğrafı SVG'nin içine gömer; varsa kaynak satırını bildirir."""
    import base64
    import io

    from PIL import Image, ImageOps

    from evren_sdk import girdi_yolu

    yol = girdi_yolu(i.get("dosya") or "")
    try:
        im = ImageOps.exif_transpose(Image.open(yol))
        im.thumbnail((2000, 2000))
    except (OSError, Image.DecompressionBombError) as e:
        raise ValueError(f"Resim açılamadı: {yol.name} ({e})") from None
    saydam = im.mode in ("RGBA", "LA", "P")
    b = io.BytesIO()
    im.convert("RGBA" if saydam else "RGB").save(b, "PNG" if saydam else "JPEG", **({} if saydam else {"quality": 88}))
    x, y, w, h = tz.boyut(kok)
    en = float(i.get("genislik") or min(w * 0.4, im.width))
    if not 1 <= en <= 1e5:
        raise ValueError("genislik geçersiz.")
    boy = en * im.height / im.width
    Tuval.o("image", kok, x=float(i["x"]) if i.get("x") is not None else x + (w - en) / 2, y=float(i["y"]) if i.get("y") is not None else y + (h - boy) / 2, width=en, height=boy,
                href=f"data:image/{'png' if saydam else 'jpeg'};base64," + base64.b64encode(b.getvalue()).decode())
    kimlikle(kok)
    s_ = f"{kok[-1].get('id')}: resim eklendi"
    try:
        k = json.loads((yol.parent / "KAYNAKLAR.json").read_text(encoding="utf-8")).get(yol.name) or {}
        if k.get("satir"):
            s_ += f" (kaynak{', atıf zorunlu' if k.get('atif_zorunlu') else ''}: {k['satir']})"
    except (OSError, ValueError, AttributeError):
        pass
    return s_


def duzelt(kok, islemler) -> list[str]:
    if isinstance(islemler, str):
        islemler = json.loads(islemler)
    if isinstance(islemler, dict):
        islemler = [islemler]
    yapilan, tasinan = [], set()

    def bul(k):
        k = str(k or "").lstrip("#")
        for e, _, _ in _hedefler(kok):
            if k and (e.get("id") == k or e.get("data-ad") == k):
                return e
        for e in kok.iter():
            if k and e.get("id") == k:
                return e
        raise ValueError(f"'{k}' kimlikli öğe yok. cizim_incele ile kimliklere bakın.")
    ust_ = lambda e: next(p for p in kok.iter() if any(c is e for c in p))
    for i in islemler:
        ne = str(i.get("islem", "")).lower()
        if ne == "resim":
            yapilan.append(resim_ekle(kok, i))
            continue
        if ne == "ekle":
            y, rap = tz.temizle(f'<svg xmlns="{SVG}" xmlns:xlink="{tz.XLINK}">{i.get("svg", "")}</svg>')
            if not len(y):
                raise ValueError("Eklenecek SVG öğesi boş.")
            for c in list(y):
                (bul(i["icine"]) if i.get("icine") else kok).append(c)
            kimlikle(kok)
            yapilan.append(f"{len(y)} öğe eklendi" + (". " + tz.rapor_metni(rap) if rap else ""))
            continue
        kim = i.get("id")
        for e in [bul(k) for k in (kim if isinstance(kim, list) else [kim])]:
            ad, rol = e.get("id"), lambda *r: [c for c in e.iter() if c.get("data-rol") in r]
            if ne == "metin":
                _metin(e, i.get("metin", ""))
                if e.get("data-ad"):
                    tasinan.add(e.get("data-ad"))
            elif ne == "renk":
                if i.get("dolgu"):
                    for c in rol("sekil") or ([e] if _yerel(e.tag)[1] != "g" else []) or [c for c in e.iter() if _yerel(c.tag)[1] in ("rect", "circle", "ellipse", "polygon", "path") and c.get("fill") != "none"]:
                        if c.get("fill") != "none" or c is e:
                            _stil_sok(c, "fill", renk(i["dolgu"]))
                    ozel = _ES.get(str(i["dolgu"]).lower(), str(i["dolgu"]).lower())
                    if ozel in RENK and rol("sekil"):       # adlandırılmış renkte çizgi ve yazı da uyumlu değişir
                        i = {"cizgi": ozel, "yazi": ozel, **i}
                if i.get("cizgi"):
                    r = renk(i["cizgi"], "cizgi")
                    for c in rol("sekil", "yol") or ([e] if _yerel(e.tag)[1] != "g" else [c for c in e.iter() if c.get("stroke")]):
                        _stil_sok(c, "stroke", r)
                    for c in rol("uc"):
                        _stil_sok(c, "fill", r)
                if i.get("yazi"):
                    for c in e.iter(f"{{{SVG}}}text"):
                        _stil_sok(c, "fill", renk(i["yazi"], "yazi"))
            elif ne == "tasi":
                a = _alan(e, kok)
                dx, dy = float(i.get("dx") or 0), float(i.get("dy") or 0)
                if a and i.get("x") is not None:
                    dx = float(i["x"]) - a[0]
                if a and i.get("y") is not None:
                    dy = float(i["y"]) - a[1]
                tasi(e, dx, dy)
                if e.get("data-ad"):
                    tasinan.add(e.get("data-ad"))
            elif ne == "olcekle":
                a, k = _alan(e, kok), float(i.get("oran") or 1)
                if not a or not 0.02 <= k <= 50:
                    raise ValueError("oran 0.02 ile 50 arasında olmalı.")
                cx, cy = (a[0] + a[2]) / 2, (a[1] + a[3]) / 2
                e.set("transform", f"translate({s(cx - k * cx)} {s(cy - k * cy)}) scale({k:g}) {e.get('transform') or ''}".strip())
                if e.get("data-kutu"):
                    x, y, w, h = _kutu(e)
                    e.set("data-kutu", " ".join(map(s, (cx + (x - cx) * k, cy + (y - cy) * k, w * k, h * k))))
                    tasinan.add(e.get("data-ad"))
            elif ne == "sil":
                if e.get("data-evren") == "dugum":
                    for b in [b for b in kok.iter(f"{{{SVG}}}g") if b.get("data-evren") == "baglanti" and e.get("data-ad") in (b.get("data-kaynak"), b.get("data-hedef"))]:
                        ust_(b).remove(b)
                ust_(e).remove(e)
            elif ne in ("one", "arkaya"):
                u = ust_(e)
                u.remove(e)
                if ne == "one":
                    u.append(e)
                else:
                    u.insert(next((n for n, c in enumerate(u) if _yerel(c.tag)[1] not in geo.GIZLI and c.get("data-evren") != "zemin"), len(u)), e)
            elif ne == "nitelik":
                a, d = str(i.get("ad", "")), str(i.get("deger", ""))
                if a not in tz.NITELIKLER or a in ("id", "href", "style", "class") or not tz.css_guvenli(d):
                    raise ValueError(f"'{a}' niteliği değiştirilemez.")
                _stil_sok(e, a, d)
            else:
                raise ValueError(f"'{ne}' işlemi yok. İşlemler: metin, renk, tasi, olcekle, sil, one, arkaya, nitelik, ekle, resim")
            yapilan.append(f"{ad}: {ne}")
    if tasinan:
        baglari_yenile(kok, tasinan)
    sigdir(kok)
    return yapilan


def sigdir(kok, pay=16) -> None:
    """İçerik tuvalin dışına taştıysa tuvali büyütür; hiçbir zaman küçültmez."""
    x, y, w, h = tz.boyut(kok)
    zemin = next((c for c in kok if c.get("data-evren") == "zemin"), None)
    a = [geo.alan(e, ad, o, m) for e, ad, o, m, _ in geo.gez(kok) if e is not zemin]
    a = [v for v in a if v]
    if not a or zemin is None:                              # serbest çizimde bilinçli taşma olabilir
        return
    x1, y1, x2, y2 = min(x, min(v[0] for v in a) - pay), min(y, min(v[1] for v in a) - pay), max(x + w, max(v[2] for v in a) + pay), max(y + h, max(v[3] for v in a) + pay)
    if (x1, y1, x2, y2) != (x, y, x + w, y + h):
        k = tz.sayi(kok.get("width"), w) / w
        kok.set("viewBox", f"{s(x1)} {s(y1)} {s(x2 - x1)} {s(y2 - y1)}")
        kok.set("width", s((x2 - x1) * k))
        kok.set("height", s((y2 - y1) * k))
        for n, v in (("x", x1), ("y", y1), ("width", x2 - x1), ("height", y2 - y1)):
            zemin.set(n, s(v))
