"""Kesme, ekleme, birleştirme, görünüm ve dışa aktarma."""
from __future__ import annotations

import re
from pathlib import Path

import cekirdek as c
from cekirdek import (Cikti, Kurgu, aralik, bildir, bilgi, cift, ffmpeg, gecici_klasor, girdi_yolu, kaydet,
                      kok_ad, kurgu_icin, parca, saniye, ses_uzantisi, tuval, uzunluk, videolu, zaman)

# SlaytFilm'deki geçişlerin FFmpeg'de doğrudan karşılığı olanları
GECISLER = {
    "yumusak": "fade", "siyah": "fadeblack", "beyaz": "fadewhite", "bulanik": "hblur", "yakinlas": "zoomin",
    "sola": "slideleft", "saga": "slideright", "yukari": "slideup", "asagi": "slidedown",
    "ustune-sola": "coverleft", "ustune-saga": "coverright", "acilarak": "revealleft",
    "silme": "wiperight", "capraz": "diagtl", "daire": "circleopen", "saat": "radial", "kapi": "vertopen",
    "jaluzi": "hlslice", "parca": "dissolve", "piksel": "pixelize", "sikistir": "squeezeh", "ruzgar": "hlwind",
}

FILTRELER = {
    "siyah-beyaz": "hue=s=0",
    "kara-film": "hue=s=0,eq=contrast=1.35:brightness=-0.04,vignette=PI/4",
    "sepya": "colorchannelmixer=.393:.769:.189:0:.349:.686:.168:0:.272:.534:.131",
    "vintage": "curves=r='0/0.09 0.5/0.55 1/0.95':g='0/0.05 0.5/0.5 1/0.92':b='0/0.16 0.5/0.46 1/0.8',eq=saturation=0.85,vignette=PI/5",
    "eski-film": "colorchannelmixer=.393:.769:.189:0:.349:.686:.168:0:.272:.534:.131,eq=contrast=1.1:brightness='0.03*sin(2*PI*t*7)':eval=frame,noise=alls=22:allf=t,vignette=PI/4",
    "vhs": "rgbashift=rh=4:bh=-4,eq=saturation=1.25:contrast=0.95,noise=alls=12:allf=t,drawgrid=w=0:h=4:t=1:c=black@0.18",
    "mat": "curves=all='0/0.1 0.5/0.52 1/0.92',eq=saturation=0.8",
    "sicak": "colorbalance=rm=0.10:gm=0.02:bm=-0.10:rh=0.05:bh=-0.06",
    "soguk": "colorbalance=rm=-0.08:bm=0.10:bh=0.05",
    "canli": "eq=saturation=1.4:contrast=1.08",
    "sinematik": "colorbalance=rs=-0.08:bs=0.10:rh=0.10:bh=-0.08,eq=contrast=1.08:saturation=1.05,drawbox=y=0:w=iw:h=ih*0.11:c=black:t=fill,drawbox=y=ih*0.89:w=iw:h=ih*0.11+1:c=black:t=fill",
    "ruya": "gblur=sigma=1.2,eq=brightness=0.05:saturation=1.12:contrast=0.94",
    "piksel": "pixelize=w=16:h=16",
    "keskin": "unsharp=5:5:0.9",
}


# Bir kategori adı verilince içinden karışık seçilir
GECIS_KATEGORI = {
    "yumusak-gecisler": ["yumusak", "bulanik", "siyah", "beyaz", "parca"],
    "kayan-gecisler": ["sola", "saga", "yukari", "asagi", "ustune-sola", "ustune-saga", "acilarak"],
    "sekilli-gecisler": ["daire", "saat", "kapi", "jaluzi", "silme", "capraz"],
    "hareketli-gecisler": ["yakinlas", "ruzgar", "sikistir", "piksel"],
}
FILTRE_KATEGORI = {
    "nostaljik-filtreler": ["sepya", "vintage", "eski-film", "vhs"],
    "siyah-beyaz-filtreler": ["siyah-beyaz", "kara-film"],
    "renk-filtreleri": ["sicak", "soguk", "canli", "mat"],
    "sinema-filtreleri": ["sinematik", "ruya", "keskin"],
}


def gecis_adi(ad: str) -> str | None:
    if ad in ("", None, "yok"):
        return None
    if ad not in GECISLER:
        raise ValueError(f"Geçiş bilinmiyor: {ad}. Seçenekler: yok, stil, rastgele, {', '.join([*GECIS_KATEGORI, *GECISLER])}")
    return GECISLER[ad]


def _filtre(ad: str) -> str:
    if ad in ("", None, "yok"):
        return ""
    if ad not in FILTRELER:
        raise ValueError(f"Filtre bilinmiyor: {ad}. Seçenekler: {', '.join([*FILTRE_KATEGORI, *FILTRELER])}")
    return FILTRELER[ad]


def medya_bilgi(dosya: str, sahneler: bool = False) -> str:
    """Dosyanın süresini, boyutunu, sesini ve istenirse sahne değişimlerini söyler."""
    b = bilgi(dosya)
    if b["resim"]:
        return f"{b['ad']}: resim, {b['en']}x{b['boy']}"
    s = [f"{b['ad']}: süre {zaman(b['sure'])} ({b['sure']:.2f} sn)"]
    if b["video"]:
        s.append(f"görüntü {b['en']}x{b['boy']}, {float(b['fps']):.2f} kare/sn, {b['vcodec']}" + (", HDR" if b["hdr"] else ""))
    s.append(f"ses {b['acodec']}" if b["ses"] else "ses yok")
    m = "; ".join(s)
    if sahneler:
        t = sahne_bul(videolu(dosya))
        m += f"\nSahne değişimleri ({len(t)}): " + (", ".join(zaman(x) for x in t[:80]) or "bulunamadı")
    return m


def sahne_bul(b: dict) -> list[float]:
    bildir("Sahneler aranıyor")
    m = ffmpeg(["-i", b["yol"], "-an", "-vf", "scale=320:-2,scdet=threshold=10", "-f", "null", "-"], b["sure"], "Sahneler")
    out: list[float] = []
    for t in re.findall(r"lavfi\.scd\.time: ?([\d.]+)", m):
        if float(t) > 0.3 and (not out or float(t) - out[-1] > 0.5):
            out.append(float(t))
    return out


def medya_kes(dosya: str, araliklar: list, islem: str = "sil", dosya_adi: str = "") -> str:
    """Aralıkları siler, yalnız onları tutar veya verilen anlardan böler. Video ve seste çalışır."""
    b = bilgi(dosya)
    if b["resim"]:
        raise ValueError("Resim kesilemez.")
    if isinstance(araliklar, dict):
        araliklar = [araliklar]
    if not araliklar:
        raise ValueError("En az bir aralık verin.")
    sure, k = b["sure"], kurgu_icin(b)
    if islem == "bol":
        n = sorted({round(saniye(a.get("bas") if isinstance(a, dict) else a, sure), 3) for a in araliklar})
        if n[0] <= 0.02 or n[-1] >= sure - 0.02:
            raise ValueError(f"Bölme anı 0 ile {zaman(sure)} arasında olmalı.")
        uc = [0.0, *n, sure]
        dosyalar = [kaydet(k, [parca(b, x, y)], f"{dosya_adi or kok_ad(b)}-bolum{i + 1}", ses_uzantisi(b))
                    for i, (x, y) in enumerate(zip(uc, uc[1:]))]
        return f"{len(dosyalar)} parçaya bölündü: " + "; ".join(f"{d.name} ({zaman(s)})" for d, s in dosyalar)
    ar = [aralik(a, sure) for a in araliklar]
    if islem == "tut":
        ps = [parca(b, x, y) for x, y in ar]  # verilen sıra korunur: yer değiştirmek için de kullanılır
    elif islem == "sil":
        ps, t = [], 0.0
        for x, y in sorted(ar):
            if x - t > 0.02:
                ps.append(parca(b, t, x))
            t = max(t, y)
        if sure - t > 0.02:
            ps.append(parca(b, t, sure))
        if not ps:
            raise ValueError("Bu aralık dosyanın tamamını siliyor.")
    else:
        raise ValueError("islem: sil, tut veya bol olmalı.")
    yol, yeni = kaydet(k, ps, dosya_adi or f"{kok_ad(b)}-kesilmis", ses_uzantisi(b))
    ne = "Çıkarılan" if islem == "sil" else "Tutulan"
    return (f"{ne}: " + ", ".join(f"{zaman(x)}-{zaman(y)}" for x, y in ar) +
            f". Süre {zaman(sure)} iken {zaman(yeni)} oldu. Yeni dosya: {yol.name}")


def medya_birlestir(dosyalar: list, gecis: str = "yok", gecis_sn: float = 0.8, oran: str = "",
                    resim_sn: float = 3, dosya_adi: str = "") -> str:
    """Dosyaları verilen sırayla uç uca ekler."""
    if len(dosyalar) < 2:
        raise ValueError("Birleştirmek için en az iki dosya gerekir.")
    bs = [bilgi(d) for d in dosyalar]
    k = kurgu_icin(*bs)
    yalniz_ses = next((b["ad"] for b in bs if not (b["video"] or b["resim"])), None)
    if k.gorsel and yalniz_ses:
        raise ValueError(f"{yalniz_ses} yalnız ses içeriyor, görüntülü dosyaların arasına eklenemez. Videonun altına koymak için ses_ekle kullanın.")
    if oran and k.gorsel:
        k = Kurgu(*tuval(oran, min(k.W, k.H)), k.fps)
    ps = [parca(b, 0, resim_sn if b["resim"] else None) for b in bs]
    x = "fade" if gecis != "yok" and not k.gorsel else gecis_adi(gecis)
    yol, s = kaydet(k, ps, dosya_adi or f"{kok_ad(bs[0])}-birlesik", ses_uzantisi(bs[0]),
                    [(x, gecis_sn)] * (len(ps) - 1) if x else None)
    return f"{len(bs)} dosya birleştirildi, süre {zaman(s)}. Yeni dosya: {yol.name}{_kaynak(*bs)}"


KONUM = {"sol-ust": ("{m}", "{m}"), "sag-ust": ("W-w-{m}", "{m}"), "sol-alt": ("{m}", "H-h-{m}"),
         "sag-alt": ("W-w-{m}", "H-h-{m}"), "orta": ("(W-w)/2", "(H-h)/2"),
         "ust": ("(W-w)/2", "{m}"), "alt": ("(W-w)/2", "H-h-{m}")}


def _kaynak(*bs) -> str:
    """Eklenen dosyanın sahibi anılmak zorundaysa bunu sonuca yazar."""
    from kutuphane import kaynak_satiri

    k = [x for x in (kaynak_satiri(b["asil"]) for b in bs) if x]
    return "\nKaynak gösterilmeli: " + "; ".join(k) if k else ""


def video_ekle(ana: str, eklenen: str, an: str = "", mod: str = "araya", bas: str = "", son: str = "",
               sure: float = 0, ses: str = "ana", konum: str = "sag-ust", boyut: float = 30,
               yesil_perde: str = "", dosya_adi: str = "") -> str:
    """Bir videoya başka video veya resim ekler."""
    a, e = videolu(ana), bilgi(eklenen)
    if not (e["video"] or e["resim"]):
        raise ValueError("Ses eklemek için ses_ekle aracını kullanın.")
    t = min(saniye(an, a["sure"], a["sure"] if mod == "araya" else 0.0), a["sure"])
    if e["resim"]:
        x, y = 0.0, float(sure or (3 if mod == "araya" else a["sure"] - t))
    else:
        x, y = aralik({"bas": bas, "son": son}, e["sure"])
        if sure:
            y = min(y, x + sure)
    ad = dosya_adi or f"{kok_ad(a)}-eklenmis"
    if mod == "araya":
        k = kurgu_icin(a)
        ps = [parca(a, 0, t)] * (t > 0.02) + [parca(e, x, y)] + [parca(a, t)] * (a["sure"] - t > 0.02)
        yol, yeni = kaydet(k, ps, ad)
        return f"{e['ad']} ({zaman(y - x)}) {zaman(t)} anına eklendi. Süre {zaman(yeni)}. Yeni dosya: {yol.name}{_kaynak(e)}"
    if mod not in ("ustune", "kose"):
        raise ValueError("mod: araya, ustune veya kose olmalı.")
    y = min(y, x + a["sure"] - t)
    if y - x < 0.05:
        raise ValueError(f"Bu anda eklenecek yer yok. Ana videonun süresi {zaman(a['sure'])}.")
    W, H, d = cift(a["en"]), cift(a["boy"]), y - x
    with gecici_klasor() as g:
        g = Path(g)
        gir = ["-i", a["yol"]]
        if e["resim"]:
            # Logo ve çıkartmaların saydamlığı korunur
            from PIL import Image, ImageOps

            with Image.open(e["yol"]) as im:
                im = ImageOps.exif_transpose(im).convert("RGBA")
                im.thumbnail((W * 2, H * 2))
                im.save(g / "e.png", compress_level=1)
            gir += ["-loop", "1", "-framerate", str(a["fps"]), "-t", f"{d:.6f}", "-i", g / "e.png"]
        else:
            gir += ["-ss", f"{x:.6f}", "-t", f"{d:.6f}", "-i", e["yol"]]
        anahtar = f"chromakey={_renk(yesil_perde)}:0.16:0.06,despill=type={'blue' if _renk(yesil_perde) == '0x0000FF' else 'green'}," if yesil_perde else ""
        if mod == "ustune":
            olcek = f"scale={W}:{H}:force_original_aspect_ratio=" + (
                f"decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=black@0" if yesil_perde or e["resim"] and _saydam(e["yol"]) else f"increase,crop={W}:{H}")
            px, py = "0", "0"
        else:
            if konum not in KONUM:
                raise ValueError(f"konum: {', '.join(KONUM)}")
            w = cift(W * max(3, min(100, boyut)) / 100)
            olcek, m = f"scale={w}:-2", round(min(W, H) * 0.03)
            px, py = (v.format(m=m) for v in KONUM[konum])
        # Eklenen klip kare kare ana videonun saatine oturtulur, dışında hiç çizilmez.
        suz = (f"[0:v]{c.sigdir(W, H, 'sigdir', a['hdr'])},fps={a['fps']}[z];"
               f"[1:v]{anahtar}format=rgba,{olcek},setsar=1,fps={a['fps']},setpts=PTS-STARTPTS+{t:.6f}/TB[u];"
               f"[z][u]overlay={px}:{py}:eof_action=pass:enable='between(t,{t:.6f},{t + d - 0.5 / float(a['fps']):.6f})',format=yuv420p[v]")
        ses_var = e["ses"] and ses in ("eklenen", "karistir")
        harita = ["-map", "[v]"]
        if ses_var:
            ms = round(t * 1000)
            ek = f"[1:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}:all=1[b]"
            if not a["ses"]:
                suz += f";{ek};[b]apad,atrim=end={a['sure']:.3f}[s]"
            else:
                kis = f"volume=0:enable='between(t,{t:.3f},{t + d:.3f})'," if ses == "eklenen" else ""
                suz += (f";[0:a]{kis}aresample=48000,aformat=channel_layouts=stereo[a0];{ek};"
                        f"[a0][b]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.97:level=0[s]")
            harita += ["-map", "[s]", *c.AAC]
        elif a["ses"]:
            harita += ["-map", "0:a:0", *c.AAC]
        ck = Cikti(ad, "mp4")
        with ck as f:
            ffmpeg([*gir, "-filter_complex", suz, *harita, *c.X264, "-movflags", "+faststart", "-t", f"{a['sure']:.3f}", f], a["sure"], "Ekleniyor")
    return f"{e['ad']} {zaman(t)}-{zaman(t + d)} arasında görünüyor, süre değişmedi. Yeni dosya: {ck.son.name}{_kaynak(e)}"


def _saydam(yol: Path) -> bool:
    from PIL import Image

    with Image.open(yol) as im:
        return im.mode in ("RGBA", "LA") or "transparency" in im.info


def _renk(r: str) -> str:
    r = str(r).strip().lower()
    r = {"yesil": "00FF00", "yeşil": "00FF00", "evet": "00FF00", "true": "00FF00", "mavi": "0000FF"}.get(r, r.lstrip("#"))
    if not re.fullmatch(r"[0-9a-fA-F]{6}", r):
        raise ValueError("Renk #RRGGBB, yesil veya mavi olmalı.")
    return "0x" + r.upper()


def video_ayarla(dosya: str, bas: str = "", son: str = "", hiz: float = 1, ters: bool = False, filtre: str = "",
                 oran: str = "", yerlesim: str = "bulanik", dondur: int = 0, ayna: bool = False,
                 parlaklik: float = 0, kontrast: float = 0, doygunluk: float = 0, ses_duzeyi: float = 1,
                 ses_dengele: bool = False, kararma: float = 0, dosya_adi: str = "") -> str:
    """Hız, renk, oran, dönüş, ses düzeyi. bas/son verilirse yalnız o aralığa uygulanır."""
    b = bilgi(dosya)
    if b["resim"]:
        raise ValueError("Bu araç video veya ses ister.")
    if not 0.1 <= hiz <= 10:
        raise ValueError("Hız 0.1 ile 10 arasında olmalı.")
    if yerlesim not in ("bulanik", "doldur", "sigdir"):
        raise ValueError("yerlesim: bulanik, doldur veya sigdir olmalı.")
    if dondur % 90:
        raise ValueError("dondur: 90, 180 veya 270 olmalı.")
    x, y = aralik({"bas": bas, "son": son}, b["sure"])
    vf, af = [], []
    if _filtre(filtre):
        vf.append(_filtre(filtre))
    if parlaklik or kontrast or doygunluk:
        vf.append(f"eq=brightness={parlaklik / 200:.3f}:contrast={1 + kontrast / 100:.3f}:saturation={max(0, 1 + doygunluk / 100):.3f}")
    if ayna:
        vf.append("hflip")
    if ses_duzeyi != 1:
        af.append(f"volume={max(0, min(8, ses_duzeyi)):.3f},alimiter=limit=0.97:level=0")
    if ses_dengele:
        af.append("loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000")
    orta = parca(b, x, y, hiz=float(hiz), ters=bool(ters), vf=",".join(vf), af=",".join(af))
    ps = [parca(b, 0, x)] * (x > 0.02) + [orta] + [parca(b, y)] * (b["sure"] - y > 0.02)
    k = kurgu_icin(b, yerlesim=yerlesim)
    if k.gorsel:
        don = {90: "transpose=1", 180: "hflip,vflip", 270: "transpose=2"}.get(dondur % 360)
        if don:
            ps = [{**p, "on_vf": don} for p in ps]
            if dondur % 180:
                k.W, k.H = k.H, k.W
        if oran:
            k.W, k.H = tuval(oran, min(k.W, k.H))
    if kararma:
        d = min(float(kararma), sum(map(uzunluk, ps)) / 2)
        L0, L1 = uzunluk(ps[0]), uzunluk(ps[-1])
        d0, d1 = min(d, L0), min(d, L1)
        ps[0] = {**ps[0], "vf": _ek(ps[0].get("vf"), f"fade=t=in:d={d0:.3f}"), "af": _ek(ps[0].get("af"), f"afade=t=in:d={d0:.3f}")}
        ps[-1] = {**ps[-1], "vf": _ek(ps[-1].get("vf"), f"fade=t=out:st={L1 - d1:.3f}:d={d1:.3f}"),
                  "af": _ek(ps[-1].get("af"), f"afade=t=out:st={L1 - d1:.3f}:d={d1:.3f}")}
    yol, s = kaydet(k, ps, dosya_adi or f"{kok_ad(b)}-duzenlenmis", ses_uzantisi(b))
    return f"Uygulandı ({zaman(x)}-{zaman(y)}). Süre {zaman(s)}" + (f", boyut {k.W}x{k.H}" if k.gorsel else "") + f". Yeni dosya: {yol.name}"


def _ek(var, yeni):
    return f"{var},{yeni}" if var else yeni


def kare_al(dosya: str, zamanlar: list, dosya_adi: str = "") -> str:
    """Videonun verilen anlarındaki kareleri PNG olarak kaydeder."""
    b = videolu(dosya)
    out = []
    for z in zamanlar[:60]:
        t = max(0.0, min(saniye(z, b["sure"]), b["sure"] - 1.0 / float(b["fps"])))
        ck = Cikti(f"{dosya_adi or kok_ad(b)}-{zaman(t).replace(':', '.')}", "png")
        with ck as f:
            ffmpeg(["-ss", f"{t:.4f}", "-i", b["yol"], "-frames:v", "1", "-update", "1", f])
            if not f.exists():
                raise RuntimeError(f"{zaman(t)} anında kare okunamadı.")
        out.append(ck.son.name)
    return f"{len(out)} kare kaydedildi: " + ", ".join(out)


def disa_aktar(dosya: str, bicim: str = "mp4", en_cok_mb: float = 0, yukseklik: int = 0, dosya_adi: str = "") -> str:
    """Biçim değiştirir veya dosyayı istenen boyutun altına indirir."""
    b = videolu(dosya)
    kisa = min(b["en"], b["boy"])
    hedef = min(kisa, int(yukseklik)) if yukseklik else kisa
    ad = dosya_adi or f"{kok_ad(b)}-{bicim}"
    if bicim == "gif":
        w = min(b["en"], int(yukseklik * b["en"] / b["boy"]) if yukseklik else 480)
        ck = Cikti(ad, "gif")
        with ck as f:
            ffmpeg(["-i", b["yol"], "-an", "-vf", f"fps=12,scale={w}:-1:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4", "-loop", "0", f], b["sure"], "GIF")
        return f"GIF hazır ({ck.son.stat().st_size / 1e6:.1f} MB): {ck.son.name}"
    if bicim not in ("mp4", "webm"):
        raise ValueError("bicim: mp4, webm veya gif olmalı. Yalnız ses için ses_ayir kullanın.")
    vk = ["-c:v", "libx264", "-preset", "medium"] if bicim == "mp4" else ["-c:v", "libvpx-vp9", "-row-mt", "1", "-cpu-used", "4", "-b:v", "0"]
    sesk = ["-c:a", "aac" if bicim == "mp4" else "libopus", "-b:a"]
    son = ["-movflags", "+faststart"] if bicim == "mp4" else []
    ck = Cikti(ad, bicim)
    with ck as f, gecici_klasor() as g:
        def suz(kk):
            o = "" if kk == kisa else (f"scale=-2:{cift(kk)}," if b["en"] >= b["boy"] else f"scale={cift(kk)}:-2,")
            return ["-vf", o + "scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p"]
        if not en_cok_mb:
            ffmpeg(["-i", b["yol"], "-map", "0:v:0", "-map", "0:a:0?", *suz(hedef), *vk, "-crf", "23" if bicim == "mp4" else "32", *sesk, "128k", *son, f], b["sure"], "Dönüştürülüyor")
        else:
            toplam = en_cok_mb * 8e6 * 0.95 / b["sure"]  # bit/sn, %5 pay
            sb = min(128e3, max(32e3, toplam * 0.12)) if b["ses"] else 0
            vb = toplam - sb
            if vb < 60e3:
                raise ValueError(f"{zaman(b['sure'])} uzunluğundaki video {en_cok_mb} MB içine izlenebilir kalitede sığmaz.")
            for kk, gerek in ((1080, 2.2e6), (720, 1.0e6), (480, 4e5), (360, 0)):
                if vb >= gerek:
                    hedef = min(hedef, kk)
                    break
            for deneme in range(3):
                ort = ["-i", b["yol"], "-map", "0:v:0", *suz(hedef), *vk, "-b:v", f"{vb:.0f}", "-passlogfile", Path(g) / "p"]
                ffmpeg([*ort, "-pass", "1", "-an", "-f", "null", "-"], b["sure"], "Ölçülüyor")
                ffmpeg([*ort, "-map", "0:a:0?", "-pass", "2", *sesk, f"{sb:.0f}", *son, f] if b["ses"] else [*ort, "-pass", "2", *son, f], b["sure"], "Sıkıştırılıyor")
                if f.stat().st_size <= en_cok_mb * 1e6:
                    break
                vb *= en_cok_mb * 1e6 / f.stat().st_size * 0.95
            else:
                raise RuntimeError("Dosya istenen boyutun altına indirilemedi.")
    return f"Hazır ({ck.son.stat().st_size / 1e6:.1f} MB, kısa kenar {hedef} piksel): {ck.son.name}"
