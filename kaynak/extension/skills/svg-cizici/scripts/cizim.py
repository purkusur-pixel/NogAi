"""Gelişmiş SVG çizici araçları.

Şemalarda model yalnızca kısa bir tanım yazar, yerleşimi kod yapar. Düzeltmeler kimlikle
hedeflenir; dosyanın tamamı modele gidip gelmez.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from evren_sdk import calisma_klasoru, cikti_klasoru, cikti_yolu, girdi_yolu, llm, model_gorsel_okur_mu, svg_png

import kod_akis
import svg_aktar
import svg_belge as bg
import svg_geo as geo
import svg_sema
import svg_temizle as tz

SKILL = Path(__file__).resolve().parent.parent


def _liste(d) -> list[str]:
    return [x.strip().lower().lstrip(".").replace("jpeg", "jpg").replace("tif", "tiff").replace("tifff", "tiff") for x in (d if isinstance(d, list) else re.split(r"[,;\s]+", str(d or ""))) if x.strip()]


def _yazilabilir(yol: Path) -> Path:
    """Yalnızca çalışma ve çıktı klasöründeki dosya yerinde değişir; dışarıdakinin kopyası alınır."""
    if any(k.resolve() in yol.parents for k in (calisma_klasoru(), cikti_klasoru())):
        return yol
    return cikti_yolu(yol.stem, "svg")


def _svg_yolu(dosya: str) -> Path:
    y = girdi_yolu(dosya)
    if y.suffix.lower() != ".svg":
        raise ValueError("Bir .svg dosyası verin.")
    return y


def _onizle(kok, yol: Path) -> str:
    """Çizimin PNG'sini yazar veya tazeler."""
    p = bg.png_yolu(kok, yol)
    svg_aktar.kaydet(kok, p, "png", 192)
    return str(p)


def _yeni(kok, yol: Path) -> None:
    """Yeni çizimin PNG'si aynı adı alır; o adda başka bir resim varsa ona dokunulmaz."""
    if not yol.with_suffix(".png").exists():
        kok.set("data-png", yol.stem + ".png")


def _sonuc(yol, bas, kok, uyari=(), rapor=None) -> str:
    s = [f"{bas}: {_onizle(kok, yol)}", f"Düzeltme için kaynak: {yol}"]
    if rapor:
        s.append(tz.rapor_metni(rapor))
    s += [f"Uyarı: {u}" for u in [*uyari, *geo.denetle(kok)]]
    return "\n".join(s)


def sema_ciz(tur: str = "", tanim: str = "", dosya_adi: str = "", stil: str = "", yon: str = "", baslik: str = "", yazi: str = "", yazi_boyu: int = 0, guncelle: str = "") -> str:
    """Kısa tanımdan şema çizer. guncelle verilirse o şema, yalnızca verilen değerler değişerek yeniden çizilir."""
    onceki, sabit, yol = {}, None, None
    if guncelle:
        eski_yol = _svg_yolu(guncelle)
        eski, _ = bg.oku(eski_yol)
        onceki = bg.kaynak(eski)
        if not onceki:
            raise ValueError("Bu dosya bir şema tanımı içermiyor. cizim_duzelt ile düzeltin.")
        if not tur or tur == onceki["tur"]:
            sabit = bg.elle_konum(eski) if not yon or yon == onceki.get("yon") else None
        yol = _yazilabilir(eski_yol)
    al = lambda ad, v, vars_="": v or onceki.get(ad) or vars_
    if not al("tanim", tanim):
        raise ValueError("tanim boş.")
    tur = al("tur", tur)
    if not tur:
        raise ValueError("tur boş. Türler: " + ", ".join(svg_sema.TURLER))
    kok, bilgi = svg_sema.ciz(tur, al("tanim", tanim), al("stil", stil, "akademik"), al("yon", yon), "" if baslik.strip().lower() == "yok" else al("baslik", baslik), al("yazi", yazi, "sans"), float(al("boy", yazi_boyu, 14)), sabit)
    kok, _ = tz.temizle(tz.metne(kok))
    uyari = list(bilgi.get("uyari", []))
    if guncelle:
        uyari.append("Şema tanımdan yeniden çizildi; önceki halde elle değişen renk ve yazılar korunmaz. cizim_geri_al ile dönülebilir.")
    if yol:
        if bg.png_yolu(eski, eski_yol).name == yol.stem + ".png":
            kok.set("data-png", yol.stem + ".png")
    else:
        yol = cikti_yolu(dosya_adi or baslik or f"sema-{tur}", "svg")
        _yeni(kok, yol)
    bg.yaz(yol, kok)
    return _sonuc(yol, "Şema çizildi", kok, uyari)


def kod_semasi(kod: str = "", dosya: str = "", fonksiyon: str = "", dosya_adi: str = "", stil: str = "renkli", baslik: str = "", kod_goster: bool = True) -> str:
    """Python fonksiyonunu açıklamalı akış şemasına çevirir. Kod okunur, çalıştırılmaz."""
    if dosya:
        y = girdi_yolu(dosya)
        if y.stat().st_size > 2_000_000:
            raise ValueError("Dosya 2 MB sınırını aşıyor.")
        kod = y.read_bytes().decode("utf-8-sig", "replace")
        if y.suffix.lower() == ".ipynb":
            kod = "\n\n".join("".join(h["source"]) for h in json.loads(kod).get("cells", []) if h.get("cell_type") == "code")
            kod = re.sub(r"(?m)^\s*[%!].*$", "", kod)
    if not kod.strip():
        raise ValueError("kod veya dosya verin.")
    tanim, ad = kod_akis.cevir(kod, fonksiyon, kod_goster)
    return sema_ciz("akis", tanim, dosya_adi or f"{ad.replace('.', '-')}-akis", stil, "TD", baslik)


KURAL_EK = {
    "genel": "", "akademik": "Style: publication figure. White background, thin dark strokes, at most 3 muted colors that also work in grayscale, no gradients, shadows or decoration, sans-serif labels of equal size.",
    "simge": "Style: a single simple icon. Transparent background, no text, 1-3 colors, geometric shapes on a consistent stroke width, readable at 24 px. Fill about 85% of the canvas.",
    "afis": "Style: poster or banner. One strong focal point, clear type hierarchy, generous margins.",
    "cizgi": "Style: line drawing. Only strokes with round caps and joins, one dark color, no fills except white.",
}


def cizim_olustur(istek: str, boyut: str = "1200x800", tarz: str = "genel", dosya_adi: str = "", tur: int = 2) -> str:
    """Serbest çizimi (illüstrasyon, simge, afiş, bilimsel düzenek) modele SVG olarak yaptırır, denetler ve düzelttirir."""
    m = re.fullmatch(r"\s*(\d+)\s*[x×*]\s*(\d+)\s*", str(boyut))
    if not m or not all(16 <= int(v) <= 8192 for v in m.groups()):
        raise ValueError("Boyut 1200x800 biçiminde ve 16-8192 piksel arasında olmalı.")
    if tarz not in KURAL_EK:
        raise ValueError("tarz şunlardan biri olmalı: " + ", ".join(KURAL_EK))
    w, h = m.groups()
    kural = (SKILL / "cizim_kurallari.md").read_text(encoding="utf-8").replace("{W}", w).replace("{H}", h) + "\n" + KURAL_EK[tarz]
    soru = f"Canvas: {w}x{h} pixels.\nRequest: {istek}"
    istem, gorsel, iyi, hata, tur = soru, None, None, 0, max(1, min(int(tur), 4))
    adim = 0
    while adim < tur and hata < 3:
        print(f"Çiziliyor (adım {adim + 1})")
        yanit = llm(istem, kural, gorsel, 0.6)
        if iyi and re.match(r"\W*OK\b", yanit) and "<svg" not in yanit:
            break
        g = re.search(r"<svg[\s\S]*</svg>", yanit, re.I)
        try:
            if not g:
                raise ValueError("Yanıtta tam bir SVG yok.")
            kok, rapor = tz.temizle(g[0])
            png = svg_png(tz.metne(kok), min(1024, int(w)))
        except Exception as e:  # noqa: BLE001 - modelin bozuk çıktısı düzelttirilir
            hata += 1
            print(f"Düzeltiliyor: {e}")
            istem, gorsel = f"{soru}\n\nYour previous reply could not be used: {e}\nReturn the full corrected SVG.\nPrevious reply:\n{yanit[:12000]}", None
            continue
        sorun = geo.denetle(kok)
        if iyi is None or len(sorun) <= len(iyi[2]):
            iyi = (kok, rapor, sorun)
        adim += 1
        # Görsel okuyamayan modele yalnızca bulunan bir sorun varsa yeniden sorulur.
        if adim >= tur or not (sorun or model_gorsel_okur_mu()):
            break
        istem = (f"{soru}\n\nCheck your SVG against the request. " + ("Problems found automatically:\n- " + "\n- ".join(sorun) + "\n" if sorun else "")
                 + f"Return the full corrected SVG, or reply only OK if it is already correct.\n```svg\n{g[0]}\n```")
        gorsel = [png] if model_gorsel_okur_mu() else None
    if not iyi:
        raise RuntimeError("Model geçerli bir SVG üretemedi. İsteği sadeleştirip yeniden deneyin.")
    kok, rapor, _ = iyi
    bg.kimlikle(kok)
    yol = cikti_yolu(dosya_adi or istek[:40], "svg")
    _yeni(kok, yol)
    bg.yaz(yol, kok)
    return _sonuc(yol, "Çizim kaydedildi", kok, rapor=rapor)


def cizim_kaydet(svg: str, dosya_adi: str = "cizim") -> str:
    """Hazır SVG kodunu veya dışarıdan gelen bir .svg dosyasını temizler ve kaydeder."""
    kok, rapor = tz.temizle(svg) if "<svg" in svg else bg.oku(_svg_yolu(svg))
    bg.kimlikle(kok)
    yol = cikti_yolu(dosya_adi, "svg")
    _yeni(kok, yol)
    bg.yaz(yol, kok)
    return _sonuc(yol, "Kaydedildi", kok, rapor=rapor)


def cizim_incele(dosya: str) -> str:
    """Dosyadaki öğelerin kimliğini, yazısını, rengini ve yerini kısa liste olarak verir."""
    kok, _ = bg.oku(_svg_yolu(dosya))
    bg.kimlikle(kok)
    k = bg.kaynak(kok)
    s = []
    if k:
        s.append(f"Şema: tur={k.get('tur')} stil={k.get('stil')} yon={k.get('yon') or 'kendiliğinden'}\nTanım:\n{k['tanim']}\n")
        if bg.elle_konum(kok):
            s.append("Elle taşınmış kutular var; sema_ciz ile güncellemede yerleri korunur.")
    s.append(bg.ozet(kok))
    return "\n".join(s + [f"Uyarı: {u}" for u in geo.denetle(kok)])


def cizim_duzelt(dosya: str, islemler: list) -> str:
    """Öğeleri kimlikleriyle düzeltir. Dosya yerinde değişir, önceki hali geri alınabilir."""
    y = _svg_yolu(dosya)
    kok, _ = bg.oku(y)
    bg.kimlikle(kok)
    yapilan = bg.duzelt(kok, islemler)
    kok, _ = tz.temizle(tz.metne(kok))
    yol = _yazilabilir(y)
    bg.yaz(yol, kok)
    return _sonuc(yol, "Düzeltildi (" + "; ".join(yapilan) + ")", kok)


def cizim_geri_al(dosya: str) -> str:
    """Çizimin bir önceki haline döner."""
    y = _svg_yolu(dosya)
    if _yazilabilir(y) != y:
        raise ValueError("Bu dosya çalışma klasörünün dışında.")
    if not bg.geri_al(y):
        return "Geri alınacak önceki hal yok."
    return _sonuc(y, "Önceki hale dönüldü", bg.oku(y)[0])


def cizim_aktar(dosya: str, bicimler: str = "png", dpi: int = 300, genislik_mm: float = 0, arka_plan: str = "", dosya_adi: str = "") -> str:
    """SVG'yi PNG, JPG, WebP, TIFF veya PDF yapar. Basılı genişlik mm ile verilebilir."""
    y = _svg_yolu(dosya)
    kok, _ = bg.oku(y)
    l = list(dict.fromkeys(_liste(bicimler)))
    kotu = [b for b in l if b not in svg_aktar.BICIMLER]
    if kotu or not l:
        raise ValueError(f"Biçim desteklenmiyor: {', '.join(kotu) or 'boş'}. Biçimler: " + ", ".join(svg_aktar.BICIMLER))
    s = []
    for b in l:
        hedef = cikti_yolu(dosya_adi or (y.stem + (f"-{dpi}dpi" if b not in ("pdf", "svg") else "")), b)
        s.append(f"{hedef} ({svg_aktar.kaydet(kok, hedef, b, int(dpi), float(genislik_mm or 0), arka_plan)})")
    return "Aktarıldı:\n" + "\n".join(s)


def cizim_duzenleyici(dosya: str) -> str:
    """Çizimi elle düzenleme ekranında açar."""
    import svg_sunucu

    y = _svg_yolu(dosya)
    kok, _ = bg.oku(y)
    yol = _yazilabilir(y)
    if yol != y:
        bg.kimlikle(kok)
        bg.yaz(yol, kok)
    adres = svg_sunucu.baslat(yol)
    return (f"Düzenleme ekranı tarayıcıda açıldı: {yol}\nAçılmadıysa adres: {adres}\n"
            "Kullanıcı Kaydet dediğinde aynı dosya değişir. Buradan yapılan düzeltmeler açık ekrana kendiliğinden gelir.")
