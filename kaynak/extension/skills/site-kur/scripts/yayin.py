"""Sunucu ve masaüstü paketleri. Hiçbir yere yükleme yapmaz; zip ve kurulum adımları üretir."""
from __future__ import annotations

import json
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

from evren_sdk import cikti_yolu

import kitaplik as kt
import varlik
from ortak import (ATLA, KUNYE, NETLI, PYTHONLU, SKILL, WIN, Hata, bilgi, calis, gerekli, kunye_oku, ortam_python, ozel_klasor, proje_yolu, venv_python)

SABLON = SKILL / "yayin"
HEDEFLER = ("linux", "windows", "docker", "masaustu")
METIN = {".py", ".cs", ".cshtml", ".razor", ".js", ".mjs", ".ts", ".ejs", ".html", ".json", ".txt", ".yml", ".yaml", ".toml", ".ini", ".cfg", ".config", ".md", ".xml", ".env", ".csproj", ".ps1", ".sh"}
# Biçimi belli anahtarlar: bulunursa paket üretilmez.
KESIN = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{24,}|\bAKIA[0-9A-Z]{16}\b|\bgh[pousr]_[A-Za-z0-9]{36}\b|\bgithub_pat_\w{60,}|\bAIza[\w-]{35}\b|\bxox[bap]-[\w-]{20,}|\bnvapi-[\w-]{40,}")
OLASI = re.compile(r"""(?i)\b\w*(?:password|passwd|parola|sifre|secret|api_?key|token|gizli)\w*["']?\s*[:=]\s*["']([^"'\s{}<>$]{8,})["']""")


def _girer(g: Path) -> bool:
    ad = g.name.lower()
    if any(x in ATLA or x in ("veri", "statik-toplu", ".vscode", "ciktilar") for x in g.parts):
        return False
    if ad == ".env" or (ad.startswith(".env.") and ad != ".env.example"):
        return False
    return not ad.endswith((".pyc", ".log", ".sqlite3", ".sqlite3-journal", ".db", ".pfx", ".pem", ".key", ".evrenskill", ".user")) and ad not in (KUNYE, ".gitignore", ".ds_store")


def _dosyalar(p: Path) -> list[Path]:
    return [f for f in sorted(p.rglob("*")) if f.is_file() and not f.is_symlink() and _girer(f.relative_to(p))]


def gizli_tara(p: Path) -> tuple[list[str], list[str]]:
    kesin, olasi = [], []
    for f in _dosyalar(p):
        if (f.suffix.lower() not in METIN and f.name != ".env.example") or f.stat().st_size > 2_000_000 or f.name in ("package-lock.json", kt.KILIT):
            continue
        for i, s in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            yer = f"{f.relative_to(p).as_posix()}:{i}"
            if KESIN.search(s):
                kesin.append(yer)
            elif OLASI.search(s):
                olasi.append(yer)
    return kesin, olasi


def _doldur(metin: str, d: dict) -> str:
    return re.sub(r"@@(\w+)@@", lambda m: str(d[m[1]]), metin)


def _kopyala(p: Path, h: Path) -> None:
    for f in _dosyalar(p):
        y = h / f.relative_to(p)
        y.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, y)


def _zip(k: Path, hedef: Path, kok: str) -> Path:
    with zipfile.ZipFile(hedef, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(k.rglob("*")):
            if f.is_file():
                b = zipfile.ZipInfo.from_file(f, f"{kok}/{f.relative_to(k).as_posix()}")
                b.compress_type = zipfile.ZIP_DEFLATED
                # Windows'ta çalıştırma izni yoktur; Linux'ta gerekecek dosyalara elle verilir.
                calisir = f.suffix == ".sh" or f.stat().st_mode & 0o111 or f.read_bytes()[:4] == b"\x7fELF"
                b.external_attr = (0o100755 if calisir else 0o100644) << 16
                z.writestr(b, f.read_bytes())
    return hedef


def site_paketle(proje: str, hedef: str, alan_adi: str = "") -> str:
    """Projeyi sunucuya veya masaüstüne hazır paket yapar. Yükleme yapmaz."""
    p = proje_yolu(proje)
    k = kunye_oku(p)
    hedef = str(hedef).strip().lower()
    if hedef not in HEDEFLER:
        raise Hata("hedef: " + ", ".join(HEDEFLER))
    if alan_adi and not re.fullmatch(r"(?=.{4,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,24}", alan_adi):
        raise Hata("Alan adı ornek.com biçiminde olmalı (http:// ve / olmadan; Türkçe harfliyse xn-- hali).")
    t = k["teknoloji"]
    if t == "ozel":
        raise Hata("Bu proje özel komutla tanıtılmış; hazır paketleme yalnızca şablonlu teknolojilerde var. Yayın adımlarını projenin kendi belgesine göre hazırlayın.")
    kesin, olasi = gizli_tara(p)
    if kesin:
        raise Hata("Kodun içinde gizli anahtar var, paket üretilmedi: " + ", ".join(kesin[:10]) + ". Değeri .env dosyasına taşıyın; anahtar daha önce paylaşıldıysa yenileyin.")
    uyari = ("\nKontrol edin, koda yazılmış parola veya anahtar olabilir: " + ", ".join(olasi[:10])) if olasi else ""
    d = {"AD": k["ad"], "PORT": k["port"], "ALAN": alan_adi or "ornek.com", "TEK": t}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as g:
        c = Path(g) / "paket"
        c.mkdir()
        if hedef == "masaustu":
            y, notu = _masaustu(p, k, c, Path(g))
        else:
            y, notu = _sunucu(p, k, c, hedef, d)
    return f"Paket hazır: {y} ({y.stat().st_size / 1e6:.1f} MB)\n{notu}\nPakette .env, veritabanı ve günlük yok.{uyari}"


# ------------------------------------------------------------------ sunucu
def _calistirma(t: str) -> dict:
    """Sunucuda çalışacak komut. {k}: uygulama klasörü, {py}: venv python."""
    return {
        "fastapi": "-m uvicorn app.main:app --host 127.0.0.1 --port @@PORT@@",
        "flask": "-m waitress --listen=127.0.0.1:@@PORT@@ --trusted-proxy=127.0.0.1 --trusted-proxy-headers=x-forwarded-proto app:app",
        "django": "-m waitress --listen=127.0.0.1:@@PORT@@ --trusted-proxy=127.0.0.1 --trusted-proxy-headers=x-forwarded-proto proje.wsgi:application",
    }.get(t, "")


def _sunucu(p: Path, k: dict, c: Path, hedef: str, d: dict) -> tuple[Path, str]:
    t, uy = k["teknoloji"], c / "uygulama"
    d["ARG"] = _doldur(_calistirma(t), d)
    if t in NETLI:
        if hedef == "docker":
            _kopyala(p, uy)
        else:
            proj = next(p.glob("*.csproj"))
            calis([gerekli("dotnet"), "publish", proj, "-c", "Release", "-r", "linux-x64" if hedef == "linux" else "win-x64",
                   "--self-contained", "true", "-o", uy, "--nologo", "-v", "q"], p)
            for ad in (".env", "evren-site.json"):
                (uy / ad).unlink(missing_ok=True)
            d["DLL"] = proj.stem
    elif t == "statik":
        shutil.copytree(p / "public", uy)
    else:
        _kopyala(p, uy)
    d.setdefault("DLL", "Site")
    caddy = SABLON / ("Caddyfile.statik" if t == "statik" else "Caddyfile")
    kok = {"linux": f"/opt/{k['ad']}", "windows": f"C:\\Siteler\\{k['ad']}\\uygulama", "docker": "/srv"}[hedef]
    d["KOK"] = kok
    (c / "Caddyfile").write_text(_doldur(caddy.read_text(encoding="utf-8"), d | ({"UST": "site"} if hedef == "docker" else {"UST": "127.0.0.1"})), encoding="utf-8")
    if hedef == "docker":
        ds = SABLON / "docker"
        if t == "statik":
            (c / "compose.yaml").write_text(_doldur((ds / "compose.statik.yaml").read_text(encoding="utf-8"), d), encoding="utf-8")
        else:
            tur = "python" if t in PYTHONLU else "razor" if t in NETLI else t
            d["KOMUT"] = json.dumps(["python"] + d["ARG"].replace("127.0.0.1:", "0.0.0.0:").replace("--host 127.0.0.1", "--host 0.0.0.0 --proxy-headers --forwarded-allow-ips=*")
                                    .replace("--trusted-proxy=127.0.0.1", "--trusted-proxy=*").split())
            d["ONCE"] = "RUN GIZLI_ANAHTAR=derleme python manage.py collectstatic --no-input\n" if t == "django" else ""
            if t == "django":
                d["KOMUT"] = json.dumps(["sh", "-c", "python manage.py migrate --no-input && exec " + " ".join(json.loads(d["KOMUT"])).replace("--trusted-proxy=*", "'--trusted-proxy=*'")])
            d["PYV"] = ".".join(map(str, sys.version_info[:2]))
            if t in NETLI:
                m = re.search(r"<TargetFramework>net(\d+\.\d+)", next(p.glob("*.csproj")).read_text(encoding="utf-8-sig"))
                d["NETV"], d["DLL"] = m[1] if m else "10.0", next(p.glob("*.csproj")).stem
            (uy / "Dockerfile").write_text(_doldur((ds / f"Dockerfile.{tur}").read_text(encoding="utf-8"), d), encoding="utf-8")
            (uy / ".dockerignore").write_text(".env\n.env.*\nveri\nbin\nobj\nnode_modules\n.venv\n", encoding="utf-8")
            (c / "compose.yaml").write_text(_doldur((ds / "compose.yaml").read_text(encoding="utf-8"), d), encoding="utf-8")
            (c / "env.ornek").write_text(f"GIZLI_ANAHTAR=\nIZINLI_ADRESLER={d['ALAN']},localhost,127.0.0.1\n", encoding="utf-8")
    elif hedef == "linux":
        ad = "kur-statik.sh" if t == "statik" else "kur.sh"
        (c / "kur.sh").write_text(_doldur((SABLON / ad).read_text(encoding="utf-8"), d), encoding="utf-8", newline="\n")
    else:
        ad = "kur-statik.ps1" if t == "statik" else "kur.ps1"
        # Windows PowerShell 5.1, imi olmayan UTF-8 dosyada Türkçe harfleri bozar.
        (c / "kur.ps1").write_text(_doldur((SABLON / ad).read_text(encoding="utf-8"), d), encoding="utf-8-sig", newline="\r\n")
    oku = _doldur((SABLON / f"OKU-{hedef}.md").read_text(encoding="utf-8"), d)
    if varlik.PANEL.get(t) and (p / varlik.PANEL[t]).is_file():
        yer = {"linux": f"`sudo cat /var/lib/{k['ad']}/{varlik.PAROLA}`", "windows": f"`C:\\Siteler\\{k['ad']}\\veri\\{varlik.PAROLA}` dosyasında",
               "docker": f"`docker compose exec site cat /veri/{varlik.PAROLA}`"}[hedef]
        oku += (f"\n## Yönetim paneli\n\nAdres: `/panel`, kullanıcı adı: `yonetici`. Sunucuda ilk açılışta yeni bir parola üretilir: {yer}\n"
                "Bu bilgisayardaki kayıtlar pakete girmez; sunucu boş veritabanıyla başlar. Yapı güncellemeleri yeni sürüm açılırken kendiliğinden uygulanır.\n")
    (c / "YAYINLAMA.md").write_text(oku, encoding="utf-8")
    y = _zip(c, cikti_yolu(f"{k['ad']}-{hedef}", "zip"), k["ad"])
    return y, "Adımlar paketin içindeki YAYINLAMA.md dosyasında:\n\n" + oku


# ------------------------------------------------------------------ masaüstü
def _masaustu(p: Path, k: dict, c: Path, g: Path) -> tuple[Path, str]:
    t, ad = k["teknoloji"], k["ad"]
    isl = "windows" if WIN else "linux" if sys.platform.startswith("linux") else "mac"
    uy = c
    if t in NETLI:
        calis([gerekli("dotnet"), "publish", next(p.glob("*.csproj")), "-c", "Release", "-r", {"windows": "win-x64", "linux": "linux-x64", "mac": "osx-arm64"}[isl],
               "--self-contained", "true", f"-p:AssemblyName={ad}", *(["-p:OutputType=WinExe"] if WIN else []), "-o", uy, "--nologo", "-v", "q"], p)
        for x in (".env", KUNYE):
            (uy / x).unlink(missing_ok=True)
        ac = f"{ad}{'.exe' if WIN else ''} --masaustu"
        _baslatici(uy, ad, f"{ad}.exe", "--masaustu")
    elif t == "express":
        _kopyala(p, uy / "uygulama")
        calis([gerekli("npm"), "ci", "--omit=dev", "--no-audit"], uy / "uygulama")
        shutil.copyfile(gerekli("node"), uy / ("node.exe" if WIN else "node"))
        shutil.copyfile(SABLON / "masaustu/masaustu.mjs", uy / "masaustu.mjs")
        ac = "Baslat.cmd" if WIN else "baslat.sh"
        _baslatici(uy, ad, "node.exe", "masaustu.mjs " + ad)
    else:
        kay = g / "kaynak"
        _kopyala(p, kay)
        shutil.copyfile(SABLON / "masaustu/masaustu.py", kay / "masaustu.py")
        (kay / "masaustu_bilgi.json").write_text(json.dumps({"ad": ad, "teknoloji": t}), encoding="utf-8")
        dv = ozel_klasor(p) / "derleme"            # PyInstaller projenin kendi ortamına karışmasın
        if not ortam_python(dv):
            calis([sys.executable, "-I", "-m", "venv", "--clear", dv], p)
        py = dv / ("Scripts/python.exe" if WIN else "bin/python")
        ku = [py, "-I", "-m", "pip", "--disable-pip-version-check", "--no-input", "install", "pyinstaller"]
        if t != "statik":
            ku += ["-r", p / "requirements.txt"] + (["-c", p / kt.KILIT] if (p / kt.KILIT).is_file() else [])
        calis(ku, p)
        if t == "django":
            calis([py, "manage.py", "collectstatic", "--no-input"], kay, ek={"GIZLI_ANAHTAR": "derleme"})
            shutil.rmtree(kay / "veri", ignore_errors=True)
        komut = [py, "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir", "--log-level", "WARN", "--name", ad, "--distpath", g / "dist", "--workpath", g / "is", "--specpath", g,
                 "--paths", kay]
        if WIN:
            komut.append("--noconsole")
        for x in kay.iterdir():
            if x.name in ("masaustu.py", "requirements.txt", kt.KILIT, "manage.py", ".env.example") or (x.is_file() and x.suffix == ".py"):
                continue
            komut += ["--add-data", f"{x}{';' if WIN else ':'}{x.name if x.is_dir() else '.'}"]
        moduller = [".".join(f.relative_to(kay).with_suffix("").parts).removesuffix(".__init__") for f in kay.rglob("*.py")
                    if f.name not in ("masaustu.py", "manage.py") and all(x.isidentifier() for x in f.relative_to(kay).with_suffix("").parts)]
        if t != "statik":
            for m in moduller:
                komut += ["--hidden-import", m]
        for m in {"django": ["django.contrib", "whitenoise"], "fastapi": ["uvicorn", *(["alembic"] if (p / "gecisler").is_dir() else [])]}.get(t, []):
            komut += ["--collect-submodules", m]
        if t == "django":
            komut += ["--collect-data", "django"]
        if (p / "gecisler").is_dir():
            komut += ["--collect-data", "alembic"]
        calis([*komut, kay / "masaustu.py"], kay, sure=1500, ek={"GIZLI_ANAHTAR": "derleme"})
        shutil.copytree(g / "dist" / ad, c, dirs_exist_ok=True, symlinks=False)
        ac = ad + (".exe" if WIN else "")
    panel = f" Yönetim parolası da orada, {varlik.PAROLA} dosyasındadır." if (p / varlik.PANEL.get(t, "-")).is_file() else ""
    y = _zip(c, cikti_yolu(f"{ad}-masaustu-{isl}", "zip"), ad)
    return y, (f"Zip açılıp {ac} çalıştırılır. Site internete açılmadan kendi penceresinde (Edge veya Chrome) açılır, pencere kapanınca durur. "
               f"Veriler kullanıcının uygulama verisi klasöründe ({ad}) tutulur.{panel}\nBu paket yalnızca {isl} içindir; diğer işletim sisteminin paketi o sistemde üretilir."
               + (" Program imzasız olduğu için Windows SmartScreen uyarabilir." if WIN else ""))


def _baslatici(uy: Path, ad: str, prog: str, arg: str) -> None:
    if WIN:
        (uy / "Baslat.cmd").write_bytes(f'@echo off\r\ncd /d "%~dp0"\r\nstart "" /min "%~dp0{prog}" {arg}\r\n'.encode("ascii"))
    else:
        f = uy / "baslat.sh"
        f.write_text(f'#!/bin/sh\ncd "$(dirname "$0")" && exec ./{prog.removesuffix(".exe")} {arg}\n', encoding="utf-8")
        f.chmod(0o755)
