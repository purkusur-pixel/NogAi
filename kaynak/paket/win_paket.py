"""Derlenmiş Windows klasöründen kurulum dosyasını yapar.

win_paket.py --kaynak <derle.py çıktısı> --simge <evren.ico> --cikti <klasör> [--surum <x.y.z>] [--onceki <eski derleme> ...] [--kucuk <eski derleme> ...]
--surum: çıktı adında ve kurulumda kullanılacak sürüm. Verilmezse paket/paket_yaz.py'deki sürüm kullanılır.
         İş akışı bunu hedef etiketten geçirir; böylece dosya adı etiketle her zaman aynı olur.
--onceki: içeriği değişmemiş dosyaları kurulu sürümden tanımak için (en çok 2; yalnızca 1.19.1 ve öncesi için gerekir, sonrakilerin zaman damgası içerikten gelir).
--kucuk:  verilen sürümlerin hepsinden güncelleyebilen, yalnızca değişen dosyaları taşıyan NogAiStudio-Guncelleme-<en eski>-<yeni>.exe de yapılır.
"""
import argparse, hashlib, os, re, shutil, subprocess, tempfile
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
SURUM = re.search(r'"version":"([\d.]+)"', (KOK / "paket/paket_yaz.py").read_text(encoding="utf8"))[1]


def tara(k):
    return {f.relative_to(k).as_posix(): (f.stat().st_size, int(f.stat().st_mtime) // 2 * 2, hashlib.sha256(f.read_bytes()).hexdigest()) for f in sorted(k.rglob("*")) if f.is_file()}


def damga(ozet):
    """Dosyanın zamanı içeriğinden çıkarılır (2020-2025 arası): iki derlemede aynı kalan dosya aynı zamanı alır, değişen almaz.
    makensis zamanı 2 saniyenin katına indirdiği için hep çift saniyedir."""
    return 1577836800 + int(ozet[:12], 16) % 78840000 * 2


# Program açılınca kendisi yeniden yazar; içeriği ve zamanı kurulu sürümle hiçbir zaman tutmaz.
ONBELLEK = "resources/app/node-compile-cache/"
pencere = lambda t: str(t * 10_000_000 + 116444736000000000)     # Unix zamanı -> Windows FILETIME


def derle(kaynak, liste, lisans, simge, cikti, *ek):
    subprocess.run(["makensis", "-V2", f"-DKAYNAK={kaynak}", f"-DLISTE={liste}", f"-DLISANS={lisans}", f"-DSIMGE={simge}", f"-DCIKTI={cikti}", f"-DSURUM={SURUM}", *ek, str(KOK / "paket/kurulum.nsi")], check=True)
    print(hashlib.sha256(cikti.read_bytes()).hexdigest(), cikti.stat().st_size, cikti)


def surum(k):
    return re.search(r'"version": *"([\d.]+)"', (k / "resources/app/extensions/evren-ajan/package.json").read_text(encoding="utf8"))[1]


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for x in ("kaynak", "simge", "cikti"): p.add_argument("--" + x, required=True, type=Path)
    for x in ("onceki", "kucuk"): p.add_argument("--" + x, nargs="*", default=[], type=Path)
    p.add_argument("--surum", default=None)
    a = p.parse_args(); k, a.cikti, a.simge = a.kaynak.resolve(), a.cikti.resolve(), a.simge.resolve()
    if a.surum:
        SURUM = a.surum
    assert len(a.onceki) <= 2 and surum(k) == SURUM, f"kaynak sürümü {surum(k)}, beklenen {SURUM}"
    yeni, eski = tara(k), [tara(x) for x in a.onceki]
    satir = ["BASLIK"] + ["D" + d.relative_to(k).as_posix().replace("/", "\\") for d in sorted(k.rglob("*")) if d.is_dir()]
    for ad, (boy, _, oz) in yeni.items():
        t = damga(oz); os.utime(k / ad, (t, t)); onc = []
        for e in eski:
            b, z, o = e.get(ad, (0, 0, ""))
            onc.append(pencere(z) if o == oz else " " * 18)
            # Boyutu ve zamanı aynı, içeriği farklı eski dosya "değişmemiş" sanılırdı.
            assert o == oz or not (b == boy and z in {t, *(x[ad][1] for x in eski if ad in x and x[ad][2] == oz)}), ad
        satir.append(f"{'S' if ad.startswith(ONBELLEK) else 'F'}{boy:<10}{pencere(t)}{''.join(onc):<36}" + ad.replace("/", "\\"))
    with tempfile.TemporaryDirectory(dir=a.cikti) as g:
        liste = Path(g) / "liste.txt"; liste.write_bytes(b"\xff\xfe" + "".join(s + "\r\n" for s in satir).encode("utf-16-le"))
        lisans = k / "resources/app/LICENSE.txt"
        if a.kucuk:
            tabanlar = [tara(x) for x in a.kucuk]; fark = Path(g) / "fark"
            degisen = [ad for ad, x in yeni.items() if not ad.startswith(ONBELLEK) and any(t.get(ad, ("",) * 3)[2] != x[2] for t in tabanlar)]
            for ad in degisen: (fark / ad).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(k / ad, fark / ad)
            print(len(degisen), "değişen dosya"); en = min((surum(x) for x in a.kucuk), key=lambda s: [*map(int, s.split("."))])
            derle(fark, liste, lisans, a.simge, a.cikti / f"NogAiStudio-Guncelleme-{en}-{SURUM}.exe", "-DKUCUK", f"-DADET={len(degisen)}")
        derle(k, liste, lisans, a.simge, a.cikti / f"NogAiStudio-Kurulum-{SURUM}.exe")
