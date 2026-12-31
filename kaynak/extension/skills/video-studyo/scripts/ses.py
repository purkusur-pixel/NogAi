"""Sesi ayırma, müzik ekleme ve sessiz yerleri kesme."""
from __future__ import annotations

import subprocess

import numpy as np

from cekirdek import (AAC, SES_KODEK, _PENCERESIZ, Cikti, aralik, bildir, bilgi, ffmpeg, ffmpeg_yolu, kaydet, kok_ad,
                      kurgu_icin, parca, saniye, ses_uzantisi, videolu, zaman)

MP4_KOPYA = {"h264", "hevc", "mpeg4", "av1", "vp9"}


def ses_ayir(dosya: str, bicim: str = "mp3", bas: str = "", son: str = "", sessiz_video: bool = False,
             dosya_adi: str = "") -> str:
    """Videonun sesini ayrı dosyaya çıkarır; istenirse sessiz video da verir."""
    b = bilgi(dosya)
    if not b["ses"]:
        raise ValueError(f"{b['ad']} içinde ses yok.")
    if bicim not in SES_KODEK:
        raise ValueError(f"bicim: {', '.join(SES_KODEK)}")
    x, y = aralik({"bas": bas, "son": son}, b["sure"])
    tam = x == 0 and y == b["sure"]
    ck = Cikti(dosya_adi or f"{kok_ad(b)}-ses", bicim)
    # Özgün ses zaten AAC ise m4a'ya kayıpsız kopyalanır.
    kodek = ["-c:a", "copy"] if tam and bicim == "m4a" and b["acodec"] == "aac" else SES_KODEK[bicim]
    with ck as f:
        ffmpeg(["-ss", f"{x:.6f}", *([] if tam else ["-t", f"{y - x:.6f}"]), "-i", b["yol"], "-map", "0:a:0", "-vn", *kodek, f], y - x, "Ses ayrılıyor")
    m = f"Ses ayrıldı ({zaman(y - x)}): {ck.son.name}"
    if sessiz_video and b["video"]:
        uz = b["yol"].suffix.lower().lstrip(".")
        cv = Cikti(f"{kok_ad(b)}-sessiz", uz if uz in ("mp4", "mov", "mkv", "webm") else "mkv")
        with cv as f:
            ffmpeg(["-i", b["yol"], "-map", "0:v:0", "-c", "copy", "-an", f], b["sure"], "Sessiz video")
        m += f". Görüntü yeniden kodlanmadan sesi çıkarılan video: {cv.son.name}"
    return m


def karistir(video, ses, hedef, sure: float, an: float = 0, mod: str = "karistir", duzey: float = 0.35,
             asil_duzey: float = 1, dongu: bool = False, kis: bool = True, kapanis: float = 2,
             ses_bas: float = 0) -> float:
    """Videoya ses ekler, görüntüye dokunmaz. Eklenen sesin çaldığı süreyi döndürür."""
    v, s = videolu(video), bilgi(ses)
    if not s["ses"]:
        raise ValueError(f"{s['ad']} içinde ses yok.")
    d = min(sure - an, 1e9 if dongu else s["sure"] - ses_bas)
    if d < 0.05:
        raise ValueError("Bu anda veya bu başlangıçta eklenecek ses kalmıyor.")
    kapanis = min(kapanis, d / 2)
    bicim = "aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo"
    ek = f"[1:a:0]{bicim},atrim=end={d:.4f},asetpts=PTS-STARTPTS,volume={max(0, min(4, duzey)):.3f}"
    if kapanis > 0:
        ek += f",afade=t=out:st={d - kapanis:.3f}:d={kapanis:.3f}"
    ek += f",adelay={round(an * 1000)}:all=1,apad,atrim=end={sure:.4f}"
    if mod == "degistir" or not v["ses"]:
        suz = ek + "[s]"
    else:
        asil = f"[0:a:0]{bicim}:,volume={max(0, min(4, asil_duzey)):.3f},apad,atrim=end={sure:.4f}".replace("stereo:,", "stereo,")
        if kis:
            suz = (f"{asil},asplit[a][k];{ek}[m];[m][k]sidechaincompress=threshold=0.03:ratio=6:attack=80:release=600[m2];"
                   f"[a][m2]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.97:level=0[s]")
        else:
            suz = f"{asil}[a];{ek}[m];[a][m]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.97:level=0[s]"
    girdi = ["-i", v["yol"], *(["-stream_loop", "-1"] if dongu else []), *(["-ss", f"{ses_bas:.4f}"] if ses_bas else []), "-i", s["yol"]]
    ffmpeg([*girdi, "-filter_complex", suz, "-map", "0:v:0", "-map", "[s]", "-c:v", "copy", *AAC,
            *(["-movflags", "+faststart"] if hedef.suffix == ".mp4" else []), "-t", f"{sure:.4f}", hedef], sure, "Ses ekleniyor")
    return d


def ses_ekle(video: str, ses: str, mod: str = "karistir", an: str = "", ses_bas: str = "", duzey: float = 0,
             asil_duzey: float = 1, dongu: bool = False, kis: bool = True, dosya_adi: str = "") -> str:
    """Videoya müzik veya konuşma ekler ya da videonun sesini değiştirir."""
    v = videolu(video)
    if mod not in ("karistir", "degistir"):
        raise ValueError("mod: karistir veya degistir olmalı.")
    t = saniye(an, v["sure"], 0.0)
    sb = saniye(ses_bas, bilgi(ses)["sure"], 0.0)
    duzey = duzey or (1.0 if mod == "degistir" else 0.35)
    ck = Cikti(dosya_adi or f"{kok_ad(v)}-sesli", "mp4" if v["vcodec"] in MP4_KOPYA else "mkv")
    with ck as f:
        d = karistir(video, ses, f, v["sure"], t, mod, duzey, asil_duzey, dongu, kis, ses_bas=sb)
    from kutuphane import kaynak_satiri

    k = kaynak_satiri(bilgi(ses)["asil"])
    return f"Ses {zaman(t)}-{zaman(t + d)} arasında çalıyor. Yeni dosya: {ck.son.name}" + (f"\nKaynak gösterilmeli: {k}" if k else "")


def pcm(b: dict, hiz: int = 16000, bas: float = 0, sure: float = 0):
    """Dosyanın sesini tek kanallı parçalar halinde okur (int16 dizileri)."""
    p = subprocess.Popen([ffmpeg_yolu(), "-hide_banner", "-loglevel", "error", "-nostdin", *(["-ss", f"{bas:.4f}"] if bas else []),
                          *(["-t", f"{sure:.4f}"] if sure else []), "-i", str(b["yol"]), "-map", "0:a:0", "-vn",
                          "-af", f"aresample={hiz}:async=1:first_pts=0", "-ac", "1", "-f", "s16le", "-"],
                         stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, **_PENCERESIZ)
    try:
        while True:
            v = p.stdout.read(hiz * 2 * 20)
            if not v:
                break
            yield np.frombuffer(v[:len(v) // 2 * 2], np.int16)
        p.wait()
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()
    if p.returncode:
        raise RuntimeError(f"{b['ad']} dosyasının sesi okunamadı.")


def sesli_yerler(b: dict, en_az_sn: float, pay: float, esik_db: float | None) -> list[tuple[float, float]]:
    """Ses zarfı gürültü tabanının belirgin üstünde olan aralıklar (SlaytFilm'deki yöntem)."""
    R, kalan, zarf = 50, np.empty(0, np.int16), []
    w = 16000 // R
    for x in pcm(b):
        x = np.concatenate([kalan, x])
        n = len(x) // w
        k = x[:n * w].reshape(n, w).astype(np.float32) / 32768
        zarf.append(np.sqrt((k * k).mean(1)))
        kalan = x[n * w:]
    e = np.concatenate(zarf) if zarf else np.zeros(1)
    lo, hi = np.percentile(e, 10), np.percentile(e, 95)
    if hi < 0.003:
        return []
    esik = 10 ** (esik_db / 20) if esik_db else max(lo * 2, lo + (hi - lo) * 0.12, 0.004)
    sesli = np.concatenate([[0], (e > esik).astype(np.int8), [0]])
    d = np.diff(sesli)
    out: list[list[float]] = []
    for x, y in zip(np.flatnonzero(d == 1) / R, np.flatnonzero(d == -1) / R):
        if out and x - out[-1][1] < en_az_sn:
            out[-1][1] = y
        elif y - x > 0.05:
            out.append([x, y])
    son: list[list[float]] = []
    for x, y in out:
        x, y = max(0.0, float(x) - pay), min(b["sure"], float(y) + pay)
        if son and x <= son[-1][1]:
            son[-1][1] = y
        else:
            son.append([x, y])
    return [(x, y) for x, y in son]


def sessizlik_kes(dosya: str, en_az_sn: float = 0.6, pay: float = 0.15, esik_db: float = 0, dosya_adi: str = "") -> str:
    """Konuşmadaki uzun duraklamaları çıkarır."""
    b = bilgi(dosya)
    if not b["ses"]:
        raise ValueError(f"{b['ad']} içinde ses yok.")
    bildir("Sessiz yerler aranıyor")
    ar = sesli_yerler(b, max(0.2, en_az_sn), max(0, pay), -abs(esik_db) if esik_db else None)
    if not ar:
        return "Dosyada belirgin bir ses bulunamadı, kesim yapılmadı."
    kesilen = b["sure"] - sum(y - x for x, y in ar)
    if kesilen < 0.3:
        return "Kesilecek kadar uzun sessizlik bulunamadı, yeni dosya oluşturulmadı."
    yol, s = kaydet(kurgu_icin(b), [parca(b, x, y) for x, y in ar], dosya_adi or f"{kok_ad(b)}-sessizliksiz", ses_uzantisi(b))
    return f"{kesilen:.1f} sn sessizlik çıkarıldı, {len(ar)} parça kaldı. Süre {zaman(b['sure'])} iken {zaman(s)} oldu. Yeni dosya: {yol.name}"


def vuruslar(b: dict) -> tuple[list[float], float]:
    """Müziğin vuruş anlarını ve dakikadaki vuruş sayısını bulur. Belirgin ritim yoksa ([], 0)."""
    R, w = 100, 1024
    adim, kalan, zarf, onceki = 16000 // R, np.zeros(w // 2, np.float32), [], None
    pencere = np.hanning(w).astype(np.float32)
    bildir("Müziğin ritmi bulunuyor")
    for x in pcm(b):  # 20 saniyelik parçalar: uzun müzikte de bellek sabit kalır
        x = np.concatenate([kalan, x.astype(np.float32) / 32768])
        n = (len(x) - w) // adim + 1
        if n < 1:
            kalan = x
            continue
        k = np.lib.stride_tricks.sliding_window_view(x, w)[::adim][:n] * pencere
        g = np.log1p(100 * np.abs(np.fft.rfft(k, axis=1))[:, 1:400]).astype(np.float32)
        fark = np.diff(g, axis=0, prepend=g[:1] if onceki is None else onceki)
        zarf.append(np.maximum(fark, 0).mean(1))
        onceki, kalan = g[-1:], x[n * adim:]
    e = np.concatenate(zarf) if zarf else np.zeros(1)
    if len(e) < 4 * R or e.max() < 1e-4:
        return [], 0.0
    e = np.maximum(0, e - np.convolve(e, np.ones(R) / R, "same"))
    e /= e.std() + 1e-9
    f = np.fft.rfft(e, 2 * len(e))
    oz = np.fft.irfft(f * f.conj())[:2 * R]
    gec = np.arange(30, 151)  # 40-200 vuruş/dakika
    puan = oz[gec] / (oz[0] + 1e-9)
    if puan.max() < 0.35:
        return [], 0.0
    T = int(gec[np.argmax(puan * np.exp(-0.5 * (np.log2(gec / 55) / 0.9) ** 2))])
    # Dinamik programlama: güçlü başlangıçlara oturan, aralığı T'ye yakın dizi (Ellis, 2007)
    d = np.arange(-2 * T, -(T // 2))
    ceza = -100 * np.log(-d / T) ** 2
    top, once = e.copy(), np.full(len(e), -1)
    for i in range(2 * T, len(e)):
        a = top[i + d] + ceza
        j = int(a.argmax())
        top[i] += a[j]
        once[i] = i + d[j]
    i, out = len(e) - T + int(top[-T:].argmax()), []
    while i >= 0:
        out.append(i / R)
        i = int(once[i])
    return out[::-1], 60 * R / T
