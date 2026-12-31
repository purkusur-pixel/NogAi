"""Proje, port, süreç ve komut yardımcıları. Yalnızca standart kütüphane kullanır."""
from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path

from evren_sdk import calisma_klasoru

WIN = os.name == "nt"
SKILL = Path(__file__).resolve().parent.parent
KUNYE = "evren-site.json"
TEKNOLOJILER = {
    "razor": "ASP.NET Core Razor Pages (C#)",
    "blazor": "ASP.NET Core Blazor (C#)",
    "fastapi": "FastAPI + Jinja2 (Python)",
    "django": "Django (Python)",
    "flask": "Flask (Python)",
    "express": "Express (Node.js)",
    "statik": "Statik HTML/CSS/JS",
}
NETLI = ("razor", "blazor")
PYTHONLU = ("fastapi", "django", "flask")
# Tarayıcıların güvenlik gerekçesiyle açmadığı 1024 üstü portlar.
YASAK_PORT = {1719, 1720, 1723, 2049, 3659, 4045, 4190, 5060, 5061, 6000, 6566, 6665, 6666, 6667, 6668, 6669, 6679, 6697, 10080}
ATLA = {".git", ".evren", ".venv", "venv", "env", "node_modules", "bin", "obj", "__pycache__", "dist", "build", ".vs", ".idea"}


class Hata(RuntimeError):
    """Kullanıcıya gösterilecek hata."""


Hata.__name__ = "Sorun"


def slug(ad: str) -> str:
    s = str(ad).replace("ı", "i").replace("İ", "I")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:40].strip("-")
    if not s:
        raise Hata("Proje adı en az bir harf veya rakam içermeli.")
    return s if s[0].isalpha() else "site-" + s


# ------------------------------------------------------------------ proje
def proje_yolu(proje: str = ".") -> Path:
    kok = calisma_klasoru().resolve()
    p = (kok / str(proje or ".")).resolve()
    if p != kok and kok not in p.parents:
        raise Hata(f"'{proje}' açık çalışma klasörünün dışında.")
    if not p.is_dir():
        raise Hata(f"'{proje}' klasörü yok.")
    return p


def kunye_oku(p: Path) -> dict:
    d = p / KUNYE
    if not d.is_file():
        raise Hata(f"Bu klasörde {KUNYE} yok. Var olan bir projeyse önce site_tanit ile tanıtın.")
    k = json.loads(d.read_text(encoding="utf-8-sig"))
    k["ad"] = slug(k.get("ad") or p.name)
    k["port"] = port_sayi(k.get("port"))
    if k.get("teknoloji") not in (*TEKNOLOJILER, "ozel"):
        raise Hata(f"{KUNYE} içindeki teknoloji tanınmıyor: {k.get('teknoloji')}")
    return k


def kunye_yaz(p: Path, k: dict) -> None:
    (p / KUNYE).write_text(json.dumps(k, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def projeler() -> list[Path]:
    kok = calisma_klasoru().resolve()
    aday = [kok] + sorted(d for d in kok.iterdir() if d.is_dir() and d.name not in ATLA)
    return [d for d in aday if (d / KUNYE).is_file()]


def env_oku(p: Path) -> dict:
    d, out = p / ".env", {}
    if d.is_file():
        for s in d.read_text(encoding="utf-8-sig").splitlines():
            m = re.match(r"^\s*([A-Za-z_]\w*)\s*=\s*(.*?)\s*$", s)
            if m:
                out[m[1]] = m[2].strip("\"'")
    return out


def ozel_klasor(p: Path) -> Path:
    """Proje içinde yedek ve ara dosyalar; git'e ve yayın paketine girmez."""
    d = p / ".evren"
    d.mkdir(exist_ok=True)
    if not (d / ".gitignore").exists():
        (d / ".gitignore").write_text("*\n", encoding="utf-8")
    return d


# ------------------------------------------------------------------ makineye özel durum (projenin dışında)
def durum_kok() -> Path:
    if WIN:
        k = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData/Local") / "EvrenStudio" / "site-kur"
    else:
        k = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state") / "evrenstudio" / "site-kur"
    k.mkdir(parents=True, exist_ok=True)
    return k


def _anahtar(p: Path) -> str:
    return hashlib.sha256(os.path.normcase(str(p.resolve())).encode()).hexdigest()[:20]


def durum_oku(p: Path) -> dict:
    try:
        return json.loads((durum_kok() / f"{_anahtar(p)}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def durum_yaz(p: Path, d: dict) -> None:
    (durum_kok() / f"{_anahtar(p)}.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")


def gunluk_yolu(p: Path) -> Path:
    return durum_kok() / f"{_anahtar(p)}.log"


# ------------------------------------------------------------------ program bulma
def program(ad: str) -> str | None:
    """PATH'e ek olarak alışılmış kurulum yerlerine bakar; yeni kurulan program uygulama açıkken de bulunur."""
    y = shutil.which(ad)
    if y or not WIN:
        return y
    pf, la = os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("LOCALAPPDATA", "")
    for a in {"dotnet": [rf"{pf}\dotnet\dotnet.exe", rf"{la}\Microsoft\dotnet\dotnet.exe"],
              "node": [rf"{pf}\nodejs\node.exe", rf"{la}\Programs\nodejs\node.exe"],
              "npm": [rf"{pf}\nodejs\npm.cmd", rf"{la}\Programs\nodejs\npm.cmd"]}.get(ad, []):
        if os.path.isfile(a):
            return a
    return None


KURMA = {
    "dotnet": "ASP.NET için .NET SDK gerekli. İndirme: https://dotnet.microsoft.com/download"
              + (" veya komut: winget install Microsoft.DotNet.SDK.10" if WIN else ""),
    "node": "Node.js gerekli. İndirme: https://nodejs.org" + (" veya komut: winget install OpenJS.NodeJS.LTS" if WIN else ""),
}
KURMA["npm"] = KURMA["node"]


def gerekli(ad: str) -> str:
    y = program(ad)
    if not y:
        raise Hata(KURMA.get(ad, f"{ad} bulunamadı."))
    return y


def tarayici() -> str | None:
    adaylar = []
    if WIN:
        for k in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
            if os.environ.get(k):
                adaylar += [os.path.join(os.environ[k], r"Microsoft\Edge\Application\msedge.exe"),
                            os.path.join(os.environ[k], r"Google\Chrome\Application\chrome.exe")]
    elif sys.platform == "darwin":
        adaylar = [f"/Applications/{a}.app/Contents/MacOS/{a}" for a in ("Google Chrome", "Microsoft Edge", "Chromium", "Brave Browser")]
    y = next((a for a in adaylar if os.path.isfile(a)), None)
    return y or next((shutil.which(a) for a in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge") if shutil.which(a)), None)


def ortam_python(v: Path) -> Path | None:
    """Sanal ortamın Python'u; kullanılamıyorsa None. Ortam, kurulduğu Python'un tam yolunu saklar: uygulama başka klasöre
    kurulduysa şimdiki Python'a bağlanır, içindeki paketler kalır. Uygulamanın kurmadığı ortamlara dokunulmaz."""
    y, c = v / ("Scripts/python.exe" if WIN else "bin/python"), v / "pyvenv.cfg"
    try:
        t = c.read_text("utf-8")
    except (OSError, ValueError):
        return y if y.is_file() else None
    al = lambda ad: (re.search(rf"(?mi)^{ad}[ \t]*=[ \t]*(.*?)[ \t]*$", t) or ("", ""))[1]
    if not re.search(r"(Evren|NogAi) ?Studio", al("home"), re.I) or ((Path(al("home")) / "python.exe").is_file() if WIN else y.is_file()):
        return y if y.is_file() else None
    yeni, s = Path(getattr(sys, "_base_executable", "") or sys.executable), "%d.%d" % sys.version_info[:2]
    if not f"{al('version')}.".startswith(s + ".") or (WIN and not y.is_file()):
        return None
    if not WIN:
        for ad in ("python", "python3", f"python{s}"):
            b = v / "bin" / ad
            if b.is_symlink() and not b.exists():
                b.unlink()
                b.symlink_to(yeni)
    for ad, d in (("home", yeni.parent), ("executable", yeni)):
        t = re.sub(rf"(?mi)^{ad}[ \t]*=.*$", lambda _: f"{ad} = {d}", t)
    c.write_text(t, "utf-8")
    return y if y.is_file() else None


def venv_python(p: Path) -> Path | None:
    return next((y for v in (".venv", "venv", "env") if (y := ortam_python(p / v))), None)


def ortam(ek: dict | None = None) -> dict:
    e = {k: v for k, v in os.environ.items() if not k.startswith(("ELECTRON_", "VSCODE_")) and k not in ("PYTHONHOME", "PYTHONPATH")}
    # MSBuild arka plan süreçleri kalmasın; aksi halde dosyaları kilitli tutabilirler.
    e.update(DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1", MSBUILDDISABLENODEREUSE="1", UseSharedCompilation="false",
             DOTNET_CLI_USE_MSBUILD_SERVER="0", NO_COLOR="1", npm_config_fund="false", npm_config_update_notifier="false", PYTHONUTF8="1", FLASK_SKIP_DOTENV="1")
    for ad in ("node", "dotnet"):
        y = program(ad)
        if y and os.path.dirname(y) not in e.get("PATH", e.get("Path", "")):
            k = "Path" if WIN and "Path" in e else "PATH"
            e[k] = os.path.dirname(y) + os.pathsep + e.get(k, "")
    e.update(ek or {})
    return e


def bilgi(s: str) -> None:
    """Yalnızca ilerleme olarak görünür; modele dönen yanıta girmez."""
    sys.__stderr__.write(s.rstrip() + "\n")
    sys.__stderr__.flush()


def calis(komut: list | str, cwd: Path, sure: int = 900, ek: dict | None = None, hata_ver: bool = True) -> tuple[int, str]:
    """Komutu bitene dek çalıştırır. Çıktı dosyaya yazılır; arkada kalan torun süreçler bizi bekletmez."""
    kabuk = isinstance(komut, str)
    bilgi("$ " + komut if kabuk else "$ " + " ".join(Path(str(k)).name if i == 0 else str(k) for i, k in enumerate(komut)))
    no, ad = tempfile.mkstemp(prefix="evren-site-", suffix=".log")
    os.close(no)
    try:
        with open(ad, "ab") as yaz, open(ad, "rb") as oku:
            try:
                s = subprocess.Popen(komut if kabuk else [str(k) for k in komut], shell=kabuk, cwd=cwd, stdin=subprocess.DEVNULL, stdout=yaz, stderr=subprocess.STDOUT,
                                     env=ortam(ek), **(_gizli_pencere() if WIN else {"start_new_session": True}))
            except OSError as e:
                raise Hata(f"{komut[0]} başlatılamadı: {e}") from None
            bas = time.time()
            while s.poll() is None:
                try:
                    s.wait(0.3)
                except subprocess.TimeoutExpired:
                    pass
                yeni = oku.read()
                if yeni.strip():
                    bilgi(yeni.decode("utf-8", "replace"))
                if s.returncode is None and time.time() - bas > sure:
                    agac_durdur(s.pid)
                    raise Hata(f"{komut if kabuk else Path(str(komut[0])).name} {sure} saniyede bitmedi, durduruldu.")
            oku.seek(0)
            out = oku.read().decode("utf-8", "replace")
    finally:
        try:
            os.unlink(ad)
        except OSError:
            pass
    if hata_ver and s.returncode:
        raise Hata(f"Komut {s.returncode} koduyla bitti ({komut if kabuk else ' '.join(map(str, komut[1:5]))}):\n{out.strip()[-2500:]}")
    return s.returncode, out


# ------------------------------------------------------------------ süreç
def _gizli_pencere() -> dict:
    return {"creationflags": subprocess.CREATE_NO_WINDOW} if WIN else {}


def surec_baslangici(pid: int) -> str | None:
    """Sürecin başlangıç zamanı. Aynı numara başka bir programa verildiyse farklı çıkar."""
    if WIN:
        import ctypes
        from ctypes import wintypes as w
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.OpenProcess.restype, k.OpenProcess.argtypes = w.HANDLE, [w.DWORD, w.BOOL, w.DWORD]
        k.CloseHandle.argtypes = [w.HANDLE]
        k.GetProcessTimes.argtypes = [w.HANDLE] + [ctypes.POINTER(w.FILETIME)] * 4
        k.GetExitCodeProcess.argtypes = [w.HANDLE, ctypes.POINTER(w.DWORD)]
        h = k.OpenProcess(0x1000, False, pid)
        if not h:
            return None
        try:
            t, kod = [w.FILETIME() for _ in range(4)], w.DWORD()
            if not k.GetExitCodeProcess(h, ctypes.byref(kod)) or kod.value != 259:
                return None
            if not k.GetProcessTimes(h, *[ctypes.byref(x) for x in t]):
                return None
            return f"{t[0].dwHighDateTime}-{t[0].dwLowDateTime}"
        finally:
            k.CloseHandle(h)
    try:
        s = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        return None if s[0] == "Z" else s[19]
    except (OSError, IndexError):
        pass
    if sys.platform == "darwin":
        r = subprocess.run(["ps", "-o", "lstart=", "-p", str(pid)], capture_output=True, text=True)
        return r.stdout.strip() or None
    return None


def agac_durdur(pid: int) -> None:
    if WIN:
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, **_gizli_pencere())
        return
    try:
        if os.getpgid(pid) == pid:
            os.killpg(pid, signal.SIGTERM)
            for _ in range(30):
                time.sleep(0.1)
                os.killpg(pid, 0)
            os.killpg(pid, signal.SIGKILL)
        else:
            os.kill(pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def arkada_baslat(komut, cwd: Path, env: dict, gunluk: Path, kabuk: bool = False) -> int:
    """Çıktısı günlüğe giden, sohbet bitse de çalışan süreç. Uygulama kapanınca bekci.py durdurur."""
    ek = {"creationflags": subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP} if WIN else {"start_new_session": True}
    with open(gunluk, "wb") as g:
        pid = subprocess.Popen(komut, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=g, stderr=subprocess.STDOUT,
                               shell=kabuk, **ek).pid
    uygulama, bas = os.environ.get("VSCODE_PID", ""), surec_baslangici(pid)
    if uygulama.isdigit() and bas:
        subprocess.Popen([sys.executable, "-I", "-B", "-X", "utf8", str(Path(__file__).resolve().parent / "bekci.py"), uygulama, str(pid), bas,
                          str(Path(sys.modules["evren_sdk"].__file__).resolve().parent)],
                         cwd=tempfile.gettempdir(), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **ek)
    return pid


# ------------------------------------------------------------------ port
def port_sayi(x) -> int:
    try:
        n = int(x)
    except (TypeError, ValueError):
        raise Hata(f"Port bir sayı olmalı: {x}") from None
    if not 1024 <= n <= 65535:
        raise Hata("Port 1024 ile 65535 arasında olmalı. 80 ve 443 yalnızca gerçek sunucudaki web sunucusunda (Caddy, IIS) kullanılır.")
    if n in YASAK_PORT:
        raise Hata(f"{n} portunu tarayıcılar güvenlik gerekçesiyle açmaz. Başka bir port seçin (ör. {bos_port(8000)}).")
    return n


def dinleyen_var(n: int, adres: str = "127.0.0.1", sure: float = 0.4) -> bool:
    try:
        with socket.create_connection((adres, n), sure):
            return True
    except OSError:
        return False


def port_durumu(n: int) -> str:
    """'' boş; doluysa açıklama."""
    if dinleyen_var(n) or dinleyen_var(n, "::1"):
        return "başka bir program kullanıyor" + _portu_tutan(n)
    for aile, adres in ((socket.AF_INET, "127.0.0.1"), (socket.AF_INET, "0.0.0.0")):
        with socket.socket(aile, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE if WIN else socket.SO_REUSEADDR, 1)
            try:
                s.bind((adres, n))
            except PermissionError:
                return "Windows tarafından ayrılmış" if WIN else "kullanım izni yok"
            except OSError:
                return "başka bir program kullanıyor" + _portu_tutan(n)
    return ""


def _portu_tutan(n: int) -> str:
    try:
        if WIN:
            o = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True, errors="replace", timeout=10, **_gizli_pencere()).stdout
            pid = next((s.split()[-1] for s in o.splitlines() if re.search(rf":{n}\s+\S+:0\s", s)), None)
            if pid:
                t = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"], capture_output=True, text=True, errors="replace", timeout=10, **_gizli_pencere()).stdout
                return f" ({t.split(',')[0].strip(chr(34) + chr(13) + chr(10))}, PID {pid})"
        elif shutil.which("ss"):
            o = subprocess.run(["ss", "-Hltnp", f"sport = :{n}"], capture_output=True, text=True, timeout=10).stdout
            m = re.search(r'\(\("([^"]+)",pid=(\d+)', o)
            return f" ({m[1]}, PID {m[2]})" if m else ""
    except (OSError, subprocess.SubprocessError):
        pass
    return ""


def bos_port(bas: int) -> int:
    for n in range(max(1024, bas), 65536):
        if n not in YASAK_PORT and not port_durumu(n):
            return n
    raise Hata("Boş port bulunamadı.")


def port_iste(n: int) -> int:
    n = port_sayi(n)
    d = port_durumu(n)
    if d:
        raise Hata(f"{n} portu dolu: {d}. Kullanıcıya sorun; yakındaki boş port: {bos_port(n + 1)}")
    return n


def ag_adresi() -> str | None:
    """Bu bilgisayarın yerel ağ adresi. UDP soketi veri göndermez, yalnızca yönü öğrenir."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))
            a = s.getsockname()[0]
            return None if a.startswith(("127.", "0.")) else a
    except OSError:
        return None


# ------------------------------------------------------------------ http
class _Yonlendirme(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


_yerel = urllib.request.build_opener(urllib.request.ProxyHandler({}), _Yonlendirme)


def yerel_getir(port: int, yol: str = "/", sure: float = 10) -> tuple[int, str, str]:
    """(durum, içerik türü, gövde). Yalnızca bu bilgisayara bağlanır."""
    if not yol.startswith("/") or yol.startswith("//") or re.search(r"[\s\\]", yol):
        raise Hata("Sayfa yolu / ile başlamalı, ör. /hakkinda")
    from urllib.parse import quote
    adres = f"http://127.0.0.1:{port}" + quote(yol, safe="/?&=%#+,;:@!$'()*~-._")
    try:
        y = _yerel.open(urllib.request.Request(adres, headers={"Accept": "text/html,*/*"}), timeout=sure)
    except urllib.error.HTTPError as e:
        y = e
    with y:
        return y.status, y.headers.get("Content-Type", ""), y.read(2_000_000).decode("utf-8", "replace")


def gizli_uret() -> str:
    return secrets.token_urlsafe(48)
