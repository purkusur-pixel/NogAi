"""FreeCAD ile parametrik parça modeli ve ölçülü teknik resim üretir.

cizim_hazirla  : modelin yazdığı FreeCAD kodunu denetler, .py dosyası olarak kaydeder (çalıştırmaz)
cizim_calistir : kullanıcı onayladıktan sonra dosyayı FreeCAD'in komut satırıyla çalıştırır
"""
from __future__ import annotations

import ast
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from evren_sdk import ayar, cikti_klasoru, girdi_yolu

BURASI = Path(__file__).resolve().parent
ISARET = "# ==== EVREN ÇİZİM MOTORU ===="
WIN = os.name == "nt"
UYARI = "Bu çizim taslaktır. Üretimden önce bir mühendis ölçüleri, toleransları, malzemeyi ve dayanımı kontrol etmelidir."
KURULUM = """FreeCAD bu bilgisayarda bulunamadı. Ücretsizdir, bir kez kurulur (yaklaşık 430 MB indirme):

@@YOL@@

Kurulumdan sonra başka ayar gerekmez, skill FreeCAD'i kendisi bulur. Taşınabilir (.7z) sürümü kullanıyorsanız
Ayarlar > Skill'ler > Teknik çizim > FreeCAD yolu alanına klasörünü yazın.""".replace("@@YOL@@", """1. Yol (Windows 10/11): Terminalde `winget install -e --id FreeCAD.FreeCAD`
2. Yol: https://www.freecad.org/downloads.php adresinden Windows kurulum dosyasını indirip çalıştırın.""" if WIN else """1. Yol: https://www.freecad.org/downloads.php adresinden Mac sürümünü indirip Uygulamalar klasörüne sürükleyin.
2. Yol (Homebrew kuruluysa): Terminalde `brew install --cask freecad`""" if sys.platform == "darwin" else """1. Yol: Terminalde `sudo apt install freecad`
2. Yol: https://www.freecad.org/downloads.php adresinden Linux sürümünü indirin.""")


# ------------------------------------------------------------------ FreeCAD'i bulma
def _surum(yol: Path) -> tuple:
    m = re.search(r"FreeCAD[ _-]?v?(\d+(?:\.\d+)*)", str(yol), re.I)
    return tuple(int(x) for x in m[1].split(".")) if m else (0,)


def _klasorden(p: Path) -> Path | None:
    """Verilen dosya veya klasörden komut satırı programına ulaşır."""
    adlar = ("freecadcmd.exe", "FreeCADCmd.exe") if WIN else ("freecadcmd", "FreeCADCmd")
    if p.is_file():
        if p.stem.lower() in ("freecadcmd",):
            return p
        p = p.parent
    for alt in ("bin", ".", "Contents/Resources/bin"):
        for a in adlar:
            if (p / alt / a).is_file():
                return (p / alt / a).resolve()
    if p.is_dir():
        for d in sorted(p.glob("FreeCAD*"), key=_surum, reverse=True):
            if d.is_dir() and d != p and (y := _klasorden(d)):
                return y
    return None


def _kayit_defteri() -> list[Path]:
    if not WIN:
        return []
    import winreg
    out = []
    for kok in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for dal in (r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall", r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"):
            try:
                with winreg.OpenKey(kok, dal) as k:
                    for i in range(winreg.QueryInfoKey(k)[0]):
                        ad = winreg.EnumKey(k, i)
                        if "freecad" not in ad.lower():
                            continue
                        with winreg.OpenKey(k, ad) as a:
                            for alan in ("InstallLocation", "DisplayIcon"):
                                try:
                                    d = str(winreg.QueryValueEx(a, alan)[0]).split(",")[0].strip('" ')
                                    if d:
                                        out.append(Path(d))
                                except OSError:
                                    pass
            except OSError:
                pass
    return out


def freecad_bul() -> Path | None:
    elle = str(ayar("FREECAD_YOLU", "")).strip().strip('"')
    if elle:
        y = _klasorden(Path(elle).expanduser())
        if not y:
            raise RuntimeError(f"FreeCAD yolu ayarındaki yerde freecadcmd bulunamadı: {elle}")
        return y
    for ad in ("freecadcmd", "FreeCADCmd"):
        if y := shutil.which(ad):
            return Path(y)
    adaylar = _kayit_defteri()
    if WIN:
        kokler = [os.environ.get(k) for k in ("ProgramFiles", "ProgramW6432", "ProgramFiles(x86)")]
        kokler += [os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs"), os.path.join(os.environ.get("LOCALAPPDATA", ""), "FreeCAD")]
        for k in dict.fromkeys(k for k in kokler if k):
            adaylar += [Path(x) for x in glob.glob(os.path.join(glob.escape(k), "FreeCAD*"))]
    else:
        adaylar += [Path("/Applications/FreeCAD.app"), Path("/usr/lib/freecad"), Path("/usr/local/bin"), *map(Path, glob.glob("/opt/FreeCAD*"))]
    bulunan = [y for a in adaylar if (y := _klasorden(a))]
    return max(bulunan, key=_surum) if bulunan else None


def _ortam() -> dict:
    e = {k: v for k, v in os.environ.items() if k.upper() not in ("PYTHONHOME", "PYTHONPATH", "PYTHONSTARTUP")}
    e["PYTHONUTF8"] = "1"
    if not WIN:
        e.update(QT_QPA_PLATFORM="offscreen", LC_ALL="C.UTF-8")
    return e


def freecad_durumu() -> str:
    """FreeCAD kurulu mu, hangi sürüm; kurulu değilse nasıl kurulacağını anlatır."""
    y = freecad_bul()
    if not y:
        return KURULUM
    try:
        r = subprocess.run([str(y), "--version"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
                           stdin=subprocess.DEVNULL, env=_ortam(), creationflags=0x08000000 if WIN else 0)
        surum = next((s for s in (r.stdout + r.stderr).splitlines() if "FreeCAD" in s), "sürümü okunamadı").strip()
    except subprocess.TimeoutExpired:
        surum = "sürümü okunamadı (yanıt vermedi)"
    return f"FreeCAD hazır: {surum}\n{y}"


# ------------------------------------------------------------------ kodu denetleme
IZINLI_MODUL = {"math", "FreeCAD", "Part"}
YASAK_AD = {"open", "exec", "eval", "compile", "input", "globals", "locals", "vars", "getattr", "setattr", "delattr", "breakpoint",
            "memoryview", "help", "exit", "quit"}
YASAK_UYE = {"save", "saveAs", "saveCopy", "export", "exportStep", "exportStl", "exportBrep", "exportIges", "write", "read", "insert",
             "openDocument", "open", "loadFile", "closeDocument", "ParamGet", "addImport", "importBrep", "importStep", "system", "popen",
             "addDocumentObserver", "Console", "runMacro", "dumpContent", "restoreContent", "recompute_script"}


def _denetle(kod: str) -> ast.Module:
    try:
        agac = ast.parse(kod)
    except SyntaxError as e:
        raise ValueError(f"Kodda yazım hatası, {e.lineno}. satır: {e.msg}: {(e.text or '').strip()}") from None
    for n in agac.body:
        if isinstance(n, (ast.Assign, ast.AnnAssign, ast.FunctionDef, ast.Import, ast.ImportFrom)) or (
                isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)):
            continue
        raise ValueError(f"{n.lineno}. satır: en üst düzeyde yalnızca atama, fonksiyon ve import olabilir.")
    for n in ast.walk(agac):
        ad = ""
        if isinstance(n, ast.Import):
            ad = next((a.name for a in n.names if a.name not in IZINLI_MODUL), "")
        elif isinstance(n, ast.ImportFrom):
            ad = "" if n.module in IZINLI_MODUL and not n.level else (n.module or ".")
        elif isinstance(n, ast.Name) and (n.id in YASAK_AD or n.id.startswith("__")):
            ad = n.id
        elif isinstance(n, ast.Attribute) and (n.attr in YASAK_UYE or n.attr.startswith("__")):
            ad = n.attr
        if ad:
            raise ValueError(f"{n.lineno}. satır: '{ad}' çizim kodunda kullanılamaz. Dosya kaydetme ve çalıştırma işini skill yapar; "
                             f"yalnızca {', '.join(sorted(IZINLI_MODUL))} modülleri kullanılabilir.")
    ust = {t.id for n in agac.body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
    if "PARAMETRELER" not in ust or "BILGI" not in ust:
        raise ValueError("Kodda BILGI ve PARAMETRELER sözlükleri bulunmalı (SKILL.md örneğine bakın).")
    if not any(isinstance(n, ast.FunctionDef) and n.name == "modelle" and len(n.args.args) == 1 for n in agac.body):
        raise ValueError("Kodda modelle(m) fonksiyonu bulunmalı.")
    return agac


def _sabit(agac: ast.Module, ad: str, bos):
    for n in agac.body:
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == ad for t in n.targets):
            try:
                return ast.literal_eval(n.value)
            except ValueError:
                raise ValueError(f"{ad} yalnızca düz değerlerden oluşmalı (hesap için \"en/2\" gibi metin yazın).") from None
    return bos


def _parametre_degistir(kod: str, yeni: dict) -> str:
    """PARAMETRELER içindeki değerleri kaynak metinde değiştirir; kullanıcının verdiği değer 'verildi' olur."""
    agac = ast.parse(kod)
    sozluk = next((n.value for n in agac.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "PARAMETRELER"), None)
    if not isinstance(sozluk, ast.Dict):
        raise ValueError("PARAMETRELER sözlüğü okunamadı.")
    yerler = {k.value: v for k, v in zip(sozluk.keys, sozluk.values) if isinstance(k, ast.Constant)}
    satirlar = [s.encode("utf-8") for s in kod.split("\n")]
    bas = [0]
    for s in satirlar:
        bas.append(bas[-1] + len(s) + 1)
    ham = kod.encode("utf-8")
    degisim = []
    for ad, deger in yeni.items():
        if ad not in yerler:
            raise ValueError(f"'{ad}' adlı parametre yok. Olanlar: {', '.join(yerler)}")
        v = yerler[ad]
        t = ast.literal_eval(v)
        t = list(t) if isinstance(t, (tuple, list)) else [t]
        t += ["mm", "varsayim", ""][len(t) - 1:]
        if isinstance(deger, str):
            try:
                deger = float(deger.replace(",", "."))
            except ValueError:
                pass                                  # ifade de olabilir: "en/2"
        if isinstance(deger, float) and deger.is_integer():
            deger = int(deger)
        t[0], t[2] = deger, "verildi"
        metin = "(" + ", ".join(json.dumps(x, ensure_ascii=False) for x in t) + ")"
        degisim.append((bas[v.lineno - 1] + v.col_offset, bas[v.end_lineno - 1] + v.end_col_offset, metin.encode("utf-8")))
    for a, b, m in sorted(degisim, reverse=True):
        ham = ham[:a] + m + ham[b:]
    return ham.decode("utf-8")


def _ozet(veri: bytes) -> str:
    return hashlib.sha256(veri).hexdigest()[:12]


def _dosya_adi(s: str) -> str:
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", str(s)).strip(" .")
    return (s or "cizim")[:60]


def _klasor(ad: str) -> Path:
    """Bitmiş çizimin üzerine yazmaz; yarım kalmış denemenin klasörünü yeniden kullanır."""
    kok, n = cikti_klasoru(), 1
    while True:
        k = kok / (ad if n == 1 else f"{ad}-{n}")
        if not (k / f"{ad}.FCStd").exists():
            k.mkdir(parents=True, exist_ok=True)
            return k
        n += 1


def cizim_hazirla(kod: str = "", dosya: str = "", parametreler: dict | None = None) -> str:
    """Çizim kodunu denetler ve çalıştırmadan .py olarak kaydeder."""
    if dosya:
        kod = girdi_yolu(dosya).read_text(encoding="utf-8-sig").split(ISARET)[0]
    elif not kod.strip():
        raise ValueError("kod veya dosya verilmeli.")
    kod = re.sub(r"^\s*```(?:python)?\s*\n|\n```\s*$", "", kod.replace("\r\n", "\n")).split(ISARET)[0].rstrip() + "\n"
    _denetle(kod)
    if isinstance(parametreler, str):
        parametreler = json.loads(parametreler)
    if parametreler:
        kod = _parametre_degistir(kod, parametreler)
    agac = _denetle(kod)
    bilgi, par, eksik = _sabit(agac, "BILGI", {}), _sabit(agac, "PARAMETRELER", {}), _sabit(agac, "EKSIKLER", [])
    if not par:
        raise ValueError("PARAMETRELER boş. Bütün ölçüler parametre olarak yazılmalı.")
    liste = []
    for ad, t in par.items():
        t = list(t) if isinstance(t, (tuple, list)) else [t]
        t += ["mm", "varsayim", ""][len(t) - 1:]
        if t[2] not in ("verildi", "varsayim", "hesap"):
            raise ValueError(f"{ad}: kaynak 'verildi', 'varsayim' veya 'hesap' olmalı.")
        liste.append((ad, *t[:4]))
    ad = _dosya_adi(bilgi.get("ad") or "cizim")
    hedef = _klasor(ad) / f"{ad}.py"
    veri = (kod + "\n\n" + (BURASI / "motor.py").read_text(encoding="utf-8")).encode("utf-8")
    hedef.write_bytes(veri)
    satir = lambda l: "\n".join(f"- {a} = {d} {b}: {c}" for a, d, b, _, c in l) or "- yok"
    fc = freecad_bul()
    return "\n".join([
        f"Kod denetlendi ve kaydedildi, henüz çalıştırılmadı: {hedef}", f"onay_kodu: {_ozet(veri)}", "",
        "Kullanıcının verdiği ölçüler:", satir([x for x in liste if x[3] == "verildi"]),
        "Hesaplanan:", satir([x for x in liste if x[3] == "hesap"]),
        "VARSAYILAN ölçüler (kullanıcıya göster, onaylat):", satir([x for x in liste if x[3] == "varsayim"]),
        "Verilmeyen ve çizilmeyen bilgiler:", "\n".join(f"- {e}" for e in eksik) or "- yok", "",
        f"Sıradaki adım: cizim_calistir(dosya, onay_kodu). FreeCAD: {fc}" if fc else KURULUM])


# ------------------------------------------------------------------ çalıştırma
def _kos(program: Path, betik: bytes, ad: str) -> tuple[dict, Path]:
    gecici = Path(tempfile.mkdtemp(prefix="evren-cizim-"))
    (gecici / "model.py").write_bytes(betik)
    sinir = max(30, int(float(ayar("SURE_SINIRI", 300))))
    kayit = gecici / "_kayit.txt"
    with open(kayit, "wb") as k:
        p = subprocess.Popen([str(program), "model.py"], cwd=gecici, stdin=subprocess.DEVNULL, stdout=k, stderr=subprocess.STDOUT,
                             env={**_ortam(), "EVREN_CIZIM_CIKTI": str(gecici), "EVREN_CIZIM_AD": ad}, creationflags=0x08000000 if WIN else 0)
        bas, bitis = time.time(), None
        while p.poll() is None:
            if time.time() - bas > sinir:
                p.kill(), p.wait()
                raise RuntimeError(f"FreeCAD {sinir} saniyede bitiremedi ve durduruldu. Modeli sadeleştirin veya skill ayarından süreyi artırın.")
            if bitis is None and (gecici / "_sonuc.json").exists():
                bitis = time.time()
            if bitis and time.time() - bitis > 15:      # sonuç yazıldı ama program kapanmadı
                p.kill(), p.wait()
                break
            time.sleep(0.2)
    sonuc = gecici / "_sonuc.json"
    if not sonuc.exists():
        cikti = kayit.read_text(encoding="utf-8", errors="replace")
        cikti = "\n".join(s for s in cikti.splitlines() if s.strip() and not re.match(r"\s*\(\d+ %\)|Recompute", s))
        shutil.rmtree(gecici, ignore_errors=True)
        raise RuntimeError(f"FreeCAD sonuç üretmeden kapandı (kod {p.returncode}):\n{cikti[-1500:]}")
    return json.loads(sonuc.read_text(encoding="utf-8")), gecici


def _s(x, b=2) -> str:
    return "-" if x is None else f"{x:.{b}f}".rstrip("0").rstrip(".").replace(".", ",") if b else f"{x:.0f}"


def _rapor(s: dict) -> str:
    durum = {"tamam": "tamam", "hata": "**HATALI**", "uyari": "karşılaştırılmadı"}
    par = "\n".join(f"| {a} | {_s(p['deger'], 3)} {p['birim']} | {'**VARSAYIM**' if p['varsayim'] else {'verildi': 'verildi', 'hesap': 'hesaplandı'}[p['kaynak']]} | {p['formul'] or ''} | {p['aciklama']} |"
                    for a, p in s["parametreler"].items())
    parca = "\n".join(f"| {p['ad']} | {p['adet']} | {p['malzeme'] or 'belirtilmedi'} | {' x '.join(_s(b) for b in p['boyut_mm'])} | {_s(p['hacim_mm3'] / 1000)} |" for p in s["parcalar"])
    kont = "\n".join(f"| {k['ad']} | {_s(k.get('olculen'), 3)} | {_s(k.get('beklenen'), 3)} | {durum[k['durum']]} {k.get('not', '')} |" for k in s["kontroller"])
    liste = lambda l: "\n".join(f"- {x}" for x in l) or "- yok"
    return f"""# {s['bilgi'].get('baslik') or s['ad']}

**{UYARI}**

FreeCAD {s['freecad']}, kâğıt {s['sayfa']['kagit']}, ölçek {'%s:1' % _s(s['sayfa']['olcek']) if s['sayfa']['olcek'] >= 1 else '1:%s' % _s(1 / s['sayfa']['olcek'])}

## Ölçüler
| Parametre | Değer | Kaynak | Formül | Açıklama |
|---|---|---|---|---|
{par}

## Verilmeyen ve çizilmeyen bilgiler
{liste(s['eksikler'])}

## Parçalar
| Parça | Adet | Malzeme | Dış boyut (mm) | Hacim (cm³) |
|---|---|---|---|---|
{parca}

## Denetim
Ölçüler üretilen modelin izdüşümünden okunup beklenen değerle karşılaştırıldı. {s['techdraw_olcu']}/{s['olcu_sayisi']} ölçü ayrıca FreeCAD'in TeknikResim sayfasında da ölçülüp aynı bulundu.

| Denetim | Ölçülen | Beklenen | Sonuç |
|---|---|---|---|
{kont}

## Uyarılar
{liste(s['uyarilar'])}
"""


def cizim_calistir(dosya: str, onay_kodu: str) -> str:
    """Hazırlanmış çizim dosyasını FreeCAD ile çalıştırır; çıktıları dosyanın klasörüne koyar."""
    yol = girdi_yolu(dosya)
    veri = yol.read_bytes()
    if ISARET.encode("utf-8") not in veri:
        raise ValueError("Bu dosya cizim_hazirla ile üretilmemiş. Önce cizim_hazirla(dosya=...) çağırın.")
    if _ozet(veri) != str(onay_kodu).strip():
        raise ValueError("Dosya hazırlandıktan sonra değişmiş veya onay kodu yanlış. cizim_hazirla(dosya=...) ile yeniden denetleyin.")
    metin = veri.decode("utf-8")
    kod, motor = metin.split(ISARET, 1)
    _denetle(kod)
    if ISARET + motor != (BURASI / "motor.py").read_text(encoding="utf-8"):
        raise ValueError("Dosyanın ortak bölümü bu skill sürümüyle aynı değil. cizim_hazirla(dosya=...) ile yenileyin.")
    program = freecad_bul()
    if not program:
        raise RuntimeError(KURULUM)
    print(f"FreeCAD çalışıyor: {program}")
    ad = yol.stem
    s, gecici = _kos(program, veri, ad)
    try:
        if not s["ok"]:
            raise RuntimeError("Çizim üretilemedi: " + s["hata"] + "".join("\n  " + i for i in s["iz"])
                               + "\nKodu düzeltip cizim_hazirla ile yeniden hazırlayın; ölçüyü tutturmak için parametre değerini değiştirmeyin.")
        import yazici
        print("PDF, DXF ve önizleme yazılıyor...")
        yazici.pdf(s, gecici / f"{ad}.pdf")
        yazici.dxf(s, gecici / f"{ad}.dxf")
        yazici.resim_png(gecici / f"{ad}.svg", gecici / f"{ad}-resim.png")
        yazici.onizleme(s["ag"], gecici / f"{ad}-onizleme.png")
        (gecici / f"{ad}-rapor.md").write_text(_rapor(s), encoding="utf-8")
        ozet = {k: v for k, v in s.items() if k not in ("ogeler", "ag", "dogrusal")}
        (gecici / f"{ad}.cizim.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=1), encoding="utf-8")
        hedef = yol.parent
        if (hedef / f"{ad}.FCStd").exists():          # önceki sonucu ezme
            hedef = _klasor(ad)
            shutil.copyfile(yol, hedef / yol.name)
        for u in (".FCStd", ".step", ".pdf", ".svg", ".dxf", "-resim.png", "-onizleme.png", "-rapor.md", ".cizim.json"):
            shutil.copyfile(gecici / (ad + u), hedef / (ad + u))
    finally:
        shutil.rmtree(gecici, ignore_errors=True)
    hatali = [k for k in s["kontroller"] if k["durum"] == "hata"]
    vars_ = [f"{a} = {_s(p['deger'], 3)} {p['birim']}" for a, p in s["parametreler"].items() if p["varsayim"]]
    return "\n".join([
        (f"DİKKAT: {len(hatali)} denetim HATALI, bu çizimi bitmiş sayma: " + "; ".join(f"{k['ad']}: {_s(k.get('olculen'), 3)}, beklenen {_s(k.get('beklenen'), 3)} {k.get('not', '')}" for k in hatali))
        if hatali else f"Çizim üretildi, {len(s['kontroller'])} denetimin hepsi tamam.",
        f"Klasör: {hedef}", f"Dış boyut: {' x '.join(_s(b) for b in s['genel_boyut_mm'])} mm, {s['sayfa']['kagit']}",
        "Varsayılan ölçüler: " + (", ".join(vars_) or "yok"), "Verilmeyen, çizilmeyen: " + ("; ".join(s["eksikler"]) or "yok"),
        "Uyarılar: " + ("; ".join(s["uyarilar"]) or "yok"), UYARI])
