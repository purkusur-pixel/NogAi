"""SVG temizleyici: yalnızca izin listesindeki öğe ve nitelikleri bırakır.

Script, olay işleyicisi, dış bağlantı, dış görsel, dış yazı tipi, gömülü HTML ve animasyon
çıkarılır. Aynı liste düzenleme ekranında (duzenleyici.js) da uygulanır.
"""
from __future__ import annotations

import base64
import re
import xml.etree.ElementTree as ET

SVG, XLINK = "http://www.w3.org/2000/svg", "http://www.w3.org/1999/xlink"
XML = "http://www.w3.org/XML/1998/namespace"
ET.register_namespace("", SVG)
ET.register_namespace("xlink", XLINK)

EN_COK_BAYT, EN_COK_OGE, EN_COK_ACILIM = 12_000_000, 40_000, 100_000

OGELER = set("""svg g defs symbol use title desc metadata style path rect circle ellipse line polyline polygon
text tspan textPath image marker linearGradient radialGradient stop pattern clipPath mask switch filter
feBlend feColorMatrix feComponentTransfer feComposite feConvolveMatrix feDiffuseLighting feDisplacementMap
feDistantLight feDropShadow feFlood feFuncA feFuncB feFuncG feFuncR feGaussianBlur feImage feMerge feMergeNode
feMorphology feOffset fePointLight feSpecularLighting feSpotLight feTile feTurbulence""".split())
NITELIKLER = set("""id class style transform x y x1 y1 x2 y2 cx cy r rx ry fx fy fr d points width height viewBox
preserveAspectRatio version role href offset dx dy rotate textLength lengthAdjust startOffset method spacing
gradientUnits gradientTransform spreadMethod patternUnits patternContentUnits patternTransform clipPathUnits
maskUnits maskContentUnits markerWidth markerHeight markerUnits refX refY orient pathLength filterUnits
primitiveUnits in in2 result stdDeviation mode type values tableValues slope intercept amplitude exponent operator
k1 k2 k3 k4 order kernelMatrix divisor bias targetX targetY edgeMode preserveAlpha surfaceScale diffuseConstant
specularConstant specularExponent scale xChannelSelector yChannelSelector azimuth elevation radius baseFrequency
numOctaves seed stitchTiles pointsAtX pointsAtY pointsAtZ limitingConeAngle
alignment-baseline baseline-shift clip-path clip-rule color color-interpolation color-interpolation-filters
direction display dominant-baseline fill fill-opacity fill-rule filter flood-color flood-opacity font-family
font-size font-size-adjust font-stretch font-style font-variant font-weight image-rendering letter-spacing
lighting-color marker-end marker-mid marker-start mask mix-blend-mode opacity overflow paint-order
shape-rendering stop-color stop-opacity stroke stroke-dasharray stroke-dashoffset stroke-linecap stroke-linejoin
stroke-miterlimit stroke-opacity stroke-width text-anchor text-decoration text-rendering unicode-bidi
vector-effect visibility word-spacing writing-mode""".split())
VERI_GORSEL = re.compile(r"data:image/(png|jpeg|jpg|gif|webp);base64,([A-Za-z0-9+/=\s]+)", re.I)
IC_BAG = re.compile(r"#[\w.:-]+")


class SvgHatasi(ValueError):
    """Temizlenemeyen, kabul edilmeyen SVG."""


def _yerel(ad) -> tuple[str, str]:
    if not isinstance(ad, str):
        return "?", "?"
    return tuple(ad[1:].split("}", 1)) if ad[:1] == "{" else ("", ad)  # type: ignore[return-value]


def css_guvenli(d: str) -> bool:
    """url() yalnızca belge içini gösterebilir; kaçış dizisi ve yorumla gizleme kabul edilmez."""
    if "\\" in d or "/*" in d or re.search(r"javascript:|expression\s*\(|image-set|-moz-binding|behavior\s*:|@import|src\s*\(", d, re.I):
        return False
    return all(re.fullmatch(r"\s*[\"']?#[\w.:-]+[\"']?\s*", u) for u in re.findall(r"url\s*\(([^)]*)\)?", d, re.I))


def _bildirimler(d: str, rapor: dict) -> str:
    out = []
    for b in d.split(";"):
        if not b.strip():
            continue
        if ":" in b and css_guvenli(b):
            out.append(b.strip())
        else:
            rapor["güvensiz stil"] = rapor.get("güvensiz stil", 0) + 1
    return ";".join(out)


def _stil_sayfasi(d: str, rapor: dict) -> str:
    d = re.sub(r"/\*.*?\*/|<!--|-->", "", d, flags=re.S)
    out = []
    # @ ile başlayan kurallar (import, font-face, media) bütünüyle atılır.
    temiz = re.sub(r"@[^;{}]*(?:;|\{(?:[^{}]|\{[^{}]*\})*\})", lambda _: rapor.__setitem__("@ kuralı", rapor.get("@ kuralı", 0) + 1) or "", d)
    for s, g in re.findall(r"([^{}]+)\{([^{}]*)\}", temiz):
        if re.fullmatch(r"[\w\s.#,>*:()+~-]+", s):
            b = _bildirimler(g, rapor)
            if b:
                out.append(f"{s.strip()}{{{b}}}")
    return "\n".join(out)


def _gorsel_uygun(d: str) -> bool:
    m = VERI_GORSEL.fullmatch(d.strip())
    if not m:
        return False
    try:
        h = base64.b64decode(re.sub(r"\s", "", m[2])[:64] + "", validate=False)
    except ValueError:
        return False
    return h[:4] == b"\x89PNG" or h[:2] == b"\xff\xd8" or h[:4] in (b"GIF8", b"RIFF")


def _isle(e, rapor: dict, sayac: list) -> bool:
    ns, ad = _yerel(e.tag)
    if ns not in (SVG, ""):
        return False                                   # Inkscape/Illustrator ek bilgisi, sessizce düşer
    if ad == "a":                                      # bağlantı kalkar, içindeki çizim kalır
        ad = "g"
        e.attrib.clear()
        rapor["bağlantı"] = rapor.get("bağlantı", 0) + 1
    if ad not in OGELER:
        rapor[f"<{ad}>"] = rapor.get(f"<{ad}>", 0) + 1
        return False
    e.tag = f"{{{SVG}}}{ad}"
    sayac[0] += 1
    if sayac[0] > EN_COK_OGE:
        raise SvgHatasi(f"SVG çok karmaşık ({EN_COK_OGE} öğeden fazla).")
    for tam in list(e.attrib):
        d = e.attrib.pop(tam)
        n, a = _yerel(tam)
        if n == XML and a == "space":
            e.set(tam, d)
        elif n == XLINK and a != "href" or n not in ("", XLINK):
            continue
        elif a == "href":
            d = d.strip()
            if IC_BAG.fullmatch(d) or (ad in ("image", "feImage") and _gorsel_uygun(d)):
                e.set("href" if n == "" else tam, d)
            else:
                rapor["dış bağlantı"] = rapor.get("dış bağlantı", 0) + 1
        elif a.lower().startswith("on"):
            rapor["olay işleyicisi"] = rapor.get("olay işleyicisi", 0) + 1
        elif a == "style":
            b = _bildirimler(d, rapor)
            if b:
                e.set(a, b)
        elif a in NITELIKLER or re.fullmatch(r"(data|aria)-[a-z-]+", a):
            if a.startswith(("data-", "aria-")) or css_guvenli(d):
                e.set(a, d)
            else:
                rapor["dış bağlantı"] = rapor.get("dış bağlantı", 0) + 1
        elif a != "xmlns":
            rapor["bilinmeyen nitelik"] = rapor.get("bilinmeyen nitelik", 0) + 1
    if ad == "style":
        e.text = _stil_sayfasi("".join(e.itertext()), rapor)
        e[:] = []
        return bool(e.text)
    if ad == "metadata" and e.get("id") != "evren-kaynak":
        return False
    for c in list(e):
        if not _isle(c, rapor, sayac):
            i = list(e).index(c)                       # öğe çıkarken ardındaki metin korunur
            if c.tail and c.tail.strip():
                if i:
                    e[i - 1].tail = (e[i - 1].tail or "") + c.tail
                else:
                    e.text = (e.text or "") + c.tail
            e.remove(c)
    if ad == "image" and not (e.get("href") or e.get(f"{{{XLINK}}}href")):
        return False
    return True


def _acilim(kok) -> None:
    """İç içe <use>, desen ve maskelerle belleği şişiren dosyaları reddeder."""
    idler = {e.get("id"): e for e in kok.iter() if e.get("id")}
    bellek: dict = {}

    def say(e, yol):
        k = id(e)
        if k in yol:
            raise SvgHatasi("SVG kendi kendini çağıran bir öğe içeriyor.")
        if k in bellek:
            return bellek[k]
        t = 1 + sum(say(c, yol | {k}) for c in e)
        bag = [e.get("href") or e.get(f"{{{XLINK}}}href") or ""] if _yerel(e.tag)[1] in ("use", "textPath", "pattern", "feImage") else []
        bag += ["#" + m for v in e.attrib.values() for m in re.findall(r"url\(\s*[\"']?#([\w.:-]+)", v)]
        for h in bag:
            if h[1:] in idler:
                t += say(idler[h[1:]], yol | {k})
        if t > EN_COK_ACILIM:
            raise SvgHatasi("SVG açıldığında çok büyüyor, işlenmedi.")
        bellek[k] = t
        return t

    try:
        say(kok, frozenset())
    except RecursionError:
        raise SvgHatasi("SVG çok derin iç içe geçmiş.") from None


def sayi(d, varsayilan: float = 0.0) -> float:
    m = re.match(r"\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?)\s*(px|pt|mm|cm|in)?\s*$", str(d or ""), re.I)
    return float(m[1]) * {"pt": 4 / 3, "mm": 96 / 25.4, "cm": 96 / 2.54, "in": 96}.get((m[2] or "").lower(), 1) if m else varsayilan


def boyut(kok) -> tuple[float, float, float, float]:
    """viewBox değerleri; yoksa genişlik ve yükseklikten kurar."""
    p = [float(x) for x in re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?", kok.get("viewBox") or "")]
    if len(p) == 4 and p[2] > 0 and p[3] > 0:
        return tuple(p)  # type: ignore[return-value]
    w, h = sayi(kok.get("width"), 0), sayi(kok.get("height"), 0)
    return 0, 0, w or 800, h or 600


def temizle(metin: str | bytes) -> tuple[ET.Element, dict]:
    """SVG metnini çözümler. (kök öğe, çıkarılanların sayımı) döndürür."""
    ham = metin.encode("utf-8") if isinstance(metin, str) else metin
    if len(ham) > EN_COK_BAYT:
        raise SvgHatasi("SVG 12 MB sınırını aşıyor.")
    if isinstance(metin, bytes):
        metin = metin.decode("utf-8-sig", "replace")
    metin = re.sub(r"^\s*<\?xml[^>]*\?>", "", metin.lstrip("\ufeff"))
    metin = re.sub(r"<!DOCTYPE[^\[>]*>", "", metin, count=1, flags=re.I)
    if re.search(r"<!(DOCTYPE|ENTITY)", metin, re.I):
        raise SvgHatasi("SVG içinde varlık tanımı (ENTITY) var; güvenlik için reddedildi.")
    metin = metin.replace("&nbsp;", "\u00a0")
    metin = re.sub(r"&(?!(?:#\d+|#x[0-9a-fA-F]+|amp|lt|gt|quot|apos);)", "&amp;", metin)
    if "xlink:" in metin and "xmlns:xlink" not in metin:
        metin = re.sub(r"<svg\b", f'<svg xmlns:xlink="{XLINK}"', metin, count=1)
    try:
        kok = ET.fromstring(metin)
    except ET.ParseError as e:
        raise SvgHatasi(f"SVG kodu bozuk: {e}") from None
    if _yerel(kok.tag)[1] != "svg":
        raise SvgHatasi("Dosya bir SVG değil.")
    rapor: dict = {}
    try:
        _isle(kok, rapor, [0])
    except RecursionError:
        raise SvgHatasi("SVG çok derin iç içe geçmiş.") from None
    _acilim(kok)
    x, y, w, h = boyut(kok)
    if not (0 < w <= 1e5 and 0 < h <= 1e5):
        raise SvgHatasi("SVG boyutu geçersiz.")
    kok.set("viewBox", f"{x:g} {y:g} {w:g} {h:g}")
    if not re.fullmatch(r"\s*[\d.]+(px|pt|mm|cm|in)?\s*", kok.get("width") or "") or not re.fullmatch(r"\s*[\d.]+(px|pt|mm|cm|in)?\s*", kok.get("height") or ""):
        kok.set("width", f"{w:g}")
        kok.set("height", f"{h:g}")
    return kok, rapor


def metne(kok) -> str:
    return ET.tostring(kok, encoding="unicode") + "\n"


def rapor_metni(rapor: dict) -> str:
    return "Güvenlik için çıkarıldı: " + ", ".join(f"{k} ({v})" for k, v in rapor.items()) if rapor else ""
