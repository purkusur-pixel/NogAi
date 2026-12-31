"""Yazı ölçme: kutuların metne göre boyutlanması ve taşma denetimi için."""
from __future__ import annotations

import os
import re
from functools import lru_cache
from pathlib import Path

AILE = {"sans": "Arial, Liberation Sans, Helvetica, sans-serif", "serif": "Times New Roman, Liberation Serif, Times, serif", "mono": "Consolas, Liberation Mono, DejaVu Sans Mono, Courier New, monospace"}
_ADLAR = {
    ("sans", 0, 0): ["arial.ttf", "LiberationSans-Regular.ttf", "DejaVuSans.ttf"],
    ("sans", 1, 0): ["arialbd.ttf", "Arial Bold.ttf", "LiberationSans-Bold.ttf", "DejaVuSans-Bold.ttf"],
    ("sans", 0, 1): ["ariali.ttf", "Arial Italic.ttf", "LiberationSans-Italic.ttf", "DejaVuSans-Oblique.ttf"],
    ("sans", 1, 1): ["arialbi.ttf", "Arial Bold Italic.ttf", "LiberationSans-BoldItalic.ttf", "DejaVuSans-BoldOblique.ttf"],
    ("serif", 0, 0): ["times.ttf", "Times New Roman.ttf", "LiberationSerif-Regular.ttf", "DejaVuSerif.ttf"],
    ("serif", 1, 0): ["timesbd.ttf", "Times New Roman Bold.ttf", "LiberationSerif-Bold.ttf", "DejaVuSerif-Bold.ttf"],
    ("serif", 0, 1): ["timesi.ttf", "Times New Roman Italic.ttf", "LiberationSerif-Italic.ttf"],
    ("serif", 1, 1): ["timesbi.ttf", "Times New Roman Bold Italic.ttf", "LiberationSerif-BoldItalic.ttf"],
    ("mono", 0, 0): ["consola.ttf", "LiberationMono-Regular.ttf", "DejaVuSansMono.ttf", "cour.ttf"],
    ("mono", 1, 0): ["consolab.ttf", "LiberationMono-Bold.ttf", "DejaVuSansMono-Bold.ttf", "courbd.ttf"],
    ("mono", 0, 1): ["consolai.ttf", "LiberationMono-Italic.ttf", "DejaVuSansMono-Oblique.ttf"],
    ("mono", 1, 1): ["consolaz.ttf", "LiberationMono-BoldItalic.ttf", "DejaVuSansMono-BoldOblique.ttf"],
}


@lru_cache(None)
def _kokler() -> dict:
    if os.name == "nt":
        yer = [Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"]
    else:
        yer = [Path("/usr/share/fonts"), Path("/Library/Fonts"), Path("/System/Library/Fonts"), Path.home() / ".fonts"]
    aranan = {a.lower() for l in _ADLAR.values() for a in l}
    out: dict = {}
    for y in yer:
        for d, _, fs in os.walk(y):
            for f in fs:
                if f.lower() in aranan:
                    out.setdefault(f.lower(), os.path.join(d, f))
    return out


def tur(aile: str) -> str:
    a = (aile or "").lower()
    if re.search(r"mono|consol|courier", a):
        return "mono"
    return "serif" if re.search(r"times|(?<!sans-)(?<!sans )serif|georgia|garamond|cambria", a) and "arial" not in a else "sans"


def dosya(aile: str = "sans", kalin=False, egik=False) -> str:
    for a in _ADLAR[(aile, int(bool(kalin)), int(bool(egik)))] + _ADLAR[(aile, 0, 0)]:
        if a.lower() in _kokler():
            return _kokler()[a.lower()]
    return ""


@lru_cache(64)
def _font(yol):
    from PIL import ImageFont
    return ImageFont.truetype(yol, 100)


def genislik(metin: str, boy: float, aile="sans", kalin=False, egik=False) -> float:
    yol = dosya(aile, kalin, egik)
    if not yol:
        return len(metin) * boy * (0.6 if aile == "mono" else 0.58 if kalin else 0.53)
    return _font(yol).getlength(metin) * boy / 100


def sar(metin: str, en: float, boy: float, aile="sans", kalin=False) -> list[str]:
    """Metni verilen genişliğe böler. Kullanıcının koyduğu satır sonları korunur."""
    out = []
    for parca in str(metin).split("\n"):
        satir = ""
        parca = re.sub(r"(?<=\S) ([=≥≤<>±≈]) (?=\S)", "\u00a0\\1\u00a0", parca)   # "n = 24" bölünmesin
        for k in parca.split(" "):
            aday = f"{satir} {k}".strip()
            if satir and genislik(aday, boy, aile, kalin) > en:
                out.append(satir)
                satir = k
            else:
                satir = aday
        out.append(satir)
    return out or [""]


def sar_kod(kod: str, en: int = 46) -> list[str]:
    """Kod satırlarını en çok `en` harfe böler; girinti bölünmez boşlukla korunur, devam satırı içeriden başlar."""
    out = []
    for ham in str(kod).expandtabs(4).rstrip().split("\n"):
        g = len(ham) - len(ham.lstrip())
        t, bos = ham.strip(), "\u00a0" * g
        while len(bos) + len(t) > en:
            yer = max(16, en - len(bos))
            k = max(t.rfind(" ", 8, yer), t.rfind(",", 8, yer - 1) + 1, t.rfind("(", 8, yer - 1) + 1)
            k = k if k > 8 else yer
            out.append(bos + t[:k].rstrip())
            t, bos = t[k:].lstrip(), "\u00a0" * (g + 4)
        out.append(bos + t)
    return out
