"""Kod haritası: projeyi Graphify ile bu bilgisayarda çözümler, yapısı hakkındaki soruları yanıtlar."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

from evren_sdk import cikti_klasoru, cikti_yolu, girdi_yolu

SURUM = "0.9.139-1"      # Graphify veya aşağıdaki seçenekler değişince harita baştan çıkarılır
ATLA = {"node_modules", "__pycache__", "venv", "env", "dist", "build", "target", "site-packages"}
DISLA = ("*.min.js", "*.min.css", "*.min.mjs")
EN_COK_DOSYA = 30_000
VARLIK = Path(__file__).resolve().parent / "varlik"
ISLEM = {"tanim": "def", "cagiranlar": "callers", "cagirdiklari": "callees", "etkilenenler": "affected", "ice_aktaranlar": "importers",
         "testler": "tests", "dosya_ozeti": "outline", "baglantilar": "explain", "yol": "chain"}
# Haritanın sayfasındaki yazılar
CEVIRI = {'lang="en"': 'lang="tr"', ">Light<": ">Açık<", ">Dark<": ">Koyu<", ">System<": ">Sistem<", 'aria-label="Theme"': 'aria-label="Tema"',
          "Search nodes...": "İşlev, sınıf veya dosya ara", ">Node Info<": ">Seçilen öğe<", "Click a node to inspect it": "Ayrıntı için bir noktaya tıklayın",
          ">Communities<": ">Bölümler<", ">Select All<": ">Hepsini seç<", ">Type: $": ">Tür: $", ">Community: $": ">Bölüm: $", ">Source: $": ">Dosya: $", ">Members: $": ">Öğe sayısı: $",
          ">Degree: $": ">Bağlantı sayısı: $", ">Neighbors ($": ">Bağlı olduğu öğeler ($"}


def bildir(m: str) -> None:
    print(m, file=sys.__stderr__, flush=True)


def kok() -> Path:
    if k := os.environ.get("EVREN_KOD_HARITASI_KLASORU"):
        return Path(k)
    if os.environ.get("LOCALAPPDATA"):
        return Path(os.environ["LOCALAPPDATA"]) / "EvrenStudio" / "kod-haritasi"
    return Path.home() / ".cache" / "evren-studio" / "kod-haritasi"


def _yer(proje: Path) -> Path:
    return kok() / hashlib.sha256(os.path.normcase(str(proje)).encode()).hexdigest()[:16]


def _graphify(*arg: str, sure: int = 1700) -> tuple[int, str]:
    s = importlib.util.find_spec("graphify")
    if not s or not s.origin:
        raise ModuleNotFoundError("graphify", name="graphify")
    # Model anahtarları süreçten çıkarılır: kod hiçbir koşulda bir servise gönderilmesin.
    ortam = {k: v for k, v in os.environ.items() if not re.search(r"API_KEY|TOKEN|SECRET|_BASE_URL|^GRAPHIFY|^PYTHON", k, re.I)}
    # PYTHONHASHSEED: aynı koddan aynı harita çıksın; ayrıca Graphify'ın kendini "-m graphify" ile yeniden başlatmasını önler
    ortam |= {"PYTHONHASHSEED": "0", "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8", "GRAPHIFY_NO_TIPS": "1", "NO_COLOR": "1"}
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(__file__).with_name("kos.py")), str(Path(s.origin).parent.parent), *arg],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=ortam, stdin=subprocess.DEVNULL, timeout=sure,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return r.returncode, (r.stdout if r.returncode in (0, 3, 4) and r.stdout.strip() else r.stdout + r.stderr).strip()


def _proje(klasor: str) -> Path:
    p = girdi_yolu(klasor or ".")
    if not p.is_dir():
        raise ValueError(f"'{p.name}' bir klasör değil. Projenin klasörünü verin, dosyayı 'ad' alanına yazın.")
    if p == p.parent or p == Path.home().resolve():
        raise ValueError(f"'{p}' çok geniş. Projenin klasörünü verin.")
    return p


def _imza(proje: Path) -> str:
    """Dosyaların adı, tarihi ve boyutu. Değişmediyse harita yeniden çıkarılmaz."""
    h, n, cikti = hashlib.sha256(SURUM.encode()), 0, cikti_klasoru().resolve()
    for yol, altlar, adlar in os.walk(proje):
        altlar[:] = sorted(a for a in altlar if not a.startswith(".") and a.lower() not in ATLA and (Path(yol) / a).resolve() != cikti)
        for a in sorted(adlar):
            n += 1
            try:
                s = os.stat(os.path.join(yol, a))
            except OSError:
                continue
            h.update(f"{os.path.join(yol, a)}|{s.st_mtime_ns}|{s.st_size}\n".encode("utf-8", "surrogatepass"))
        if n > EN_COK_DOSYA:
            raise ValueError(f"'{proje}' içinde {EN_COK_DOSYA} dosyadan fazlası var. Kodun bulunduğu alt klasörü verin.")
    return h.hexdigest()


def _hazirla(proje: Path) -> Path:
    """Güncel graph.json dosyasının yolu. Kod değiştiyse yalnızca değişen dosyalar yeniden okunur."""
    yer = _yer(proje)
    g, damga = yer / "graphify-out" / "graph.json", yer / "imza.txt"
    imza = _imza(proje)
    if g.is_file() and damga.is_file() and damga.read_text() == imza:
        return g
    yer.mkdir(parents=True, exist_ok=True)
    if damga.is_file() or not g.is_file():
        damga.unlink(missing_ok=True)
    bildir("Kod haritası çıkarılıyor" if not g.is_file() else "Kod değişmiş, harita yenileniyor")
    disla = list(DISLA)
    c = cikti_klasoru().resolve()
    if proje in c.parents:
        disla.append("/" + c.relative_to(proje).as_posix() + "/")
    arg = ["extract", str(proje), "--code-only", "--out", str(yer)]
    for d in disla:
        arg += ["--exclude", d]
    kod, metin = _graphify(*arg)
    if kod or not g.is_file():
        if re.search(r"no (code|supported|files)|nothing to|0 code", metin, re.I) or not g.is_file() and not kod:
            raise ValueError(f"'{proje.name}' klasöründe haritası çıkarılabilecek kod bulunamadı.")
        raise RuntimeError("Harita çıkarılamadı: " + " ".join(metin.splitlines()[-3:])[-600:])
    (yer / "proje.txt").write_text(str(proje), encoding="utf-8")
    damga.write_text(imza)
    return g


def _oku(g: Path) -> dict:
    return json.loads(g.read_text(encoding="utf-8"))


def _sayfa(proje: Path, g: Path) -> Path | None:
    """Tarayıcıda açılan harita. Çizim kütüphanesi sayfanın içine yazılır, internet gerekmez."""
    kod, _ = _graphify("cluster-only", str(proje), "--graph", str(g), "--no-label")
    kaynak = g.with_name("graph.html")
    if kod or not kaynak.is_file():
        return None
    h = kaynak.read_text(encoding="utf-8")
    js = (VARLIK / "vis-network.min.js").read_text(encoding="utf-8").replace("</script", "<\\/script")
    h, n = re.subn(r'<script src="https://unpkg\.com/vis-network@[^>]*></script>', lambda _: f"<script>{js}</script>", h, count=1)
    if not n:
        return None
    # Bölümlere sayı yerine en çok öğesi bulunan dosyanın adı verilir
    sayim: dict[str, Counter] = {}
    for x in _oku(g)["nodes"]:
        if x.get("source_file") and x.get("community") is not None:
            sayim.setdefault(str(x["community"]), Counter())["/".join(Path(x["source_file"]).parts[-2:])] += 1
    adlar = {k: json.dumps(v.most_common(1)[0][0], ensure_ascii=False)[1:-1].replace("<", "\\u003c") for k, v in sayim.items()}
    h = h[:(b := h.find("<body>"))] + re.sub(r"\bCommunity (\d+)\b", lambda m: adlar.get(m[1], f"Bölüm {m[1]}"), h[b:])
    for a, b in CEVIRI.items():
        h = h.replace(a, b, 1)
    h = re.sub(r"<title>.*?</title>", lambda _: f"<title>Kod haritası: {proje.name.replace('<', '')}</title>", h, count=1, flags=re.S)
    h = re.sub(r"(\d+) nodes &middot; (\d+) edges &middot; (\d+) communities", r"\1 öğe &middot; \2 bağlantı &middot; \3 bölüm", h, count=1)
    hedef = cikti_yolu(f"{proje.name} kod haritası", "html")
    hedef.write_text(h, encoding="utf-8")
    return hedef


# ------------------------------------------------------------------ araçlar
def kod_haritasi(klasor: str = ".", sayfa: bool = True) -> str:
    proje = _proje(klasor)
    g = _hazirla(proje)
    d = _oku(g)
    dugum = {n["id"]: n for n in d["nodes"]}
    bag = d.get("links") or d.get("edges") or []
    dosyalar = {n["source_file"] for n in d["nodes"] if n.get("source_file")}
    uzanti = Counter(Path(f).suffix.lower() or "uzantısız" for f in dosyalar)
    cagri, icerik, klasorler = Counter(), Counter(), Counter()
    for e in bag:
        a, b = dugum.get(e["source"], {}), dugum.get(e["target"], {})
        fa, fb = a.get("source_file"), b.get("source_file")
        if e["relation"] in ("calls", "indirect_call") and fb:
            cagri[e["target"]] += 1 + len(e.get("also_seen") or [])
        if fa and fb and fa != fb:
            icerik[fb] += 1
            ka, kb = (Path(x).parent.as_posix() for x in (fa, fb))
            if ka != kb:
                klasorler[ka, kb] += 1
    s = [f"{proje.name}: {len(dosyalar)} dosya, {len(dugum)} öğe, {len(bag)} bağlantı.",
         "Dosya türleri: " + ", ".join(f"{u} {n}" for u, n in uzanti.most_common(10))]

    def ekle(baslik, satirlar):
        if satirlar:
            s.append(f"\n{baslik}:\n" + "\n".join("- " + x for x in satirlar))
    ekle("En çok çağrılan işlevler", [f"{dugum[i]['label']} ({dugum[i]['source_file']}:{str(dugum[i].get('source_location') or '').lstrip('L')}), {n} çağrı"
                                       for i, n in cagri.most_common(15)])
    ekle("Başka dosyaların en çok bağlandığı dosyalar", [f"{f}: {n} bağlantı" for f, n in icerik.most_common(12)])
    ekle("Klasörler arasındaki bağlar", [f"{a} → {b}: {n}" for (a, b), n in klasorler.most_common(12)])
    kod, dongu = _graphify("cycles", "--graph", str(g), "--top", "8", "--json", sure=120)
    try:
        j = json.loads(dongu) if not kod else []
        j = j if isinstance(j, list) else j.get("cycles") or []
        ekle("Birbirini döngüsel içe aktaran dosyalar", [" → ".join(map(str, x.get("cycle") or x.get("files") or []) if isinstance(x, dict) else map(str, x)) for x in j])
    except ValueError:
        pass
    if sayfa:
        h = _sayfa(proje, g)
        s.append(f"\nTarayıcıda açılan harita: {h}" + (" (büyük proje: her nokta bir bölümü gösterir)" if len(dugum) > 5000 else "") if h
                 else "\nTarayıcı haritası bu proje için üretilemedi; sorular yine yanıtlanır.")
    s.append("\nBelirli bir işlev, sınıf veya dosya için kod_sor kullanın.")
    return "\n".join(s)


def _gecen(proje: Path, g: Path, ad: str, cikti: str) -> str:
    """Haritada bağlantısı görünmeyen ama adın geçtiği satırlar: çözümleyicinin kaçırdığı çağrılar burada çıkar."""
    kisa = re.split(r"[.:/\\]", ad.strip().removesuffix("()"))[-1]
    if not re.fullmatch(r"[^\W\d][\w$]*", kisa):
        return ""
    d = _oku(g)
    bilinen = set(re.findall(r"^(\S.*?:\d+)\s", cikti, re.M)) | {f"{a}:{b}" for a, b in re.findall(r"^- .*\] (\S.*):L(\d+)$", cikti, re.M)}
    for n in d["nodes"]:      # tanım satırları çağrı değildir
        if str(n.get("label", "")).strip(".()").split(".")[-1] == kisa:
            bilinen.add(f"{n.get('source_file')}:{str(n.get('source_location') or '').lstrip('L')}")
    kalip, out, n = re.compile(rf"(?<![\w$]){re.escape(kisa)}(?![\w$])"), [], 0
    for f in sorted({x["source_file"] for x in d["nodes"] if x.get("source_file")}):
        p = proje / f
        try:
            if p.stat().st_size > 2_000_000:
                continue
            satirlar = p.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for i, t in enumerate(satirlar, 1):
            if kalip.search(t) and f"{f}:{i}" not in bilinen:
                n += 1
                if len(out) < 25:
                    k = kalip.search(t).start()
                    out.append(f"{f}:{i}  {t[max(0, k - 60):k + 100].strip()}")
    if not out:
        return "\n\nAdın geçtiği başka satır yok."
    return f"\n\nHaritada bağlantısı olmayan ama adın geçtiği satırlar ({n}{', ilk 25' if n > 25 else ''}); çağrı, içe aktarma, açıklama veya aynı adlı başka bir şey olabilir:\n" + "\n".join(out)


def kod_sor(islem: str, ad: str, hedef: str = "", derinlik: int = 2, klasor: str = ".") -> str:
    if islem not in ISLEM:
        raise ValueError(f"'{islem}' bilinmiyor. Seçenekler: {', '.join(ISLEM)}")
    ad, hedef = str(ad or "").strip(), str(hedef or "").strip()
    if not ad or ad.startswith("-") or hedef.startswith("-"):
        raise ValueError("'ad' alanına işlevin, sınıfın veya dosyanın adını yazın.")
    if islem == "yol" and not hedef:
        raise ValueError("'yol' için 'hedef' alanına ikinci adı yazın.")
    proje = _proje(klasor)
    if islem in ("dosya_ozeti", "ice_aktaranlar"):
        ad = ad.replace("\\", "/")
        if Path(ad).is_absolute() and Path(ad).resolve().is_relative_to(proje):
            ad = Path(ad).resolve().relative_to(proje).as_posix()
        ad = ad.removeprefix("./")
    g = _hazirla(proje)
    arg = [ISLEM[islem], ad]
    if islem == "yol":
        arg.append(hedef)
    if islem in ("cagiranlar", "etkilenenler"):
        arg += ["--depth", str(max(1, min(int(derinlik or 2), 5)) if islem == "etkilenenler" else 1)]
    kod, c = _graphify(*arg, "--graph", str(g), sure=300)
    if islem == "yol" and (kod == 4 or re.search(r"no (directed |call )?(path|chain)", c, re.I)):
        k2, c2 = _graphify("path", ad, hedef, "--undirected", "--graph", str(g), sure=300)
        if not k2 and not re.search(r"no (undirected )?path", c2, re.I):
            kod, c = k2, "Doğrudan çağrı zinciri yok. Yönüne bakılmadan en kısa bağlantı:\n" + c2
    c = re.split(r"\n?^(?:rg (?:found|agrees)|note: rg )", c, maxsplit=1, flags=re.M)[0].strip()      # kendi denetimimiz aşağıda
    c = "\n".join(x for x in c.splitlines() if "graphify " not in x)
    if kod not in (0, 3, 4):
        raise RuntimeError(f"Harita okunamadı: {c[-400:]}")
    if kod == 3:
        c = "Bu ad birden çok yerde var. 'Sinif.islev' veya 'dosya.py:islev' yazarak yeniden sorun:\n" + c
    elif kod == 4 or not c or re.match(r"no unique node|not found", c, re.I):
        c = f"'{ad}' haritada bulunamadı veya bu tür bir bağlantısı yok."
    if islem in ("cagiranlar", "etkilenenler", "testler", "tanim") and kod != 3:
        c += _gecen(proje, g, ad, c)
    return c


def kod_haritasi_sil(klasor: str = "") -> str:
    """Saklanan haritayı siler. Projenin dosyalarına dokunmaz."""
    if klasor:
        y = _yer(_proje(klasor))
        var_ = y.is_dir()
        shutil.rmtree(y, ignore_errors=True)
        return "Bu projenin saklanan haritası silindi." if var_ else "Bu projenin saklanan haritası yok."
    n = 0
    for y in kok().iterdir() if kok().is_dir() else []:
        if y.is_dir() and re.fullmatch(r"[0-9a-f]{16}", y.name):
            shutil.rmtree(y, ignore_errors=True)
            n += 1
    return f"{n} projenin saklanan haritası silindi. Projelerin dosyaları yerinde duruyor."
