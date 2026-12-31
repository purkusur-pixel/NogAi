"""Node.js gerektiren skill'ler için ortak kurulum: sabit sürüm Node ve kilit dosyasıyla npm paketleri.

Node resmî nodejs.org adresinden iner, sha256 özeti doğrulanmadan kullanılmaz. Paketler skill'in içindeki
package-lock.json ile kurulur (npm ci), kurulum betikleri çalıştırılmaz. Sistemdeki Node'a dokunulmaz.
"""
from __future__ import annotations

import hashlib
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

SURUM = "24.22.1"
ADRES = f"https://nodejs.org/dist/v{SURUM}/"
OZETLER = {
    "darwin-arm64.tar.gz": "89c682593d76cd44233fa53b1563264e7de9cbb189cad169135c5b4fadfbc0a7",
    "darwin-x64.tar.gz": "d132557e7ee2b85af08b0c8c34338e65c6430f2238d01f727728ef42dc83b035",
    "linux-arm64.tar.xz": "dbabf7a1cbf947e6059ffad2c27b80041db97dea1e553b62afdee7f13fca336e",
    "linux-x64.tar.xz": "6c172a9ab6718f7b801fb5a7bd486af2ee5e32758086a04b84fcce2aa77095e6",
    "win-arm64.zip": "a0c807319fede24c4a0d8f84564c82a619bd313b16b10c007c383c2609e99171",
    "win-x64.zip": "d2046d28c2c3dcd211ac5145c0bf30e2047ef9dfb306693c8c6e2eccd8b95fa5",
}
WIN = os.name == "nt"
# Alt programa yalnızca bunlar geçer: API anahtarları ve belirteçler ortamda olsa bile verilmez.
ORTAM = {"PATH", "HOME", "USER", "LOGNAME", "LANG", "LC_ALL", "LC_CTYPE", "TZ", "TMPDIR", "TEMP", "TMP", "DISPLAY", "WAYLAND_DISPLAY", "XAUTHORITY",
         "XDG_RUNTIME_DIR", "SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "COMSPEC", "PATHEXT", "APPDATA", "LOCALAPPDATA", "PROGRAMDATA", "PROGRAMFILES",
         "PROGRAMFILES(X86)", "PROGRAMW6432", "USERPROFILE", "USERNAME", "HOMEDRIVE", "HOMEPATH", "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE",
         "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY", "ALL_PROXY", "NODE_EXTRA_CA_CERTS", "SSL_CERT_FILE", "SSL_CERT_DIR"}


def bildir(m: str) -> None:
    print(m, file=sys.__stderr__, flush=True)


def kok() -> Path:
    """Node ve paketler burada durur; uygulama veya skill güncellenince silinmez."""
    if k := os.environ.get("EVREN_NODE_KLASORU"):
        return Path(k)
    if os.environ.get("LOCALAPPDATA"):
        return Path(os.environ["LOCALAPPDATA"]) / "EvrenStudio" / "node"
    return Path.home() / ".cache" / "evren-studio" / "node"


def _dosya() -> str:
    sis = {"win32": "win", "darwin": "darwin"}.get(sys.platform, "linux" if sys.platform.startswith("linux") else "")
    mim = {"amd64": "x64", "x86_64": "x64", "arm64": "arm64", "aarch64": "arm64"}.get(platform.machine().lower(), "")
    ad = next((a for a in OZETLER if sis and mim and a.startswith(f"{sis}-{mim}.")), "")
    if not ad:
        raise RuntimeError(f"Bu bilgisayarın işlemcisi veya sistemi desteklenmiyor: {sys.platform} {platform.machine()}.")
    return ad


def _node_koku() -> Path:
    return kok() / f"node-{SURUM}"


def node() -> Path:
    return _node_koku() / ("node.exe" if WIN else "bin/node")


def _npm() -> Path:
    return _node_koku() / ("node_modules" if WIN else "lib/node_modules") / "npm" / "bin" / "npm-cli.js"


def node_var() -> bool:
    return node().is_file() and _npm().is_file()


def _indir(adres: str, hedef: Path, ozet: str) -> None:
    h, n, son = hashlib.sha256(), 0, -1
    try:
        with urllib.request.urlopen(urllib.request.Request(adres, headers={"User-Agent": "NogAiStudio"}), timeout=60) as r, open(hedef, "wb") as f:
            toplam = int(r.headers.get("Content-Length") or 0)
            while v := r.read(1 << 20):
                f.write(v)
                h.update(v)
                n += len(v)
                if n > 200 * 10**6:
                    raise RuntimeError("Node.js dosyası beklenenden büyük, indirme durduruldu.")
                if toplam and (y := n * 10 // toplam) != son:
                    son = y
                    bildir(f"Node.js indiriliyor: %{y * 10} ({n // 10**6} / {toplam // 10**6} MB)")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Node.js sunucusu (nodejs.org) {e.code} yanıtı verdi. Birkaç dakika sonra yeniden deneyin.") from None
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
        raise RuntimeError(f"Node.js indirilemedi: {getattr(e, 'reason', e)}. İnternet bağlantınızı denetleyip yeniden deneyin.") from None
    if h.hexdigest() != ozet:
        raise RuntimeError("Node.js dosyası bozuk indi, kullanılmadı ve silindi. Yeniden deneyin.")


def _ic_yol(ad: str) -> PurePosixPath | None:
    """Arşivdeki yolun ilk klasörü atılmış hâli; yalnızca node, npm ve lisans alınır."""
    p = PurePosixPath(ad.replace("\\", "/"))
    if p.is_absolute() or ".." in p.parts or len(p.parts) < 2:
        return None
    ic = PurePosixPath(*p.parts[1:])
    s = str(ic)
    return ic if s in ("node.exe", "bin/node", "LICENSE") or s.startswith(("node_modules/npm/", "lib/node_modules/npm/")) else None


def _ac(arsiv: Path, hedef: Path) -> None:
    if arsiv.name.endswith(".zip"):
        with zipfile.ZipFile(arsiv) as z:
            for i in z.infolist():
                if i.is_dir() or not (ic := _ic_yol(i.filename)):
                    continue
                y = hedef / ic
                y.parent.mkdir(parents=True, exist_ok=True)
                with z.open(i) as k, open(y, "wb") as f:
                    shutil.copyfileobj(k, f)
        return
    with tarfile.open(arsiv) as t:
        for i in t:
            if not i.isfile() or not (ic := _ic_yol(i.name)):   # bağlar alınmaz, gerekmiyor
                continue
            y = hedef / ic
            y.parent.mkdir(parents=True, exist_ok=True)
            with t.extractfile(i) as k, open(y, "wb") as f:
                shutil.copyfileobj(k, f)
            if str(ic) == "bin/node":
                y.chmod(0o755)


def _yerlestir(gecici: Path, hedef: Path, tamam) -> None:
    """Yarım kurulum hiç görünmez: klasör tamamlanınca son adını alır. Aynı anda süren başka bir kurulum önce bitirdiyse (tamam) onunkine dokunulmaz, kullanılıyor olabilir."""
    for i in range(6):
        if tamam():
            return
        try:
            if hedef.exists():
                shutil.rmtree(hedef)
            os.replace(gecici, hedef)
            return
        except OSError:   # Windows'ta virüs tarayıcı dosyayı kısa süre tutabilir
            if i == 5:
                raise
            time.sleep(1 + i)


def node_hazirla() -> None:
    if node_var():
        return
    ad = _dosya()
    kok().mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(kok()).free < 400 * 10**6:
        raise RuntimeError("Diskte yer yok: Node.js için yaklaşık 400 MB boş alan gerekiyor.")
    with tempfile.TemporaryDirectory(prefix="gecici-", dir=kok(), ignore_cleanup_errors=True) as g:
        arsiv = Path(g) / f"node-v{SURUM}-{ad}"
        _indir(ADRES + arsiv.name, arsiv, OZETLER[ad])
        bildir("Node.js açılıyor")
        _ac(arsiv, Path(g) / "node")
        _yerlestir(Path(g) / "node", _node_koku(), node_var)
    if not node_var():
        raise RuntimeError("Node.js kurulamadı: arşivde beklenen dosyalar yok.")


def ortam(**ek) -> dict:
    o = {k: v for k, v in os.environ.items() if k.upper() in ORTAM}
    y = next((k for k in o if k.upper() == "PATH"), "PATH")
    o[y] = str(node().parent) + os.pathsep + o.get(y, "")
    o.update({"DO_NOT_TRACK": "1", "NO_COLOR": "1", "CI": "1", **{k: str(v) for k, v in ek.items()}})
    return o


def _durdur(p: subprocess.Popen) -> None:
    if p.poll() is not None:
        return
    if WIN:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True, creationflags=0x08000000)
    else:
        import signal
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except OSError:
            p.kill()


def kos(argv: list, *, klasor: Path | None = None, sure: int = 600, satir=None, **ek_ortam) -> subprocess.CompletedProcess:
    """Node ile bir program çalıştırır. Süre dolarsa alt süreçleriyle durdurur. satir: hata akışının her satırı için çağrılır."""
    p = subprocess.Popen([str(node()), *map(str, argv)], cwd=klasor, env=ortam(**ek_ortam), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         **({"creationflags": 0x08000000} if WIN else {"start_new_session": True}))
    cik, hat = [], []

    def oku(akis, liste, cagir):
        for b in akis:
            s = b.decode("utf-8", "replace")
            liste.append(s)
            if cagir:
                cagir(s.rstrip())
    isler = [threading.Thread(target=oku, args=a, daemon=True) for a in ((p.stdout, cik, None), (p.stderr, hat, satir))]
    for i in isler:
        i.start()
    try:
        p.wait(timeout=sure)
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"İşlem {sure // 60 or 1} dakikada bitmedi ve durduruldu.") from None
    finally:
        _durdur(p)
        for i in isler:
            i.join(10)
    return subprocess.CompletedProcess(argv, p.returncode, "".join(cik), "".join(hat))


def _paket_yolu(ad: str, kilit: Path) -> Path:
    return kok() / "paket" / f"{ad}-{hashlib.sha256((kilit / 'package-lock.json').read_bytes()).hexdigest()[:12]}"


def paket(ad: str, kilit: Path) -> Path | None:
    """Kurulu paketin node_modules klasörü; kurulu değilse None."""
    y = _paket_yolu(ad, kilit) / "node_modules"
    return y if y.is_dir() and node_var() else None


def paket_kur(ad: str, kilit: Path, mb: int) -> Path:
    if y := paket(ad, kilit):
        return y
    node_hazirla()
    hedef = _paket_yolu(ad, kilit)
    hedef.parent.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(hedef.parent).free < mb * 2 * 10**6:
        raise RuntimeError(f"Diskte yer yok: yaklaşık {mb * 2} MB boş alan gerekiyor.")
    bildir(f"{ad} indiriliyor (yaklaşık {mb} MB), birkaç dakika sürebilir")
    with tempfile.TemporaryDirectory(prefix="g-", dir=hedef.parent, ignore_cleanup_errors=True) as g:
        y = Path(g) / "p"
        y.mkdir()
        for d in ("package.json", "package-lock.json"):
            shutil.copyfile(kilit / d, y / d)
        s = kos([_npm(), "ci", "--ignore-scripts", "--no-audit", "--no-fund", "--omit=dev", "--registry=https://registry.npmjs.org/",
                 f"--cache={Path(g) / 'onbellek'}", f"--userconfig={Path(g) / 'k.npmrc'}", f"--globalconfig={Path(g) / 's.npmrc'}"], klasor=y, sure=1800)
        if s.returncode:
            raise RuntimeError(f"{ad} kurulamadı. İnternet bağlantınızı denetleyip yeniden deneyin.\n" + (s.stderr or s.stdout).strip()[-800:])
        _yerlestir(y, hedef, lambda: paket(ad, kilit))
    for e in hedef.parent.glob(f"{ad}-*"):   # eski sürüm yer kaplamasın
        if e != hedef and e.is_dir():
            shutil.rmtree(e, ignore_errors=True)
    return hedef / "node_modules"


def paket_kaldir(ad: str) -> bool:
    """Paketi, başka paket kalmadıysa Node'u da siler."""
    p, vardi = kok() / "paket", False
    for e in list(p.glob(f"{ad}-*")) if p.is_dir() else []:
        shutil.rmtree(e, ignore_errors=True)
        vardi = True
    if not p.is_dir() or not any(p.iterdir()):
        for e in list(kok().glob("node-*")):
            shutil.rmtree(e, ignore_errors=True)
    return vardi


def tarayici_yolu() -> str:
    """Kurulu Edge veya Chrome'un yolu (Windows, Mac, Linux)."""
    from evren_yerel import TARAYICI_YOK, tarayici
    y = ""
    if WIN:
        for ic in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe", r"BraveSoftware\Brave-Browser\Application\brave.exe"):
            for d in ("PROGRAMFILES(X86)", "PROGRAMFILES", "PROGRAMW6432", "LOCALAPPDATA"):
                if not y and os.environ.get(d) and (p := Path(os.environ[d]) / ic).is_file():
                    y = str(p)
    else:
        y = tarayici()
    if not y:
        raise RuntimeError(TARAYICI_YOK)
    return y
