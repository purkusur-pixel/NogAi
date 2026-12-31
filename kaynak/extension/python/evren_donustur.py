"""Sıradan Python kodunu NogAi skill'ine dönüştürür.

Kod ÇALIŞTIRILMAZ; yalnızca sözdizimi ağacı incelenir. Üç durum vardır:
  * üst düzey fonksiyonlar  -> her biri bir araç
  * argparse kullanan betik -> seçenekleri parametre olan tek araç
  * düz betik               -> üstteki BÜYÜK_HARF sabitleri değiştirilebilen tek araç
Koda yazılmış API anahtarları kopyadan çıkarılır ve skill ayarına dönüştürülür.
"""
from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

PAKETLER = {
    "cv2": "opencv-python", "PIL": "Pillow", "pptx": "python-pptx", "docx": "python-docx",
    "bs4": "beautifulsoup4", "yaml": "PyYAML", "sklearn": "scikit-learn", "skimage": "scikit-image",
    "fitz": "PyMuPDF", "dotenv": "python-dotenv", "win32com": "pywin32", "win32api": "pywin32",
    "win32gui": "pywin32", "serial": "pyserial", "Crypto": "pycryptodome", "dateutil": "python-dateutil",
    "google.generativeai": "google-generativeai", "google.genai": "google-genai", "jwt": "PyJWT",
    "OpenSSL": "pyOpenSSL", "usb": "pyusb", "speech_recognition": "SpeechRecognition",
    "moviepy.editor": "moviepy", "edge_tts": "edge-tts", "pygetwindow": "PyGetWindow",
    "telegram": "python-telegram-bot", "psycopg2": "psycopg2-binary", "MySQLdb": "mysqlclient",
    "magic": "python-magic", "barcode": "python-barcode", "slugify": "python-slugify",
    "resvg_py": "resvg_py", "evren_sdk": None,
}
GIZLI_AD = re.compile(
    r"(api_?key|token|secret|passw|parola|sifre|şifre|anahtar|account_?id|credential|private_?key)", re.I)
GIZLI_DEGER = re.compile(
    r"^(sk-[\w-]{16,}|gh[pousr]_\w{20,}|github_pat_\w{20,}|AIza[\w-]{30,}|xox[abprs]-[\w-]{10,}|AKIA[A-Z0-9]{16}"
    r"|cfut_[\w-]{20,}|hf_\w{20,}|pypi-[\w-]{20,}|\d{8,10}:AA[\w-]{30,})$")
ORNEK = re.compile(r"(your|xxx|buraya|example|ornek|örnek|<|\.\.\.|changeme|placeholder)", re.I)
RISK = {
    "subprocess": "Bilgisayarda komut çalıştırıyor", "os.system": "Bilgisayarda komut çalıştırıyor",
    "os.popen": "Bilgisayarda komut çalıştırıyor", "shutil.rmtree": "Klasör siliyor",
    "os.remove": "Dosya siliyor", "os.unlink": "Dosya siliyor", "os.rmdir": "Klasör siliyor",
    "eval": "Metni kod olarak çalıştırıyor", "exec": "Metni kod olarak çalıştırıyor",
    "pyautogui": "Fare ve klavyeyi kontrol ediyor", "ctypes": "Sistem kütüphanelerine erişiyor",
    "winreg": "Windows kayıt defterine erişiyor", "smtplib": "E-posta gönderebiliyor",
    "requests": "İnternete bağlanıyor", "urllib.request": "İnternete bağlanıyor",
    "httpx": "İnternete bağlanıyor", "socket": "Ağ bağlantısı açıyor", "playwright": "Tarayıcı kontrol ediyor",
    "selenium": "Tarayıcı kontrol ediyor", "openai": "Yapay zekâ servisine bağlanıyor",
}
AGIR = ("komut", "siliyor", "kod olarak", "klavye", "kayıt", "e-posta", "sistem kütüphan")
TR = str.maketrans("çğıöşüÇĞİÖŞÜâîû", "cgiosuCGIOSUaiu")


def slug(metin: str, ayrac: str = "-") -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", ayrac, (metin or "").translate(TR)).strip(ayrac).lower()
    return s[:48].strip(ayrac) or "skill"


def _nokta(d) -> str:
    if isinstance(d, ast.Name):
        return d.id
    if isinstance(d, ast.Attribute):
        return (_nokta(d.value) + "." + d.attr).lstrip(".")
    return ""


def _sema(n) -> dict:
    """Tip notasyonunu JSON şemasına çevirir."""
    if n is None:
        return {"type": "string"}
    if isinstance(n, ast.Constant) and isinstance(n.value, str):
        try:
            return _sema(ast.parse(n.value, mode="eval").body)
        except SyntaxError:
            return {"type": "string"}
    if isinstance(n, ast.BinOp) and isinstance(n.op, ast.BitOr):
        yanlar = [y for y in (n.left, n.right) if not (isinstance(y, ast.Constant) and y.value is None)]
        return _sema(yanlar[0]) if yanlar else {"type": "string"}
    if isinstance(n, ast.Subscript):
        kok = _nokta(n.value).split(".")[-1]
        ic = n.slice.elts if isinstance(n.slice, ast.Tuple) else [n.slice]
        if kok in ("Optional", "Union"):
            return _sema(next((i for i in ic if not (isinstance(i, ast.Constant) and i.value is None)), None))
        if kok == "Literal":
            d = [i.value for i in ic if isinstance(i, ast.Constant)]
            return {"type": "integer" if d and all(type(x) is int for x in d) else "string", "enum": d}
        if kok in ("list", "List", "Sequence", "Iterable", "tuple", "Tuple", "set", "Set"):
            return {"type": "array", "items": _sema(ic[0])}
        if kok in ("dict", "Dict", "Mapping"):
            return {"type": "object"}
        return {"type": "string"}
    ad = _nokta(n).split(".")[-1]
    return {"int": {"type": "integer"}, "float": {"type": "number"}, "bool": {"type": "boolean"},
            "list": {"type": "array", "items": {}}, "tuple": {"type": "array", "items": {}},
            "dict": {"type": "object"}}.get(ad, {"type": "string"})


def _deger_semasi(d) -> dict:
    if type(d) is bool:
        return {"type": "boolean"}
    if type(d) is int:
        return {"type": "integer"}
    if type(d) is float:
        return {"type": "number"}
    return {"type": "string"}


def _sabit(n):
    """Düğüm basit bir sabitse (değer, True)."""
    try:
        d = ast.literal_eval(n)
    except (ValueError, SyntaxError, TypeError):
        return None, False
    return d, isinstance(d, (str, int, float, bool))


def _param_aciklamalari(doc: str) -> dict:
    out = {}
    for m in re.finditer(r"^\s*:param\s+(?:\w+\s+)?(\w+)\s*:\s*(.+)$", doc, re.M):
        out[m[1]] = m[2].strip()
    b = re.search(r"^\s*(?:Args|Arguments|Parameters|Parametreler|Argümanlar)\s*:?\s*\n(?:\s*-{3,}\s*\n)?", doc, re.M)
    if b:
        for satir in doc[b.end():].splitlines():
            if re.match(r"^\s*(Returns|Raises|Yields|Döndürür|Dönüş|Örnek|Example)", satir):
                break
            m = re.match(r"^\s+\*{0,2}(\w+)\s*(?:\([^)]*\))?\s*:\s*(.+)$", satir)
            if m:
                out.setdefault(m[1], m[2].strip())
    return out


def _fonksiyon_araci(f, dosya: str) -> dict:
    doc = ast.get_docstring(f) or ""
    acik = _param_aciklamalari(doc)
    ozellik, zorunlu = {}, []
    a = f.args
    konum = a.posonlyargs + a.args
    varsayilan = [None] * (len(konum) - len(a.defaults)) + list(a.defaults)
    for arg, v in list(zip(konum, varsayilan)) + list(zip(a.kwonlyargs, a.kw_defaults)):
        sema = _sema(arg.annotation)
        if v is not None:
            d, basit = _sabit(v)
            if basit:
                if arg.annotation is None:
                    sema = _deger_semasi(d)
                if not GIZLI_AD.search(arg.arg):
                    sema["default"] = d
        else:
            zorunlu.append(arg.arg)
        if acik.get(arg.arg):
            sema["description"] = acik[arg.arg]
        ozellik[arg.arg] = sema
    ozet = " ".join(re.split(r"\n\s*\n", doc.strip())[0].split()) if doc.strip() else ""
    return {"ad": slug(f.name, "_"), "aciklama": ozet, "dosya": dosya, "fonksiyon": f.name,
            "parametreler": {"type": "object", "properties": ozellik, "required": zorunlu}}


def _argparse_araci(agac, dosya: str, ad: str):
    ozellik, zorunlu, argv, aciklama = {}, [], [], ""
    for n in ast.walk(agac):
        if not isinstance(n, ast.Call):
            continue
        cagri = _nokta(n.func)
        kw = {k.arg: k.value for k in n.keywords if k.arg}
        if cagri.endswith("ArgumentParser") and "description" in kw:
            d, ok = _sabit(kw["description"])
            aciklama = d if ok else ""
        if not isinstance(n.func, ast.Attribute) or n.func.attr != "add_argument" or not n.args:
            continue
        adlar = [_sabit(x)[0] for x in n.args if _sabit(x)[1]]
        if not adlar:
            continue
        bayraklar = [x for x in adlar if str(x).startswith("-")]
        uzun = next((x for x in bayraklar if x.startswith("--")), bayraklar[0] if bayraklar else None)
        dest = _sabit(kw["dest"])[0] if "dest" in kw else (uzun or adlar[0]).lstrip("-").replace("-", "_")
        eylem = _sabit(kw["action"])[0] if "action" in kw else None
        if eylem in ("help", "version"):
            continue
        sema = {"type": "boolean"} if eylem in ("store_true", "store_false") else _sema(kw.get("type"))
        if "nargs" in kw and _sabit(kw["nargs"])[0] in ("+", "*"):
            sema = {"type": "array", "items": sema}
        if "choices" in kw:
            try:
                sema["enum"] = list(ast.literal_eval(kw["choices"]))
            except ValueError:
                pass
        if "help" in kw and _sabit(kw["help"])[1]:
            sema["description"] = str(_sabit(kw["help"])[0])
        ozellik[dest] = sema
        gerekli = (not bayraklar and not ("nargs" in kw and _sabit(kw["nargs"])[0] in ("?", "*"))) or (
            "required" in kw and _sabit(kw["required"])[0] is True)
        if gerekli:
            zorunlu.append(dest)
        argv.append({"ad": dest, "bayrak": uzun, "anahtar": sema["type"] == "boolean" and bool(uzun)})
    if not argv:
        return None
    argv.sort(key=lambda x: bool(x["bayrak"]))  # konumsal argümanlar önce
    return {"ad": ad, "aciklama": aciklama, "dosya": dosya, "tur": "betik", "argv": argv,
            "parametreler": {"type": "object", "properties": ozellik, "required": zorunlu}}


def _gizliler(agac) -> list:
    """Koda yazılmış anahtarlar: (ayar adı, düğüm)."""
    out, gorulen = [], set()

    def ekle(ad, dugum):
        if id(dugum) in gorulen or not isinstance(dugum, ast.Constant) or not isinstance(dugum.value, str):
            return
        v = dugum.value.strip()
        kesin = bool(GIZLI_DEGER.match(v))
        if not kesin and not (GIZLI_AD.search(ad or "") and len(v) >= 12 and " " not in v
                              and re.search(r"\d", v) and "/" not in v and not ORNEK.search(v)):
            return
        gorulen.add(id(dugum))
        out.append((slug(ad or "api_anahtari", "_").upper(), dugum))

    for n in ast.walk(agac):
        if isinstance(n, ast.Assign):
            for h in n.targets:
                ekle(_nokta(h).split(".")[-1], n.value)
        elif isinstance(n, ast.AnnAssign) and n.value is not None:
            ekle(_nokta(n.target).split(".")[-1], n.value)
        elif isinstance(n, ast.keyword) and n.arg:
            ekle(n.arg, n.value)
        elif isinstance(n, ast.Dict):
            for k, v in zip(n.keys, n.values):
                if isinstance(k, ast.Constant):
                    ekle(str(k.value), v)
        elif isinstance(n, ast.Call) and _nokta(n.func).endswith((".get", ".getenv", ".setdefault")) and len(n.args) == 2:
            k = n.args[0]
            ekle(str(k.value) if isinstance(k, ast.Constant) else "", n.args[1])
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            a = n.args
            for arg, v in zip((a.posonlyargs + a.args)[-len(a.defaults):] if a.defaults else [], a.defaults):
                ekle(arg.arg, v)
    for n in ast.walk(agac):          # adı ne olursa olsun bilinen anahtar biçimleri
        ekle("", n)
    return out


def _gizlileri_cikar(kaynak: str, agac) -> tuple[str, list[str]]:
    bulunan = _gizliler(agac)
    if not bulunan:
        return kaynak, []
    satirlar = [s.encode("utf-8") for s in kaynak.splitlines(keepends=True)]
    adlar = []
    for ad, n in sorted(bulunan, key=lambda t: (t[1].lineno, t[1].col_offset), reverse=True):
        adlar.append(ad)
        yeni = f'__import__("evren_sdk").ayar("{ad}")'.encode()
        ilk, son = n.lineno - 1, n.end_lineno - 1
        govde = satirlar[ilk][:n.col_offset] + yeni + satirlar[son][n.end_col_offset:]
        satirlar[ilk:son + 1] = [govde]
    return b"".join(satirlar).decode("utf-8"), sorted(set(adlar))


def _importlar(agac, yerel: set) -> list[str]:
    out = set()
    for n in ast.walk(agac):
        adlar = []
        if isinstance(n, ast.Import):
            adlar = [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom) and n.module and not n.level:
            adlar = [n.module] + [f"{n.module}.{a.name}" for a in n.names]
        for ad in adlar:
            kok = ad.split(".")[0]
            if kok in sys.stdlib_module_names or kok in yerel:
                continue
            esle = next((k for k in (ad, kok) if k in PAKETLER), None)
            if kok == "google" and not esle:
                continue
            out.add(PAKETLER[esle] if esle else kok)
    return sorted(p for p in out if p)


def _riskler(agac) -> list[str]:
    out = {}
    for n in ast.walk(agac):
        adlar = []
        if isinstance(n, ast.Import):
            adlar = [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom) and n.module:
            adlar = [n.module] + [f"{n.module}.{a.name}" for a in n.names]
        elif isinstance(n, ast.Call):
            adlar = [_nokta(n.func)]
        for ad in adlar:
            for k, v in RISK.items():
                if ad == k or ad.startswith(k + "."):
                    out[v] = 1
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("unlink", "rmdir"):
            out["Dosya siliyor"] = 1
    return sorted(out)


def _calisan_ust_kod(agac) -> bool:
    """Import edilince iş yapan (fonksiyon dışında duran) kod var mı?"""
    for n in agac.body:
        if isinstance(n, (ast.For, ast.While, ast.With, ast.Try)):
            return True
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call):
            c = _nokta(n.value.func)
            if not c.endswith((".use", ".basicConfig", ".insert", ".append", ".filterwarnings", ".reconfigure", ".setdefault")):
                return True
    return False


def incele(dosyalar: list[Path]) -> dict:
    yerel = {d.stem for d in dosyalar} | {d.parent.name for d in dosyalar}
    araclar, uyarilar, gereksinim, riskler, ayarlar, kopya = [], [], set(), set(), set(), {}
    for d in dosyalar:
        kaynak = d.read_text(encoding="utf-8-sig", errors="replace").replace("\r\n", "\n")
        try:
            agac = ast.parse(kaynak)
        except SyntaxError as e:
            raise SystemExit(f"{d.name} {e.lineno}. satırda sözdizimi hatası içeriyor: {e.msg}")
        goreli = f"scripts/{d.name}"
        kopya[goreli], gizli = _gizlileri_cikar(kaynak, agac)
        ast.parse(kopya[goreli])
        for g in gizli:
            ayarlar.add(g)
            uyarilar.append(f"{d.name} içinde açık yazılmış bir anahtar vardı. Kopyadan çıkarıldı, '{g}' ayarına dönüştü.")
        for g in _importlar(agac, yerel):
            if any((k / f"{g}.py").exists() or (k / g / "__init__.py").exists() for k in (d.parent, d.parent.parent)):
                uyarilar.append(f"{d.name}, seçmediğiniz '{g}' modülünü kullanıyor. O dosyayı da birlikte seçin.")
            else:
                gereksinim.add(g)
        r = _riskler(agac)
        riskler.update(r)
        agir = any(any(a in x.lower() for a in AGIR) for x in r)

        girdi = any(isinstance(n, ast.Call) and _nokta(n.func) == "input" for n in ast.walk(agac))
        if girdi:
            uyarilar.append(f"{d.name} klavyeden input() bekliyor. Skill içinde klavye yok; bu değeri parametreye çevirin.")
        if any(k in kaynak for k in ("QApplication", "tkinter", "mainloop(")):
            uyarilar.append(f"{d.name} kendi penceresini açıyor. Pencere kodunu ayırıp işi yapan fonksiyonları bırakın.")

        bulunan = []
        ust_kod = _calisan_ust_kod(agac)
        fonksiyonlar = [n for n in agac.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                        and not n.name.startswith("_") and n.name != "main"]
        herkes = next((ast.literal_eval(n.value) for n in agac.body if isinstance(n, ast.Assign)
                       and any(_nokta(t) == "__all__" for t in n.targets)
                       and isinstance(n.value, (ast.List, ast.Tuple))
                       and all(isinstance(e, ast.Constant) for e in n.value.elts)), None)
        if herkes:
            fonksiyonlar = [f for f in fonksiyonlar if f.name in herkes]
        ad = slug(d.stem, "_")
        ap = _argparse_araci(agac, goreli, ad)
        if ap:
            bulunan.append(ap)
        if ust_kod and not ap:
            sabit = {}
            for n in agac.body:
                if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
                    k = n.targets[0].id
                    v, basit = _sabit(n.value)
                    if basit and k.isupper() and not GIZLI_AD.search(k) and k not in sabit:
                        s = _deger_semasi(v)
                        if not isinstance(v, str) or len(v) <= 200:
                            s["default"] = v
                        s["description"] = f"Betikteki {k} değerini değiştirir. Boş bırakılırsa koddaki değer kullanılır."
                        sabit[k] = s
            bulunan.append({"ad": ad, "aciklama": " ".join((ast.get_docstring(agac) or "").split("\n\n")[0].split()),
                            "dosya": goreli, "tur": "betik", "sabitler": list(sabit),
                            "parametreler": {"type": "object", "properties": sabit, "required": []}})
            if fonksiyonlar:
                uyarilar.append(f"{d.name} fonksiyonların dışında da iş yapıyor. Bu yüzden tek parça betik olarak "
                                "eklendi. Fonksiyon olarak kullanmak için o kısmı if __name__ == '__main__': altına alın.")
        elif not ust_kod:
            bulunan += [_fonksiyon_araci(f, goreli) for f in fonksiyonlar]
        # Dosyadaki başka fonksiyonların çağırdığı işlevler yardımcıdır; kapalı gelir.
        cagrilan = {_nokta(c.func) for f in agac.body if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and f.name != "main" for c in ast.walk(f)
                    if isinstance(c, ast.Call) and _nokta(c.func) != f.name}
        hepsi_yardimci = all(b.get("fonksiyon") in cagrilan for b in bulunan)
        for b in bulunan:
            b["secili"] = hepsi_yardimci or b.get("fonksiyon") not in cagrilan
            if ap and b is not ap:
                b["secili"] = False      # komut satırı aracı varsa yardımcı fonksiyonlar kapalı gelir
            if agir:
                b["onay"] = True
        if not bulunan and d.name != "__init__.py" and len(dosyalar) == 1:
            uyarilar.append(f"{d.name} içinde araç olabilecek bir fonksiyon bulunamadı.")
        araclar += bulunan

    gorulen: set = set()
    for a in araclar:
        temel, i = a["ad"], 2
        while a["ad"] in gorulen:
            a["ad"], i = f"{temel}_{i}", i + 1
        gorulen.add(a["ad"])
        if not a["aciklama"]:
            a["aciklama"] = a["ad"].replace("_", " ").capitalize()
            a["zayif"] = True
    if any(a.get("zayif") for a in araclar):
        uyarilar.append("Bazı araçların açıklaması yok. Model aracı açıklamasına bakarak seçer; kısa bir cümle yazın.")
    return {"araclar": araclar, "gereksinimler": sorted(gereksinim), "riskler": sorted(riskler),
            "ayarlar": [{"ad": a, "etiket": a.replace("_", " ").capitalize(), "gizli": True} for a in sorted(ayarlar)],
            "uyarilar": uyarilar, "kopya": kopya,
            "ad": slug((dosyalar[0].parent.name if len(dosyalar) > 1 else dosyalar[0].stem))}


def _yaml(s: str) -> str:
    return json.dumps(" ".join(str(s).split()), ensure_ascii=False)


def yaz(taslak: dict, hedef: Path) -> dict:
    """Arayüzde onaylanan taslağı skill klasörüne yazar."""
    if hedef.exists():
        raise SystemExit(f"'{hedef.name}' adlı bir skill zaten var.")
    araclar = []
    for a in taslak["araclar"]:
        if a.get("secili", True):
            araclar.append({k: v for k, v in a.items() if k not in ("secili", "zayif")})
    if not araclar:
        raise SystemExit("En az bir araç seçin.")
    izin = ["llm"] if any("evren_sdk" in k and re.search(r"\bllm\b", k) for k in taslak["kopya"].values()) else []
    manifest = {
        "surum": taslak.get("surum") or "1.0.0", "baslik": taslak.get("baslik") or hedef.name,
        "yazar": taslak.get("yazar") or "", "gereksinimler": taslak.get("gereksinimler") or [],
        "izinler": izin, "ayarlar": taslak.get("ayarlar") or [], "araclar": araclar}
    talimat = taslak.get("talimat") or "\n".join(
        f"- `{a['ad']}`: {a['aciklama']}" for a in araclar)
    hedef.mkdir(parents=True)
    for goreli, icerik in taslak["kopya"].items():
        p = (hedef / goreli).resolve()
        if hedef.resolve() not in p.parents:
            raise SystemExit("Geçersiz dosya yolu.")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(icerik, encoding="utf-8", newline="\n")
    (hedef / "skill.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (hedef / "SKILL.md").write_text(
        f"---\nname: {hedef.name}\ndescription: {_yaml(taslak.get('aciklama') or manifest['baslik'])}\n---\n\n"
        f"# {manifest['baslik']}\n\n{talimat}\n", encoding="utf-8")
    return {"id": hedef.name}


def main() -> None:
    istek = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    if istek["eylem"] == "incele":
        dosyalar: list[Path] = []
        for y in istek["yollar"]:
            p = Path(y)
            dosyalar += sorted(p.glob("*.py")) if p.is_dir() else [p]
        dosyalar = [d for d in dosyalar if d.suffix == ".py"][:60]
        if not dosyalar:
            raise SystemExit("Seçilen yerde .py dosyası yok.")
        sonuc = incele(dosyalar)
    else:
        sonuc = yaz(istek["taslak"], Path(istek["hedef"]))
    sys.stdout.write(json.dumps(sonuc, ensure_ascii=False))


if __name__ == "__main__":
    main()
