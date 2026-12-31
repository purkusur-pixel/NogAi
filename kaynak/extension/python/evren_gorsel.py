"""Görsel modeli için dosya işleri: arşiv açma, eğitim görsellerini hazırlama, küçük resim. JSON alır, JSON verir."""
import base64
import io
import json
import shutil
import sys
import zipfile
from pathlib import Path


def ac(i):
    """ComfyUI arşivini tek üst klasörünü atarak açar."""
    hedef = Path(i["hedef"])
    gecici = hedef.with_name(hedef.name + ".yeni")
    shutil.rmtree(gecici, ignore_errors=True)
    kok = gecici.resolve()
    with zipfile.ZipFile(i["zip"]) as z:
        for n in z.infolist():
            ad = n.filename.split("/", 1)[1] if "/" in n.filename else ""
            if not ad or n.is_dir():
                continue
            yol = (kok / ad).resolve()
            if kok not in yol.parents:
                raise ValueError("Arşivde güvenli olmayan dosya yolu var.")
            yol.parent.mkdir(parents=True, exist_ok=True)
            with z.open(n) as k, open(yol, "wb") as h:
                shutil.copyfileobj(k, h)
    if not (gecici / "main.py").is_file():
        raise ValueError("ComfyUI arşivi eksik indi. Yeniden deneyin.")
    shutil.rmtree(hedef, ignore_errors=True)
    gecici.rename(hedef)
    return {}


def _ac(yol):
    from PIL import Image, ImageOps
    with Image.open(yol) as r:
        r = ImageOps.exif_transpose(r)
        if r.mode in ("RGBA", "LA", "P"):
            r = r.convert("RGBA")
            zemin = Image.new("RGBA", r.size, "white")
            zemin.alpha_composite(r)
            r = zemin
        return r.convert("RGB")


def _jpeg(r, kenar, kalite=82):
    r = r.copy()
    r.thumbnail((kenar, kenar))
    b = io.BytesIO()
    r.save(b, "JPEG", quality=kalite)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def _onizle(r):
    """Sayfada gösterilecek küçük görsel; saydamlık korunur."""
    if r.mode != "RGBA":
        return _jpeg(r, 768, 88)
    r = r.copy()
    r.thumbnail((768, 768))
    b = io.BytesIO()
    r.save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def _saydam(r):
    """Düz arka planı siler, RGBA döner; arka plan düz değilse None.

    Yalnızca köşelerden ulaşılan alan silinir. Beyaz önlük gibi arka planla aynı renkteki iç alanlar kalır.
    """
    import numpy as np
    from PIL import Image
    from scipy import ndimage
    z = _zemin(r)
    if z is None:
        return None
    d = np.asarray(r).astype(float)
    fark = abs(d - z).max(2)
    et, _ = ndimage.label(fark <= 14)
    # Çizim alt kenarda kesiliyorsa alt köşeler nesnenin parçası olabilir.
    kose = [et[0, 0], et[0, -1]]
    if (fark[-1] <= 14).all() or not any(kose):
        kose += [et[-1, 0], et[-1, -1]]
    arka = np.isin(et, [k for k in kose if k])
    if not arka.any():
        return None
    a = np.where(arka, 0.0, 1.0)
    kenar = ndimage.binary_dilation(arka, np.ones((3, 3)), iterations=2) & ~arka
    a[kenar] = np.clip(fark[kenar] / 90, 0.05, 1)
    # Kenardaki arka plan rengi ayıklanır; koyu zeminde beyaz hale kalmaz.
    renk = np.where(a[..., None] > 0, (d - (1 - a[..., None]) * np.array(z)) / np.maximum(a[..., None], 0.05), 0)
    return Image.fromarray(np.dstack([np.clip(renk, 0, 255), a * 255]).round().astype("uint8"), "RGBA")


def kes(i):
    """Şablondaki bölgeleri yeniden üretmeden ayrı PNG olarak kaydeder."""
    from PIL import Image, ImageOps
    r = _ac(i["yol"])
    s = None
    if i.get("saydam"):
        with Image.open(i["yol"]) as h:
            h = ImageOps.exif_transpose(h).convert("RGBA")
        s = h if h.getchannel("A").getextrema()[0] < 250 else _saydam(r)
    out = []
    for b in i["bolgeler"]:
        p = (s or r).crop((b["x"], b["y"], min(r.width, b["x"] + b["en"]), min(r.height, b["y"] + b["boy"])))
        p.save(b["hedef"])
        out.append({"yol": b["hedef"], "en": p.width, "boy": p.height, "resim": _onizle(p)})
    return {"liste": out, "saydamOlmadi": bool(i.get("saydam")) and s is None}


def kucult(i):
    out = []
    for y in i["yollar"]:
        try:
            r = _ac(y)
            out.append({"yol": y, "en": r.width, "boy": r.height, "resim": _jpeg(r, i.get("kenar", 180))})
        except Exception as e:  # bozuk dosya bütün seçimi düşürmesin
            out.append({"yol": y, "hata": str(e)[:200]})
    return {"liste": out}


def kova(en, boy, boyut):
    """En-boy oranı korunur, alan boyut*boyut'a yakın, kenarlar 64'ün katı olur; oran 1:2 ile 2:1 arasında tutulur."""
    oran = min(2.0, max(0.5, en / boy))
    w = max(64, round(boyut * oran ** 0.5 / 64) * 64)
    h = max(64, round(boyut / oran ** 0.5 / 64) * 64)
    return w, h


def hazirla(i):
    from PIL import Image, ImageOps
    hedef = Path(i["hedef"])
    shutil.rmtree(hedef, ignore_errors=True)
    hedef.mkdir(parents=True)
    kovalar, kucuk = {}, 0
    for n, o in enumerate(i["resimler"], 1):
        r = _ac(o["yol"])
        w, h = kova(r.width, r.height, i["boyut"])
        kucuk += r.width * r.height < w * h * 0.5
        kovalar[f"{w}x{h}"] = kovalar.get(f"{w}x{h}", 0) + 1
        ImageOps.fit(r, (w, h), Image.Resampling.LANCZOS).save(hedef / f"{n:04}.png")
        (hedef / f"{n:04}.txt").write_text(o["metin"], encoding="utf-8")
    return {"kovalar": kovalar, "kucuk": kucuk}


def _zemin(r, esik=18):
    """Görselin düz arka plan rengi. Kenarlar tek renk değilse None."""
    import numpy as np
    d = np.asarray(r).astype(int)
    k = np.concatenate([d[0], d[-1], d[:, 0], d[:, -1]])
    # En sık renk alınır; nesne kenara değse de arka plan bulunur.
    kaba, say = np.unique(k // 16, axis=0, return_counts=True)
    renk = np.median(k[(k // 16 == kaba[say.argmax()]).all(1)], axis=0)
    return tuple(int(x) for x in renk) if (abs(k - renk).max(1) <= esik).mean() >= 0.6 else None


def _maske(r, zemin, esik=22):
    import numpy as np
    from scipy import ndimage
    return ndimage.binary_opening(abs(np.asarray(r).astype(int) - zemin).max(2) > esik, np.ones((2, 2)))


def _icerik(r):
    """Düz arka plan üzerindeki nesnenin kutusu (sol, üst, sağ, alt) ve arka plan rengi."""
    import numpy as np
    z = _zemin(r)
    if z is None:
        return None, None
    m = _maske(r, z)
    if not m.any():
        return None, z
    x, y = np.flatnonzero(m.any(0)), np.flatnonzero(m.any(1))
    return (int(x[0]), int(y[0]), int(x[-1]) + 1, int(y[-1]) + 1), z


def _bolge(r, b, pay=0):
    """Bölgeyi keser; pay verilirse çevresine arka plan renginde boşluk ekler."""
    from PIL import Image
    r = r.crop((b["x"], b["y"], b["x"] + b["en"], b["y"] + b["boy"]))
    if not pay:
        return r
    p = round(max(r.size) * pay)
    t = Image.new("RGB", (r.width + 2 * p, r.height + 2 * p), _zemin(r) or (255, 255, 255))
    t.paste(r, (p, p))
    return t


def bolgeler(i):
    """Şablondaki nesneleri bulur. Arka plan düz değilse liste boş döner; kullanıcı ızgarayla veya elle böler."""
    import numpy as np
    from scipy import ndimage
    r = _ac(i["yol"])
    out = {"en": r.width, "boy": r.height, "resim": _jpeg(r, 1000, 85), "liste": []}
    z = _zemin(r)
    out["duz"] = z is not None
    if z is None:
        return out
    k = min(1.0, 1400 / max(r.size))
    m = _maske(r.resize((max(1, round(r.width * k)), max(1, round(r.height * k)))) if k < 1 else r, z)
    # Nesnenin kopuk parçaları (gölge, yıldız, harf) yakınsa tek nesne sayılır.
    ara = max(1, round(max(m.shape) * 0.006))
    et, n = ndimage.label(ndimage.binary_dilation(m, np.ones((2 * ara + 1, 2 * ara + 1))))
    et[~m] = 0
    kutular = []
    for dilim in ndimage.find_objects(et, n):
        if dilim is None:
            continue
        sy, sx = dilim
        en, boy = sx.stop - sx.start, sy.stop - sy.start
        if en * boy >= m.size * 0.0004 and min(en, boy) >= 6:
            x, y = int(sx.start / k), int(sy.start / k)
            kutular.append({"x": x, "y": y, "en": min(r.width, round(sx.stop / k)) - x, "boy": min(r.height, round(sy.stop / k)) - y})
    # Başka bir nesnenin kutusunda kalan parçalar ayrı nesne değildir.
    ic = lambda a, b: a is not b and b["x"] <= a["x"] and b["y"] <= a["y"] and a["x"] + a["en"] <= b["x"] + b["en"] and a["y"] + a["boy"] <= b["y"] + b["boy"]
    kutular = [a for a in kutular if not any(ic(a, b) for b in kutular)]
    # Okuma sırası: satır satır, soldan sağa.
    satirlar = []
    for a in sorted(kutular, key=lambda a: a["y"] + a["boy"] / 2):
        orta = a["y"] + a["boy"] / 2
        s = next((s for s in satirlar if s[0]["y"] <= orta <= s[0]["y"] + s[0]["boy"]), None)
        s.append(a) if s else satirlar.append([a])
    out["liste"] = [a for s in satirlar for a in sorted(s, key=lambda a: a["x"])][:60]
    return out


def bitir(i):
    """Üretilen görseli istenen ölçüye birebir getirip kaydeder. Şablon verilirse nesne, şablondaki nesnenin yerine ve büyüklüğüne oturtulur."""
    from PIL import Image, ImageOps
    r, olcu = _ac(i["kaynak"]), (i["en"], i["boy"])
    if i.get("sablon"):
        eski, _ = _icerik(_bolge(_ac(i["sablon"]), i["bolge"]))
        yeni, z = _icerik(r)
        r = i.get("saydam") and _saydam(r) or r
        if eski and yeni:
            r = r.crop(yeni)
            k = min((eski[2] - eski[0]) / r.width, (eski[3] - eski[1]) / r.height)
            r = r.resize((max(1, round(r.width * k)), max(1, round(r.height * k))), Image.Resampling.LANCZOS)
            t = Image.new(r.mode, olcu, (0, 0, 0, 0) if r.mode == "RGBA" else z)
            t.paste(r, ((eski[0] + eski[2] - r.width) // 2, (eski[1] + eski[3] - r.height) // 2))
            r = t
    elif i.get("saydam"):
        r = _saydam(r) or r
    if r.size != olcu:
        r = ImageOps.fit(r, olcu, Image.Resampling.LANCZOS)
    r.save(i["hedef"])
    return {"resim": _onizle(r), "saydamOlmadi": bool(i.get("saydam")) and r.mode != "RGBA"}


def sayfa(i):
    """Yeni parçaları şablondaki yerlerine koyup aynı ölçüde bir sayfa oluşturur."""
    from PIL import Image
    s = _ac(i["sablon"])
    z = _zemin(s)
    t = Image.new("RGBA", s.size) if i.get("saydam") else Image.new("RGB", s.size, z) if z else s
    for p in i["parcalar"]:
        if t.mode == "RGBA":
            with Image.open(p["yol"]) as h:
                t.alpha_composite(h.convert("RGBA"), (p["x"], p["y"]))
        else:
            t.paste(_ac(p["yol"]), (p["x"], p["y"]))
    t.save(i["hedef"])
    return {"resim": _onizle(t), "en": t.width, "boy": t.height}


def girdi(i):
    """Başlangıç görselini üretim boyutuna getirir."""
    from PIL import Image, ImageOps
    r = _ac(i["yol"])
    if i.get("bolge"):
        r = _bolge(r, i["bolge"], i.get("pay", 0))
        if min(r.size) < 512 and not i.get("en"):
            k = 512 / min(r.size)
            r = r.resize((round(r.width * k), round(r.height * k)), Image.Resampling.LANCZOS)
    if i.get("en"):
        r = ImageOps.fit(r, (i["en"], i["boy"]), Image.Resampling.LANCZOS)
    else:
        r.thumbnail((i.get("kenar", 1024),) * 2, Image.Resampling.LANCZOS)
        r = r.crop((0, 0, r.width // 16 * 16, r.height // 16 * 16))
    Path(i["hedef"]).parent.mkdir(parents=True, exist_ok=True)
    r.save(i["hedef"])
    return {}


def _ust_bekle(pid):
    """Üst süreç (NogAi Studio) kapanana kadar bekler."""
    if sys.platform != "win32":
        import os
        import time
        while os.getppid() == pid:
            time.sleep(1)
        return True
    import ctypes
    from ctypes import wintypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.OpenProcess.argtypes, k.OpenProcess.restype = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD), wintypes.HANDLE
    k.WaitForSingleObject.argtypes, k.WaitForSingleObject.restype = (wintypes.HANDLE, wintypes.DWORD), wintypes.DWORD
    h = k.OpenProcess(0x00100000, False, pid)        # SYNCHRONIZE
    return bool(h) and k.WaitForSingleObject(h, 0xFFFFFFFF) == 0


def sunucu(argv):
    """ComfyUI'yi çalıştırır. NogAi Studio kapanır veya çökerse süreç de sonlanır; ekran kartı belleği dolu kalmaz.

    Bekçi standart girdiyi okumaz: Windows'ta bekleyen bir okuma, numpy ve scipy kitaplıkları yüklenirken aynı boruya
    bakan çağrıları kilitler ve ComfyUI hiç açılmaz.
    """
    import os
    import runpy
    import threading

    def izle():
        if _ust_bekle(int(argv[0])):
            os._exit(0)
    threading.Thread(target=izle, daemon=True).start()
    sys.argv = argv[1:]
    sys.path[0] = os.path.dirname(argv[1])
    runpy.run_path(argv[1], run_name="__main__")


if __name__ == "__main__" and sys.argv[1:2] == ["sunucu"]:
    sunucu(sys.argv[2:])
elif __name__ == "__main__":
    istek = json.load(sys.stdin)
    print(json.dumps({"ac": ac, "kucult": kucult, "hazirla": hazirla, "girdi": girdi, "bolgeler": bolgeler, "bitir": bitir, "kes": kes, "sayfa": sayfa}[istek["eylem"]](istek), ensure_ascii=False))
