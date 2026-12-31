"""Fotoğraf, video, yazı sayfası ve jenerikten slayt videosu; videoya yazı."""
from __future__ import annotations

import json
import math
import random
import re
import shutil
from fractions import Fraction
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from cekirdek import (AAC, SES_HIZI, X264, Cikti, Kurgu, aralik, bildir, bilgi, ffmpeg, gecici_klasor, kok_ad, parca,
                      saniye, sigdir, tuval, videolu, zaman)
from kutuphane import kaynak_satiri
from evren_sdk import cikti_klasoru, cikti_yolu
from ses import karistir, vuruslar
from video import FILTRE_KATEGORI, GECIS_KATEGORI, GECISLER, _filtre, gecis_adi

# Ara slaytlar neredeyse kayıpsız ve hızlı yazılır; son kodlama Kurgu'da yapılır.
ARA = ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "8", "-pix_fmt", "yuv420p"]
YAZITIPI = {
    "sade": ("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"),
    "ince": ("segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"),
    "zarif": ("georgiab.ttf", "timesbd.ttf", "DejaVuSerif-Bold.ttf"),
    "kalin": ("impact.ttf", "ariblk.ttf", "DejaVuSans-Bold.ttf"),
    "el-yazisi": ("segoescb.ttf", "segoeprb.ttf", "DejaVuSerif-Bold.ttf"),
    "daktilo": ("consolab.ttf", "courbd.ttf", "DejaVuSansMono-Bold.ttf"),
}
# ad: (degrade renkleri, ışık rengi, ışık sayısı, yazı rengi)
ARKAPLAN = {
    "gece": (("#0f2027", "#203a43", "#2c5364"), "#4fc3f7", 3, "#FFFFFF"),
    "gunbatimi": (("#2d1b69", "#b33f62", "#f9a26c"), "#ffd68c", 2, "#FFFFFF"),
    "bokeh": (("#2a1f3d", "#1a1429", "#0a0812"), "#c88cff", 9, "#FFFFFF"),
    "yildizli": (("#000510", "#001d3d", "#003566"), "#ffffff", 0, "#FFFFFF"),
    "neon": (("#0b0221", "#3b0a5a", "#8a1c7c"), "#ff2bd6", 4, "#FFFFFF"),
    "altin": (("#1a1204", "#3d2b0a", "#1a1204"), "#ffcf5a", 7, "#FFE9B0"),
    "okyanus": (("#012a4a", "#01497c", "#2a6f97"), "#a9d6e5", 4, "#FFFFFF"),
    "pastel": (("#fde2e4", "#e2ece9", "#dfe7fd"), "#ffffff", 5, "#3A3A55"),
    "beyaz": (("#ffffff", "#f4f4f0", "#e9e9e4"), "#ffffff", 0, "#222222"),
    "siyah": (("#000000", "#000000", "#000000"), "#ffffff", 0, "#FFFFFF"),
}
# SlaytFilm şablonlarının karşılıkları
STILLER = {
    "sade": dict(filtre="", havuz=["bulanik", "yumusak"], gecis_sn=1.0, yazi="sade", hareket=False, sure=3.5, arkaplan="gece"),
    "sinematik": dict(filtre="sinematik", havuz=["bulanik", "yakinlas", "siyah", "sola"], gecis_sn=0.9, yazi="kalin", hareket=True, sure=4, arkaplan="siyah"),
    "eski-anilar": dict(filtre="eski-film", havuz=["bulanik", "yumusak", "beyaz"], gecis_sn=1.4, yazi="zarif", hareket=True, sure=4, arkaplan="altin"),
    "dugun": dict(filtre="ruya", havuz=["bulanik", "yumusak", "daire"], gecis_sn=1.4, yazi="el-yazisi", hareket=True, sure=4, arkaplan="pastel"),
    "dogum-gunu": dict(filtre="canli", havuz=["daire", "yakinlas", "beyaz", "saat"], gecis_sn=0.9, yazi="kalin", hareket=True, sure=3, arkaplan="bokeh"),
    "spor": dict(filtre="canli", havuz=["sola", "saga", "beyaz", "yakinlas", "ruzgar"], gecis_sn=0.4, yazi="kalin", hareket=False, sure=2, arkaplan="siyah"),
    "seyahat": dict(filtre="sicak", havuz=["sola", "saga", "yukari", "yakinlas"], gecis_sn=0.8, yazi="sade", hareket=True, sure=3, arkaplan="okyanus"),
    "retro": dict(filtre="vhs", havuz=["piksel", "sola", "ruzgar"], gecis_sn=0.6, yazi="daktilo", hareket=False, sure=2.5, arkaplan="neon"),
    "aile": dict(filtre="vintage", havuz=["bulanik", "yumusak", "acilarak"], gecis_sn=1.2, yazi="zarif", hareket=True, sure=3.5, arkaplan="gunbatimi"),
    "siyah-beyaz": dict(filtre="kara-film", havuz=["siyah", "bulanik"], gecis_sn=1.3, yazi="zarif", hareket=True, sure=4, arkaplan="siyah"),
}
HAREKET = ("belir", "alttan", "ustten", "soldan", "sagdan", "yok")


# ------------------------------------------------------------------ yazı
def _font(ad: str, pt: int):
    if ad not in YAZITIPI:
        raise ValueError(f"yazi: {', '.join(YAZITIPI)}")
    for f in YAZITIPI[ad]:
        try:
            return ImageFont.truetype(f, pt)
        except OSError:
            continue
    return ImageFont.load_default(pt)


def _rgb(r: str) -> tuple:
    r = str(r).lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", r):
        raise ValueError(f"Renk #RRGGBB olmalı: {r}")
    return tuple(int(r[i:i + 2], 16) for i in (0, 2, 4))


def _temizle(m: str) -> str:
    """Yazı tipinin çizemeyeceği emojileri çıkarır."""
    return re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]", "", str(m or "")).strip()


def _sar(metin: str, f, en: int) -> list[str]:
    out = []
    for s in metin.split("\n"):
        satir = ""
        for k in s.split():
            if satir and f.getlength(f"{satir} {k}") > en:
                out.append(satir)
                satir = k
            else:
                satir = f"{satir} {k}".strip()
        out.append(satir)
    return out


def yazi_resmi(bloklar: list, W: int, H: int, renk: str = "#FFFFFF", yazi: str = "sade", efekt: str = "golge",
               kutu: bool = False, en: float = 0.86, boy: float = 0.8) -> Image.Image:
    """[(metin, punto yüzdesi)] bloklarını ortalı, saydam zeminli bir resme çizer. Sığmazsa küçültür."""
    bloklar = [(_temizle(m), b) for m, b in bloklar]
    bloklar = [(m, b) for m, b in bloklar if m]
    if efekt not in ("golge", "kontur", "neon", "yok"):
        raise ValueError("efekt: golge, kontur, neon veya yok olmalı.")
    k = min(W, H)
    for _ in range(25):
        satirlar = []
        for i, (m, b) in enumerate(bloklar):
            f = _font(yazi, max(8, round(k * b / 100)))
            for s in _sar(m, f, W * en):
                satirlar.append((s, f, f.size * 1.25))
            if i + 1 < len(bloklar):
                satirlar.append(("", f, f.size * 0.35))
        gen, yuk = max((f.getlength(s) for s, f, _ in satirlar), default=1), sum(h for *_, h in satirlar)
        if yuk <= H * boy and gen <= W * en:
            break
        bloklar = [(m, b * 0.9) for m, b in bloklar]
    p = max(4, round(k * 0.025))
    im = Image.new("RGBA", (math.ceil(gen) + 2 * p, math.ceil(yuk) + 2 * p), (0, 0, 0, 0))
    if kutu:
        ImageDraw.Draw(im).rounded_rectangle((0, 0, im.width - 1, im.height - 1), p * 0.7, (0, 0, 0, 140))
    def ciz(hedef, dolgu, dx=0, kontur=0, kr=None):
        d, y = ImageDraw.Draw(hedef), p
        for s, f, h in satirlar:
            if s:
                d.text((im.width / 2 + dx, y + h / 2 + dx), s, font=f, fill=dolgu, anchor="mm", stroke_width=kontur, stroke_fill=kr)
            y += h
    ana = _rgb(renk)
    if efekt in ("golge", "neon"):
        g = Image.new("RGBA", im.size, (*(ana if efekt == "neon" else (0, 0, 0)), 0))
        ciz(g, (*ana, 255) if efekt == "neon" else (0, 0, 0, 210), 0 if efekt == "neon" else max(1, k // 360))
        g = g.filter(ImageFilter.GaussianBlur(k / (90 if efekt == "neon" else 260)))
        im = Image.alpha_composite(im, g)
        if efekt == "neon":
            im = Image.alpha_composite(im, g)
    ciz(im, (*(ana if efekt != "neon" else tuple((c + 510) // 3 for c in ana)), 255), 0, max(1, k // 200) if efekt == "kontur" else 0,
        (0, 0, 0, 255) if sum(ana) > 380 else (255, 255, 255, 255))
    return im


def _yer(konum: str, w: int, h: int, W: int, H: int) -> tuple[int, int]:
    d = {"ust": 0.06, "orta": None, "alt": 0.06, "sol-ust": 0.06, "sag-ust": 0.06, "sol-alt": 0.06, "sag-alt": 0.06}
    if konum not in d:
        raise ValueError(f"konum: {', '.join(d)}")
    m = round(min(W, H) * 0.06)
    x = m if "sol" in konum else W - w - m if "sag" in konum else (W - w) // 2
    y = m if "ust" in konum else H - h - m if "alt" in konum else (H - h) // 2
    return x, y


def _katman(i: int, k: dict, onceki: str, sonraki: str) -> str:
    """Saydam resmi [bas, son] arasında hareketiyle videoya bindiren süzgeç."""
    d, a = k["son"] - k["bas"], k["hareket"]
    if a not in HAREKET:
        raise ValueError(f"hareket: {', '.join(HAREKET)}")
    g = 0 if a == "yok" else min(0.5, d / 3)
    s = f"[{i}:v]format=rgba"
    if g:
        s += f",fade=t=in:d={g:.3f}:alpha=1" + ("" if k.get("kalici") else f",fade=t=out:st={d - g:.3f}:d={g:.3f}:alpha=1")
    s += f",setpts=PTS-STARTPTS+{k['bas']:.4f}/TB[k{i}];"
    x, y = str(k["x"]), str(k["y"])
    if g:  # yavaşlayarak yerine oturur
        e = f"pow(1-min(1,max(0,(t-{k['bas']:.4f})/{g:.3f})),2)"
        x += {"soldan": f"-W*0.12*{e}", "sagdan": f"+W*0.12*{e}"}.get(a, "")
        y += {"alttan": f"+H*0.08*{e}", "ustten": f"-H*0.08*{e}"}.get(a, "")
    if k.get("y_ifade"):
        y = k["y_ifade"]
    return s + f"[{onceki}][k{i}]overlay=x='{x}':y='{y}':eval=frame:eof_action=pass:enable='between(t,{k['bas']:.4f},{k['son']:.4f})'[{sonraki}]"


def bindir(video, katmanlar: list, hedef, sure: float, fps, gecici: Path, kodek: list, on: str = "null", ses=("-c:a", "copy")) -> None:
    gir, suz, et = ["-i", video], [f"[0:v:0]{on}[z0]"], "z0"
    for i, k in enumerate(katmanlar, 1):
        f = gecici / f"k{i}.png"
        k["resim"].save(f, compress_level=1)
        gir += ["-loop", "1", "-framerate", str(fps), "-t", f"{k['son'] - k['bas']:.4f}", "-i", f]
        suz.append(_katman(i, k, et, f"z{i}"))
        et = f"z{i}"
    suz.append(f"[{et}]format=yuv420p[v]")
    ffmpeg([*gir, "-filter_complex", ";".join(suz), "-map", "[v]", "-map", "0:a:0?", *kodek, *ses, "-t", f"{sure:.5f}", hedef], sure, "Yazı işleniyor")


def yazi_ekle(video: str, yazilar: list, dosya_adi: str = "") -> str:
    """Videonun üstüne, verilen zaman aralıklarında yazılar koyar."""
    v = videolu(video)
    if isinstance(yazilar, dict):
        yazilar = [yazilar]
    if not 1 <= len(yazilar) <= 60:
        raise ValueError("1 ile 60 arasında yazı verin.")
    W, H, kat = v["en"] // 2 * 2, v["boy"] // 2 * 2, []
    for y in yazilar:
        if not _temizle(y.get("metin")):
            raise ValueError("Yazı metni boş.")
        x0, x1 = aralik(y, v["sure"])
        im = yazi_resmi([(y["metin"], float(y.get("boyut") or 7))], W, H, y.get("renk") or "#FFFFFF", y.get("yazi") or "sade",
                        y.get("efekt") or "golge", bool(y.get("kutu", False)))
        px, py = _yer(y.get("konum") or "alt", *im.size, W, H)
        kat.append({"resim": im, "x": px, "y": py, "bas": x0, "son": x1, "hareket": y.get("hareket") or "belir"})
    ck = Cikti(dosya_adi or f"{kok_ad(v)}-yazili", "mp4")
    with ck as f, gecici_klasor() as g:
        bindir(v["yol"], kat, f, v["sure"], v["fps"], Path(g), [*X264, "-movflags", "+faststart"],
               f"{sigdir(W, H, 'sigdir', v['hdr'])},fps={v['fps']}", ("-c:a", "copy") if v["acodec"] in ("aac", "mp3") else AAC)
    return f"{len(kat)} yazı eklendi. Yeni dosya: {ck.son.name}"


# ------------------------------------------------------------------ slayt zeminleri
def _tuvale(yol: Path, W: int, H: int, yerlesim: str) -> Image.Image:
    with Image.open(yol) as im:
        im = ImageOps.exif_transpose(im)
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            z = Image.new("RGBA", im.size, "white")
            im = Image.alpha_composite(z, im)
        im = im.convert("RGB")
    if yerlesim == "doldur":
        return ImageOps.fit(im, (W, H), Image.LANCZOS)
    on = ImageOps.contain(im, (W, H), Image.LANCZOS)
    if on.size == (W, H):
        return on
    if yerlesim == "sigdir":
        z = Image.new("RGB", (W, H))
    else:
        z = ImageOps.fit(im, (W // 8, H // 8)).filter(ImageFilter.GaussianBlur(5)).point(lambda v: int(v * 0.72)).resize((W, H), Image.BICUBIC)
    z.paste(on, ((W - on.width) // 2, (H - on.height) // 2))
    return z


def _yakinlasma(im: Image.Image, W: int, H: int, n: int, iceri: bool):
    """Kesirli piksellerle yumuşak yakınlaşma (titremesiz)."""
    for i in range(n):
        u = i / max(1, n - 1)
        u = u * u * (3 - 2 * u)
        z = 1 + 0.12 * (u if iceri else 1 - u)
        w, h = im.width / z, im.height / z
        x, y = (im.width - w) / 2, (im.height - h) / 2
        yield im.resize((W, H), Image.BILINEAR, box=(x, y, x + w, y + h)).tobytes()


def _hareketli_zemin(ad: str, W: int, H: int, n: int, fps: float, tohum: int):
    """Düşük çözünürlükte hesaplanıp büyütülen, yavaşça akan ışıklı degrade."""
    renkler, isik, adet, _ = ARKAPLAN[ad]
    w, h = W // 8, H // 8
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    t = (xx / w * 0.35 + yy / h * 0.65)[..., None]
    a, b, c = (np.array(_rgb(r), np.float32) for r in renkler)
    zemin = np.where(t < 0.5, a + (b - a) * t * 2, b + (c - b) * (t - 0.5) * 2)
    r, m = random.Random(tohum), min(w, h)
    top = [(r.random(), r.random(), r.uniform(0.18, 0.5) if adet < 6 else r.uniform(0.06, 0.2), r.uniform(0.2, 0.6), r.random() * 6.28) for _ in range(adet)]
    renk = np.array(_rgb(isik), np.float32)
    yildiz = [(r.randrange(W), r.randrange(H), r.choice((1, 1, 2)), r.uniform(0.5, 2.2), r.random() * 6.28) for _ in range(160)] if ad == "yildizli" else []
    for i in range(n):
        s, k = i / fps, zemin.copy()
        for x, y, q, v, f in top:
            cx, cy = (x + 0.08 * math.sin(s * v + f)) * w, (y + 0.08 * math.cos(s * v * 0.8 + f)) * h
            k += renk * (0.28 * np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * (q * m * 0.6) ** 2)))[..., None]
        im = Image.fromarray(np.clip(k, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
        if yildiz:
            d = ImageDraw.Draw(im)
            for x, y, q, v, f in yildiz:
                p = int(90 + 165 * abs(math.sin(s * v + f)))
                d.rectangle((x, y, x + q, y + q), fill=(p, p, p))
        yield im.tobytes()


# ------------------------------------------------------------------ slayt
def _jenerik_resmi(metin: str, W: int, H: int, renk: str, yazi: str) -> Image.Image:
    """'Görev: İsim' satırlarında görev küçük, isim büyük yazılır."""
    k, kutular = min(W, H), []
    for s in _temizle(metin).split("\n"):
        if m := re.match(r"^([^:]{1,40}):\s+(.+)$", s):
            kutular.append(yazi_resmi([(m[1], 3.2), (m[2], 5.6)], W, H, renk, yazi))
        elif s.strip():
            kutular.append(yazi_resmi([(s.rstrip(": "), 6.4 if s.endswith(":") else 4.2)], W, H, renk, yazi, boy=4))
    ara = round(k * 0.03)
    im = Image.new("RGBA", (max(b.width for b in kutular), sum(b.height + ara for b in kutular)), (0, 0, 0, 0))
    y = 0
    for b in kutular:
        im.paste(b, ((im.width - b.width) // 2, y))
        y += b.height + ara
    return im


def _olc(s: dict, st: dict, W: int, H: int) -> None:
    """Slaytın süresini (_sure), en uzun olabileceği süreyi (_enfazla) ve sürenin değişip değişemeyeceğini (_esnek) yazar."""
    b = bilgi(s["dosya"]) if s.get("dosya") else None
    if b and not (b["video"] or b["resim"]):
        raise ValueError(f"{b['ad']} görüntü değil. Slaytın sesi için 'ses' alanını kullanın.")
    sb = bilgi(s["ses"]) if s.get("ses") else None
    if sb and not sb["ses"]:
        raise ValueError(f"{sb['ad']} içinde ses yok.")
    sure = float(s.get("sure") or 0)
    s["_esnek"], s["_enfazla"] = not (sure or sb or s.get("jenerik")), 600.0
    if s.get("jenerik"):
        baslik, metin = s.get("baslik") or "", s.get("metin") or ""
        s["_jenerik"] = _jenerik_resmi("\n".join(x for x in (baslik + ":" if baslik else "", metin) if x), W, H,
                                       ARKAPLAN.get(s.get("arkaplan") or "siyah", ARKAPLAN["siyah"])[3], s.get("yazi") or st["yazi"])
        sure = sure or max(4.0, (H + s["_jenerik"].height) / (H * 0.16))
    elif b and b["video"]:
        x, y = aralik({"bas": s.get("bas"), "son": s.get("son")}, b["sure"])
        s["_enfazla"] = y - x
        sure = min(sure or (sb["sure"] + 0.6 if sb else y - x), y - x)
    elif not sure:
        sure = (sb["sure"] + 0.6) if sb else s.get("_hedef_sn") or st["sure"]
    s["_sure"] = sure


def _zamanla(slaytlar: list, fps: Fraction, toplam: float = 0, vurus: list | None = None) -> tuple[int, int]:
    """Slayt sürelerini toplam süreye ve müziğin vuruşlarına göre ayarlar, kare sayısına oturtur.

    Geçişler üst üste bindiği için video süresi = slayt süreleri - geçiş süreleri. Geçişin ortası
    en yakın vuruşa getirilir. (vuruşa oturan geçiş, bütün geçiş) sayısını döndürür.
    """
    ilk = [s["_sure"] for s in slaytlar]
    d = [float(s["_gecis_sn"]) if s["gecis"] != "yok" else 0.0 for s in slaytlar[1:]] + [0.0]
    for _ in range(6):
        sonuc = _dagit(slaytlar, fps, toplam, vurus, d)
        # Kurgu'daki sınırın aynısı: geçiş, kısa slaytın %45'ini aşamaz. Kısalan geçişle süreler yeniden hesaplanır.
        yeni = [float(min(round(d[i] * fps), int(round(min(s["_sure"], slaytlar[i + 1]["_sure"]) * fps) * 0.45)) / fps)
                for i, s in enumerate(slaytlar[:-1])] + [0.0]
        if all(abs(x - y) < 0.02 for x, y in zip(d, yeni)):
            break
        d = yeni
        for s, x in zip(slaytlar, ilk):
            s["_sure"] = x
    else:
        sonuc = _dagit(slaytlar, fps, toplam, vurus, d)
    for s, x in zip(slaytlar, yeni):
        s["_bindirme"] = x
    return sonuc


def _dagit(slaytlar: list, fps: Fraction, toplam: float, vurus: list | None, d: list) -> tuple[int, int]:
    n = len(slaytlar)
    net = [max(0.3, s["_sure"] - d[i]) for i, s in enumerate(slaytlar)]
    if toplam:
        esnek = [i for i, s in enumerate(slaytlar) if s["_esnek"]]
        kalan = toplam - sum(net[i] for i in range(n) if i not in esnek)
        if not esnek or kalan < 0.6 * len(esnek):
            raise ValueError(f"{n} slayt {zaman(toplam)} süreye sığmıyor. Süreyi uzatın veya slayt sayısını azaltın.")
        acik = list(esnek)
        while acik:  # klibi biten videonun payı ötekilere dağıtılır
            k = kalan / sum(net[i] for i in acik)
            dolan = [i for i in acik if net[i] * k > slaytlar[i]["_enfazla"] - d[i] + 1e-6]
            if not dolan:
                for i in acik:
                    net[i] *= k
                break
            for i in dolan:
                net[i] = max(0.3, slaytlar[i]["_enfazla"] - d[i])
                kalan -= net[i]
                acik.remove(i)
    hedef, t = [], 0.0
    for x in net:
        t += x
        hedef.append(t)  # i. slayttan sonraki geçişin başlayacağı an
    bas, oturan = 0.0, 0
    for i, s in enumerate(slaytlar):
        son = hedef[i] if s["_esnek"] else bas + net[i]
        if vurus and s["_esnek"] and i < n - 1:
            en_az, en_cok = bas + max(0.4, net[i] * 0.5), min(bas + net[i] * 1.7, bas + s["_enfazla"] - d[i])
            aday = [v - d[i] / 2 for v in vurus if en_az <= v - d[i] / 2 <= en_cok]
            if aday:
                son = min(aday, key=lambda v: abs(v - hedef[i]))
                oturan += 1
        kare = max(2, round((son - bas + d[i]) * fps))
        if s.get("dosya") and s["_enfazla"] < 600:
            kare = min(kare, max(2, int(s["_enfazla"] * fps + Fraction(1, 100))))
        s["_sure"] = float(kare / fps)
        bas += s["_sure"] - d[i]
    return oturan, n - 1


def _karisik(ad: str, kategori: dict, r: random.Random, onceki: str) -> str:
    """Kategori adıysa içinden, bir öncekiyle aynı olmayan bir tane seçer."""
    h = kategori.get(ad)
    return r.choice([x for x in h if x != onceki] or h) if h else ad


def _slayt(s: dict, i: int, st: dict, W: int, H: int, fps, hedef: Path, g: Path) -> tuple[float, bool]:
    """Tek slaytı geçişsiz klip olarak yazar. (süre, sesi var mı) döndürür."""
    k = Kurgu(W, H, fps, s.get("yerlesim") or "bulanik")
    k.kodek = ARA
    if k.yerlesim not in ("bulanik", "doldur", "sigdir"):
        raise ValueError("yerlesim: bulanik, doldur veya sigdir olmalı.")
    b = bilgi(s["dosya"]) if s.get("dosya") else None
    if b and not (b["video"] or b["resim"]):
        raise ValueError(f"{b['ad']} görüntü değil. Slaytın sesi için 'ses' alanını kullanın.")
    sb = bilgi(s["ses"]) if s.get("ses") else None
    if sb and not sb["ses"]:
        raise ValueError(f"{sb['ad']} içinde ses yok.")
    baslik, metin, jen = s.get("baslik") or "", s.get("metin") or "", bool(s.get("jenerik"))
    f = _filtre(s["filtre"] if s.get("filtre") is not None else st["filtre"]) if b else ""
    yazi, kat, sesli = s.get("yazi") or st["yazi"], [], False
    sure, jr = s["_sure"], s.get("_jenerik")
    ham = g / f"ham{i}.mov"
    ses_girdi = ["-i", sb["yol"]] if sb else ["-f", "lavfi", "-i", f"anullsrc=r={SES_HIZI}:cl=stereo"]
    if b and b["video"]:
        x, y = aralik({"bas": s.get("bas"), "son": s.get("son")}, b["sure"])
        y = min(y, x + sure)
        klip_sesi = s.get("klip_sesi", True) and not sb
        n = k.grup([parca(b, x, y, vf=f, sessiz=not klip_sesi)], ham, g)
        sesli = bool(klip_sesi and b["ses"])
        if sb:
            ham2 = g / f"ham{i}s.mov"
            ffmpeg(["-i", ham, *ses_girdi, "-map", "0:v", "-map", "1:a:0", "-c:v", "copy", "-af", f"aresample={SES_HIZI},apad", "-ac", "2", "-c:a", "pcm_s16le", "-t", f"{float(n / fps):.5f}", ham2])
            ham, sesli = ham2, True
    else:
        n = k.kare(sure)
        if b:
            im = _tuvale(b["yol"], W, H, k.yerlesim)
            h = s.get("hareket")
            hareketli = st["hareket"] if h in (None, "") else h != "yok"
            kareler = _yakinlasma(im, W, H, n, h != "uzaklas" if h else i % 2 == 0) if hareketli else (v for v in [im.tobytes()] * n)
        else:
            ad = s.get("arkaplan") or ("siyah" if jen else st["arkaplan"])
            if ad in ARKAPLAN:
                kareler = _hareketli_zemin(ad, W, H, n, float(fps), i + 1)
            else:
                z = Image.new("RGB", (W, H), _rgb(ad))
                kareler = (v for v in [z.tobytes()] * n)
        ffmpeg(["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "pipe:0", *ses_girdi, "-map", "0:v", "-map", "1:a:0",
                "-vf", ",".join(x for x in (f, "format=yuv420p") if x), *ARA, "-af", f"aresample={SES_HIZI},apad", "-ac", "2", "-c:a", "pcm_s16le",
                "-t", f"{float(n / fps):.5f}", ham], girdi=kareler)
        sesli = bool(sb)
    sure = float(n / fps)
    if jen:
        kat.append({"resim": jr, "x": (W - jr.width) // 2, "y": 0, "bas": 0.0, "son": sure, "hareket": "yok",
                    "y_ifade": f"H-t*{(H + jr.height) / sure:.4f}"})
    elif _temizle(baslik) or _temizle(metin):
        ad = s.get("arkaplan") or st["arkaplan"]
        renk = s.get("renk") or ("#FFFFFF" if b or ad not in ARKAPLAN else ARKAPLAN[ad][3])
        boyut = float(s.get("boyut") or (6 if b else 11))
        acik = not b and sum(_rgb(renk)) < 380
        im = yazi_resmi([(baslik, boyut), (metin, boyut * (0.65 if b else 0.5))], W, H, renk, yazi,
                        s.get("efekt") or ("yok" if acik else "golge"), bool(b) and s.get("kutu", True), boy=0.45 if b else 0.8)
        x, y = _yer(s.get("konum") or ("alt" if b else "orta"), *im.size, W, H)
        if b and s["filtre"] == "sinematik":  # yazı siyah sinema bandının kenarına binmesin
            y = min(max(y, round(H * 0.13)), H - im.height - round(H * 0.13))
        gec = min(st["gecis_sn"] * 0.6, sure / 4)
        kat.append({"resim": im, "x": x, "y": y, "bas": gec, "son": sure, "hareket": s.get("yazi_hareketi") or "alttan", "kalici": True})
    if kat:
        bindir(ham, kat, hedef, sure, fps, g, ARA)
        ham.unlink()
    else:
        ham.replace(hedef)
    return sure, sesli


def slayt_video(slaytlar: list, stil: str = "sade", oran: str = "16:9", cozunurluk: int = 1080, fps: int = 30, gecis: str = "stil",
                gecis_sn: float = 0, filtre: str = "", muzik: str = "", muzik_duzeyi: float = 0, muzige_uy: bool = False, toplam: str = "",
                cikti: str = "video", gecis_yazilari: list | None = None, yazi_ayari: dict | None = None, slaytfilm_projesi: bool = False,
                dosya_adi: str = "slayt-videosu", _ek: dict | None = None) -> str:
    """Fotoğraf, video, yazı sayfası ve jenerikten tek video ve istenirse SlaytFilm taslağı üretir."""
    if stil not in STILLER:
        raise ValueError(f"stil: {', '.join(STILLER)}")
    if cikti not in ("video", "taslak", "ikisi"):
        raise ValueError("cikti: video, taslak veya ikisi olmalı.")
    if slaytfilm_projesi and cikti == "video":
        cikti = "ikisi"
    if not 1 <= len(slaytlar) <= 300:
        raise ValueError("1 ile 300 arasında slayt verin.")
    st = dict(STILLER[stil])
    if gecis_sn:
        st["gecis_sn"] = max(0.1, min(5, float(gecis_sn)))
    if filtre:
        st["filtre"] = filtre
    W, H = tuval(oran, cozunurluk)
    fps = Fraction(max(10, min(60, int(fps))))
    yazi_ayari = {k: v for k, v in (yazi_ayari or {}).items() if v not in (None, "")}
    if fazla := set(yazi_ayari) - set(YAZI_ALANLARI):
        raise ValueError(f"yazi_ayari alanları: {', '.join(YAZI_ALANLARI)}. Bilinmeyen: {', '.join(fazla)}")
    # Ortak yazı ayarı görselin üstündeki yazılara uygulanır; yazı sayfası ve jenerik kendi düzenini korur.
    slaytlar = [{**(yazi_ayari if s.get("dosya") else {}), **{k: v for k, v in s.items() if v not in (None, "")}} for s in slaytlar]
    for s, y in zip(slaytlar[1:], gecis_yazilari or []):
        if _temizle(y):
            s.setdefault("gecis_yazisi", str(y))
    for i, s in enumerate(slaytlar):  # uzun işe başlamadan eksik dosyayı söyle
        for a in ("dosya", "ses"):
            if s.get(a):
                bilgi(s[a])
        if not (s.get("dosya") or s.get("baslik") or s.get("metin")):
            raise ValueError(f"{i + 1}. slayt boş: dosya, baslik veya metin verin.")
        if s.get("konum"):
            _yer(s["konum"], 1, 1, 100, 100)
        for a in [_font] if s.get("yazi") else []:
            a(s["yazi"], 20)
        if s.get("renk"):
            _rgb(s["renk"])
    gy = [i for i, s in enumerate(slaytlar) if i and _temizle(s.get("gecis_yazisi"))]
    if len(gy) > 60:
        raise ValueError("En çok 60 geçişe yazı konabilir.")
    m = bilgi(muzik) if muzik else None
    if m and not m["ses"]:
        raise ValueError(f"{m['ad']} içinde ses yok.")
    # CC BY dosyaların sahibi jenerikte anılır
    kay = {kaynak_satiri(bilgi(y)["asil"]) for y in [muzik, *(s.get(a) for s in slaytlar for a in ("dosya", "ses"))] if y}
    kay = (kay | {str(s.get("kaynak") or "").strip() for s in slaytlar}) - {""}
    kay = sorted(k for k in kay if not any(k in str(s.get("metin")) for s in slaytlar))
    if kay:
        slaytlar.append({"jenerik": True, "baslik": "Kaynaklar", "metin": "\n".join(k.replace(": ", " - ") for k in kay)})
    r, onceki, onceki_f = random.Random(), "", ""
    gecis_havuzu = {**GECIS_KATEGORI, "stil": st["havuz"], "rastgele": list(GECISLER)}
    for i, s in enumerate(slaytlar):
        f = s["filtre"] if s.get("filtre") is not None else st["filtre"]
        s["filtre"] = onceki_f = _karisik(f, FILTRE_KATEGORI, r, onceki_f)
        _filtre(s["filtre"])
        if i:
            s["gecis"] = onceki = _karisik(s.get("gecis") or gecis or "stil", gecis_havuzu, r, onceki)
            gecis_adi(onceki)
            s["_gecis_sn"] = max(0.1, min(5, float(s.get("gecis_sn") or st["gecis_sn"])))
        else:
            s["gecis"] = "yok"
    for i, s in enumerate(slaytlar):
        try:
            _olc(s, st, W, H)
        except (ValueError, RuntimeError, OSError) as e:
            raise RuntimeError(f"{i + 1}. slayt yapılamadı: {e}") from None
    if slaytlar[0].get("gecis_yazisi"):
        slaytlar[0].pop("gecis_yazisi")
        uyari = ["İlk slayttan önce geçiş olmadığı için onun geçiş yazısı konmadı."]
    else:
        uyari = []
    notlar, vurus, sure0 = [], [], sum(s["_sure"] for s in slaytlar) - sum(s["_gecis_sn"] for s in slaytlar[1:] if s["gecis"] != "yok")
    hedef = 0.0
    if str(toplam).strip().lower() in ("muzik", "müzik"):
        if not m:
            raise ValueError("toplam=muzik için müzik dosyası verin.")
        hedef = m["sure"]
    elif toplam:
        hedef = saniye(toplam, 0)
    elif m and muzige_uy and 0.6 <= m["sure"] / sure0 <= 1.8 and any(s["_esnek"] for s in slaytlar):
        hedef = m["sure"]  # süreler birbirine yakınsa video müzikle birlikte biter
    if m and muzige_uy:
        v, bpm = vuruslar(m)
        if v:
            tur = math.ceil(1.8 * max(hedef, sure0) / m["sure"])  # kısa müzik yinelenirken vuruşlar da yinelenir
            vurus = [x + k * m["sure"] for k in range(max(1, tur)) for x in v]
            notlar.append(f"Müzik dakikada yaklaşık {bpm:.0f} vuruş.")
        else:
            notlar.append("Müzikte belirgin bir ritim bulunamadı, geçişler eşit aralıkla kondu.")
    oturan, adet = _zamanla(slaytlar, fps, hedef, vurus)
    sure = sum(s["_sure"] - s["_bindirme"] for s in slaytlar)
    notlar += uyari
    if gy:
        notlar.append(f"{len(gy)} geçişe yazı kondu.")
    if vurus:
        notlar.append(f"{adet} geçişin {oturan} tanesi vuruşa oturdu.")
    if m and m["sure"] < sure - 0.5:
        notlar.append(f"Müzik ({zaman(m['sure'])}) videodan kısa, baştan yineleniyor.")
    elif m and m["sure"] > sure + 0.5:
        notlar.append(f"Müzik {zaman(m['sure'])}, videonun sonunda kısılarak bitiyor.")
    kisa = [i + 1 for i, s in enumerate(slaytlar[:-1]) if slaytlar[i + 1]["gecis"] != "yok" and s["_bindirme"] < slaytlar[i + 1]["_gecis_sn"] - 0.05]
    if kisa:
        notlar.append(f"Slayt süresi kısa olduğu için {len(kisa)} geçiş istenenden kısa sürdü.")
    if kay:
        notlar.append("Ad verilmesi gereken kaynaklar için sona jenerik eklendi.")
    sesli = any(s.get("ses") or (s.get("dosya") and s.get("klip_sesi", True) and bilgi(s["dosya"])["video"] and bilgi(s["dosya"])["ses"]) for s in slaytlar)
    out, ad, cikti_adlari = [], dosya_adi, []
    if cikti != "taslak":
        ck = Cikti(dosya_adi, "mp4")
        with ck as f, gecici_klasor() as g:
            g, ps = Path(g), []
            for i, s in enumerate(slaytlar):
                bildir(f"Slayt {i + 1}/{len(slaytlar)}")
                try:
                    gercek, _ = _slayt(s, i, st, W, H, fps, g / f"s{i}.mov", g)
                except (ValueError, RuntimeError, OSError) as e:
                    raise RuntimeError(f"{i + 1}. slayt yapılamadı: {e}") from None
                ps.append(parca(bilgi(g / f"s{i}.mov"), 0, gercek))
            k = Kurgu(W, H, fps)
            ara = g / "son.mp4" if m else f
            if gy:  # geçiş yazıları birleşmiş videoya işlenir; ara dosya neredeyse kayıpsızdır
                k.kodek = ARA
            sure = k.kur(ps, g / "yazisiz.mp4" if gy else ara, [(gecis_adi(s["gecis"]), s["_gecis_sn"]) if s["gecis"] != "yok" else None for s in slaytlar[1:]])
            if gy:
                bindir(g / "yazisiz.mp4", _gecis_katmanlari(slaytlar, gy, st, yazi_ayari, W, H, sure), ara, sure, fps, g, [*X264, "-movflags", "+faststart"])
            if m:
                karistir(ara, muzik, f, sure, duzey=muzik_duzeyi or (0.5 if sesli else 0.9), dongu=m["sure"] < sure, kis=sesli, kapanis=3)
        ad = ck.son.stem
        out.append(f"{len(slaytlar)} slaytlık video hazır ({zaman(sure)}, {W}x{H}, stil: {stil}): {ck.son.name}")
        cikti_adlari = [ck.son.name]
    if cikti != "video":
        kl = _taslak(slaytlar, st, oran, cozunurluk, int(fps), muzik, muzik_duzeyi, sesli, ad, yazi_ayari)
        cikti_adlari.append(kl.name)
        out.append(f"SlaytFilm taslağı ({len(slaytlar)} slayt, {zaman(sure)}): {kl.name} klasörü. SlaytFilm'de Projeler > Proje yükle ile {kl.name}.slaytfilm.json "
                   "dosyası, ardından sorduğunda aynı klasördeki medya dosyaları seçilir.")
        if len({s["_gecis_sn"] for s in slaytlar[1:] if s["gecis"] != "yok"}) > 1:
            out.append("SlaytFilm'de geçiş süresi bütün slaytlar için tektir; taslakta en çok kullanılan süre yazıldı.")
    ortak = dict(stil=stil, oran=oran, cozunurluk=cozunurluk, fps=int(fps), filtre=filtre, gecis_sn=st["gecis_sn"], muzik=str(m["asil"]) if m else "",
                 muzik_duzeyi=muzik_duzeyi, muzige_uy=bool(muzige_uy), toplam="muzik" if str(toplam).strip().lower() in ("muzik", "müzik") else "", yazi_ayari=yazi_ayari, **(_ek or {}))
    _tarif_yaz(cikti_adlari, ortak, slaytlar)
    return "\n".join(out + notlar)


YAZI_ALANLARI = ("konum", "renk", "yazi", "boyut", "efekt", "kutu", "yazi_hareketi")
_YUVA = (*YAZI_ALANLARI, "gecis", "gecis_yazisi", "filtre", "hareket", "yerlesim", "arkaplan")


def _tarif_yaz(adlar: list, ortak: dict, slaytlar: list) -> None:
    """Üretilen videonun düzenini saklar; video_sablonu bundan şablon yapar."""
    def tur(i, s):
        return "foto" if s.get("dosya") else "jenerik" if s.get("jenerik") else "baslik" if i == 0 else "kapanis" if i == len(slaytlar) - 1 or slaytlar[i + 1].get("jenerik") else "sayfa"

    yuvalar = [{"tur": tur(i, s), "sure": round(s["_sure"], 3), "gecis_sn": s.get("_gecis_sn"), **{k: s[k] for k in _YUVA if s.get(k) not in (None, "")},
                **({} if s.get("dosya") else {"baslik": s.get("baslik", ""), "metin": s.get("metin", "")})} for i, s in enumerate(slaytlar)]
    f = cikti_klasoru() / ".evren-video" / "tarifler.json"
    f.parent.mkdir(exist_ok=True)
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    for ad in adlar:
        d.pop(ad, None)
        d[ad] = {"ortak": ortak, "yuvalar": yuvalar}
    f.write_text(json.dumps(dict(list(d.items())[-40:]), ensure_ascii=False), encoding="utf-8")


def _gecis_yeri(slaytlar: list, i: int) -> str:
    """Geçiş yazısının, iki komşu slaytın kendi yazısına binmeyeceği ilk yer: orta, üst, alt."""
    dolu = set()
    for s in slaytlar[i - 1:i + 1]:
        if s.get("baslik") or s.get("metin"):
            k = (s.get("konum") or "alt") if s.get("dosya") else "orta"
            dolu.add("ust" if "ust" in k else "alt" if "alt" in k else "orta")
    return next((y for y in ("orta", "ust", "alt") if y not in dolu), "ust")


def _gecis_katmanlari(slaytlar: list, gy: list, st: dict, ayar: dict, W: int, H: int, toplam: float) -> list:
    """Geçiş yazıları: geçişin ortasında, geçişten biraz önce başlayıp biraz sonra biter."""
    out, bas = [], 0.0
    for i, s in enumerate(slaytlar):
        if i in gy:
            d = slaytlar[i - 1]["_bindirme"]
            yari = max(d + 0.8, 2.0) / 2
            # Komşu geçişin yazısıyla üst üste gelmesin
            orta = bas + d / 2
            x, y = max(0.0, orta - min(yari, 0.48 * slaytlar[i - 1]["_sure"])), min(toplam, orta + min(yari, 0.48 * s["_sure"]))
            im = yazi_resmi([(s["gecis_yazisi"], 9)], W, H, ayar.get("renk") or "#FFFFFF", ayar.get("yazi") or st["yazi"], ayar.get("efekt") or "golge", bool(ayar.get("kutu", False)))
            px, py = _yer(_gecis_yeri(slaytlar, i), *im.size, W, H)
            py = min(max(py, round(H * 0.13)), H - im.height - round(H * 0.13))
            out.append({"resim": im, "x": px, "y": py, "bas": x, "son": y, "hareket": "belir"})
        bas += s["_sure"] - s["_bindirme"]
    return out


# ------------------------------------------------------------------ SlaytFilm projesi
_SF_GECIS = {"yumusak": "fade", "siyah": "black", "beyaz": "white", "bulanik": "blurFade", "yakinlas": "zoomBlur", "sola": "slide", "saga": "slideR",
             "yukari": "up", "asagi": "down", "ustune-sola": "coverL", "ustune-saga": "coverR", "acilarak": "revealL", "silme": "wipe", "capraz": "diag",
             "daire": "circle", "saat": "clock", "kapi": "split", "jaluzi": "blinds", "parca": "dissolve", "piksel": "pixel", "sikistir": "flip", "ruzgar": "whipL"}
_SF_FILTRE = {"siyah-beyaz": "bw", "kara-film": "noir", "sepya": "sepia", "vintage": "vintage", "eski-film": "oldfilm", "vhs": "vhs", "mat": "faded",
              "sicak": "warm", "soguk": "cool", "canli": "vivid", "sinematik": "cinema", "ruya": "dream", "piksel": "pixelate"}
_SF_ZEMIN = {"gece": "night", "gunbatimi": "sunset", "yildizli": "stars", "neon": "neon", "bokeh": "bokeh", "siyah": "night", "beyaz": "paper", "altin": "gold", "okyanus": "ocean", "pastel": "pastel"}
_SF_EFEKT = {"golge": "shadow3d", "kontur": "outline", "neon": "neon", "yok": "none"}
_SF_YAZI = {"sade": "sans", "ince": "modern", "zarif": "serif", "kalin": "anton", "el-yazisi": "script", "daktilo": "orbitron"}


def _taslak(slaytlar, st, oran, coz, fps, muzik, duzey, sesli, ad, ayar) -> Path:
    """Proje dosyasını ve kullanılan medyanın kopyalarını tek klasöre koyar."""
    kl = cikti_yolu(f"{ad}-taslak")
    kl.mkdir()
    adlar: dict[Path, str] = {}
    for y in [*(s.get(a) for s in slaytlar for a in ("dosya", "ses")), muzik]:
        if not y or (p := bilgi(y)["asil"]) in adlar:
            continue
        yeni, n = p.name, 2
        while yeni.lower() in {x.lower() for x in adlar.values()}:  # farklı klasörlerdeki aynı adlı dosyalar
            yeni, n = f"{p.stem}-{n}{p.suffix}", n + 1
        adlar[p] = yeni
        shutil.copy2(p, kl / yeni)
    p = _proje(slaytlar, st, oran, coz, fps, muzik, duzey, sesli, ad, adlar, ayar)
    (kl / f"{kl.name}.slaytfilm.json").write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
    return kl


def _proje(slaytlar, st, oran, coz, fps, muzik, duzey, sesli, ad, adlar, ayar) -> dict:
    def dosya(yol):
        b = bilgi(yol)
        return {"name": adlar[b["asil"]], "size": b["asil"].stat().st_size, "kind": "video" if b["video"] else "image" if b["resim"] else "audio"}

    out, dosyalar = [], []
    for i, s in enumerate(slaytlar):
        # SlaytFilm'de slaytlar üst üste binmez: geçiş, yeni slaytın ilk saniyelerinde olur.
        o = {"duration": round(s["_sure"] - s["_bindirme"], 3), "transition": _SF_GECIS.get(s.get("gecis"), "none"), "font": _SF_YAZI[s.get("yazi") or st["yazi"]],
             "textAnim": "up", "filter": _SF_FILTRE.get(s["filtre"] if s.get("filtre") is not None else st["filtre"], "none") if s.get("dosya") else "none"}
        if s.get("dosya"):
            m = dosya(s["dosya"])
            dosyalar.append(m["name"])
            b = bilgi(s["dosya"])
            o |= {"type": "media", "media": m, "text": "\n".join(x for x in (s.get("baslik"), s.get("metin")) if x), "useAudio": bool(s.get("klip_sesi", True)),
                  "fit": {"doldur": "cover", "sigdir": "contain"}.get(s.get("yerlesim"), "blur"), "kenBurns": bool(b["resim"] and st["hareket"]),
                  "videoStart": saniye(s.get("bas"), b["sure"], 0.0) if b["video"] else 0}
        elif s.get("jenerik"):
            o |= {"type": "credits", "creditsTitle": s.get("baslik") or "", "creditsText": s.get("metin") or "", "creditsMode": "scroll"}
        else:
            o |= {"type": "text", "title": s.get("baslik") or "", "subtitle": s.get("metin") or "", "preset": _SF_ZEMIN.get(s.get("arkaplan") or st["arkaplan"], "night")}
        if s.get("dosya"):
            k = s.get("konum") or "alt"
            o |= {"textPos": "top" if "ust" in k else "bottom" if "alt" in k else "center", "textColor": s.get("renk") or "#ffffff",
                  "textSize": float(s.get("boyut") or 6), "textBox": bool(s.get("kutu", True)), "textFx": _SF_EFEKT.get(s.get("efekt"), "none")}
        if s.get("gecis_yazisi"):
            o["texts"] = [{"t": s["gecis_yazisi"], "x": 0.5, "y": {"orta": 0.5, "ust": 0.19, "alt": 0.81}[_gecis_yeri(slaytlar, i)], "sz": 9, "font": _SF_YAZI[ayar.get("yazi") or st["yazi"]], "color": ayar.get("renk") or "#ffffff",
                           "fx": _SF_EFEKT.get(ayar.get("efekt"), "shadow3d"), "box": "dark" if ayar.get("kutu") else "none", "anim": "fade", "t0": 0, "t1": round(max(s["_gecis_sn"] + 0.4, 1.5), 2)}]
        if s.get("ses"):
            a = dosya(s["ses"])
            o["audio"] = {"name": a["name"], "size": a["size"]}
            dosyalar.append(a["name"])
        out.append(o)
    gs = [s["_gecis_sn"] for s in slaytlar[1:] if s["gecis"] != "yok"]
    p = {"app": "SlaytFilm", "version": 1, "type": "project", "name": ad, "slides": out, "music": None, "tracks": [],
         "settings": {"aspect": oran, "res": int(coz), "fps": fps, "transDur": min(3, max(set(gs), key=gs.count)) if gs else st["gecis_sn"], "musicVolume": 1, "musicAdvanced": True}}
    if muzik:
        a, d = dosya(muzik), bilgi(muzik)["sure"]
        toplam = sum(s["_sure"] - s["_bindirme"] for s in slaytlar)
        p["tracks"] = [{"name": a["name"], "size": a["size"], "srcDur": d, "start": 0, "in": 0, "out": d if d < toplam else toplam,
                        "vol": duzey or (0.5 if sesli else 0.9), "fadeIn": 0, "fadeOut": 3, "loop": d < toplam, "len": toplam}]
        dosyalar.append(a["name"])
    p["files"] = sorted(set(dosyalar))
    return p
