"""Ortak parçalar: FFmpeg çalıştırma, dosya bilgisi, zaman okuma ve kare hassasiyetinde kurgu.

Bütün kesimler burada hesaplanır. Model yalnızca zamanı söyler; kareye yuvarlama, ses ile
görüntünün eş kalması ve dosya sınırları araç tarafında denetlenir. Özgün dosyaya yazılmaz.
"""
from __future__ import annotations

import hashlib
import io
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from fractions import Fraction
from pathlib import Path

from evren_sdk import cikti_klasoru, cikti_yolu, girdi_yolu

RESIM = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".tif", ".tiff"}
SES_HIZI = 48000
# Ara parçalar da son dosyayla aynı ayarda kodlanır, sonra yeniden kodlanmadan uç uca eklenir.
X264 = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p"]
AAC = ["-c:a", "aac", "-b:a", "192k"]
_PENCERESIZ = {"creationflags": 0x08000000} if os.name == "nt" else {}


def bildir(metin: str) -> None:
    """Sohbette ilerleme gösterir. stdout'a yazılmaz ki modele gidip kredi harcamasın."""
    sys.stderr.write(metin + "\n")
    sys.stderr.flush()


def ffmpeg_yolu() -> str:
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def ffmpeg(args: list, sure: float = 0, ad: str = "", cwd=None, girdi=None) -> str:
    """FFmpeg'i çalıştırır, yüzde bildirir, hata olursa nedenini fırlatır. stderr metnini döndürür."""
    komut = [ffmpeg_yolu(), "-hide_banner", "-y", *([] if girdi else ["-nostdin"]),
             "-progress", "pipe:1", "-nostats", *map(str, args)]
    with tempfile.TemporaryFile() as hata:
        p = subprocess.Popen(komut, stdin=subprocess.PIPE if girdi else subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL if girdi else subprocess.PIPE,
                             stderr=hata, cwd=cwd, **_PENCERESIZ)
        try:
            if girdi:
                try:
                    for kare in girdi:
                        p.stdin.write(kare)
                    p.stdin.close()
                except (BrokenPipeError, OSError):
                    pass  # asıl neden aşağıda stderr'den okunur
            else:
                son = time.monotonic()
                for satir in p.stdout:
                    if sure and satir.startswith(b"out_time_us=") and time.monotonic() - son > 3:
                        try:
                            y = int(satir.split(b"=")[1]) / 1e6 / sure
                        except ValueError:
                            continue
                        son = time.monotonic()
                        bildir(f"{ad or 'İşleniyor'}: %{min(99, max(0, round(y * 100)))}")
            p.wait()
        except BaseException:
            p.kill()
            p.wait()
            raise
        hata.seek(0)
        metin = hata.read().decode("utf-8", "replace")
    if p.returncode:
        satirlar = [s for s in metin.strip().splitlines() if s.strip()]
        raise RuntimeError("FFmpeg işlemi tamamlayamadı: " + " | ".join(satirlar[-4:])[:700])
    return metin


class Cikti:
    """Yarım kalan dosya bırakmamak için gizli ada yazar, başarıyla bitince asıl adına taşır."""

    def __init__(self, ad: str, uzanti: str):
        self.son = cikti_yolu(ad, uzanti)
        self.gecici = self.son.with_name(f".yarim-{os.getpid()}-{self.son.name}")

    def __enter__(self) -> Path:
        return self.gecici

    def __exit__(self, tur, *_):
        if tur is None:
            os.replace(self.gecici, self.son)
        else:
            self.gecici.unlink(missing_ok=True)


def gecici_klasor():
    return tempfile.TemporaryDirectory(prefix="evren-video-", ignore_cleanup_errors=True)


# ------------------------------------------------------------------ dosya bilgisi
def _svg_ac(yol: Path) -> Path:
    """SVG'yi uzun kenarı 2560 piksel olan saydam PNG'ye çevirir; değişmediyse eskisini kullanır."""
    from evren_sdk import svg_png
    from PIL import Image

    st = yol.stat()
    k = cikti_klasoru() / ".evren-video"
    k.mkdir(exist_ok=True)
    hedef = k / (hashlib.sha1(f"{yol}|{st.st_size}|{st.st_mtime_ns}".encode()).hexdigest() + ".png")
    if not hedef.exists():
        try:
            en, boy = Image.open(io.BytesIO(svg_png(yol))).size
            veri = svg_png(yol, max(1, round(2560 * min(1, en / boy))))
        except ModuleNotFoundError:
            raise
        except Exception as e:  # noqa: BLE001 - çizici kendi hata türlerini fırlatır
            raise ValueError(f"{yol.name} çizilemedi, SVG geçerli olmayabilir: {str(e)[:200]}") from None
        hedef.write_bytes(veri)
    return hedef


def bilgi(dosya) -> dict:
    """Süre, boyut, kare hızı ve ses bilgisini okur. SVG, saydam resim olarak açılır."""
    yol = girdi_yolu(str(dosya))
    if yol.suffix.lower() == ".svg":
        return {**bilgi(_svg_ac(yol)), "ad": yol.name, "asil": yol}
    if yol.is_dir():
        raise ValueError(f"Bu bir klasör, dosya değil: {yol.name}")
    b = {"yol": yol, "asil": yol, "ad": yol.name, "sure": 0.0, "video": False, "ses": False, "resim": False,
         "en": 0, "boy": 0, "fps": Fraction(30), "hdr": False, "vcodec": "", "acodec": ""}
    if yol.suffix.lower() in RESIM and not _hareketli(yol):
        from PIL import Image, ImageOps

        with Image.open(yol) as im:
            b["en"], b["boy"] = ImageOps.exif_transpose(im).size
        b["resim"] = True
        return b
    r = subprocess.run([ffmpeg_yolu(), "-hide_banner", "-nostdin", "-i", str(yol)], stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, **_PENCERESIZ)
    m = r.stderr.decode("utf-8", "replace")
    s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", m)
    if s:
        b["sure"] = int(s[1]) * 3600 + int(s[2]) * 60 + float(s[3])
    for satir in m.splitlines():
        if "Video:" in satir and "attached pic" not in satir and not b["video"]:
            o = re.search(r"[ ,](\d{2,5})x(\d{2,5})", satir)
            if not o:
                continue
            b["video"], b["en"], b["boy"] = True, int(o[1]), int(o[2])
            b["vcodec"] = re.search(r"Video: (\w+)", satir)[1]
            b["hdr"] = "arib-std-b67" in satir or "smpte2084" in satir
            sar = re.search(r"SAR (\d+):(\d+)", satir)
            if sar and int(sar[1]) and int(sar[2]):
                b["en"] = round(b["en"] * int(sar[1]) / int(sar[2]))
            f = re.search(r"([\d.]+)(k?) fps", satir) or re.search(r"([\d.]+)(k?) tbr", satir)
            b["fps"] = _fps(float(f[1]) if f and not f[2] else 30)
        elif "Audio:" in satir and not b["ses"]:
            b["ses"], b["acodec"] = True, re.search(r"Audio: (\w+)", satir)[1]
        elif "rotation of" in satir and b["video"]:
            d = re.search(r"rotation of (-?[\d.]+)", satir)
            if d and round(abs(float(d[1]))) % 180 == 90:
                b["en"], b["boy"] = b["boy"], b["en"]
    if not (b["video"] or b["ses"]):
        raise ValueError(f"Dosya okunamadı veya içinde görüntü ve ses yok: {yol.name}")
    if not b["sure"]:
        # Kimi ekran kaydı dosyalarında süre yazmaz; akış baştan sona okunarak bulunur.
        t = re.findall(r"time=(\d+):(\d+):([\d.]+)", subprocess.run(
            [ffmpeg_yolu(), "-hide_banner", "-nostdin", "-i", str(yol), "-c", "copy", "-f", "null", "-"],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
            **_PENCERESIZ).stderr.decode("utf-8", "replace"))
        if t:
            b["sure"] = int(t[-1][0]) * 3600 + int(t[-1][1]) * 60 + float(t[-1][2])
    return b


def _hareketli(yol: Path) -> bool:
    if yol.suffix.lower() not in (".gif", ".webp"):
        return False
    from PIL import Image

    with Image.open(yol) as im:
        return getattr(im, "n_frames", 1) > 1


def _fps(f: float) -> Fraction:
    for ozel in (Fraction(24000, 1001), Fraction(30000, 1001), Fraction(60000, 1001), Fraction(120000, 1001)):
        if abs(f - float(ozel)) < 0.006:
            return ozel
    if not 5 <= f <= 120:  # değişken kare hızlı veya hatalı başlık
        return Fraction(30)
    return Fraction(f).limit_denominator(1000)


def videolu(dosya) -> dict:
    b = bilgi(dosya)
    if not b["video"]:
        raise ValueError(f"Bu işlem video ister, {b['ad']} içinde görüntü yok.")
    return b


# ------------------------------------------------------------------ zaman
def saniye(deger, sure: float, varsayilan: float | None = None) -> float:
    """'1:23,5', '83', '1 dk 5 sn', 'sondan 5 sn', '%50', 'son' gibi yazımları saniyeye çevirir."""
    if deger in (None, ""):
        if varsayilan is None:
            raise ValueError("Zaman belirtilmedi.")
        return varsayilan
    if isinstance(deger, (int, float)):
        return sure + deger if deger < 0 else float(deger)
    ham = str(deger).strip()
    m = ham.lower().replace("i̇", "i").replace("ı", "i").replace("ş", "s")
    if re.fullmatch(r"bas(i|tan|langic)?", m):
        return 0.0
    if re.fullmatch(r"(en )?son(u|una|una kadar)?|bitis|end", m):
        return sure
    if m.startswith("%"):
        return sure * float(m[1:].strip().replace(",", ".")) / 100
    sondan = bool(re.match(r"-|sondan|son ", m))
    m = re.sub(r"^(-|sondan|son )\s*", "", m)
    if re.fullmatch(r"\d+(:\d{1,2}){1,2}([.,]\d+)?", m):
        t = 0.0
        for p in m.replace(",", ".").split(":"):
            t = t * 60 + float(p)
    elif re.fullmatch(r"\d+([.,]\d+)?", m):
        t = float(m.replace(",", "."))
    else:
        desen = r"(\d+(?:[.,]\d+)?)\s*(?:\.|'?[iu]nc[iu])?\s*(saniye|saat|dakika|dak|san|sa|dk|sn|s)(?:[a-z']*)"
        par = re.findall(desen, m)
        if not par or re.sub(r"[\s.,]|ve", "", re.sub(desen, "", m)):
            raise ValueError(f"Zaman anlaşılamadı: '{ham}'. Örnek: 1:23,5 veya '1 dk 23 sn'.")
        t = sum(float(s.replace(",", ".")) * (3600 if b in ("saat", "sa") else 60 if b[0] == "d" else 1) for s, b in par)
    return max(0.0, sure - t) if sondan else t


def aralik(a: dict, sure: float) -> tuple[float, float]:
    """{bas, son} çiftini doğrular. Sonu taşan aralık dosya sonuna çekilir."""
    bas, son = saniye(a.get("bas"), sure, 0.0), saniye(a.get("son"), sure, sure)
    if bas >= sure:
        raise ValueError(f"Başlangıç ({zaman(bas)}) dosyanın dışında. Dosyanın süresi {zaman(sure)}.")
    son = min(son, sure)
    if son - bas < 0.02:
        raise ValueError(f"Aralık boş veya ters: {zaman(bas)} - {zaman(son)}.")
    return bas, son


def zaman(t: float) -> str:
    """83.5 -> 1:23,50"""
    ks = round(max(0.0, t) * 100)
    sa, ks = divmod(ks, 360000)
    dk, ks = divmod(ks, 6000)
    return (f"{sa}:{dk:02d}" if sa else f"{dk}") + f":{ks // 100:02d},{ks % 100:02d}"


# ------------------------------------------------------------------ boyut
ORANLAR = {"16:9": (16, 9), "9:16": (9, 16), "1:1": (1, 1), "4:5": (4, 5), "4:3": (4, 3), "21:9": (21, 9), "2:3": (2, 3)}


def cift(x: float) -> int:
    return max(2, round(x / 2) * 2)


def tuval(oran: str, cozunurluk: int = 1080) -> tuple[int, int]:
    """Kısa kenarı verilen çözünürlük olan tuval."""
    if oran not in ORANLAR:
        raise ValueError(f"Oran şunlardan biri olmalı: {', '.join(ORANLAR)}")
    a, b = ORANLAR[oran]
    k = max(240, min(2160, int(cozunurluk)))
    return (cift(k * a / b), cift(k)) if a >= b else (cift(k), cift(k * b / a))


def sigdir(W: int, H: int, yerlesim: str = "bulanik", hdr: bool = False) -> str:
    """Görüntüyü tuvale yerleştiren süzgeç zinciri (tek girdi, tek çıktı)."""
    on = "zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p," if hdr else ""
    if yerlesim == "doldur":
        return f"{on}scale={W}:{H}:force_original_aspect_ratio=increase:flags=bicubic,crop={W}:{H},setsar=1"
    if yerlesim == "sigdir":
        return f"{on}scale={W}:{H}:force_original_aspect_ratio=decrease:force_divisible_by=2:flags=bicubic,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1"
    w, h = cift(W / 8), cift(H / 8)
    # Arka plan küçük boyutta bulanıklaştırılır: aynı görünüm, çok daha az işlem.
    return (f"{on}split[%s_a][%s_b];[%s_a]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},"
            f"gblur=sigma=5,eq=brightness=-0.12,scale={W}:{H}[%s_c];"
            f"[%s_b]scale={W}:{H}:force_original_aspect_ratio=decrease:force_divisible_by=2:flags=bicubic[%s_d];"
            f"[%s_c][%s_d]overlay=(W-w)/2:(H-h)/2,setsar=1")


# ------------------------------------------------------------------ kurgu
def parca(b: dict, bas: float = 0.0, son: float | None = None, **ek) -> dict:
    """Kurgunun birimi: bir dosyanın [bas, son) aralığı.

    ek: hiz, ters, vf/af (ek süzgeç), on_vf (yerleştirmeden önce), sessiz
    """
    return {"b": b, "bas": bas, "son": b["sure"] if son is None else son, **ek}


def uzunluk(p: dict) -> float:
    return (p["son"] - p["bas"]) / p.get("hiz", 1)


def _atempo(h: float) -> str:
    out = []
    while h > 2:
        out.append("atempo=2")
        h /= 2
    while h < 0.5:
        out.append("atempo=0.5")
        h *= 2
    return ",".join(out + [f"atempo={h:.6f}"])


class Kurgu:
    """Parçaları sabit kare hızında tek tek üretir ve yeniden kodlamadan uç uca ekler.

    Her parça tam sayıda kareye oturtulur; sesi de aynı uzunluğa kesilir. Böylece yüzlerce
    kesimden sonra bile ses ile görüntü kaymaz ve bellek kullanımı parça sayısıyla büyümez.
    """

    def __init__(self, W: int, H: int, fps: Fraction, yerlesim: str = "bulanik", gorsel: bool = True):
        self.W, self.H, self.fps, self.yerlesim, self.gorsel = cift(W), cift(H), Fraction(fps), yerlesim, gorsel
        self.kodek = X264

    def kare(self, sn: float) -> int:
        return max(1, round(sn * self.fps))

    def _oturt(self, p: dict) -> dict:
        """Aynı kare hızında kesim anını en yakın kare sınırına çeker; yarım kareye düşen an belirsiz kalmaz."""
        if not (self.gorsel and p["b"]["video"] and p["b"]["fps"] == self.fps):
            return p
        bas, son = (math.floor(math.floor(p[a] * self.fps + Fraction(1, 2)) / self.fps * 10**6) / 1e6 for a in ("bas", "son"))
        return {**p, "bas": bas, "son": son} if son > bas else p

    def _girdi(self, p: dict, gecici: Path) -> list:
        b = p["b"]
        if b["resim"]:
            return ["-loop", "1", "-framerate", str(self.fps), "-t", f"{p['son'] - p['bas'] + 0.5:.6f}",
                    "-i", resim_hazirla(b["yol"], gecici)]
        # -ss girdiden önce: yakın anahtar kareye gider, sonra tam ana kadar çözer.
        return ["-ss", f"{p['bas']:.6f}", "-t", f"{p['son'] - p['bas'] + 0.1:.6f}", "-i", b["yol"]]

    def _suz(self, p: dict, i: int, n: int) -> str:
        b, hiz, out = p["b"], p.get("hiz", 1), []
        ham = float(n / self.fps) * hiz
        if self.gorsel:
            en, boy = (b["boy"], b["en"]) if "transpose" in p.get("on_vf", "") else (b["en"], b["boy"])
            ayni = abs(en * self.H - boy * self.W) <= 2 * max(self.W, self.H)  # oran aynıysa arka plan gerekmez
            y = sigdir(self.W, self.H, "doldur" if ayni else self.yerlesim, b["hdr"])
            y = y.replace("%s", f"p{i}")
            f = [x for x in (p.get("on_vf"),) if x] + [y]
            if p.get("ters"):
                f.append(f"trim=end={ham:.6f},reverse,setpts=PTS-STARTPTS")
            if hiz != 1:
                f.append(f"setpts=PTS/{hiz:.6f}")
            f.append(f"fps={self.fps}:start_time=0")
            if p.get("vf"):
                f.append(p["vf"])
            f.append(f"tpad=stop_mode=clone:stop=-1,trim=end_frame={n},setpts=N/({self.fps})/TB,format=yuv420p")
            out.append(f"[{i}:v:0]" + ",".join(f) + f"[v{i}]")
        ornek = round(n * SES_HIZI / self.fps)
        if b["ses"] and not p.get("sessiz"):
            a = [f"aresample={SES_HIZI}:async=1:first_pts=0,aformat=sample_fmts=fltp:channel_layouts=stereo"]
            if p.get("ters"):
                a.append(f"atrim=end={ham:.6f},areverse,asetpts=PTS-STARTPTS")
            if hiz != 1:
                a.append(_atempo(hiz))
            if p.get("af"):
                a.append(p["af"])
            a.append(f"apad,atrim=end_sample={ornek},asetpts=N/SR/TB")
            out.append(f"[{i}:a:0]" + ",".join(a) + f"[a{i}]")
        else:
            out.append(f"anullsrc=r={SES_HIZI}:cl=stereo,atrim=end_sample={ornek},asetpts=N/SR/TB[a{i}]")
        return ";".join(out)

    def _yaz(self, girdiler: list, suz: str, hedef: Path) -> None:
        ffmpeg([*girdiler, "-filter_complex", suz, *(["-map", "[v]"] if self.gorsel else []), "-map", "[a]",
                  *(self.kodek + ["-video_track_timescale", str(self.fps.numerator * (1 if self.fps.numerator > 1000 else 1000))]
                    if self.gorsel else []), "-c:a", "pcm_s16le", hedef])

    def grup(self, ps: list, hedef: Path, gecici: Path) -> int:
        """Ardışık parçaları tek geçişte üretir, kare sayısını döndürür."""
        girdi, suz, toplam = [], [], 0
        for i, p in enumerate(ps):
            n = self.kare(uzunluk(p))
            girdi += self._girdi(p, gecici)
            suz.append(self._suz(p, i, n))
            toplam += n
        et = "".join((f"[v{i}]" if self.gorsel else "") + f"[a{i}]" for i in range(len(ps)))
        suz.append(f"{et}concat=n={len(ps)}:v={int(self.gorsel)}:a=1{'[v]' if self.gorsel else ''}[a]")
        self._yaz(girdi, ";".join(suz), hedef)
        return toplam

    def gecis(self, p: dict, q: dict, tur: str, n: int, hedef: Path, gecici: Path) -> int:
        """p'nin sonu ile q'nun başını n karede birbirine geçirir."""
        d = float(n / self.fps)
        suz = [self._suz(p, 0, n), self._suz(q, 1, n)]
        if self.gorsel:
            # xfade giriş süresinin tam sonunda bitince son kareyi düşürebilir; bir kare pay bırakılır.
            suz.append(f"[v0]tpad=stop_mode=clone:stop=2,settb=AVTB[x0];[v1]tpad=stop_mode=clone:stop=2,settb=AVTB[x1];"
                       f"[x0][x1]xfade=transition={tur}:duration={d:.6f}:offset=0,fps={self.fps}:start_time=0,"
                       f"trim=end_frame={n},setpts=N/({self.fps})/TB,format=yuv420p[v]")
        suz.append(f"[a0]afade=t=out:d={d:.6f}:curve=qsin[y0];[a1]afade=t=in:d={d:.6f}:curve=qsin[y1];"
                   f"[y0][y1]amix=inputs=2:normalize=0:duration=longest[a]")
        self._yaz(self._girdi(p, gecici) + self._girdi(q, gecici), ";".join(suz), hedef)
        return n

    def kur(self, ps: list, hedef: Path, gecisler: list | None = None, ses_ayar: list | None = None) -> float:
        """Parçaları hedef dosyaya yazar. gecisler[i] = (xfade adı, saniye) veya None: i ile i+1 arası."""
        ps = [self._oturt(p) for p in ps]
        gecisler = list(gecisler or [None] * (len(ps) - 1))
        isler, simdi, kayma = [], [], 0.0
        for i, p in enumerate(ps):
            g = gecisler[i] if i < len(gecisler) else None
            bas, son, h = p["bas"] + kayma * p.get("hiz", 1), p["son"], p.get("hiz", 1)
            kayma = 0.0
            if g:
                # Geçiş, komşu iki parçanın kısa olanının yarısını aşamaz.
                n = min(self.kare(g[1]), int(self.kare(min(uzunluk(p), uzunluk(ps[i + 1]))) * 0.45))
                g = (g[0], n) if n >= 2 else None
            if g:
                kayma = float(g[1] / self.fps)
                son -= kayma * h
            if son - bas > 0.5 / self.fps:
                # Ters çevirme bütün kareleri bellekte tutar; kısa dilimler sondan başa işlenir.
                if p.get("ters"):
                    if simdi:
                        isler.append(("grup", simdi))
                        simdi = []
                    t = son
                    while t - bas > 0.5 / self.fps:
                        k = max(bas, t - 4.0)
                        if k - bas < 0.2:
                            k = bas
                        isler.append(("grup", [{**p, "bas": k, "son": t}]))
                        t = k
                else:
                    simdi.append({**p, "bas": bas, "son": son})
            if g:
                if simdi:
                    isler.append(("grup", simdi))
                    simdi = []
                q = ps[i + 1]
                isler.append(("gecis", {**p, "bas": son}, {**q, "son": q["bas"] + kayma * q.get("hiz", 1)}, *g))
            elif len(simdi) == 12:
                isler.append(("grup", simdi))
                simdi = []
        if simdi:
            isler.append(("grup", simdi))
        uz = ".mov" if self.gorsel else ".wav"
        with gecici_klasor() as g:
            g, kareler, liste = Path(g), 0, []
            for i, x in enumerate(isler):
                if len(isler) > 1:
                    bildir(f"Parça {i + 1}/{len(isler)}")
                f = g / f"p{i:05d}{uz}"
                n = self.grup(x[1], f, g) if x[0] == "grup" else self.gecis(*x[1:], f, g)
                kareler += n
                liste.append(f"file '{f.name}'\nduration {float(n / self.fps):.9f}")
            (g / "liste.txt").write_text("ffconcat version 1.0\n" + "\n".join(liste) + "\n", encoding="utf-8")
            sure = float(kareler / self.fps)
            ffmpeg(["-f", "concat", "-i", "liste.txt", *(["-c:v", "copy", "-movflags", "+faststart"] if self.gorsel else []),
                    *(ses_ayar or AAC), "-t", f"{sure:.6f}", hedef.resolve()], cwd=g)
        return sure


def resim_hazirla(yol: Path, gecici: Path, en_cok: int = 4096) -> Path:
    """Telefon fotoğrafının dönüş bilgisini uygular; büyük resmi küçültür."""
    from PIL import Image, ImageOps

    hedef = gecici / f"r{abs(hash(str(yol)))}.png"
    if not hedef.exists():
        with Image.open(yol) as im:
            im = ImageOps.exif_transpose(im)
            im.thumbnail((en_cok, en_cok))
            if im.mode in ("RGBA", "LA", "P"):
                im = im.convert("RGBA")
                zemin = Image.new("RGB", im.size, "white")
                zemin.paste(im, mask=im.getchannel("A"))
                im = zemin
            im.convert("RGB").save(hedef, compress_level=1)
    return hedef


def kurgu_icin(*bs: dict, yerlesim: str = "bulanik") -> Kurgu:
    """İlk görüntülü dosyanın boyutunda ve hızında kurgu; hepsi sesse yalnız ses kurgusu."""
    v = next((b for b in bs if b["video"]), None) or next((b for b in bs if b["resim"]), None)
    if not v:
        return Kurgu(2, 2, Fraction(100), gorsel=False)
    W, H = v["en"], v["boy"]
    if v["resim"] and max(W, H) > 1920:
        k = 1920 / max(W, H)
        W, H = W * k, H * k
    return Kurgu(W, H, v["fps"], yerlesim)


def kok_ad(b: dict) -> str:
    return b["asil"].stem


SES_KODEK = {"mp3": ["-c:a", "libmp3lame", "-q:a", "2"], "m4a": AAC, "wav": ["-c:a", "pcm_s16le"],
             "flac": ["-c:a", "flac"], "ogg": ["-c:a", "libopus", "-b:a", "128k"]}


def ses_uzantisi(b: dict) -> str:
    u = b["yol"].suffix.lower().lstrip(".")
    return u if u in SES_KODEK else "mp3"


def kaydet(k: Kurgu, ps: list, ad: str, ses_uz: str = "mp3", gecisler=None) -> tuple[Path, float]:
    c = Cikti(ad, "mp4" if k.gorsel else ses_uz)
    with c as f:
        sure = k.kur(ps, f, gecisler, None if k.gorsel else SES_KODEK[ses_uz])
    return c.son, sure
