"""HTML'den video: hyperframes ile HTML/CSS sahnesini bu bilgisayardaki Edge veya Chrome'da kare kare çizip videoya çevirir."""
from __future__ import annotations

import json
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import evren_node
from evren_sdk import calisma_klasoru, cikti_yolu, girdi_yolu

AD, KOK, MB = "hyperframes", Path(__file__).resolve().parent.parent, 170
KILIT = KOK / "kilit"
BOYUT = {"yatay": (1920, 1080), "dikey": (1080, 1920), "kare": (1080, 1080)}
KALITE = {"taslak": "draft", "normal": "looks", "yuksek": "delivery"}
EN_COK_SN = 600
GEREKSIZ = {"nested_structure_needs_subcomposition", "audio_none"}     # tek dosyalı sahnede beklenen uyarılar


def hazirla() -> str:
    evren_node.paket_kur(AD, KILIT, MB)
    return f"HTML'den video hazır. Kullanacağı tarayıcı: {Path(evren_node.tarayici_yolu()).stem}."


def kaldir() -> str:
    return "hyperframes silindi." if evren_node.paket_kaldir(AD) else "Silinecek dosya yok."


def _ffmpeg() -> str:
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def _ffprobe(y: Path) -> str:
    """hyperframes ffprobe olmadan video çizmez; imageio-ffmpeg onu getirmez. Kilit dosyasıyla inen, yoksa bilgisayarda kurulu olan kullanılır."""
    mim = "arm64" if platform.machine().lower() in ("arm64", "aarch64") else "x64"
    p = y / "@ffprobe-installer" / f"{sys.platform}-{mim}" / ("ffprobe.exe" if sys.platform == "win32" else "ffprobe")
    if p.is_file():
        p.chmod(0o755)      # npm paketinde çalıştırma izni yok
        return str(p)
    if f := shutil.which("ffprobe"):
        return f
    raise RuntimeError("Video için gereken ffprobe bu işlemci için inmiyor. FFmpeg'i bilgisayara kurup NogAi Studio'yu yeniden açın.")


def _hf(*arg, klasor: Path, sure: int) -> subprocess.CompletedProcess:
    y = evren_node.paket(AD, KILIT)
    if not y:
        raise RuntimeError("hyperframes henüz inmedi. Ayarlar > Skill'ler > HTML'den video satırındaki kutuyu işaretleyin.")
    son = [-1]

    def satir(m: str) -> None:
        if (e := re.search(r'"pct":(\d+)', m)) and int(e[1]) // 10 > son[0]:
            son[0] = int(e[1]) // 10
            evren_node.bildir(f"Video çiziliyor: %{e[1]}")
    with tempfile.TemporaryDirectory(prefix="nogai-hf-", ignore_cleanup_errors=True) as g:
        return evren_node.kos([y / AD / "bin" / "hyperframes.mjs", *arg], klasor=klasor, sure=sure, satir=satir, HYPERFRAMES_NO_TELEMETRY="1", HYPERFRAMES_NO_UPDATE_CHECK="1",
                              HYPERFRAMES_BROWSER_PATH=evren_node.tarayici_yolu(), HYPERFRAMES_FFMPEG_PATH=_ffmpeg(), HYPERFRAMES_FFPROBE_PATH=_ffprobe(y), XDG_CONFIG_HOME=g, XDG_CACHE_HOME=g)


def _sahne(klasor: str) -> tuple[Path, float]:
    """Klasörü ve süreyi döndürür; işlemeden önce bulunabilen yanlışları açık yazar."""
    p = girdi_yolu(klasor)
    p = p.parent if p.is_file() and p.name == "index.html" else p
    d = p / "index.html"
    if not d.is_file():
        raise ValueError("Klasörde index.html yok. Önce html_video_basla ile sahne dosyasını oluşturun.")
    h = d.read_text("utf-8", "replace")
    hata = []
    if m := re.search(r"""(?:src|href)\s*=\s*["']?\s*(?:https?:)?//|url\(\s*["']?\s*(?:https?:)?//|@import\s+["']https?:|\bfetch\s*\(|XMLHttpRequest|WebSocket""", h, re.I):
        hata.append(f"İnternetten dosya kullanılmış ({h[m.start():m.start() + 60].strip()}...). Resmi, sesi veya yazı tipini klasöre koyup göreli yolla kullanın.")
    kok = re.search(r"<[^>]*data-composition-id[^>]*>", h)
    sure = float(s[1]) if kok and (s := re.search(r"""data-duration\s*=\s*["']([\d.]+)["']""", kok[0])) else 0
    if not sure:
        hata.append("Ana öğede data-composition-id ve data-duration (saniye) olmalı.")
    elif sure > EN_COK_SN:
        hata.append(f"Video en çok {EN_COK_SN // 60} dakika olabilir. Bölümlere ayırın.")
    if re.search(r"\binfinite\b", re.sub(r"/\*.*?\*/", "", h, flags=re.S)):
        hata.append("Sonsuz animasyon (infinite) kullanılamaz; tekrar sayısını yazın.")
    if hata:
        raise ValueError("Sahne videoya çevrilemez:\n- " + "\n- ".join(hata))
    return p, sure


def _temizle(p: Path, vardi: bool) -> None:
    if not vardi:
        shutil.rmtree(p / ".hyperframes", ignore_errors=True)


def html_video_basla(klasor: str, boyut: str = "yatay") -> str:
    if boyut not in BOYUT:
        raise ValueError("boyut: yatay, dikey veya kare")
    kok = calisma_klasoru().resolve()
    p = (kok / klasor).resolve()
    if p == kok or kok not in p.parents:
        raise ValueError("Çalışma klasörünün içinde yeni bir klasör adı verin, örnek: tanitim-videosu")
    if (p / "index.html").exists():
        raise ValueError(f"{klasor}/index.html zaten var; onu düzenleyin veya başka bir ad verin.")
    h, (en, boy) = (KOK / "sablon" / "index.html").read_text("utf-8"), BOYUT[boyut]
    h = h.replace("1920", "\0").replace("1080", str(boy)).replace("\0", str(en))
    if en < boy or en == boy:
        h = h.replace("padding: 140px 160px", "padding: 220px 130px").replace("font-size: 132px", "font-size: 116px")
    p.mkdir(parents=True, exist_ok=True)
    (p / "index.html").write_text(h, "utf-8")
    return f"{p.relative_to(kok).as_posix()}/index.html oluşturuldu ({en}x{boy}, 8 saniye, 2 sahne). Metni, renkleri ve sahneleri düzenleyip html_video_denetle çağırın."


def _denetle(p: Path) -> tuple[list[str], list[str]]:
    s = _hf("check", "--json", klasor=p, sure=300)
    try:
        d = json.loads(s.stdout)
    except ValueError:
        raise RuntimeError("Sahne denetlenemedi: " + (s.stderr or s.stdout).strip()[-600:]) from None
    hata, uyari = [], []
    for bolum in d.values():
        for f in (bolum.get("findings") or []) if isinstance(bolum, dict) else []:
            if f["code"] in GEREKSIZ or f["severity"] == "info":
                continue
            m = f"[{f.get('time', 0)} sn] {f.get('selector', '')}: {f['message']}" + (f" Çözüm: {f['fixHint']}" if f.get("fixHint") else "")
            (hata if f["severity"] == "error" else uyari).append(m[:500])
    return hata, uyari


def html_video_denetle(klasor: str, anlar: list | None = None) -> str:
    p, sure = _sahne(klasor)
    vardi = (p / ".hyperframes").exists()
    try:
        hata, uyari = _denetle(p)
        an = sorted({round(min(max(float(a), 0), sure - 0.05), 2) for a in anlar or [sure * i / 8 for i in (0, 1, 2, 3, 4, 5, 6, 7, 7.9)]})[:24]
        with tempfile.TemporaryDirectory(prefix="nogai-kare-", ignore_cleanup_errors=True) as g:
            _hf("snapshot", "--at", ",".join(map(str, an)), "--no-end", "-o", str(Path(g) / "k"), ".", klasor=p, sure=300)
            t = next((Path(g) / "k").glob("contact-sheet.*"), None)
            y = None
            if t:
                y = cikti_yolu(f"{p.name}-kareler", t.suffix)
                shutil.copyfile(t, y)
    finally:
        _temizle(p, vardi)
    s = [f"{len(hata)} hata, {len(uyari)} uyarı. Süre {sure:g} saniye."]
    s += ["", "Hatalar (düzeltilmeden video yapılmaz):", *[f"- {x}" for x in hata[:20]]] if hata else []
    s += ["", "Uyarılar:", *[f"- {x}" for x in uyari[:20]]] if uyari else []
    return "\n".join(s) + (f"\n\nKareler ({', '.join(f'{a:g}' for a in an)} sn): {y.name}" if y else "\n\nKare görüntüsü alınamadı.")


def _sesli(video: Path, ses: Path, hedef: Path, sure: float) -> None:
    s = subprocess.run([_ffmpeg(), "-v", "error", "-y", "-i", str(video), "-i", str(ses), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", *(["-c:a", "libopus"] if hedef.suffix == ".webm" else ["-c:a", "aac", "-b:a", "192k"]),
                        "-af", f"apad,afade=t=out:st={max(0, sure - 0.4):.2f}:d=0.4", "-t", f"{sure:.3f}", str(hedef)], capture_output=True, stdin=subprocess.DEVNULL, timeout=600, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if s.returncode:
        raise RuntimeError("Ses videoya eklenemedi: " + s.stderr.decode("utf-8", "replace")[-400:])


def html_video_isle(klasor: str, dosya_adi: str = "", ses: str = "", kare: int = 30, kalite: str = "normal", bicim: str = "mp4") -> str:
    if kalite not in KALITE or bicim not in ("mp4", "webm", "gif"):
        raise ValueError("kalite: taslak, normal, yuksek; bicim: mp4, webm, gif")
    if ses and bicim == "gif":
        raise ValueError("GIF ses taşımaz; mp4 veya webm seçin.")
    p, sure = _sahne(klasor)
    muzik = girdi_yolu(ses) if ses else None
    kare = max(10, min(int(kare), 60 if bicim != "gif" else 20))
    vardi = (p / ".hyperframes").exists()
    try:
        hata, _ = _denetle(p)
        if hata:
            raise ValueError("Önce şu hataları düzeltin:\n- " + "\n- ".join(hata[:20]))
        with tempfile.TemporaryDirectory(prefix="nogai-video-", ignore_cleanup_errors=True) as g:
            v = Path(g) / f"v.{bicim}"
            s = _hf("render", "-o", str(v), "-q", KALITE[kalite], "-f", str(kare), "--format", bicim, klasor=p, sure=3300)
            if s.returncode or not v.is_file() or not v.stat().st_size:
                raise RuntimeError("Video çizilemedi: " + (s.stderr + s.stdout).strip()[-700:])
            y = cikti_yolu(dosya_adi or p.name, bicim)
            if muzik:
                _sesli(v, muzik, y, sure)
            else:
                shutil.copyfile(v, y)
    finally:
        _temizle(p, vardi)
    return f"{y.name} hazır: {sure:g} saniye, {kare} kare/sn, {y.stat().st_size / 10**6:.1f} MB" + (", sesli." if muzik else ", sessiz.")
