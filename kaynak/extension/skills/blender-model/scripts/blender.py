"""Tariften Blender modeli: insan üretir, modelin yazdığı Blender kodunu çalıştırır, var olan .blend dosyasını değiştirir."""
from __future__ import annotations

import ast
import difflib
import glob
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

from evren_sdk import ayar, cikti_klasoru, girdi_yolu

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adlar  # noqa: E402

BURASI = Path(__file__).resolve().parent
WIN = os.name == "nt"
KURULUM = """Blender bu bilgisayarda bulunamadı. Ücretsizdir, bir kez kurulur:

@@YOL@@

En az 4.0 sürümü gerekir. Kurulumdan sonra başka ayar gerekmez. Taşınabilir (.zip) sürümde
Ayarlar > Skill'ler > Blender modeli > Blender yolu alanına klasörünü yazın.""".replace("@@YOL@@", """1. Yol (Windows 10/11): Terminalde `winget install -e --id BlenderFoundation.Blender`
2. Yol: https://www.blender.org/download/ adresinden Windows kurulum dosyasını indirip çalıştırın.""" if WIN else """1. Yol: https://www.blender.org/download/ adresinden Mac sürümünü indirip Uygulamalar klasörüne sürükleyin.
2. Yol (Homebrew kuruluysa): Terminalde `brew install --cask blender`""" if sys.platform == "darwin" else """1. Yol: Terminalde `sudo snap install blender --classic`
2. Yol: https://www.blender.org/download/ adresinden Linux sürümünü indirin.""")

VARSAYILAN = {"ad": "İnsan", "cinsiyet": "erkek", "yas": 30, "boy_cm": None, "kilo": "normal", "kas": "normal", "hareket": "yuru", "hiz": None,
              "ust": "tisort", "alt": "pantolon", "sac": "kisa", "ust_renk": "#2f6f8f", "alt_renk": "#2b3140", "ayakkabi_renk": "#3a3a3c",
              "sac_rengi": "#2a1b12", "ten": "#c98d6b", "goz": "#5b3a1e", "sure": 4}
SECENEK = {"cinsiyet": ("erkek", "kadin"), "kilo": ("zayif", "normal", "kilolu", "cok_kilolu"), "kas": ("az", "normal", "kasli"),
           "hareket": ("yuru", "kos", "dur"), "ust": ("tisort", "uzun_kollu", "kolsuz"), "alt": ("pantolon", "sort", "etek"),
           "sac": ("kisa", "uzun", "topuz", "kel")}


# ------------------------------------------------------------------ Blender'ı bulma
def _surum(p) -> tuple:
    m = re.search(r"blender[ _-]?v?(\d+(?:\.\d+)+)", str(p), re.I)
    return tuple(int(x) for x in m[1].split(".")) if m else (0,)


def _klasorden(p: Path) -> Path | None:
    ad = "blender.exe" if WIN else "blender"
    if p.is_file():
        return p if p.name.lower() == ad else _klasorden(p.parent)
    for alt in (".", "Contents/MacOS"):
        for a in (ad, "Blender"):
            if (p / alt / a).is_file():
                return (p / alt / a).resolve()
    for d in sorted((d for d in p.glob("[Bb]lender*") if d.is_dir()), key=_surum, reverse=True) if p.is_dir() else []:
        if y := _klasorden(d):
            return y
    return None


def blender_bul() -> list[str] | None:
    """Blender'ı başlatan komut; kurulu değilse ve bpy paketi varsa onu kullanır."""
    elle = str(ayar("BLENDER_YOLU", "")).strip().strip('"')
    son = ["-b", "--factory-startup", "--disable-autoexec", "--python"]
    if elle:
        y = _klasorden(Path(elle).expanduser())
        if not y:
            raise RuntimeError(f"Blender yolu ayarındaki yerde Blender bulunamadı: {elle}")
        return [str(y), *son]
    aday = []
    if WIN:
        for k in ("ProgramFiles", "ProgramW6432", "LOCALAPPDATA", "ProgramFiles(x86)"):
            if v := os.environ.get(k):
                aday += [Path(v) / "Blender Foundation", Path(v) / "Programs" / "Blender Foundation"]
                aday += [Path(x) for x in glob.glob(os.path.join(glob.escape(v), "Blender*"))]
        aday += [Path(os.environ.get("ProgramFiles(x86)", "")) / "Steam/steamapps/common/Blender"]
    else:
        aday += [Path("/Applications/Blender.app"), *map(Path, glob.glob("/opt/blender*"))]
    bulunan = [y for a in aday if a.exists() and (y := _klasorden(a))]
    if bulunan:
        return [str(max(bulunan, key=lambda y: _surum(y.parent))), *son]
    if y := shutil.which("blender"):
        return [y, *son]
    if WIN and (y := shutil.which("blender-launcher")):          # Microsoft Store sürümü
        return [y, *son]
    if importlib.util.find_spec("bpy"):
        return [sys.executable]
    return None


def _kos(is_: dict, sure: int) -> dict:
    komut = blender_bul()
    if not komut:
        raise RuntimeError(KURULUM)
    e = {k: v for k, v in os.environ.items() if k.upper() not in ("PYTHONHOME", "PYTHONPATH", "PYTHONSTARTUP")}
    e["PYTHONUTF8"] = "1"
    if len(komut) == 1:
        e["PYTHONPATH"] = str(Path(importlib.util.find_spec("bpy").origin).parents[1])
    with tempfile.TemporaryDirectory(prefix="evren-blender-") as g:
        dosya, sonuc, gunluk = Path(g) / "is.json", Path(g) / "sonuc.json", Path(g) / "gunluk.txt"
        dosya.write_text(json.dumps({**is_, "sonuc": str(sonuc)}, ensure_ascii=False), encoding="utf-8")
        with open(gunluk, "wb") as k:
            p = subprocess.Popen([*komut, str(BURASI / "calistir.py"), "--", str(dosya)], cwd=g, stdin=subprocess.DEVNULL, stdout=k,
                                 stderr=subprocess.STDOUT, env=e, creationflags=0x08000000 if WIN else 0)
            try:
                p.wait(sure)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
                raise RuntimeError(f"Blender {sure} saniyede bitiremedi. Videosuz deneyin veya süre sınırını skill ayarından artırın.") from None
        if sonuc.exists():
            return json.loads(sonuc.read_text(encoding="utf-8"))
        son = "\n".join(gunluk.read_text(encoding="utf-8", errors="replace").splitlines()[-12:])
        raise RuntimeError(f"Blender beklenmedik biçimde kapandı (kod {p.returncode}). Son satırlar:\n{son}")


def blender_durumu() -> str:
    """Blender kurulu mu, hangi sürüm; kurulu değilse nasıl kurulacağını anlatır."""
    k = blender_bul()
    if not k:
        return KURULUM
    if len(k) == 1:
        return "Blender programı kurulu değil, Python paketi (bpy) kullanılacak. Modeli elle düzenlemek için Blender'ı da kurun.\n\n" + KURULUM.split("\n\n", 1)[1]
    try:
        r = subprocess.run([k[0], "--version"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
                           stdin=subprocess.DEVNULL, creationflags=0x08000000 if WIN else 0)
        s = next((x for x in r.stdout.splitlines() if x.startswith("Blender")), "sürümü okunamadı")
    except subprocess.TimeoutExpired:
        s = "sürümü okunamadı"
    if (m := re.search(r"Blender (\d+)", s)) and int(m[1]) < 4:
        return f"{s} çok eski, en az 4.0 gerekir.\n{k[0]}"
    return f"Blender hazır: {s}\n{k[0]}"


# ------------------------------------------------------------------ ortak
def _temiz(s: str) -> str:
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", str(s or "")).strip(" .")[:60] or "Model"


def _klasor(ad: str) -> Path:
    kok, n = cikti_klasoru(), 2
    k = kok / ad
    while k.exists():
        k, n = kok / f"{ad}-{n}", n + 1
    k.mkdir(parents=True)
    return k


def _genel(video: bool) -> dict:
    m = str(ayar("CIZIM_MOTORU", "CYCLES")).strip().upper()
    return {"motor": "EEVEE" if "EEVEE" in m else "GPU" if "GPU" in m else "CYCLES", "butce": min(300, _sure() * 0.6), "video": bool(video)}


def _sure() -> int:
    try:
        return min(1700, max(120, int(float(ayar("SURE_SINIRI", "900")))))
    except ValueError:
        return 900


def _nesneler(l: list) -> str:
    out = []
    for o in l:
        if o["tur"] in ("LIGHT", "CAMERA", "EMPTY") or o["ad"] == "Zemin":
            continue
        s = f"- {o['ad']} ({o['tur'].lower()}, {' x '.join(f'{x:g}' for x in o['boyut'])} m"
        s += f", {o['yuz']} yüz" if "yuz" in o else ""
        s += f", malzeme: {', '.join(o['malzeme'])}" if o.get("malzeme") else ""
        s += f", animasyon: {o['animasyon'][0]}-{o['animasyon'][1]}. kare" if "animasyon" in o else ""
        out.append(s + ")" + (f"\n  kemikler: {', '.join(o['kemik'])}" if "kemik" in o else ""))
    return "\n".join(out[:60]) + (f"\n… {len(out) - 60} nesne daha" if len(out) > 60 else "")


def _bitir(s: dict, k: Path, ad: str, ek: str = "") -> str:
    if not s["ok"]:
        for d in k.glob("*"):
            if d.suffix != ".py":
                d.unlink()
        if not any(k.iterdir()):
            k.rmdir()
        raise RuntimeError(f"Blender {s['surum']} hatası: {s['hata']}")
    r = [f"Hazır: {k}", "Dosyalar: " + ", ".join(s["dosyalar"]), f"Blender {s['surum']}"]
    if ek:
        r.append(ek)
    r += [f"Uyarı: {u}" for u in s["uyari"]]
    return "\n".join(r) + "\n\nNesneler:\n" + _nesneler(s["nesneler"])


# ------------------------------------------------------------------ insan
def _dogrula(p: dict) -> None:
    for k, s in SECENEK.items():
        p[k] = str(p[k]).lower().replace("ı", "i").replace("ş", "s").replace("ç", "c").replace("ö", "o").replace("ü", "u").replace("ğ", "g")
        if p[k] not in s:
            raise ValueError(f"{k} şunlardan biri olmalı: {', '.join(s)}")
    for k in p:
        if k in ("ust_renk", "alt_renk", "ayakkabi_renk", "sac_rengi", "ten", "goz"):
            if not re.fullmatch(r"#?[0-9a-fA-F]{6}", str(p[k])):
                raise ValueError(f"{k} '#rrggbb' biçiminde olmalı, gelen: {p[k]}")
    for k, a, b in (("yas", 3, 90), ("boy_cm", 80, 230), ("hiz", 0.3, 2.4 if p["hareket"] == "yuru" else 8), ("sure", 1, 20)):
        if p[k] is not None and not a <= float(p[k]) <= b:
            raise ValueError(f"{k} {a} ile {b} arasında olmalı, gelen: {p[k]}")


def _ic(p: dict) -> dict:
    return {**p, "erkeklik": 1.0 if p["cinsiyet"] == "erkek" else 0.0, "kas": {"az": 0.25, "normal": 0.52, "kasli": 0.9}[p["kas"]],
            "kilo": {"zayif": 0.2, "normal": 0.47, "kilolu": 0.78, "cok_kilolu": 1.0}[p["kilo"]]}


def insan_modelle(ad: str = "", cinsiyet: str = "", yas: float = 0, boy_cm: float = 0, kilo: str = "", kas: str = "", hareket: str = "",
                  hiz: float = 0, ust: str = "", alt: str = "", sac: str = "", ust_renk: str = "", alt_renk: str = "", ayakkabi_renk: str = "",
                  sac_rengi: str = "", ten: str = "", goz: str = "", sure: float = 0, video: bool = True, dosya: str = "") -> str:
    """Giyimli, iskeletli, yürüyen insan. dosya verilirse o insanın ayarlarından başlar, yalnızca verilenleri değiştirir."""
    verilen = {k: v for k, v in locals().items() if k in VARSAYILAN and v not in ("", 0, None)}
    p = dict(VARSAYILAN)
    if dosya:
        y = girdi_yolu(dosya)
        y = y if y.suffix == ".json" else y.with_suffix(".json")
        if not y.exists():
            raise ValueError("Bu modelin ayar dosyası (.json) yanında yok. Elle düzenlenmiş veya başka .blend dosyasını model_hazirla ile değiştirin.")
        p.update({k: v for k, v in json.loads(y.read_text(encoding="utf-8")).items() if k in p})
    if "cinsiyet" in verilen and verilen["cinsiyet"] == "kadin" and "sac" not in verilen and not dosya:
        p["sac"] = "uzun"
    p.update(verilen)
    _dogrula(p)
    p["ad"] = ad = _temiz(p["ad"])
    k = _klasor(ad)
    ic = _ic(p)
    try:
        s = _kos({"is": "insan", "insan": ic, "ad": ad, "klasor": str(k), **_genel(video)}, _sure())
    except RuntimeError:
        if not any(k.iterdir()):
            k.rmdir()
        raise
    b = s.get("bilgi", {})
    ek = f"Boy {b.get('boy_cm')} cm" + ("" if p["hareket"] == "dur" else f", hız {b.get('hiz_m_s')} m/sn, adım {b.get('adim_uzunlugu_m')} m") + \
        f", döngü {b.get('dongu_kare')} kare"
    r = _bitir(s, k, ad, ek)
    (k / f"{ad}.json").write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
    bos = [x for x in ("cinsiyet", "yas", "boy_cm", "hareket", "ust", "alt", "sac") if x not in verilen] if not dosya else []
    return r + (f"\n\nSöylenmediği için varsayılan alınanlar: {', '.join(bos)}" if bos else "")


# ------------------------------------------------------------------ çok kişili sahne
MEKAN = ("koy_kahvesi", "bos")
HAREKET = ("otur", "dur", "zipla", "alkisla", "el_salla", "yuru", "kos")
# Söylenmeyen özellikler kişiden kişiye değişsin diye sırayla kullanılır
CESIT = [{"yas": 34, "ust_renk": "#b5473c", "alt_renk": "#2b3140", "sac_rengi": "#1d130d", "biyik": True},
         {"yas": 66, "ust_renk": "#d8d3c4", "alt_renk": "#4a4238", "sac_rengi": "#b9b6b0", "biyik": True, "kilo": "kilolu", "sapka": "kasket", "yelek": True, "cay": True},
         {"yas": 50, "ust_renk": "#5f7a94", "alt_renk": "#33302c", "sac_rengi": "#4a4038", "yelek": True, "yelek_renk": "#4d3b2a"},
         {"yas": 72, "ust_renk": "#7d8a5a", "alt_renk": "#3a3a40", "sac_rengi": "#d0cdc8", "kilo": "zayif", "sapka": "kasket", "sapka_renk": "#3c3f45", "cay": True},
         {"yas": 27, "ust_renk": "#c08a3e", "alt_renk": "#2f3a34", "sac_rengi": "#2a1b12"},
         {"yas": 43, "ust_renk": "#54506e", "alt_renk": "#3d352e", "sac_rengi": "#2a1b12", "biyik": True}]
EK = {"sapka": "", "sapka_renk": "", "biyik": False, "yelek": False, "yelek_renk": "", "cay": False, "konum": None, "yon": 0, "hareketler": None}


def _dogru(v) -> bool:
    return v.strip().lower() in ("1", "true", "evet", "yes") if isinstance(v, str) else bool(v)


def sahne_kur(kisiler: list | None = None, mekan: str = "", ad: str = "", sure: float = 0, video: bool = True, tepki: bool = True, dosya: str = "") -> str:
    """Birden çok kişinin aynı mekânda ayrı ayrı hareket ettiği sahne. dosya verilirse aynı addaki kişilerin yalnızca verilen değerleri değişir."""
    kisiler = json.loads(kisiler) if isinstance(kisiler, str) else list(kisiler or [])
    onceki = {}
    if dosya:
        y = girdi_yolu(dosya)
        y = y if y.suffix == ".json" else y.with_suffix(".json")
        onceki = json.loads(y.read_text(encoding="utf-8")) if y.exists() else {}
        if "kisiler" not in onceki:
            raise ValueError("Bu dosyanın yanında sahne ayarı (.json) yok. .blend dosyasını model_hazirla ile değiştirin.")
        eski = {p["ad"]: p for p in onceki["kisiler"]}
        for p in kisiler:
            eski[str(p.get("ad") or "")] = {**eski.get(p.get("ad"), {}), **p}
        kisiler = [p for p in eski.values() if not p.get("cikar")]
    if not 1 <= len(kisiler) <= 8:
        raise ValueError("kisiler 1 ile 8 kişi arasında olmalı.")
    mekan = mekan or onceki.get("mekan") or "bos"
    if mekan not in MEKAN:
        raise ValueError(f"mekan şunlardan biri olmalı: {', '.join(MEKAN)}. Başka yer için mekan='bos' ile üretip eşyaları model_hazirla ile ekleyin.")
    sure = float(sure or onceki.get("sure") or 6)
    if not 1 <= sure <= 20:
        raise ValueError("sure 1 ile 20 saniye arasında olmalı.")
    tam, saklanan, adlar = [], [], set()
    for i, v in enumerate(kisiler):
        if not isinstance(v, dict):
            raise ValueError("Her kişi bir nesne olmalı, ör. {\"ad\": \"Ali\", \"hareketler\": [{\"saniye\": 0, \"hareket\": \"otur\"}]}")
        if bil := [k for k in v if k not in VARSAYILAN and k not in EK]:
            raise ValueError(f"Bilinmeyen kişi alanı: {', '.join(bil)}")
        v = {k: x for k, x in v.items() if x not in ("", None)}
        c = dict(CESIT[i % len(CESIT)])
        if v.get("cinsiyet") == "kadin":
            c = {k: x for k, x in c.items() if k.endswith("renk") or k in ("yas", "cay")} | {"sac": "topuz" if i % 2 else "uzun", "boy_cm": 163}
        if float(v.get("yas") or 30) < 18:
            c = {k: x for k, x in c.items() if k in ("ust_renk", "alt_renk")}
            if v.get("cinsiyet") == "kadin":
                c["sac"] = "uzun"
        elif mekan != "koy_kahvesi":
            c = {k: x for k, x in c.items() if k not in ("sapka", "yelek", "cay")}
        if float(v.get("yas") or 30) >= 18 and v.get("cinsiyet") != "kadin":
            c.setdefault("boy_cm", (175, 172, 178, 168)[i % 4])
        c.setdefault("ust", "uzun_kollu")
        if v.get("ayakkabi_renk") is None:
            c["ayakkabi_renk"] = "#2b2420"
        p = {**VARSAYILAN, **EK, **c, **v}
        p["ad"] = _temiz(v.get("ad") or f"Kişi {i + 1}")[:24]
        if p["ad"] in adlar:
            raise ValueError(f"Kişi adları farklı olmalı: {p['ad']}")
        adlar.add(p["ad"])
        h = p["hareketler"] or [{"saniye": 0, "hareket": "otur" if mekan == "koy_kahvesi" else "dur"}]
        akis = sorted((float(x.get("saniye") or 0), str(x.get("hareket"))) for x in ([{"hareket": h}] if isinstance(h, str) else h))
        if kotu := [x for _, x in akis if x not in HAREKET]:
            raise ValueError(f"{p['ad']}: bilinmeyen hareket {kotu[0]}. Olanlar: {', '.join(HAREKET)}")
        if any(x in ("yuru", "kos") for _, x in akis) and len(akis) > 1:
            raise ValueError(f"{p['ad']}: yuru ve kos baştan sona sürer, başka harekete bağlanamaz.")
        if akis[0][0] > 0 or akis[0][1] not in ("otur", "dur", "zipla", "yuru", "kos"):
            akis.insert(0, (0.0, "otur" if mekan == "koy_kahvesi" else "dur"))
        if akis[-1][0] >= sure:
            raise ValueError(f"{p['ad']}: {akis[-1][1]} hareketi sahne bittikten sonra başlıyor ({akis[-1][0]} sn).")
        p["hareket"] = akis[0][1] if akis[0][1] in ("yuru", "kos") else "dur"
        p["sure"] = sure
        for k in ("biyik", "yelek", "cay"):
            p[k] = _dogru(p[k])
        if p["sapka"] not in ("", "yok", "kasket"):
            raise ValueError("sapka: kasket veya yok")
        for k in ("sapka_renk", "yelek_renk"):
            if p[k] and not re.fullmatch(r"#?[0-9a-fA-F]{6}", str(p[k])):
                raise ValueError(f"{k} '#rrggbb' biçiminde olmalı, gelen: {p[k]}")
        if p["konum"] is not None and not (isinstance(p["konum"], (list, tuple)) and len(p["konum"]) == 2):
            raise ValueError("konum [x, y] biçiminde, metre olmalı.")
        _dogrula(p)
        tam.append({**_ic(p), "akis": akis})
        saklanan.append({**{k: x for k, x in p.items() if k not in ("sure", "hareket")}, "hareketler": [{"saniye": a, "hareket": x} for a, x in akis]})
    ad = _temiz(ad or onceki.get("ad") or ("Köy kahvesi" if mekan == "koy_kahvesi" else "Sahne"))
    k = _klasor(ad)
    genel = _genel(video)
    genel["butce"] = _sure() * 0.7                          # kalabalık sahne daha yavaş çizilir
    try:
        s = _kos({"is": "sahne", "sahne": {"kisiler": tam, "mekan": mekan, "sure": sure, "tepki": bool(tepki)}, "ad": ad, "klasor": str(k), **genel}, _sure())
    except RuntimeError:
        if not any(k.iterdir()):
            k.rmdir()
        raise
    ek = f"{len(tam)} kişi, {sure:g} saniye\n" + "\n".join(f"- {p['ad']}, {p['yas']} yaş: " + ", ".join(f"{a:g}. sn {x}" for a, x in p["akis"]) for p in tam)
    r = _bitir(s, k, ad, ek)
    (k / f"{ad}.json").write_text(json.dumps({"ad": ad, "mekan": mekan, "sure": sure, "kisiler": saklanan}, ensure_ascii=False, indent=1), encoding="utf-8")
    return r + "\n\nSöylenmeyen yaş, giysi ve aksesuarlar kişiden kişiye farklı seçildi."


# ------------------------------------------------------------------ çizgi film
RENK_SIRA = ("#d8533f", "#3f8fc8", "#4fa05a", "#e0a030", "#8a63b8", "#2f9c95", "#d8709a", "#6a7a90")


def _sec(v, liste, ne: str) -> str:
    v = str(v).strip().lower().translate(str.maketrans("ıışçöüğâî ", "iiscougai_"))
    if v not in liste:
        yakin = difflib.get_close_matches(v, liste, 3, 0.5)
        raise ValueError(f"{ne}: '{v}' yok. " + (f"Bunu mu demek istediniz: {', '.join(yakin)}? " if yakin else "") + f"Olanlar: {', '.join(liste)}")
    return v


def _alan(v, izin: set, ne: str) -> dict:
    if not isinstance(v, dict):
        raise ValueError(f"{ne} bir nesne ({{...}}) olmalı, gelen: {str(v)[:60]}")
    if bil := sorted(set(v) - izin):
        raise ValueError(f"{ne}: bilinmeyen alan {', '.join(bil)}. Olanlar: {', '.join(sorted(izin))}")
    return {k: x for k, x in v.items() if x not in (None, "")}


def _sayi(v: dict, k: str, a: float, b: float, ne: str) -> None:
    if k in v:
        try:
            v[k] = float(v[k])
        except (TypeError, ValueError):
            raise ValueError(f"{ne}: {k} sayı olmalı, gelen: {v[k]}") from None
        if not a <= v[k] <= b:
            raise ValueError(f"{ne}: {k} {a:g} ile {b:g} arasında olmalı, gelen: {v[k]:g}")


def _renk(v: dict, alanlar, ne: str) -> None:
    for k in alanlar:
        if k in v:
            if not re.fullmatch(r"#?[0-9a-fA-F]{6}", str(v[k])):
                raise ValueError(f"{ne}: {k} '#rrggbb' biçiminde olmalı, gelen: {v[k]}")
            v[k] = "#" + str(v[k]).lstrip("#")


def _parcalar(v: dict, ne: str) -> None:
    """Serbest çizim parçaları: Blender açılmadan önce yazım denetimi."""
    if not isinstance(v.get("parcalar"), list) or not v["parcalar"]:
        raise ValueError(f"{ne}: ciz için parcalar listesi gerekir.")
    for i, q in enumerate(v["parcalar"]):
        yer = f"{ne} parça {i + 1}"
        q = v["parcalar"][i] = _alan(q, {"yol", "daire", "dik", "metin", "yer", "punto", "renk", "kalinlik", "kontur", "cizgi", "delikli", "isik", "ad"}, yer)
        _renk(q, ("renk",), yer)
        if not any(k in q for k in ("yol", "daire", "dik", "metin")):
            raise ValueError(f"{yer}: yol, daire, dik veya metin olmalı.")
        for k, n in (("daire", (3, 4)), ("dik", (4, 5)), ("yer", (2,))):
            if k in q and not (isinstance(q[k], list) and len(q[k]) in n and all(isinstance(x, (int, float)) for x in q[k])):
                raise ValueError(f"{yer}: {k} {' veya '.join(map(str, n))} sayıdan oluşmalı.")
        if "yol" in q and not re.fullmatch(r"\s*[mM][mMlLhHvVcCsSqQtTaAzZ0-9eE\s,.+-]*", str(q["yol"])):
            raise ValueError(f"{yer}: yol, M ile başlayan bir SVG yolu olmalı.")


def _nesne_denetle(v, uc: bool, ne: str) -> dict:
    v = _alan(v, adlar.NESNE, ne)
    v["tur"] = _sec(v.get("tur", ""), adlar.ESYA_3B if uc else adlar.ESYA_2B, f"{ne} tur")
    _sayi(v, "boyut", 0.05, 12, ne)
    for k, a, b in (("x", -2.5, 2.5), ("y", -14, 14), ("derinlik", -2, 12), ("yukseklik", -1, 5), ("saniye", 0, 120), ("bitis", 0, 120), ("en", 0.2, 30), ("punto", 0.1, 5)):
        _sayi(v, k, a, b, ne)
    _renk(v, [k for k in ("renk", "cati", "kapi", "yazi_renk", "tabela_renk") if k in v], ne)
    if v["tur"] == "ciz":
        _parcalar(v, ne)
    if "simge" in v:
        v["simge"] = _sec(v["simge"], [x for x in adlar.ESYA_2B if x not in ("ciz", "kart")], f"{ne} simge")
    if "hareket" in v:
        v["hareket"] = _sec(v["hareket"], ("sallan", "suz", "don", "nabiz", "titre"), f"{ne} hareket")
    if "giris" in v:
        v["giris"] = _sec(v["giris"], ("yok", "zipla", "sol", "sag", "ust", "alt"), f"{ne} giris")
    if "git" in v:
        v["git"] = _alan(v["git"], {"x", "y", "yukseklik", "saniye", "sure", "yay"}, f"{ne} git")
        for k in list(v["git"]):
            _sayi(v["git"], k, -20, 120, f"{ne} git")
        if v["git"].get("sure") == 0:
            v["git"]["sure"] = 0.1
    return v


def _film_denetle(f: dict) -> dict:
    """Tarifi denetler; Blender'a gidecek tam biçimi döndürür. f değişmez."""
    f = json.loads(json.dumps(f))
    f["tarz"] = _sec(f.get("tarz") or "cizgi", adlar.TARZ, "tarz")
    f["bicim"] = _sec(f.get("bicim") or "dikey", adlar.BICIM, "bicim")
    if f.get("zaman"):
        f["zaman"] = _sec(f["zaman"], adlar.ZAMAN, "zaman")
    kadro = {}
    for i, k in enumerate(f.get("kadro") or []):
        k = _alan(k, adlar.KISI, f"kadro {i + 1}. karakter")
        if not k.get("ad"):
            raise ValueError(f"kadro {i + 1}. karakterin adı yok.")
        kadro[str(k["ad"])] = k
    if not isinstance(f.get("sahneler"), list) or not 1 <= len(f["sahneler"]) <= 15:
        raise ValueError("sahneler 1 ile 15 sahne arasında bir liste olmalı.")
    sira = {a: i for i, a in enumerate(kadro)}
    for n, s in enumerate(f["sahneler"], 1):
        ne = f"{n}. sahne"
        s = f["sahneler"][n - 1] = _alan(s, adlar.SAHNE, ne)
        t = s["tarz"] = _sec(s.get("tarz") or f["tarz"], adlar.TARZ, f"{ne} tarz")
        uc = t == "masal"
        if "mekan" in s:
            s["mekan"] = _sec(s["mekan"], adlar.MEKAN_3B if uc else adlar.MEKAN_2B, f"{ne} mekan")
        for k, l in (("zaman", adlar.ZAMAN), ("hava", adlar.HAVA), ("altyazi_yeri", ("ust", "orta", "alt"))):
            if k in s:
                s[k] = _sec(s[k], l, f"{ne} {k}")
        _sayi(s, "sure", 1, 30, ne)
        _sayi(s, "kapi_x", -1, 1, ne)
        _renk(s, ("renk", "vurgu"), ne)
        if "kamera" in s:
            km = s["kamera"] = _alan({"hareket": s["kamera"]} if isinstance(s["kamera"], str) else s["kamera"], {"hareket", "odak"}, f"{ne} kamera")
            km["hareket"] = _sec(km.get("hareket") or "yavas", adlar.KAMERA, f"{ne} kamera")
        ad_ = set()
        ks = s["karakterler"] = [({"ad": k} if isinstance(k, str) else k) for k in s.get("karakterler") or []]
        if len(ks) > 6:
            raise ValueError(f"{ne}: en çok 6 karakter olabilir.")
        for i, k in enumerate(ks):
            k = _alan(k, adlar.ROL, f"{ne} {i + 1}. karakter")
            a = str(k.get("ad") or f"Karakter {i + 1}")
            yr = f"{ne}, {a}"
            if a in ad_:
                raise ValueError(f"{ne}: {a} iki kez yazılmış.")
            ad_.add(a)
            k = ks[i] = {**kadro.get(a, {}), **k, "ad": a}
            sira.setdefault(a, len(sira))
            k["tur"] = _sec(k.get("tur") or ("karga" if uc else "insan"), adlar.TUR_3B if uc else adlar.TUR_2B, f"{yr} tur" + (" (masal tarzında yalnız hayvan olur)" if uc else ""))
            for q, l in (("sapka", adlar.SAPKA), ("sac", adlar.SAC), ("kiyafet", adlar.KIYAFET), ("yas", adlar.YAS), ("duygu", adlar.DUYGU), ("bakis", ("sol", "sag", "on")), ("cinsiyet", ("erkek", "kadin")),
                         ("kilo", ("zayif", "normal", "kilolu")), ("alt", ("pantolon", "sort", "etek")), ("yuz", ("yuvarlak", "uzun", "genis")), ("burun", ("kucuk", "normal", "buyuk")), ("el", ("L", "R"))):
                if q in k and q != "el":
                    k[q] = _sec(k[q], l, f"{yr} {q}")
            for q in ("biyik", "sakal", "gozluk", "onluk", "canta"):
                if q in k:
                    k[q] = _dogru(k[q])
            _renk(k, adlar.RENKLER, yr)
            if not uc and k["tur"] == "insan" or (not uc and k["tur"] in adlar.TUR_2B[:14] and k.get("kiyafet", "ciplak") != "ciplak"):
                k.setdefault("ust_renk", RENK_SIRA[sira[a] % len(RENK_SIRA)])
            if not uc and k["tur"] in adlar.TUR_2B[1:14]:
                k.setdefault("kiyafet", "ciplak")
                if k["kiyafet"] == "ciplak":
                    k.setdefault("alt_renk", {"kedi": "#e8933f", "kopek": "#b9814e", "tilki": "#e2672a", "ayi": "#8a5a38", "tavsan": "#cfc6bd", "koyun": "#f4efe6", "inek": "#f6f1ea", "esek": "#9a938d",
                                                  "porsuk": "#6e6a6a", "fare": "#a9a3a5", "aslan": "#e3a94a", "domuz": "#f2a5a5", "kurt": "#7f8793"}[k["tur"]])
            if len(ks) > 1 and "x" not in k:
                k["x"] = round(-0.5 + i / (len(ks) - 1), 2)
            for q, l, h in (("x", -2.5, 2.5), ("y", -14, 10), ("derinlik", -1.5, 8), ("yukseklik", -1, 5), ("boyut", 0.1, 5)):
                _sayi(k, q, l, h, yr)
            if "elde" in k:
                k["elde"] = _nesne_denetle({"tur": k["elde"]} if isinstance(k["elde"], str) else k["elde"], uc, f"{yr} elde")
            hs = k.get("hareketler") or []
            hs = k["hareketler"] = [({"ne": h} if isinstance(h, str) else h) for h in ([hs] if isinstance(hs, (str, dict)) else hs)]
            for j, h in enumerate(hs):
                h = hs[j] = _alan(h, adlar.OLAY, f"{yr} hareket")
                h["ne"] = _sec(h.get("ne", ""), adlar.HAREKET, f"{yr} hareket")
                for q, l, b in (("saniye", 0, 60), ("sure", 0.1, 60), ("x", -3, 3), ("guc", 0.1, 3)):
                    _sayi(h, q, l, b, f"{yr} {h['ne']}")
                for q, l in (("duygu", adlar.DUYGU), ("bakis", ("sol", "sag", "on"))):
                    if q in h:
                        h[q] = _sec(h[q], l, f"{yr} {q}")
        s["nesneler"] = [_nesne_denetle({"tur": o} if isinstance(o, str) else o, uc, f"{ne} {i + 1}. nesne") for i, o in enumerate(s.get("nesneler") or [])]
        mt_ = s.get("metin") or []
        s["metin"] = []
        for m in [mt_] if isinstance(mt_, (str, dict)) else mt_:
            m = _alan({"soz": m} if isinstance(m, str) else m, adlar.SOZ, f"{ne} metin")
            m["soz"] = " ".join(str(m.get("soz") or "").split())
            if not m["soz"]:
                raise ValueError(f"{ne}: metinde soz boş.")
            if len(m["soz"]) > 400:
                raise ValueError(f"{ne}: bir söz en çok 400 harf olabilir, bölün.")
            if m.get("kim") and m["kim"] not in ad_:
                raise ValueError(f"{ne}: konuşan {m['kim']} sahnedeki karakterlerde yok. Anlatıcı için kim boş kalsın.")
            _sayi(m, "saniye", 0, 60, f"{ne} metin")
            s["metin"].append(m)
        if not (s["karakterler"] or s["nesneler"] or s["metin"] or s.get("mekan")):
            raise ValueError(f"{ne} boş.")
    return f


def _seslendir(f: dict, g: Path, ses: str, anlatici: str) -> str:
    """Sözleri Evren'in konuşma modeliyle seslendirir; olmazsa film sessiz sürer."""
    n = 0
    for i, s in enumerate(f["sahneler"]):
        for j, m in enumerate(s["metin"]):
            yol = g / f"ses-{i + 1:02d}-{j + 1}.wav"
            if m.get("ses_dosyasi"):
                kaynak = girdi_yolu(m["ses_dosyasi"])
                if kaynak.suffix.lower() != ".wav":
                    raise ValueError("ses_dosyasi .wav olmalı.")
                shutil.copyfile(kaynak, yol)
            elif ses is not None:
                try:
                    from evren_sdk import ses_oku
                    yol.write_bytes(ses_oku(m["soz"], ses=m.get("ses") or anlatici or "default", bicim="wav"))
                except Exception as e:  # noqa: BLE001 - ses ektir, film yine üretilir
                    return f"Seslendirme yapılamadı, video sessiz: {str(e)[:200]}"
            else:
                continue
            try:
                with wave.open(str(yol)) as w:
                    m["ses_sure"] = min(60.0, w.getnframes() / w.getframerate())
                    # akıştan yazılan bazı dosyalarda uzunluk alanı doldurulmaz
                    if w.getnframes() > yol.stat().st_size:
                        m["ses_sure"] = (yol.stat().st_size - 44) / (w.getframerate() * w.getnchannels() * w.getsampwidth())
                m["ses"], n = str(yol), n + 1
            except (wave.Error, EOFError) as e:
                m.pop("ses", None)
                return f"Ses dosyası okunamadı, video sessiz: {e}"
    return f"{n} söz seslendirildi." if n else ""


def cizgi_film(sahneler: list | None = None, tarz: str = "", kadro: list | None = None, ad: str = "", bicim: str = "", zaman: str = "", altyazi: bool | None = None, altyazi_yeri: str = "",
               seslendir: bool | None = None, ses: str = "", muzik: str = "", video: bool = True, dosya: str = "", degisiklik: list | None = None) -> str:
    """Tariften sahne sahne çizgi film veya masal animasyonu. dosya verilirse önceki filmin yalnızca verilen yerleri değişir."""
    oku = lambda v: json.loads(v) if isinstance(v, str) and v.strip() else v or None  # noqa: E731
    sahneler, kadro, degisiklik = oku(sahneler), oku(kadro), oku(degisiklik)
    f = {}
    if dosya:
        y = girdi_yolu(dosya)
        y = y if y.suffix == ".json" else y.with_suffix(".json")
        f = json.loads(y.read_text(encoding="utf-8")) if y.exists() else {}
        if "sahneler" not in f:
            raise ValueError("Bu dosyanın yanında film ayarı (.json) yok.")
    if kadro:
        eski = {k.get("ad"): k for k in f.get("kadro") or []}
        for k in kadro:
            eski[k.get("ad")] = {**eski.get(k.get("ad"), {}), **k}
        f["kadro"] = list(eski.values())
    if sahneler:
        f["sahneler"] = sahneler
    for d in degisiklik or []:                           # {"sahne": 2, ...}: yalnız o sahnenin verilen alanları
        d = dict(d)
        i = int(d.pop("sahne", 0))
        if not 1 <= i <= len(f.get("sahneler") or []):
            raise ValueError(f"degisiklik: {i}. sahne yok.")
        f["sahneler"][i - 1] = {**f["sahneler"][i - 1], **d}
    for k, v in (("tarz", tarz), ("bicim", bicim), ("zaman", zaman), ("altyazi_yeri", altyazi_yeri), ("muzik", muzik), ("ses", ses)):
        if v:
            f[k] = v
    for k, v in (("altyazi", altyazi), ("seslendir", seslendir)):
        if v is not None:
            f[k] = _dogru(v)
    if f.get("altyazi_yeri"):
        f["altyazi_yeri"] = _sec(f["altyazi_yeri"], ("ust", "orta", "alt"), "altyazi_yeri")
    f["ad"] = ad = _temiz(ad or f.get("ad") or "Çizgi film")
    tam = _film_denetle(f)
    if f.get("muzik"):
        tam["muzik"] = str(girdi_yolu(f["muzik"]))
    k = _klasor(ad)
    genel = _genel(video)
    genel["butce"] = _sure() * 0.7
    try:
        with tempfile.TemporaryDirectory(prefix="evren-ses-") as g:
            ses_notu = _seslendir(tam, Path(g), "x" if f.get("seslendir") else None, f.get("ses") or "") if video or f.get("seslendir") else ""
            s = _kos({"is": "film", "film": tam, "ad": ad, "klasor": str(k), **genel}, _sure())
    except RuntimeError:
        for d in k.glob("*"):
            d.unlink()
        k.rmdir()
        raise
    if not s["ok"]:
        for d in k.glob("*"):
            d.unlink()
        k.rmdir()
        raise RuntimeError(f"Blender {s['surum']} hatası: {s['hata']}")
    (k / f"{ad}.json").write_text(json.dumps(f, ensure_ascii=False, indent=1), encoding="utf-8")
    b = s.get("bilgi") or {}
    r = [f"Hazır: {k}", "Dosyalar: " + ", ".join(s["dosyalar"]), f"Tarz: {tam['tarz']}, {len(tam['sahneler'])} sahne, {sum(x['sure'] for x in s['sahneler']):.1f} saniye"
         + (f", {b['boy'][0]}x{b['boy'][1]}" if b else "") + f", Blender {s['surum']}"]
    r += [f"- {i}. sahne, {x['sure']} sn: {q.get('mekan') or 'olağan mekân'}; {', '.join(z['ad'] for z in q['karakterler']) or 'karakter yok'}" for i, (x, q) in enumerate(zip(s["sahneler"], tam["sahneler"]), 1)]
    r += [ses_notu] if ses_notu else [] if f.get("seslendir") else ["Video sessizdir; istenirse seslendir=true ile seslendirilir."] if video else []
    return "\n".join(r + [f"Uyarı: {u}" for u in s["uyari"]])


# ------------------------------------------------------------------ serbest model
IZINLI = {"bpy", "bmesh", "math", "mathutils", "random"}
YASAK_AD = {"open", "exec", "eval", "compile", "input", "globals", "locals", "vars", "getattr", "setattr", "delattr", "breakpoint", "help", "exit", "quit"}
YASAK_UYE = {"wm", "script", "text", "texts", "preferences", "extensions", "export_scene", "export_mesh", "export_anim", "import_scene", "import_mesh", "import_anim",
             "import_curve", "utils", "app", "libraries", "driver_add", "driver_namespace", "as_module", "load", "save", "save_render", "save_as", "write", "filepath",
             "filepath_raw", "render_output", "image", "sound", "render", "ffmpeg", "open", "system", "popen", "expression", "register_class", "pack", "unpack", "console", "file"}


def _denetle(kod: str) -> None:
    try:
        agac = ast.parse(kod)
    except SyntaxError as e:
        raise ValueError(f"Kodda yazım hatası, {e.lineno}. satır: {e.msg}: {(e.text or '').strip()}") from None
    for n in ast.walk(agac):
        ad = ""
        if isinstance(n, ast.Import):
            ad = next((a.name for a in n.names if a.name.split(".")[0] not in IZINLI or a.name.startswith("bpy.")), "")
        elif isinstance(n, ast.ImportFrom):
            ad = "" if n.module and n.module.split(".")[0] in IZINLI - {"bpy"} and not n.level else (n.module or ".")
        elif isinstance(n, ast.Name) and (n.id in YASAK_AD or n.id.startswith("__")):
            ad = n.id
        elif isinstance(n, ast.Attribute) and (n.attr in YASAK_UYE or n.attr.startswith("__")):
            ad = n.attr
        if ad:
            raise ValueError(f"{n.lineno}. satır: '{ad}' model kodunda kullanılamaz. Dosya açma, kaydetme, çizim ve dışa aktarmayı skill yapar; "
                             f"yalnızca {', '.join(sorted(IZINLI))} modülleri ve arac kullanılabilir.")


def _ozet(kod: str, kaynak: str) -> str:
    h = hashlib.sha256(kod.encode("utf-8") + b"\0" + kaynak.encode("utf-8"))
    if kaynak:
        h.update(Path(kaynak).read_bytes())
    return h.hexdigest()[:12]


def model_hazirla(kod: str, ad: str = "", dosya: str = "") -> str:
    """Blender kodunu denetleyip kaydeder, çalıştırmaz."""
    kod = kod.replace("\r\n", "\n")
    _denetle(kod)
    kaynak = ""
    if dosya:
        y = girdi_yolu(dosya)
        if y.suffix.lower() != ".blend":
            raise ValueError("dosya bir .blend dosyası olmalı.")
        kaynak = str(y)
        ad = ad or y.stem
    ad = _temiz(ad)
    k = _klasor(ad)
    bas = f"# kaynak: {json.dumps(kaynak, ensure_ascii=False)}\n"
    yol = k / f"{ad}.py"
    yol.write_bytes((bas + kod).encode("utf-8"))
    return (f"Kod hazır, çalıştırılmadı: {yol}\nonay_kodu: {_ozet(bas + kod, kaynak)}\n"
            + (f"Değişecek dosya: {kaynak} (aslı korunur, sonuç yeni dosyaya yazılır)\n" if kaynak else "") + "Şimdi model_calistir çağırın.")


def model_calistir(dosya: str, onay_kodu: str, video: bool = False) -> str:
    """Hazırlanan kodu Blender'da çalıştırır."""
    yol = girdi_yolu(dosya)
    kod = yol.read_bytes().decode("utf-8")
    if cikti_klasoru().resolve() not in yol.parents or yol.suffix != ".py" or not kod.startswith("# kaynak: "):
        raise ValueError("dosya, model_hazirla'nın verdiği .py yolu olmalı.")
    kaynak = json.loads(kod.split("\n", 1)[0][len("# kaynak: "):])
    if _ozet(kod, kaynak) != str(onay_kodu).strip():
        raise ValueError("Kod veya kaynak .blend, hazırlandıktan sonra değişmiş. model_hazirla'yı yeniden çağırın.")
    _denetle(kod)
    s = _kos({"is": "kod", "kod": str(yol), "kaynak": kaynak, "ad": yol.stem, "klasor": str(yol.parent), **_genel(video)}, _sure())
    return _bitir(s, yol.parent, yol.stem, f"Asıl dosya değişmedi: {kaynak}" if kaynak else "")


def sahne_bilgisi(dosya: str) -> str:
    """Bir .blend dosyasındaki nesne, malzeme, kemik ve animasyonları listeler."""
    y = girdi_yolu(dosya)
    if y.suffix.lower() != ".blend":
        raise ValueError("dosya bir .blend dosyası olmalı.")
    s = _kos({"is": "bilgi", "kaynak": str(y)}, 180)
    if not s["ok"]:
        raise RuntimeError(f"Dosya okunamadı (Blender {s['surum']}): {s['hata']}")
    b = s["bilgi"]
    return f"{y.name}: {b['kare'][0]}-{b['kare'][1]}. kare, saniyede {b['fps']}\n\nNesneler:\n" + _nesneler(s["nesneler"])
