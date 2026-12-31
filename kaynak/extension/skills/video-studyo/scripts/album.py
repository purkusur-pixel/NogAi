"""Bir klasördeki, belgedeki veya arşivdeki görsellerden stile göre video."""
from __future__ import annotations

import datetime
import json
import random
import re
import zipfile
from pathlib import Path

from cekirdek import RESIM, bildir, bilgi, zaman
from evren_sdk import calisma_klasoru, cikti_klasoru, girdi_yolu
from kutuphane import KAYNAK, kaynak_satiri
from slayt import YAZI_ALANLARI, slayt_video

VIDEO = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}
ARSIV = {".docx", ".pptx", ".odt", ".odp", ".epub", ".zip"}
EN_COK = 250


# ------------------------------------------------------------------ görselleri toplama
def _belgeden(yol: Path) -> Path:
    """Belgenin veya zip'in içindeki görselleri çıktı klasörüne çıkarır."""
    from io import BytesIO

    from PIL import Image

    kl = cikti_klasoru() / (re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", yol.stem)[:60].strip(" .") + "-gorseller")
    n = 2
    while kl.exists():
        kl, n = kl.with_name(re.sub(r"(-gorseller)(-\d+)?$", rf"\1-{n}", kl.name)), n + 1

    def hepsi():
        if yol.suffix.lower() == ".pdf":
            from pypdf import PdfReader

            for s, sayfa in enumerate(PdfReader(yol).pages, 1):
                try:
                    for j, g in enumerate(sayfa.images, 1):
                        yield f"sayfa {s:03d} gorsel {j}{Path(g.name).suffix.lower() or '.png'}", g.data
                except Exception as e:  # noqa: BLE001 - bozuk bir görsel bütün belgeyi durdurmasın
                    bildir(f"{s}. sayfadaki görsel okunamadı: {e}")
        else:
            with zipfile.ZipFile(yol) as z:
                for i in z.infolist():
                    if Path(i.filename).suffix.lower() in RESIM and i.file_size < 80_000_000 and "thumbnail" not in i.filename.lower() and "__MACOSX" not in i.filename:
                        yield Path(i.filename).name, z.read(i)

    gorulen = set()
    for ad, veri in hepsi():
        try:
            with Image.open(BytesIO(veri)) as im:
                if min(im.size) < 200:  # simge ve süsler
                    continue
        except OSError:
            continue
        if hash(veri) in gorulen:
            continue
        gorulen.add(hash(veri))
        kl.mkdir(exist_ok=True)
        hedef, k = kl / re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", ad), 2
        while hedef.exists():
            hedef, k = kl / f"{Path(ad).stem}-{k}{Path(ad).suffix}", k + 1
        hedef.write_bytes(veri)
        if len(gorulen) >= EN_COK:
            break
    if not gorulen:
        raise ValueError(f"{yol.name} içinde kullanılabilecek boyutta görsel yok.")
    return kl


def _dogal(ad: str) -> list:
    """foto2, foto10'dan önce gelir."""
    return [(0, int(x), "") if x.isdigit() else (1, 0, x) for x in re.findall(r"\d+|\D+", ad.lower())]


def _topla(kaynak: str) -> tuple[Path, list[Path]]:
    yol = girdi_yolu(kaynak)
    if yol.is_file():
        if yol.suffix.lower() not in ARSIV | {".pdf"}:
            raise ValueError("kaynak bir klasör ya da docx, pptx, odt, odp, epub, pdf veya zip dosyası olmalı.")
        yol = _belgeden(yol)
    d = [p for p in yol.iterdir() if p.is_file() and not p.name.startswith(".") and p.suffix.lower() in RESIM | VIDEO | {".svg"}]
    if not d:
        alt = [p.name for p in yol.iterdir() if p.is_dir() and not p.name.startswith(".")]
        raise ValueError(f"{yol.name} klasöründe fotoğraf veya video yok." + (f" Alt klasörler: {', '.join(alt[:20])}" if alt else ""))
    if len(d) > EN_COK:
        raise ValueError(f"Klasörde {len(d)} dosya var, en çok {EN_COK} dosya işlenir. Bir bölümünü ayrı klasöre koyun.")
    return yol, sorted(d, key=lambda p: _dogal(p.name))


# ------------------------------------------------------------------ tarih
def _coz(m) -> tuple | None:
    """'1975', '1975-04', '12.04.1975', '1975:04:12 10:11:12' -> (yıl, ay, gün)."""
    m = str(m or "").strip()
    if x := re.match(r"(\d{1,2})[./-](\d{1,2})[./-](\d{4})", m):
        t = int(x[3]), int(x[2]), int(x[1])
    elif x := re.match(r"(\d{4})(?:[-:./](\d{1,2})(?:[-:./](\d{1,2}))?)?", m):
        t = int(x[1]), int(x[2] or 0), int(x[3] or 0)
    else:
        return None
    return t if 1800 <= t[0] <= datetime.date.today().year and t[1] <= 12 and t[2] <= 31 else None


def _addan(kok: str) -> tuple | None:
    if re.fullmatch(r"(?i)(img|dsc|dscn|dscf|mvi|pict|p|foto|image|resim)?[ _-]?\d{4}", kok) and not re.fullmatch(r"\d{4}", kok):
        return None  # IMG_1987 sıra numarasıdır, yıl değil
    x = re.search(r"(?<![\dx×])(1[89]\d\d|20\d\d)(?:[-_. ]?(0[1-9]|1[0-2])(?:[-_. ]?(0[1-9]|[12]\d|3[01]))?)?(?!\d| ?px|[x×]\d)", kok)
    return _coz("-".join(k for k in x.groups() if k)) if x else None


def _tarih(p: Path, elle: dict, kay: dict) -> tuple[tuple | None, str]:
    """(tarih, nereden bilindiği). Dosyanın değiştirilme tarihi hiçbir zaman kullanılmaz."""
    if elle.get("tarih"):
        t = _coz(elle["tarih"])
        if not t:
            raise ValueError(f"{p.name} için verilen tarih anlaşılamadı: {elle['tarih']}. Örnek: 1975 veya 1975-04-12.")
        return t, "siz verdiniz"
    if t := _coz((kay.get(p.name) or {}).get("tarih")):
        return t, "kaynağın beyanı"
    if t := _addan(p.stem):
        return t, "dosya adı"
    if p.suffix.lower() in RESIM:
        from PIL import Image

        try:
            with Image.open(p) as im:
                if t := _coz(im.getexif().get_ifd(0x8769).get(0x9003)):
                    return t, "çekim bilgisi (taranmış fotoğrafta tarama günü olabilir)"
        except (OSError, ValueError, SyntaxError):
            pass
    return None, ""


def _yaz(t: tuple) -> str:
    return ".".join(f"{x:02d}" for x in reversed(t[1:]) if x) + ("." if t[1] else "") + str(t[0])


def _oku(kaynak: str, bilgiler: list | None):
    kl, dosyalar = _topla(kaynak)
    elle, sayfalar = {}, []
    adlar = {p.name.lower(): p.name for p in dosyalar}
    for x in bilgiler or []:
        if not x.get("dosya"):
            sayfalar.append(x)
            continue
        ad = adlar.get(Path(str(x["dosya"]).replace("\\", "/")).name.lower())
        if not ad:
            raise ValueError(f"{kl.name} içinde böyle bir dosya yok: {x['dosya']}")
        elle[ad] = x
    kj = kl / KAYNAK
    kay = json.loads(kj.read_text(encoding="utf-8")) if kj.exists() else {}
    return kl, [(p, elle.get(p.name, {}), *_tarih(p, elle.get(p.name, {}), kay)) for p in dosyalar], sayfalar, list(elle)


def klasor_incele(kaynak: str) -> str:
    """Klasördeki veya belgedeki görselleri tarihleri ve kaynaklarıyla listeler, video üretmez."""
    kl, liste, _, _ = _oku(kaynak, None)
    out = []
    for p, _, t, nereden in liste:
        b = bilgi(p)
        k = kaynak_satiri(p)
        ne = f"{zaman(b['sure'])} video" if b["video"] else f"{b['en']}x{b['boy']}"
        out.append(f"{p.name} | {ne} | " + (f"{_yaz(t)}, {nereden}" if t else "tarihi bilinmiyor") + (f" | atıf: {k}" if k else ""))
    n = sum(1 for x in liste if x[2])
    return f"{kl} içinde {len(liste)} dosya, {n} tanesinin tarihi var:\n" + "\n".join(out)


def klasor_video(kaynak: str, sablon: str = "", stil: str = "", baslik: str = "", alt_baslik: str = "", kapanis: str = "", sira: str = "", etiket: str = "",
                 bilgiler: list | None = None, foto_sn: float = 0, toplam: str = "", gecis: str = "", gecis_sn: float = 0, gecis_yazilari: list | None = None,
                 yazi_ayari: dict | None = None, filtre: str = "", muzik: str = "", muzige_uy: bool | None = None, oran: str = "", cikti: str = "video",
                 dosya_adi: str = "") -> str:
    """Klasördeki bütün fotoğraf ve videolardan tek çağrıda video veya SlaytFilm taslağı yapar."""
    sb = _sablon_oku(sablon) if sablon else {"ortak": {}, "yuvalar": []}
    o, yuva = sb["ortak"], {}
    for y in sb["yuvalar"]:
        yuva.setdefault(y["tur"], []).append(y)
    etiket, sira = etiket or o.get("etiket", "yok"), sira or o.get("sira", "")
    if etiket not in ("yok", "tarih", "ad"):
        raise ValueError("etiket: yok, tarih veya ad olmalı.")
    if "baslik" in yuva and not (baslik or alt_baslik):
        raise ValueError(f"'{sablon}' şablonunun başında bir yazı sayfası var (önceki yazı: {yuva['baslik'][0]['baslik'] or yuva['baslik'][0]['metin']}). "
                         "Yeni videonun başına ne yazılacağını kullanıcıya sorup baslik alanına yazın.")
    kl, liste, sayfalar, elle_sira = _oku(kaynak, bilgiler)
    if not sira or (sira == "tarih" and not any(x[2] for x in liste) and sablon):
        sira = "tarih" if any(x.get("tarih") for x in sayfalar) else "ad"
    notlar = []
    if sira == "tarih":
        # Ara sayfa (dosyasız bilgi) aynı yılın fotoğraflarından önce gelir.
        tarihli = [((t, 1, i), p, e, t) for i, (p, e, t, _) in enumerate(liste) if t]
        for i, x in enumerate(sayfalar):
            t = _coz(x.get("tarih"))
            if not t:
                raise ValueError("Tarih sırasında ara sayfaya da tarih verin: " + str(x.get("baslik") or x.get("metin")))
            tarihli.append(((t, 0, i), None, x, t))
        tarihsiz = [(None, p, e, None) for p, e, t, _ in liste if not t]
        dizi = sorted(tarihli, key=lambda x: x[0]) + tarihsiz
        if tarihsiz:
            notlar.append(f"Tarihi bilinmeyen {len(tarihsiz)} dosya sıraya sokulmadı, sona kondu: " + ", ".join(x[1].name for x in tarihsiz[:10]) + (" ..." if len(tarihsiz) > 10 else ""))
        sayim: dict[str, int] = {}
        for _, _, t, nereden in liste:
            if t:
                sayim[nereden] = sayim.get(nereden, 0) + 1
        if sayim:
            notlar.append("Tarihler: " + "; ".join(f"{n} dosya, {k}" for k, n in sayim.items()) + ".")
    elif sira in ("ad", "verilen", "rastgele"):
        dizi = [(None, p, e, t) for p, e, t, _ in liste]
        if sira == "verilen":
            dizi.sort(key=lambda x: elle_sira.index(x[1].name) if x[1].name in elle_sira else len(elle_sira))
        elif sira == "rastgele":
            random.shuffle(dizi)
        if sayfalar:
            notlar.append(f"{len(sayfalar)} ara sayfa yalnız tarih sırasında yerleştirilebilir, eklenmedi.")
    else:
        raise ValueError("sira: ad, tarih, verilen veya rastgele olmalı.")
    genel = {k: v for k, v in (("gecis", gecis), ("gecis_sn", gecis_sn), ("filtre", filtre)) if v}
    sayac = {"foto": 0, "sayfa": 0}

    def kalip(tur: str) -> dict:
        """Şablondaki sıradaki yuvanın düzeni; fotoğraf çoksa yuvalar baştan yinelenir. Çağrıda verilen genel ayar şablonu geçer."""
        y = yuva.get(tur)
        if not y:
            return {}
        n = sayac.get(tur, 0)
        sayac[tur] = n + 1
        y = y[n % len(y)]
        a = {k: v for k, v in y.items() if k not in ("tur", "sure", "baslik", "metin", "gecis_yazisi") and v is not None and k not in genel and k not in (yazi_ayari or {})}
        if gecis_yazilari is None and y.get("gecis_yazisi") and n < len(yuva[tur]):
            a["gecis_yazisi"] = y["gecis_yazisi"]
        return a | {"_hedef_sn": y["sure"]}

    slaytlar = [{**kalip("baslik"), "baslik": baslik, "metin": alt_baslik}] if baslik or alt_baslik else []
    for _, p, e, t in dizi:
        s = kalip("foto" if p else "sayfa")
        s |= {k: e[k] for k in ("baslik", "metin", "sure", "gecis", "gecis_sn", "gecis_yazisi", "filtre", "arkaplan", "hareket", "kaynak", *YAZI_ALANLARI) if e.get(k) not in (None, "")}
        if p:
            s["dosya"] = str(p)
            if not (s.get("baslik") or s.get("metin")) and etiket != "yok":
                s["metin"] = _yaz(t) if etiket == "tarih" and t else re.sub(r"[_-]+", " ", p.stem) if etiket == "ad" else ""
            if p.suffix.lower() in VIDEO:
                if s.get("_hedef_sn") and not s.get("sure"):
                    s["sure"] = s["_hedef_sn"]  # şablonda klip, yerine geçtiği fotoğraf kadar sürer
            elif foto_sn and not s.get("sure"):
                s["_hedef_sn"] = float(foto_sn)
        slaytlar.append(s)
    if not kapanis and "kapanis" in yuva:
        k = yuva["kapanis"][0]
        slaytlar.append({**kalip("kapanis"), "baslik": k["baslik"], "metin": k["metin"]})
        notlar.append(f"Kapanış yazısı şablondan alındı: {k['baslik'] or k['metin']}")
    elif kapanis:
        slaytlar.append({**kalip("kapanis"), "baslik": kapanis})
    if sablon:
        if y := [s["gecis_yazisi"] for s in slaytlar if s.get("gecis_yazisi")] if gecis_yazilari is None else []:
            notlar.append("Geçiş yazıları şablondan alındı: " + " | ".join(y))
        if not muzik and o.get("muzik"):
            if Path(o["muzik"]).exists():
                muzik = o["muzik"]
                notlar.append(f"Müzik şablondan alındı: {Path(muzik).name}")
            else:
                notlar.append(f"Şablondaki müzik dosyası bulunamadı, video müziksiz: {Path(o['muzik']).name}")
        toplam = toplam or (o.get("toplam", "") if muzik else "")
    if muzik.strip().lower() == "yok":
        muzik = ""
    if muzige_uy is None:
        muzige_uy = o.get("muzige_uy", True)
    out = slayt_video(slaytlar, stil=stil or o.get("stil") or "aile", oran=oran or o.get("oran") or "16:9", cozunurluk=o.get("cozunurluk", 1080), fps=o.get("fps", 30),
                      gecis=gecis or "stil", gecis_sn=gecis_sn or o.get("gecis_sn", 0), gecis_yazilari=gecis_yazilari, yazi_ayari={**o.get("yazi_ayari", {}), **(yazi_ayari or {})},
                      filtre=filtre or o.get("filtre", ""), muzik=muzik, muzik_duzeyi=o.get("muzik_duzeyi", 0), muzige_uy=muzige_uy, toplam=toplam, cikti=cikti,
                      dosya_adi=dosya_adi or f"{kl.name}-video", _ek={"etiket": etiket, "sira": sira})
    return "\n".join([out, *notlar])


# ------------------------------------------------------------------ video şablonu
def _sablon_klasoru() -> Path:
    return calisma_klasoru() / "video-sablonlari"


def _sablon_yolu(ad: str) -> Path:
    ad = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", str(ad)).strip(" .")[:60]
    if not ad:
        raise ValueError("Şablona bir ad verin.")
    return _sablon_klasoru() / f"{ad}.json"


def _sablon_oku(ad: str) -> dict:
    f = _sablon_yolu(re.sub(r"\.json$", "", Path(str(ad).replace("\\", "/")).name))
    if not f.exists():
        var = [x.stem for x in sorted(_sablon_klasoru().glob("*.json"))] if _sablon_klasoru().exists() else []
        raise ValueError(f"'{ad}' adlı video şablonu yok." + (f" Olanlar: {', '.join(var)}" if var else " Henüz kayıtlı şablon yok."))
    d = json.loads(f.read_text(encoding="utf-8"))
    if d.get("tur") != "evren-video-sablonu" or not d.get("yuvalar"):
        raise ValueError(f"{f.name} bir video şablonu değil.")
    return d


def _ozet(d: dict) -> str:
    o, y = d["ortak"], d["yuvalar"]
    n = {t: sum(1 for x in y if x["tur"] == t) for t in ("baslik", "foto", "sayfa", "kapanis")}
    return (f"stil {o['stil']}, {o['oran']}, {n['foto']} görsel yeri" + (", başta yazı" if n["baslik"] else "") + (", sonda yazı" if n["kapanis"] else "")
            + (f", {sum(1 for x in y if x.get('gecis_yazisi'))} geçiş yazısı" if any(x.get("gecis_yazisi") for x in y) else "")
            + (f", müzik: {Path(o['muzik']).name}" if o.get("muzik") else ", müziksiz"))


def video_sablonu(islem: str, ad: str = "", video: str = "") -> str:
    """Üretilmiş slayt videosunun düzenini şablon olarak kaydeder veya kayıtlı şablonları listeler."""
    if islem == "listele":
        out = []
        for f in sorted(_sablon_klasoru().glob("*.json")) if _sablon_klasoru().exists() else []:
            try:
                out.append(f"{f.stem}: {_ozet(_sablon_oku(f.stem))}")
            except (ValueError, KeyError):
                continue
        return "\n".join(out) or "Kayıtlı video şablonu yok."
    if islem != "kaydet":
        raise ValueError("islem: kaydet veya listele olmalı.")
    f = cikti_klasoru() / ".evren-video" / "tarifler.json"
    t = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    if not t:
        raise ValueError("Bu projede henüz klasor_video veya slayt_video ile yapılmış video yok. Şablon, bu araçlarla yapılan videodan çıkarılır.")
    v = Path(video.replace("\\", "/")).name if video else list(t)[-1]
    v = next((k for k in (v, f"{v}.mp4") if k in t), v)
    if v not in t:
        raise ValueError(f"{v} için kayıtlı düzen yok. Şablon yalnız bu eklentinin yaptığı videolardan çıkar: {', '.join(list(t)[-8:])}")
    d = {"tur": "evren-video-sablonu", "surum": 1, "video": v, **t[v]}
    if not any(y["tur"] == "foto" for y in d["yuvalar"]):
        raise ValueError(f"{v} içinde görsel yok, şablon yapılamaz.")
    hedef = _sablon_yolu(ad or Path(v).stem)
    if hedef.exists():
        raise ValueError(f"'{hedef.stem}' adlı şablon zaten var. Başka bir ad verin.")
    hedef.parent.mkdir(exist_ok=True)
    hedef.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    return f"Şablon kaydedildi: {hedef.stem} ({_ozet(d)}). Fotoğraflar ve resim altı yazıları şablona girmez. Kullanmak için klasor_video kaynak=yeni klasör, sablon={hedef.stem}."
