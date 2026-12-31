"""Linux ve Mac'te bilgisayarın kendi araçları: ücretsiz ses, OCR ve kurulu tarayıcı.

Windows'ta ses ve OCR winrt ile çalışır; bu modül orada boş liste döndürür.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

MAC, LINUX = sys.platform == "darwin", sys.platform.startswith("linux")
SES_TARIF = ("Mac'te Sistem Ayarları > Erişilebilirlik > Seslendirilen İçerik > Sistem Sesi bölümünden ses indirin" if MAC else
             "terminalde `sudo apt install espeak-ng` ile ses kurun" if LINUX else "Windows Ayarlar > Zaman ve dil > Konuşma > Ses ekle bölümünden ses kurun")
OCR_TARIF = ("terminalde `brew install tesseract tesseract-lang` ile kurun" if MAC else "terminalde `sudo apt install tesseract-ocr tesseract-ocr-tur` ile kurun")
SES_ADI, OCR_ADI = ("Windows sesi", "Windows OCR") if os.name == "nt" else ("bilgisayarın sesi", "Tesseract OCR")


def _bul(ad: str) -> str | None:
    """Finder'dan açılan uygulamanın PATH'inde Homebrew bulunmayabilir."""
    return shutil.which(ad) or next((str(p) for k in ("/opt/homebrew/bin", "/usr/local/bin") if (p := Path(k) / ad).is_file()), None)


def _kos(argv: list, sure: int = 120, **k) -> subprocess.CompletedProcess:
    return subprocess.run(argv, capture_output=True, timeout=sure, **k)


# ------------------------------------------------------------------ ses
def sesler() -> list[tuple[str, str]]:
    """(ad, dil kodu) listesi."""
    try:
        if MAC:
            s = _kos(["say", "-v", "?"], 20).stdout.decode("utf-8", "replace")
            return [(m[1].strip(), m[2].replace("_", "-")) for x in s.splitlines() if (m := re.match(r"(.+?)\s+([a-z]{2,3}[_-][A-Za-z0-9]+)\s+#", x))]
        if LINUX and (e := _bul("espeak-ng")):
            out = []
            for x in _kos([e, "--voices"], 20).stdout.decode("utf-8", "replace").splitlines()[1:]:
                p = x.split()
                if len(p) >= 4:
                    out.append((f"espeak {p[1]}", p[1]))
            return out
    except (OSError, subprocess.SubprocessError):
        pass
    return []


def seslendir(metin: str, ad: str, hiz: float = 1.0) -> bytes:
    """Metni 16 bit WAV olarak döndürür. ad, sesler() listesindeki addır."""
    with tempfile.TemporaryDirectory() as g:
        m, w = Path(g, "m.txt"), Path(g, "s.wav")
        m.write_text(metin, encoding="utf-8")
        hiz = min(3.0, max(0.5, hiz or 1.0))
        if MAC:
            k = ["say", "-v", ad, "-r", str(round(175 * hiz)), "--file-format=WAVE", "--data-format=LEI16@22050", "-o", str(w), "-f", str(m)]
        else:
            k = [_bul("espeak-ng") or "espeak-ng", "-b", "1", "-v", ad.removeprefix("espeak "), "-s", str(round(155 * hiz)), "-w", str(w), "-f", str(m)]
        r = _kos(k, 300)
        if r.returncode or not w.exists():
            raise RuntimeError("Ses üretilemedi: " + r.stderr.decode("utf-8", "replace").strip()[:200])
        return w.read_bytes()


# ------------------------------------------------------------------ OCR
_UC = {"tr": "tur", "en": "eng", "de": "deu", "fr": "fra", "es": "spa", "it": "ita", "ar": "ara", "ru": "rus"}


def ocr_dilleri() -> list[str]:
    """Kurulu Tesseract dilleri, iki harfli kodla (bilinmeyenler olduğu gibi)."""
    if os.name == "nt" or not (t := _bul("tesseract")):
        return []
    try:
        l = _kos([t, "--list-langs"], 20).stdout.decode("utf-8", "replace").splitlines()[1:]
    except (OSError, subprocess.SubprocessError):
        return []
    ters = {v: k for k, v in _UC.items()}
    return [ters.get(x.strip(), x.strip()) for x in l if x.strip() not in ("", "osd")]


def ocr(png: bytes, dil: str) -> str:
    r = _kos([_bul("tesseract") or "tesseract", "-", "-", "-l", _UC.get(dil, dil)], 180, input=png, env={**os.environ, "OMP_THREAD_LIMIT": "1"})
    if r.returncode:
        raise RuntimeError("Tesseract sayfayı okuyamadı: " + r.stderr.decode("utf-8", "replace").strip()[:200])
    return r.stdout.decode("utf-8", "replace").strip()


# ------------------------------------------------------------------ tarayıcı
TARAYICI_YOK = "Edge veya Chrome bulunamadı. https://www.google.com/chrome adresinden kurup yeniden deneyin."


def tarayici() -> str:
    """Kurulu Edge, Chrome, Chromium veya Brave; yoksa boş metin (Linux ve Mac)."""
    if MAC:
        for k in (Path("/Applications"), Path.home() / "Applications"):
            for ad in ("Microsoft Edge", "Google Chrome", "Chromium", "Brave Browser"):
                if (p := k / f"{ad}.app/Contents/MacOS/{ad}").is_file():
                    return str(p)
        return ""
    for ad in ("microsoft-edge", "microsoft-edge-stable", "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "brave-browser"):
        if y := shutil.which(ad):
            return y
    return ""


def snap_mi(yol: str) -> bool:
    """Ubuntu'nun Chromium'u snap paketidir; gizli klasörlere (~/.local) yazamaz."""
    y = os.path.realpath(yol)
    if "/snap" in y:
        return True
    try:
        with open(y, "rb") as f:
            b = f.read(4096)
        return b.startswith(b"#!") and b"/snap/" in b
    except OSError:
        return False
