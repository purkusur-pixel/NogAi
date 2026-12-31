"""556 hazır Python aracını bulan, kuran ve çalıştıran NogAi araçları."""
from __future__ import annotations

import hashlib
import importlib.metadata as md
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import wave
from pathlib import Path

import evren_sdk
import kos
from evren_sdk import ayar, calisma_klasoru, cikti_klasoru, cikti_yolu, girdi_yolu

SKILL = Path(__file__).resolve().parent.parent
K = {a["ad"]: a for a in json.loads((SKILL / "katalog.json").read_text(encoding="utf-8"))}
WIN = os.name == "nt"
AYARLAR = ("SMTP_KULLANICI", "SMTP_PAROLA", "SMTP_SUNUCU", "TELEGRAM_TOKEN", "TELEGRAM_SOHBET", "DISCORD_WEBHOOK", "KAMERA_ADRES",
           "DOSYA_PAROLA", "GUNLUK_PAROLA", "PDF_PAROLA", "TOTP_GIZLI")
MODEL_ADRES = "https://storage.googleapis.com/mediapipe-models/{0}/{0}{1}/float16/latest/{0}{1}.task"
MODELLER = {"face_landmarker.task": MODEL_ADRES.format("face_landmarker", ""), "hand_landmarker.task": MODEL_ADRES.format("hand_landmarker", ""),
            "pose_landmarker.task": "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/latest/pose_landmarker_lite.task",
            "mobile_sam.pt": "https://raw.githubusercontent.com/ChaoningZhang/MobileSAM/f706ad9c4eb7f219c00d9050e46328518ffb65d2/weights/mobile_sam.pt"}
OZET = {"mobile_sam.pt": "6dbb90523a35330fedd7f1d3dfc66f995213d81b29a5ca8108dbcdd4e37d6c2f"}
PROGRAM = {"Tesseract": ("tesseract", "Yazı okumak için yardimci-modeller skill'inin yazi_oku aracını kullan."),
           "Graphviz": ("dot", "Akış, ağaç ve zihin haritası için svg-cizici skill'inin sema_ciz, koddan şema için kod_semasi aracını kullan; ikisi de program istemez."),
           "LibreOffice": ("soffice", "Kullanıcı libreoffice.org adresinden ücretsiz kurabilir.")}
BUYUK = {"torch", "torchvision", "bpy", "ultralytics", "mediapipe", "faster-whisper", "diffusers", "transformers", "gradio", "MobileSAM"}
# Araçların art arda işlerken bıraktığı ara dosyalar; kullanıcıya kopyalanmaz.
ARA = re.compile(r"^(_|r\d{3}\.wav|(av|kv|sv)\d+[._]|(pod|kv|sv|av|kitap)\.txt$|pod\.png$|bolum(\d+\.wav|\.txt)$)")


# ---------------------------------------------------------------- yerler
def _kutuphane() -> Path:
    """Uygulamanın bu skill için ayırdığı kütüphane klasörü; skill silinince uygulama onu da siler."""
    if os.environ.get("EVREN_ARAC_KUTUPHANE"):
        return Path(os.environ["EVREN_ARAC_KUTUPHANE"])
    kok = os.environ.get("LOCALAPPDATA") if WIN else None
    return (Path(kok, "EvrenStudio") if kok else Path.home() / ".local/share/EvrenStudio") / "kutuphaneler" / SKILL.name


def _is_klasoru() -> Path:
    """Araçların cikti/ klasörü burada durur; zincirdeki bir sonraki araç aynı dosyaları bulur."""
    p = Path(tempfile.gettempdir(), "evren-araclar", hashlib.sha256(str(calisma_klasoru().resolve()).encode()).hexdigest()[:16])
    (p / "cikti").mkdir(parents=True, exist_ok=True)
    if not (p / "ornek").exists():
        shutil.copytree(SKILL / "ornek", p / "ornek")
    return p


def _yollar() -> list[str]:
    k = _kutuphane()
    return [str(k), *(str(y) for y in [k.parent / "video-studyo"] if y.is_dir())]


# ---------------------------------------------------------------- bulma
_sade = lambda s: s.replace("I", "ı").replace("İ", "i").lower().translate(str.maketrans("çğıöşüâîû", "cgiosuaiu"))
_yalin = lambda p: re.sub(r"[-_.]+", "-", re.split(r"[\[<>=!~@ ]", p)[0]).lower()


_kelime = lambda t: [k for k in re.findall(r"[a-z0-9]+", _sade(t).replace("_", " ")) if len(k) > 1]
DUR = {"icin", "bir", "ve", "ile", "bu", "yap", "olan", "bana"}


def _bul(ad: str) -> dict:
    ad = str(ad).strip().removesuffix(".py")
    if ad in K:
        return K[ad]
    raise ValueError(f"'{ad}' adlı araç yok. Yakın olanlar:\n" + arac_ara(ad.replace("_", " ")))


def _satir(a: dict) -> str:
    p = " ".join(f"{x['ad']}" + ("=(kendiliğinden)" if x.get("hesap") else "=[birden çok değer]" if x.get("cok") else f"={x['varsayilan']!r}") for x in a["parametre"])
    ek = [f"gerekir: {a['gerekir']}" if a["gerekir"] else "", f"onay ister ({a['onay']})" if a.get("onay") else "", "denenmedi" if a["durum"] == "denenmedi" else ""]
    return f"{a['ad']}: {a['baslik']}" + (f"\n  {p}" if p else "") + "".join(f"\n  {x}" for x in ek if x)


def arac_ara(is_tanimi: str = "", kategori: str = "") -> str:
    """İşe uygun araçları listeler."""
    if not is_tanimi and not kategori:
        say: dict = {}
        for a in K.values():
            say[a["kategori"]] = say.get(a["kategori"], 0) + 1
        return "Kategoriler: " + ", ".join(f"{k} ({n})" for k, n in say.items())
    aday = [a for a in K.values() if _sade(kategori) in _sade(a["kategori"])]
    if is_tanimi:
        soz = {a["ad"]: [(3, _kelime(a["ad"])), (3, _kelime(a.get("es", ""))), (2, _kelime(a["baslik"])), (1, _kelime(a["kategori"]))] for a in K.values()}
        p = dict.fromkeys(soz, 0.0)
        for k in {x[:5] for x in _kelime(is_tanimi)} - DUR:
            uyan = {ad: max((g for g, l in y if any(x.startswith(k) or (len(x) > 3 and k.startswith(x)) for x in l)), default=0) for ad, y in soz.items()}
            n = sum(v > 0 for v in uyan.values())
            for ad, v in uyan.items():          # "üret", "yap" gibi her yerde geçen sözcük az, ayırt eden sözcük çok sayılır
                p[ad] += v * math.log(1 + len(K) / n) ** 2 if v else 0
        aday = sorted((a for a in aday if p[a["ad"]]), key=lambda a: -p[a["ad"]])[:12]
    return "\n".join(map(_satir, aday)) or "Uygun araç bulunamadı."


def arac_bilgi(ad: str) -> str:
    """Aracın parametrelerini, durumunu ve kodunu verir."""
    a = _bul(ad)
    d = {"calisti": "çalıştırılarak denendi", "sahte-model": "sahte dil modeliyle denendi", "kismen": "taklit cihaz veya servisle denendi", "denenmedi": "denenmedi"}[a["durum"]]
    return f"{_satir(a)}\n  durum: {d}\n\n" + (SKILL / a["dosya"]).read_text(encoding="utf-8")


# ---------------------------------------------------------------- kütüphaneler
def _ffmpeg_var() -> bool:
    return bool(shutil.which("ffmpeg")) or any("imageio-ffmpeg" in _kurulu(y) for y in [_yollar() + sys.path])


def _kurulu(yollar) -> set:
    return {_yalin(d.metadata["Name"] or "") for d in md.distributions(path=[y for y in yollar if os.path.isdir(y)])}


def _model(a: dict) -> str:
    m = re.search(r"\((\w+\.task)\)", a["gerekir"])
    return m[1] if m else "mobile_sam.pt" if "MobileSAM" in a["paket"] else ""


def _eksik(a: dict) -> tuple[list, list]:
    """(eksik kütüphaneler, eksik model dosyaları)"""
    var = _kurulu(_yollar() + sys.path)
    if "opencv-contrib-python" in var:
        var.add("opencv-python")
    ad = {"mobilesam": "mobile-sam"}
    p = [x for x in a["paket"].split() if ad.get(_yalin(x), _yalin(x)) not in var]
    if a.get("ffmpeg") and not _ffmpeg_var():
        p.append("imageio-ffmpeg")
    m = _model(a)
    return p, [m] if m and not (_kutuphane() / "modeller" / m).exists() else []


def _pip(*arg, sure=3600) -> str:
    env = {**os.environ, "PYTHONPATH": str(_kutuphane()), "PYTHONUTF8": "1"}
    p = subprocess.Popen([sys.executable, "-m", "pip", *arg], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         encoding="utf-8", errors="replace", creationflags=subprocess.CREATE_NO_WINDOW if WIN else 0)
    son = []
    for s in p.stdout:
        son = [*son, s.rstrip()][-12:]
        if s.startswith(("Collecting", "Downloading", "Installing")):
            print(s.strip()[:120], file=sys.stderr, flush=True)
    if p.wait(sure):
        raise RuntimeError("Kütüphane kurulamadı:\n" + "\n".join(son))
    return "\n".join(son)


def arac_kur(ad: str) -> str:
    """Aracın eksik kütüphanelerini ve model dosyasını kurar."""
    a = _bul(ad)
    paket, model = _eksik(a)
    if not paket and not model:
        return f"{a['ad']} için kurulacak bir şey yok."
    k = _kutuphane()
    k.mkdir(parents=True, exist_ok=True)
    if paket:
        surum = json.loads((SKILL / "surumler.json").read_text(encoding="utf-8"))
        istek = [surum.get(_yalin(x), x) for x in ("opencv-contrib-python" if _yalin(x) == "opencv-python" else x for x in paket)]
        with tempfile.TemporaryDirectory() as g:
            # Uygulamada zaten bulunan kütüphaneler yeniden inmesin diye önce yalnızca eksikler hesaplanır.
            r = Path(g, "r.json")
            kisit = Path(g, "kisit.txt")
            kisit.write_text("\n".join(v for v in surum.values() if "==" in v), encoding="utf-8")
            _pip("install", "--disable-pip-version-check", "--no-input", "--dry-run", "--report", str(r), "-c", str(kisit), *istek)
            l = []
            for x in json.loads(r.read_text(encoding="utf-8"))["install"]:
                n, u = x["metadata"]["name"], x["download_info"]["url"]
                if _yalin(n) == "opencv-python" and "opencv-contrib-python" in _kurulu(_yollar()) | {_yalin(i) for i in istek}:
                    continue
                l.append(f"{n} @ {u}" if "archive_info" in x["download_info"] and "github.com" in u else f"{n}=={x['metadata']['version']}")
        if l:
            _pip("install", "--disable-pip-version-check", "--no-input", "--no-deps", "--upgrade", "--target", str(k), *l)
        paket_metni = ", ".join(x.split(" @")[0] for x in l)
    for m in model:
        h = k / "modeller" / m
        h.parent.mkdir(exist_ok=True)
        print(f"Model indiriliyor: {m}", file=sys.stderr, flush=True)
        urllib.request.urlretrieve(MODELLER[m], str(h) + ".indiriliyor")
        if m in OZET and hashlib.sha256(Path(str(h) + ".indiriliyor").read_bytes()).hexdigest() != OZET[m]:
            os.unlink(str(h) + ".indiriliyor")
            raise RuntimeError(f"{m} beklenen dosya değil, kurulmadı. Daha sonra yeniden dene.")
        os.replace(str(h) + ".indiriliyor", h)
    return f"Kuruldu: {'; '.join([x for x in [paket_metni if paket else '', *model] if x])}. Şimdi {a['ad']} aracını çalıştır."


# ---------------------------------------------------------------- çalıştırma
def _metne(yol: Path, w: Path) -> Path:
    """PDF, Word ve sunuyu düz metne çevirir; metin bekleyen araçlar onları da alabilsin."""
    u = yol.suffix.lower()
    if u == ".pdf":
        from pypdf import PdfReader
        t = "\n\n".join(s.extract_text() or "" for s in PdfReader(str(yol)).pages)
    elif u == ".docx":
        from evren_sdk import docx_metni
        t = docx_metni(yol)
    elif u == ".pptx":
        from pptx import Presentation
        t = "\n\n".join("\n".join(s.text_frame.text for s in sl.shapes if s.has_text_frame) for sl in Presentation(str(yol)).slides)
    else:
        return yol
    if len(t.strip()) < 20:
        raise ValueError(f"{yol.name} içinde metin yok, büyük olasılıkla taranmış. Önce yardimci-modeller skill'inin yazi_oku aracıyla metne çevirin.")
    h = w / "cikti" / "_girdi" / (yol.stem + ".txt")
    h.parent.mkdir(exist_ok=True)
    h.write_text(t, encoding="utf-8")
    return h


def _deger(v, p: dict, w: Path) -> str:
    """Parametre değerindeki dosya adını aracın bulacağı tam yola çevirir."""
    if isinstance(v, bool):
        v = "evet" if v else "hayir"
    v = str(v)
    ilk = p.get("varsayilan", "")
    dosya_mi = ilk.startswith(("ornek/", "cikti/"))
    if not v or "\n" in v or len(v) > 500:
        return v
    if v.startswith(("cikti/", "ornek/")) and (w / v).exists() and not (calisma_klasoru() / v).exists():
        return v
    if dosya_mi or re.search(r"[\\/]|\.\w{2,5}$", v):
        try:
            y = girdi_yolu(v)
        except (OSError, ValueError):
            y = None
        if y:
            if dosya_mi and ilk.endswith((".txt", ".md")):
                y = _metne(y, w)
            if y.suffix.lower() == ".srt":      # ffmpeg süzgeci C: içeren yolu okuyamaz
                h = w / "cikti" / "_girdi" / re.sub(r"[^\w.-]", "_", y.name)
                h.parent.mkdir(exist_ok=True)
                if h != y:
                    shutil.copyfile(y, h)
                return h.relative_to(w).as_posix()
            return y.as_posix()
        if ilk.startswith("ornek/") and not re.search(r"[*?]", v):
            raise FileNotFoundError(f"Dosya bulunamadı: {v}")
        if dosya_mi:                            # yazılacak klasör veya *.jpg gibi desen
            return Path(calisma_klasoru(), v).as_posix()
    # Sorgu içinde tırnaklı dosya adı: FROM 'satis.csv'
    return re.sub(r"'([^']+\.\w{2,7})'", lambda m: f"'{(calisma_klasoru() / m[1]).as_posix()}'" if (calisma_klasoru() / m[1]).exists() else m[0], v)


def _tara(d: Path) -> dict:
    return {p: (p.stat().st_mtime_ns, p.stat().st_size) for p in d.rglob("*") if p.is_file()}


def _teslim(d: Path, once: dict, ad: str) -> list[Path]:
    """Yeni veya değişen çıktıları kullanıcının çıktı klasörüne, var olanı ezmeden kopyalar."""
    yeni = [p for p, z in _tara(d).items() if once.get(p) != z and not any(ARA.match(x) for x in p.relative_to(d).parts)]
    ust = sorted({d / p.relative_to(d).parts[0] for p in yeni})
    if len(ust) > 12:
        h = cikti_yolu(ad)
        h.mkdir()
        for p in yeni:
            (h / p.relative_to(d)).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, h / p.relative_to(d))
        return [h]
    out = []
    for u in ust:
        h = cikti_yolu(u.name)
        shutil.copytree(u, h) if u.is_dir() else shutil.copyfile(u, h)
        out.append(h)
    return out


def _durdur(p) -> None:
    if WIN:
        subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    else:
        import signal
        os.killpg(p.pid, signal.SIGKILL)


def _surec(a: dict, deger: list, w: Path, sure: float) -> tuple[str, bool]:
    """Aracı çalıştırır: (çıktı, süre doldu mu)."""
    sdk = str(Path(evren_sdk.__file__).resolve().parent)
    b: dict = {"sdk": sdk}
    env = {**os.environ, "PYTHONUTF8": "1", "MPLBACKEND": "Agg", "SAM_MODEL": str(_kutuphane() / "modeller/mobile_sam.pt"), "PYTHONPATH": os.pathsep.join(_yollar()),
           "PATH": os.pathsep.join([str(_kutuphane() / "bin"), os.environ.get("PATH", "")])}
    for x in AYARLAR:
        if d := ayar(x, ""):
            env[x] = str(d)
    eksik = [x for x in a.get("ayar", []) if not env.get(x)]
    if eksik:
        raise RuntimeError(f"{a['ad']} için {', '.join(eksik)} ayarı boş. Kullanıcı Ayarlar > Skill'ler > Python araçları bölümüne girmeli. Bu değerleri sohbette isteme.")
    sayac = None
    if "LLM_KEY" in a["gerekir"]:
        k = evren_sdk._baglanti("")
        sayac = w / f"sayac-{os.getpid()}.txt"
        env.update(LLM_KEY=k.get("api_key") or "yok", LLM_URL=k["base_url"], LLM_MODEL=k["model"])
        b["sayac"] = str(sayac)
    if a.get("ses"):
        try:
            b["konusma"] = evren_sdk._baglanti("konusma")
        except RuntimeError:
            pass
    env["EVREN_ARAC"] = json.dumps(b)
    p = subprocess.Popen([sys.executable, "-X", "utf8", str(SKILL / "scripts/kos.py"), str(SKILL / a["dosya"]), *deger], cwd=w, env=env,
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace",
                         start_new_session=not WIN, creationflags=subprocess.CREATE_NO_WINDOW if WIN else 0)
    out: dict = {"o": [], "e": []}

    def oku(boru, ad):
        for s in boru:
            out[ad].append(s)
            print(s.rstrip()[:300], file=sys.stderr, flush=True)
    ip = [threading.Thread(target=oku, args=(p.stdout, "o"), daemon=True), threading.Thread(target=oku, args=(p.stderr, "e"), daemon=True)]
    [t.start() for t in ip]
    try:
        # web_eposta "gönderilsin mi" diye sorar; kullanıcı adresi ve metni onay ekranında görüp izin vermiştir.
        p.stdin.write("e\n" if a["ad"] == "web_eposta" else "")
        p.stdin.close()
    except OSError:
        pass
    doldu = False
    try:
        p.wait(sure)
    except subprocess.TimeoutExpired:
        doldu = True
        _durdur(p)
        p.wait(20)
    [t.join(5) for t in ip]
    o, e = "".join(out["o"]), "".join(out["e"])
    if sayac and sayac.exists():
        for s in sayac.read_text(encoding="utf-8").splitlines():
            evren_sdk._kullanim.append({"ad": evren_sdk._baglanti("").get("ad", ""), **json.loads(s)})
        sayac.unlink()
    if p.returncode and not doldu:
        m = re.search(r"No module named '([\w.]+)'", e)
        son = "\n".join(e.strip().splitlines()[-6:])
        raise RuntimeError(f"{a['ad']} hata verdi: {son}" + (f"\nEksik modül: {m[1]}. Bu araç şu an çalıştırılamıyor." if m else ""))
    return o.strip(), doldu


def _calistir(ad: str, parametreler=None, ek=None, sure: int = 0, onayli: bool = False) -> str:
    a = _bul(ad)
    if a.get("engel"):
        raise RuntimeError(f"{a['ad']} sohbetten çalıştırılamaz: {a['engel']}")
    if "pencere" in a and not _tk_var():
        raise RuntimeError(f"{a['ad']} kendi penceresini açar ve bu Python'da pencere kütüphanesi (tkinter) yok. " + a["pencere"])
    if a.get("onay") and not onayli:
        raise RuntimeError(f"{a['ad']} {a['onay']}. Kullanıcının onaylaması için aynı değerlerle arac_calistir_onayli aracını çağır.")
    for ad_, (prog, oneri) in PROGRAM.items():
        if ad_ in a["gerekir"] and not kos.bul(prog):
            raise RuntimeError(f"{a['ad']} için bilgisayarda {ad_} programı kurulu olmalı. {oneri}")
    paket, model = _eksik(a)
    if paket or model:
        b = BUYUK & set(paket)
        raise RuntimeError(f"{a['ad']} için eksik: {', '.join(paket + model)}. " + (f"{', '.join(sorted(b))} büyük bir indirmedir, kullanıcıya söyle. " if b else "")
                           + f"Kurmak için arac_kur aracını ad={a['ad']!r} ile çağır; kullanıcı onaylar.")
    w = _is_klasoru()
    p = parametreler if parametreler is not None else {}
    if isinstance(p, str):
        p = json.loads(p) if p.strip().startswith(("{", "[")) else [p]
    tanim = a["parametre"]
    if isinstance(p, dict):
        p = dict(p)
        yok = [x for x in p if x not in {t["ad"] for t in tanim}]
        if yok:
            raise ValueError(f"Bilinmeyen parametre: {', '.join(yok)}. Parametreler:\n{_satir(a)}")
        if "ek" in p and tanim and tanim[-1].get("cok"):
            ek = p.pop("ek")
        verilen = set(p)
    else:
        duz = [t for t in tanim if not t.get("cok")]
        if len(p) > len(duz):
            if not tanim or not tanim[-1].get("cok"):
                raise ValueError(f"Çok fazla değer. Parametreler:\n{_satir(a)}")
            ek = [*p[len(duz):], *(ek or [])]
        p = {t["ad"]: v for t, v in zip(duz, p)}
        verilen = set(p)
    m = _model(a)
    if m.endswith(".task"):                     # model dosyasının yerini kullanıcı bilmez
        p.setdefault(next(t["ad"] for t in tanim if t["varsayilan"].endswith(".task")), str(_kutuphane() / "modeller" / m))
    # Son verilen değere kadar doldurulur; kalanların varsayılanını araç kendisi bilir.
    duz = [t for t in tanim if not t.get("cok")]
    n = len(duz) if ek else max((i + 1 for i, t in enumerate(duz) if t["ad"] in p), default=0)
    deger = []
    for t in duz[:n]:
        if t["ad"] not in p and t.get("hesap"):
            raise ValueError(f"Bu değerlerle birlikte {t['ad']} de verilmeli.")
        deger.append(_deger(p[t["ad"]], t, w) if t["ad"] in p else t["varsayilan"])
    if ek:
        deger += [_deger(v, tanim[-1] if tanim and tanim[-1].get("cok") else {}, w) for v in ([ek] if isinstance(ek, str) else ek)]
    d = w / "cikti"
    once = _tara(d)
    metin, doldu = _surec(a, deger, w, float(sure or a.get("sure") or 900))
    dosya = _teslim(d, once, a["ad"])
    s = [metin] if metin else []
    if doldu:
        s.append("Süre dolunca durduruldu; o ana kadar oluşanlar aşağıda.")
    ornek = [t["ad"] for t in tanim if t["ad"] not in verilen and t["varsayilan"].startswith("ornek/")]
    if ornek and not ek:
        s.append(f"UYARI: {', '.join(ornek)} verilmediği için skill'in örnek dosyası kullanıldı. Bunu kullanıcının sonucu gibi sunma.")
    if dosya:
        s.append("Dosyalar:\n" + "\n".join(map(str, dosya)))
    return "\n".join(s) or "Araç bitti ama yazı veya dosya üretmedi. Verdiğin değerler (ör. dosya yerine klasör, süzgeç) yanlış olabilir; arac_bilgi ile bak."


def _tk_var() -> bool:
    try:
        import tkinter  # noqa: F401
        return True
    except ImportError:
        return False


def arac_calistir(ad: str, parametreler=None, ek=None, sure: int = 0) -> str:
    """Hazır aracı çalıştırır."""
    return _calistir(ad, parametreler, ek, sure)


def arac_calistir_onayli(ad: str, parametreler=None, ek=None, sure: int = 0) -> str:
    """Onay isteyen aracı çalıştırır. Uygulama her çağrıda kullanıcıya sorar."""
    return _calistir(ad, parametreler, ek, sure, True)


# ---------------------------------------------------------------- hazır zincirler
def _sessiz(w: Path) -> str:
    with wave.open(str(w / "cikti" / "_sessiz.wav"), "wb") as f:
        f.setnchannels(2), f.setsampwidth(2), f.setframerate(44100)
        f.writeframes(b"\0" * 44100 * 4 * 5)
    return "cikti/_sessiz.wav"


def _adim(ad: str, *deger, w: Path) -> str:
    print(f"{K[ad]['baslik']}…", file=sys.stderr, flush=True)
    return _surec(K[ad], [str(x) for x in deger], w, 3600)[0]


def _hazir_mi(*adlar) -> None:
    for ad in adlar:
        p, _ = _eksik(K[ad])
        if p:
            raise RuntimeError(f"Eksik: {', '.join(p)}. arac_kur aracını ad={ad!r} ile çağır; kullanıcı onaylar. Sonra yeniden dene.")


def _ver(w: Path, adlar: dict) -> str:
    out = []
    for kaynak, hedef in adlar.items():
        h = cikti_yolu(hedef)
        shutil.copyfile(w / "cikti" / kaynak, h)
        out.append(str(h))
    return "Dosyalar:\n" + "\n".join(out)


def sesli_oku(kaynak: str = "", metin: str = "", ses: str = "kadin", baslik: str = "") -> str:
    """Belgeyi veya metni tek sesle okuyup MP3 yapar."""
    if not kaynak and not metin.strip():
        raise ValueError("kaynak (belge) veya metin ver.")
    _hazir_mi("ses_oku")
    w = _is_klasoru()
    t = _metne(girdi_yolu(kaynak), w).read_text(encoding="utf-8-sig") if kaynak else metin
    t = re.sub(r"```.*?```|!\[[^\]]*\]\([^)]*\)", " ", t, flags=re.S)
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", re.sub(r"^\s*(#+|[-*•>]|\|)\s*|\*\*|`", "", t, flags=re.M))
    t = re.sub(r"(\w)-\n(?=[a-zçğıöşü])", r"\1", t.replace("\r", ""))                # satır sonunda bölünmüş sözcük
    t = re.sub(r"(?<![.!?:…\n])\n(?=[^\n])", " ", t).strip()                         # PDF'te cümle ortasındaki satır sonu
    if len(t) > 150_000:
        raise ValueError(f"Metin {len(t):,} harf, yaklaşık {len(t) // 50_000} saat sürer. Bölüm bölüm okut.")
    g = w / "cikti" / "_girdi" / "oku.txt"
    g.parent.mkdir(exist_ok=True)
    g.write_text(t, encoding="utf-8")
    _adim("ses_oku", g.as_posix(), "erkek" if _sade(ses).startswith("erk") else "kadin", w=w)
    h = cikti_yolu(Path(baslik or (Path(kaynak).stem if kaynak else "okuma")).name, "mp3")
    subprocess.run([kos.ffmpeg(), "-y", "-loglevel", "error", "-i", str(w / "cikti/okuma.wav"), "-ac", "1", "-q:a", "3", str(h)], check=True,
                   creationflags=subprocess.CREATE_NO_WINDOW if WIN else 0)
    with wave.open(str(w / "cikti/okuma.wav")) as f:
        sn = f.getnframes() / f.getframerate()
    return f"{int(sn // 60)} dakika {int(sn % 60)} saniye.\nDosyalar:\n{h}"


def podcast_hazirla(kaynak: str = "", diyalog: str = "", dakika: int = 5, baslik: str = "", muzik: str = "", video: bool = False, yalniz_metin: bool = False) -> str:
    """Belgeden iki kişilik podcast hazırlar; hazır diyalog verilirse onu seslendirir."""
    if not kaynak and not diyalog:
        raise ValueError("kaynak (belge) veya diyalog (hazır metin) ver.")
    w, ad = _is_klasoru(), Path(baslik or Path(kaynak or diyalog).stem).name
    _hazir_mi(*(["podcast_metni_yaz"] if not diyalog else []), *([] if yalniz_metin else ["podcast_yap"]))
    if diyalog:
        shutil.copyfile(girdi_yolu(diyalog), w / "cikti/diyalog.txt")
    else:
        _adim("podcast_metni_yaz", _metne(girdi_yolu(kaynak), w).as_posix(), max(1, min(int(dakika), 30)), w=w)
    t = (w / "cikti/diyalog.txt").read_text(encoding="utf-8")
    n = len([s for s in t.splitlines() if ":" in s])
    if n < 2:
        raise RuntimeError("Model 'Ayşe: … / Mehmet: …' biçiminde bir sohbet yazmadı. Başka bir model seçip yeniden dene.")
    if yalniz_metin:
        return f"{n} replik yazıldı.\n" + _ver(w, {"diyalog.txt": f"{ad}-diyalog.txt"})
    sn = _adim("podcast_yap", "cikti/diyalog.txt", girdi_yolu(muzik).as_posix() if muzik else _sessiz(w), w=w)
    d = {"podcast.mp3": f"{ad}.mp3", "podcast.srt": f"{ad}.srt", "diyalog.txt": f"{ad}-diyalog.txt"}
    if video:
        _adim("podcast_video", "cikti/podcast.mp3", baslik or ad, "cikti/podcast.srt", w=w)
        d["podcast.mp4"] = f"{ad}.mp4"
    return f"{n} replik, {sn}.\n" + _ver(w, d)


def anlatim_videosu(kaynak: str = "", taslak: str = "", slayt_sayisi: int = 6, baslik: str = "", muzik: str = "", yalniz_taslak: bool = False) -> str:
    """Belgeden slaytlı ve seslendirilmiş anlatım videosu yapar."""
    if not kaynak and not taslak:
        raise ValueError("kaynak (belge) veya taslak (hazır Markdown) ver.")
    w, ad = _is_klasoru(), Path(baslik or Path(kaynak or taslak).stem).name
    _hazir_mi(*(["sunum_taslak_yaz"] if not taslak else []), *([] if yalniz_taslak else ["anlatim_video"]))
    h = w / "cikti/taslak.md"
    if taslak:
        t = girdi_yolu(taslak).read_text(encoding="utf-8-sig")
    else:
        _adim("sunum_taslak_yaz", _metne(girdi_yolu(kaynak), w).as_posix(), max(2, min(int(slayt_sayisi), 30)), w=w)
        t = h.read_text(encoding="utf-8")
    t = re.sub(r"^```\w*\s*$", "", t, flags=re.M).replace("\r\n", "\n").strip()
    t = re.sub(r"^[*•] ", "- ", t, flags=re.M)
    if not re.match(r"# ", t):
        t = f"# {baslik or ad}\n\n" + re.sub(r"^# ", "## ", t, flags=re.M)
    if "\n## " not in t:
        raise RuntimeError("Taslakta slayt başlığı (## ) yok. Başka bir model seçip yeniden dene veya taslağı elle ver.")
    h.write_text(t + "\n", encoding="utf-8")
    if yalniz_taslak:
        return _ver(w, {"taslak.md": f"{ad}-taslak.md"})
    sn = _adim("anlatim_video", "cikti/taslak.md", girdi_yolu(muzik).as_posix() if muzik else _sessiz(w), w=w)
    return f"{t.count(chr(10) + '## ')} slayt, {sn}.\n" + _ver(w, {"anlatim.mp4": f"{ad}-anlatim.mp4", "taslak.md": f"{ad}-taslak.md"})
