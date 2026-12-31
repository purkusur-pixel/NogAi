"""Ayarlar > Görsel modeli sayfasının kullandığı işlevler. Araç olarak modele açılmaz.

Teklif ve üretim araclar.py ile aynı defterden geçer: fiyat, harcama sınırı ve kişi denetimi burada da geçerlidir.
"""
from __future__ import annotations

import re
from pathlib import Path

import araclar as A


def teklif(secenek: str, istek: str, oran: str = "1:1", boy: str = "", kalite: str = "", adet: int = 1, girdi: str = "") -> dict:
    """Tek servis için onay kartında gösterilecek bilgileri hazırlar. Ücretsizdir."""
    y = A.medya_teklif("gorsel", istek, secenek, oran, boy, kalite, 0, adet, [girdi] if girdi else None)
    m = re.search(r'"teklif_no": "(T\w+)"', y)
    if not m:
        raise ValueError(y.split("Kullanılamayanlar:\n", 1)[-1].strip())
    pler = A._oku()["teklifler"][m[1]]["pler"]
    f = [A._fiyat(p) for p in pler]
    # tutar ve sinir karta girmez; sayfa, çeşitlerin toplamını sınırla karşılaştırır.
    return {"teklif_no": m[1], **A._ozet_hepsi(pler), "tutar": None if None in f else sum(f), "sinir": A._sinir()}


def _parcalar(is_: dict) -> dict:
    p = is_["parcalar"]
    return {"dosyalar": [b["dosya"] for b in p if b["durum"] == "bitti"],
            "hatalar": [b.get("hata", "") for b in p if b["durum"] == "hata"],
            "belirsiz": any(b["durum"] in ("belirsiz", "gonderiliyor") for b in p),
            "suruyor": any(b["durum"] == "suruyor" for b in p)}


def uret(**kart) -> dict:
    """Kullanıcının onayladığı kartı üretir. Ücretlidir."""
    A.medya_uret(**kart)
    no = "M" + kart["teklif_no"][1:]
    return {"is_no": no, **_parcalar(A._oku()["isler"][no])}


def _arka(r, yanlar):
    """Boşluğa bakan iki kenar (yanlar veya üst ile alt) tek renkse o renk, değilse None."""
    k = [r.crop(b).convert("RGB").resize((64, 1) if b[3] - b[1] <= 2 else (1, 64))
         for b in (((0, 0, 2, r.height), (r.width - 2, 0, r.width, r.height)) if yanlar else ((0, 0, r.width, 2), (0, r.height - 2, r.width, r.height)))]
    n = [x.getpixel((a, b)) for x in k for a in range(x.width) for b in range(x.height)]
    orta = tuple(sorted(c)[len(n) // 2] for c in zip(*n))
    return orta if sum(max(abs(a - b) for a, b in zip(x, orta)) <= 14 for x in n) >= 0.9 * len(n) else None


def olcule(dosyalar: list, en: int, boy: int, tam: bool = False) -> dict:
    """Üretilen görsellerin istenen ölçüde kopyasını kaydeder. Ücretsizdir; servisin gönderdiği dosya da kalır.

    tam=False: alan dolar, taşan kenar kesilir. tam=True: görselin tamamı görünür, boş kalan yer doldurulur.
    """
    from PIL import Image, ImageFilter, ImageOps
    if not (16 <= en <= 8192 and 16 <= boy <= 8192):
        raise ValueError("En ve boy 16 ile 8192 piksel arasında olmalı.")
    out = []
    for yol in map(Path, dosyalar):
        with Image.open(yol) as h:
            r = ImageOps.exif_transpose(h)
            r = r.convert("RGBA" if "A" in r.getbands() or "transparency" in r.info else "RGB")
        if tam:
            k = ImageOps.contain(r, (en, boy), Image.Resampling.LANCZOS)
            renk = (0, 0, 0, 0) if r.mode == "RGBA" else _arka(r, k.width < en)
            # Zemin tek renk değilse boşluk, görselin bulanık büyütülmüş haliyle dolar.
            t = Image.new(r.mode, (en, boy), renk) if renk else ImageOps.fit(r.resize((max(1, r.width // 8), max(1, r.height // 8))).filter(ImageFilter.GaussianBlur(6)), (en, boy), Image.Resampling.BICUBIC)
            t.paste(k, ((en - k.width) // 2, (boy - k.height) // 2))
            r = t
        elif r.size != (en, boy):
            r = ImageOps.fit(r, (en, boy), Image.Resampling.LANCZOS)
        n, hedef = 1, yol.with_name(f"{yol.stem}-{en}x{boy}.png")
        while hedef.exists():
            n += 1
            hedef = yol.with_name(f"{yol.stem}-{en}x{boy}-{n}.png")
        r.save(hedef)
        out.append(str(hedef))
    return {"dosyalar": out}
