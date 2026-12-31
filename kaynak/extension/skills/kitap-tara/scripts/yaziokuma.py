"""Taranmış sayfadaki yazıyı okur. Önce bilgisayardaki OCR (Windows'un kendi OCR'ı, Linux ve Mac'te Tesseract; ücretsiz, yerel), yoksa Evren."""
from __future__ import annotations

import asyncio
import io
import sys

import evren_sdk
import evren_yerel as yerel
import ortak as o


class OnayGerekli(Exception):
    """Yerel OCR yok; ücretli Evren OCR için kullanıcı onayı bekleniyor."""


class Windows:
    def __init__(self, dil):
        from winrt.windows.globalization import Language
        from winrt.windows.media.ocr import OcrEngine

        self.motor = OcrEngine.try_create_from_language(Language(dil))
        if not self.motor:
            raise RuntimeError(f"Windows OCR '{dil}' dilini açamadı.")
        self.tavan = OcrEngine.max_image_dimension
        self.ad = f"Windows OCR, {dil}, ücretsiz"

    async def _bir(self, g):
        from winrt.windows.graphics.imaging import BitmapPixelFormat, SoftwareBitmap

        if max(g.size) > self.tavan:
            g = g.copy()
            g.thumbnail((self.tavan, self.tavan))
        g = g.convert("L")
        b = SoftwareBitmap(BitmapPixelFormat.GRAY8, g.width, g.height)
        b.copy_from_buffer(g.tobytes())
        r = await self.motor.recognize_async(b)
        return "\n".join(s.text for s in r.lines)

    def oku(self, gorseller):
        async def hepsi():
            return [await self._bir(g) for g in gorseller]
        return asyncio.run(hepsi())


class Tesseract:
    def __init__(self, dil):
        self.dil, self.ad = dil, f"Tesseract OCR, {dil}, ücretsiz"

    def oku(self, gorseller):
        def bir(g):
            b = io.BytesIO()
            g.convert("L").save(b, "PNG", dpi=(300, 300))
            return yerel.ocr(b.getvalue(), self.dil)
        return o.paralel(bir, gorseller)


class Evren:
    ad = "Evren OCR"

    def oku(self, gorseller):
        def bir(g):
            b = io.BytesIO()
            g.save(b, "PNG")
            o.say("istek")
            return evren_sdk.ocr(b.getvalue())
        return o.paralel(bir, gorseller)


def yerel_diller() -> list[str]:
    if sys.platform != "win32":
        return yerel.ocr_dilleri()
    try:
        from winrt.windows.media.ocr import OcrEngine
        return [x.language_tag for x in OcrEngine.available_recognizer_languages]
    except ImportError:
        return []


def _yerel_motor(gorsel):
    """Türkçe tanıyıcıyla başlar; sayfa başka dildeyse ve o dil kuruluysa ona geçer."""
    diller, sinif = yerel_diller(), Windows if sys.platform == "win32" else Tesseract
    if not diller:
        return None
    m = sinif(next((d for d in diller if d.lower().startswith("tr")), diller[0]))
    bulunan = o.dil_bul(m.oku([gorsel])[0])
    baska = next((d for d in diller if bulunan and d.lower().startswith(bulunan)), None)
    return sinif(baska) if baska else m


def motor_sec(secim: str, gorsel, izin: bool = False):
    if secim not in ("yerel", "evren", "otomatik", "yok"):
        raise ValueError("ocr değeri otomatik, yerel, evren veya yok olmalı.")
    if secim == "yok":
        return None
    if secim != "evren":
        try:
            m = _yerel_motor(gorsel)
        except (OSError, RuntimeError) as e:
            print(f"Yerel OCR açılamadı: {e}")
            m = None
        if m:
            return m
    if secim == "yerel" or not hasattr(evren_sdk, "ocr"):
        return None
    if not izin:
        raise OnayGerekli
    return Evren()
