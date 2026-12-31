"""Sesi metne çevirme ve altyazı. Varsayılan yol bilgisayarda çalışır, kredi harcamaz."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
import tarfile
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

from cekirdek import (AAC, X264, Cikti, bildir, bilgi, ffmpeg, gecici_klasor, girdi_yolu, kok_ad, videolu, zaman)
from evren_sdk import ayar, cikti_klasoru
from ses import pcm

ADRES = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/"
# ad: (indirme boyutu MB, özet)
MODELLER = {
    "turbo": (564, "b11acbbcd660b44a8e0df33724feb5aaa709cf65668f2823d59f656312544f22"),
    "small": (639, "486a46afbb7ba798507190ffe02fea2dd726049af212e774537efac6afb210a6"),
    "base": (208, "911b2083efd7c0dca2ac3b358b75222660dc09fb716d64fbfc417ba6c99ff3de"),
}
VAD_OZET = "9e2449e1087496d8d4caba907f23e0bd3f78d91fa552479bb9c23ac09cbb1fd6"


def _model_koku() -> Path:
    k = os.environ.get("EVREN_SES_MODEL_KLASORU")
    if k:
        return Path(k)
    if os.environ.get("LOCALAPPDATA"):
        return Path(os.environ["LOCALAPPDATA"]) / "EvrenStudio" / "ses-modelleri"
    return Path.home() / ".cache" / "evren-studio" / "ses-modelleri"


def _indir(adres: str, hedef: Path, ozet: str, ad: str) -> None:
    gecici = hedef.with_name(f"{hedef.name}.{os.getpid()}.yarim")
    h, n, son = hashlib.sha256(), 0, -1
    try:
        with urllib.request.urlopen(urllib.request.Request(adres, headers={"User-Agent": "NogAiStudio"}), timeout=60) as r, open(gecici, "wb") as f:
            toplam = int(r.headers.get("Content-Length") or 0)
            while v := r.read(1 << 20):
                f.write(v)
                h.update(v)
                n += len(v)
                if toplam and n * 20 // toplam != son:
                    son = n * 20 // toplam
                    bildir(f"{ad} indiriliyor: %{n * 100 // toplam}")
        if h.hexdigest() != ozet:
            raise RuntimeError(f"{ad} bozuk indi veya kaynağı değişmiş, kullanılmadı.")
        os.replace(gecici, hedef)
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
        raise RuntimeError(f"{ad} indirilemedi: {e}") from None
    finally:
        gecici.unlink(missing_ok=True)


def model_hazirla(ad: str, indir: bool) -> dict:
    if ad not in MODELLER:
        raise ValueError(f"Ses modeli: {', '.join(MODELLER)}")
    kok = _model_koku()
    k = kok / ad
    dosya = {x: k / f"{ad}-{x}" for x in ("encoder.int8.onnx", "decoder.int8.onnx", "tokens.txt")}
    vad = kok / "silero_vad.onnx"
    if not (all(f.exists() for f in dosya.values()) and vad.exists()):
        mb, ozet = MODELLER[ad]
        if not indir:
            raise RuntimeError(f"Ses tanıma modeli ({ad}) bu bilgisayarda yok. Bir kez {mb} MB indirilmesi gerekiyor, sonra "
                               "internetsiz ve ücretsiz çalışır. Kullanıcıya sor, kabul ederse indir=true ile yeniden çağır.")
        kok.mkdir(parents=True, exist_ok=True)
        if not vad.exists():
            _indir(ADRES + "silero_vad.onnx", vad, VAD_OZET, "Konuşma bulucu")
        arsiv, ac = kok / f"{ad}.tar.bz2", kok / f"{ad}.ac-{os.getpid()}"
        try:
            _indir(f"{ADRES}sherpa-onnx-whisper-{ad}.tar.bz2", arsiv, ozet, f"Ses modeli ({ad})")
            bildir("Model açılıyor, birkaç dakika sürebilir")
            ac.mkdir(exist_ok=True)
            with tarfile.open(arsiv, "r|bz2") as t:
                for u in t:
                    if u.isfile() and Path(u.name).name in {f.name for f in dosya.values()}:
                        with t.extractfile(u) as a, open(ac / Path(u.name).name, "wb") as b:
                            shutil.copyfileobj(a, b, 1 << 20)
            shutil.rmtree(k, ignore_errors=True)
            os.replace(ac, k)
        finally:
            arsiv.unlink(missing_ok=True)
            shutil.rmtree(ac, ignore_errors=True)
    return {"encoder": str(dosya["encoder.int8.onnx"]), "decoder": str(dosya["decoder.int8.onnx"]),
            "tokens": str(dosya["tokens.txt"]), "vad": str(vad)}


def _bolumle(b: dict, vad_yolu: str) -> list[tuple[float, np.ndarray]]:
    """Konuşmaları bulur, en çok 28 saniyelik (başlangıç, örnekler) blokları döndürür."""
    import sherpa_onnx

    a = sherpa_onnx.VadModelConfig()
    a.silero_vad.model = vad_yolu
    a.silero_vad.min_silence_duration = 0.35
    a.silero_vad.min_speech_duration = 0.2
    a.silero_vad.max_speech_duration = 24
    a.sample_rate = 16000
    vad = sherpa_onnx.VoiceActivityDetector(a, buffer_size_in_seconds=120)
    x = np.concatenate([np.empty(0, np.int16), *pcm(b)])  # saatte yaklaşık 115 MB
    yer = []

    def cek():
        while not vad.empty():
            # Bulucu son heceyi kırpabildiği için iki yana pay eklenir.
            yer.append([max(0, vad.front.start - 2400), min(len(x), vad.front.start + len(vad.front.samples) + 5600)])
            vad.pop()

    for i in range(0, len(x) - 511, 512):
        vad.accept_waveform(x[i:i + 512].astype(np.float32) / 32768)
        cek()
    vad.flush()
    cek()
    blok: list[list[int]] = []
    for s, e in yer:
        if blok and s - blok[-1][1] < 16000 and e - blok[-1][0] < 16000 * 28:
            blok[-1][1] = e
        else:
            blok.append([max(s, blok[-1][1]) if blok else s, e])
    return [(s / 16000, x[s:e].astype(np.float32) / 32768) for s, e in blok]


def _yerel(b: dict, dil: str, indir: bool) -> tuple[list, str]:
    import sherpa_onnx

    m = model_hazirla(str(ayar("SES_MODELI", "turbo")), indir)
    bildir("Ses modeli açılıyor")
    t = sherpa_onnx.OfflineRecognizer.from_whisper(
        encoder=m["encoder"], decoder=m["decoder"], tokens=m["tokens"], language="" if dil == "oto" else dil,
        num_threads=max(1, min(8, (os.cpu_count() or 4) - 1)), enable_segment_timestamps=True)
    out, diller = [], {}
    bloklar = _bolumle(b, m["vad"])
    for bas, x in bloklar:
        bildir(f"Ses tanınıyor: %{round(bas * 100 / b['sure'])}")
        s = t.create_stream()
        s.accept_waveform(16000, x)
        t.decode_stream(s)
        r, uz = s.result, len(x) / 16000
        diller[r.lang] = diller.get(r.lang, 0) + uz
        bol = list(zip(r.segment_timestamps, r.segment_durations, r.segment_texts)) or [(0.0, uz, r.text)]
        for a, d, metin in bol:
            if metin.strip():
                out.append({"bas": round(bas + min(a, uz), 2), "son": round(bas + min(a + d, uz), 2), "metin": metin.strip()})
    return out, max(diller, key=diller.get) if diller else dil


def _evren(b: dict, dil: str) -> tuple[list, str]:
    """Evren API'nin ses modeli. Yalnız kullanıcı ayardan seçtiyse kullanılır; modeli uygulama belirler."""
    try:
        from evren_sdk import ses_yaz
    except ImportError:
        raise RuntimeError("Evren API ile ses tanıma NogAi Studio 1.2.0 veya sonrasını ister. "
                           "Skill ayarında 'Ses tanıma yolu' yerel yapılırsa bu bilgisayarda çalışır.") from None
    out, dilim, t = [], 600, 0.0
    with gecici_klasor() as g:
        while t < b["sure"]:
            f = Path(g) / "ses.mp3"
            ffmpeg(["-ss", f"{t:.3f}", "-t", dilim, "-i", b["yol"], "-map", "0:a:0", "-vn", "-ac", "1", "-ar", "16000", "-b:a", "48k", f])
            bildir(f"Evren API'ye gönderiliyor: {zaman(t)}")
            y = ses_yaz(str(f), dil="" if dil == "oto" else dil, bicim="verbose_json")
            bol = y.get("segments") or [{"start": 0, "end": min(dilim, b["sure"] - t), "text": y.get("text") or ""}]
            out += [{"bas": round(t + float(s["start"]), 2), "son": round(t + float(s["end"]), 2), "metin": s["text"].strip()} for s in bol if s["text"].strip()]
            t += dilim
    return out, dil


# ------------------------------------------------------------------ altyazı satırları
def _satirla(bol: list, en_cok: int = 80) -> list:
    """Uzun bölümleri okunur altyazılara böler; süreyi harf sayısına göre paylaştırır."""
    out = []
    for s in bol:
        par, satir = [], ""
        for k in s["metin"].split():
            if satir and (len(satir) + len(k) + 1 > en_cok or len(satir) > en_cok * 0.4 and satir[-1] in ".?!…"):
                par.append(satir)
                satir = k
            else:
                satir = f"{satir} {k}".strip()
        if satir:
            par.append(satir)
        t, hiz = s["bas"], (s["son"] - s["bas"]) / max(1, sum(map(len, par)))
        for p in par:
            d = len(p) * hiz
            out.append({"bas": round(t, 3), "son": round(t + d, 3), "metin": p})
            t += d
    return out


def _srt_zaman(t: float) -> str:
    ms = round(max(0, t) * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def _srt_oku(yol: Path) -> list:
    m = yol.read_bytes()
    try:
        m = m.decode("utf-8-sig")
    except UnicodeDecodeError:
        m = m.decode("cp1254")
    z = r"(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})"
    out = []
    for blok in re.split(r"\n\s*\n", m.replace("\r\n", "\n")):
        e = re.search(z + r"\s*-->\s*" + z + r"[^\n]*\n(.+)", blok, re.S)
        if e:
            t = [int(e[i] or 0) * 3600 + int(e[i + 1]) * 60 + int(e[i + 2]) + int(e[i + 3].ljust(3, "0")) / 1000 for i in (1, 5)]
            metin = re.sub(r"<[^>]+>|\{[^}]*\}", "", e[9]).strip()
            if t[1] > t[0] and metin:
                out.append({"bas": t[0], "son": t[1], "metin": metin})
    if not out:
        raise ValueError(f"{yol.name} içinde altyazı bulunamadı (.srt veya .vtt bekleniyor).")
    return out


# ------------------------------------------------------------------ araçlar
def _kucuk(m: str) -> str:
    m = m.replace("İ", "i").replace("I", "ı").lower().replace("â", "a").replace("î", "i").replace("û", "u")
    return re.sub(r"[^\w\s]", "", m)


def _onbellek(b: dict, dil: str, yol_adi: str) -> Path:
    st = b["yol"].stat()
    k = cikti_klasoru() / ".evren-video"
    k.mkdir(exist_ok=True)
    return k / (hashlib.sha1(f"{b['yol']}|{st.st_size}|{st.st_mtime_ns}|{dil}|{yol_adi}".encode()).hexdigest() + ".json")


def metin_al(dosya: str, dil: str, indir: bool) -> tuple[dict, list, str]:
    b = bilgi(dosya)
    if not b["ses"]:
        raise ValueError(f"{b['ad']} içinde ses yok.")
    dil = (dil or "tr").lower()
    yol_adi = str(ayar("SES_TANIMA", "yerel"))
    if yol_adi not in ("yerel", "evren"):
        raise ValueError("'Ses tanıma yolu' ayarı yerel veya evren olmalı.")
    model = ayar("SES_MODELI", "turbo") if yol_adi == "yerel" else ""
    o = _onbellek(b, dil, f"{yol_adi}:{model}")
    if o.exists():
        y = json.loads(o.read_text(encoding="utf-8"))
    else:
        bol, bulunan = _yerel(b, dil, indir) if yol_adi == "yerel" else _evren(b, dil)
        y = {"bolumler": bol, "dil": bulunan}
        o.write_text(json.dumps(y, ensure_ascii=False), encoding="utf-8")
    return b, y["bolumler"], y["dil"]


def ses_tanima(dosya: str, dil: str = "tr", ara: str = "", indir: bool = False, dosya_adi: str = "") -> str:
    """Konuşmayı zamanlı metne çevirir (.txt ve .srt) veya içinde söz arar."""
    b, bol, bulunan = metin_al(dosya, dil, indir)
    if not bol:
        return "Dosyada konuşma bulunamadı."
    if ara:
        q = _kucuk(ara).split()
        out = [s for s in bol if all(k in _kucuk(s["metin"]) for k in q)]
        if not out:  # söz iki bölüme yayılmış olabilir
            out = [{"bas": s["bas"], "son": t["son"], "metin": s["metin"] + " " + t["metin"]} for s, t in zip(bol, bol[1:])
                   if all(k in _kucuk(s["metin"] + " " + t["metin"]) for k in q)]
        return "\n".join(f"{zaman(s['bas'])}-{zaman(s['son'])} {s['metin']}" for s in out[:30]) or f"'{ara}' konuşmada geçmiyor."
    ad = dosya_adi or f"{kok_ad(b)}-metin"
    t, s = Cikti(ad, "txt"), Cikti(ad, "srt")
    with t as f:
        f.write_text("\n".join(x["metin"] for x in bol) + "\n", encoding="utf-8")
    with s as f:
        f.write_text("\n".join(f"{i}\n{_srt_zaman(x['bas'])} --> {_srt_zaman(x['son'])}\n{x['metin']}\n" for i, x in enumerate(_satirla(bol), 1)), encoding="utf-8")
    m = "\n".join(f"{zaman(x['bas'])} {x['metin']}" for x in bol)
    kirpik = f"\n... (tamamı {t.son.name} içinde)" if len(m) > 5000 else ""
    return f"Metin hazır (dil: {bulunan}, {len(bol)} bölüm): {t.son.name}, {s.son.name}\n{m[:5000]}{kirpik}"


def _ass_renk(r: str) -> str:
    r = str(r).lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", r):
        raise ValueError("Renk #RRGGBB olmalı.")
    return f"&H00{r[4:6]}{r[2:4]}{r[0:2]}".upper()


def _ass(satirlar: list, W: int, H: int, stil: str, konum: str, boyut: float, renk: str, vurgu: str) -> str:
    k = min(W, H)
    pt = max(10, round(k * boyut / 100))
    hiza, kenar = {"alt": (2, 0.06), "orta": (5, 0), "ust": (8, 0.06)}[konum]
    kutu = stil == "kutu"
    dis = "&H8C000000" if kutu else "&H00000000"
    z = lambda t: f"{int(t // 3600)}:{int(t // 60 % 60):02d}:{t % 60:05.2f}"  # noqa: E731
    bas = (f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 0\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n"
           "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n"
           f"Style: A,{'Segoe UI' if os.name == 'nt' else 'Arial' if sys.platform == 'darwin' else 'DejaVu Sans'},{pt},{_ass_renk(renk)},&H00FFFFFF,{dis},{dis},-1,0,0,0,100,100,0,0,{3 if kutu else 1},"
           f"{pt * (0.22 if kutu else 0.09):.1f},0,{hiza},{round(W * .06)},{round(W * .06)},{round(H * kenar)},1\n\n[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n")
    out = []
    for s in satirlar:
        m = s["metin"].replace("\\", "/").replace("{", "(").replace("}", ")").replace("\n", "\\N")
        kel = m.split(" ")
        if stil != "vurgulu" or len(kel) < 2:
            out.append(f"Dialogue: 0,{z(s['bas'])},{z(s['son'])},A,,0,0,0,,{m}")
            continue
        t, hiz = s["bas"], (s["son"] - s["bas"]) / sum(len(x) + 1 for x in kel)
        for i, x in enumerate(kel):
            d = (len(x) + 1) * hiz
            y = " ".join(kel[:i] + [f"{{\\c{_ass_renk(vurgu)}&}}{x}{{\\c{_ass_renk(renk)}&}}"] + kel[i + 1:])
            out.append(f"Dialogue: 0,{z(t)},{z(t + d)},A,,0,0,0,,{y}")
            t += d
    return bas + "\n".join(out) + "\n"


def altyazi_ekle(video: str, altyazi: str = "", dil: str = "tr", stil: str = "klasik", konum: str = "alt", boyut: float = 5.5,
                 renk: str = "#FFFFFF", vurgu: str = "#FFD400", gom: bool = True, indir: bool = False, dosya_adi: str = "") -> str:
    """Altyazıyı videoya işler. Altyazı dosyası verilmezse konuşmadan üretir."""
    v = videolu(video)
    if stil not in ("klasik", "kutu", "vurgulu") or konum not in ("alt", "orta", "ust"):
        raise ValueError("stil: klasik, kutu, vurgulu. konum: alt, orta, ust.")
    sat = _srt_oku(girdi_yolu(altyazi)) if altyazi else _satirla(metin_al(video, dil, indir)[1], 42 if stil == "vurgulu" else 80)
    if not sat:
        return "Videoda konuşma bulunamadı, altyazı eklenmedi."
    W, H = v["en"] // 2 * 2, v["boy"] // 2 * 2
    ck = Cikti(dosya_adi or f"{kok_ad(v)}-altyazili", "mp4")
    with ck as f, gecici_klasor() as g:
        g = Path(g)
        if gom:
            (g / "a.ass").write_text(_ass(sat, W, H, stil, konum, max(2, min(20, boyut)), renk, vurgu), encoding="utf-8")
            # Dosya adı süzgece göreli verilir: Windows yolundaki ':' ve '\\' kaçışa gerek kalmaz.
            from cekirdek import sigdir

            ffmpeg(["-i", v["yol"], "-map", "0:v:0", "-map", "0:a:0?", "-vf", f"{sigdir(W, H, 'sigdir', v['hdr'])},ass=a.ass,format=yuv420p",
                    *X264, *(["-c:a", "copy"] if v["acodec"] in ("aac", "mp3") else AAC), "-movflags", "+faststart", f.resolve()], v["sure"], "Altyazı işleniyor", cwd=g)
        else:
            (g / "a.srt").write_text("\n".join(f"{i}\n{_srt_zaman(x['bas'])} --> {_srt_zaman(x['son'])}\n{x['metin']}\n" for i, x in enumerate(sat, 1)), encoding="utf-8")
            ffmpeg(["-i", v["yol"], "-i", g / "a.srt", "-map", "0:v:0", "-map", "0:a:0?", "-map", "1:0", "-c:v", "copy", *AAC, "-c:s", "mov_text",
                    "-metadata:s:s:0", "language=" + {"tr": "tur", "en": "eng", "de": "deu", "fr": "fra", "ar": "ara"}.get(dil, "und"), f], v["sure"], "Altyazı ekleniyor")
    return f"{len(sat)} altyazı {'görüntüye işlendi' if gom else 'açılıp kapanabilen iz olarak eklendi'}. Yeni dosya: {ck.son.name}"
