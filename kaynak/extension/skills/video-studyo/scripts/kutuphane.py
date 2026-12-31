"""SlaytFilm'in telifsiz müzik, doğa sesi ve arka plan listesinde arama ve indirme.

Dosyalar pakette değildir; seçilen dosya Wikimedia Commons, Internet Archive veya UCSB'den iner.
"""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from cekirdek import bildir, zaman
from evren_sdk import ayar, cikti_klasoru

WM = "https://upload.wikimedia.org/wikipedia/commons/"
KAYNAK = "KAYNAKLAR.json"
TURLER = {"muzik": "music", "doga": "nature", "video": "bg", "foto": "bg"}


def _liste(tur: str) -> list:
    if tur not in TURLER:
        raise ValueError(f"tur: {', '.join(TURLER)}")
    d = json.loads((Path(__file__).resolve().parent.parent / "veri" / "kutuphane.json").read_text(encoding="utf-8"))[TURLER[tur]]
    return [x for x in d if tur in ("muzik", "doga") or x["k"] == ("v" if tur == "video" else "i")]


def _adresler(x: dict, tur: str) -> tuple[list, str]:
    if x.get("src") == "ia":
        return ["https://archive.org/download/" + urllib.parse.quote(x["f"])], "https://archive.org/details/" + x["f"].split("/")[0]
    if x.get("src") == "ucsb":
        return ["https://adp-assets.library.ucsb.edu/" + urllib.parse.quote(x["f"])], "https://adp.library.ucsb.edu" + x.get("p", "/")
    e = urllib.parse.quote(x["f"], safe="")
    asil, sayfa = f"{WM}{x['h']}/{e}", "https://commons.wikimedia.org/wiki/File:" + e
    if tur == "foto" and x.get("w", 0) > 1920:
        return [f"{WM}thumb/{x['h']}/{e}/1920px-{e}", asil], sayfa
    return [asil], sayfa


def _sade(m: str) -> str:
    m = m.replace("İ", "i").replace("I", "ı").lower()
    return m.translate(str.maketrans("çğıöşüâîû", "cgiosuaiu"))


def kutuphane(tur: str, ara: str = "", ruh: str = "", indir: str = "") -> str:
    """Telifsiz müzik, doğa sesi, arka plan videosu veya fotoğrafı bulur ve indirir."""
    liste = _liste(tur)
    if not indir:
        q = _sade(ara).split()
        out = [x for x in liste if all(k in _sade(" ".join(str(x.get(a, "")) for a in ("tr", "t", "by", "cat", "s", "c"))) for k in q)
               and (not ruh or ruh in x.get("moods", []))]
        if not out:
            turler = sorted({x.get("cat") or x.get("s") or x.get("c") for x in liste})
            return f"Sonuç yok. Türler: {', '.join(turler)}. Ruh halleri: sakin, duygusal, neseli, coskulu, dramatik."
        return f"{len(out)} sonuç" + (", ilk 15" if len(out) > 15 else "") + ":\n" + "\n".join(
            f"{x['id']} | {x.get('tr') or x.get('t')} | {x.get('by', '')} | {zaman(x['d'])[:-3] if x.get('d') else ''} | {x['l']}" for x in out[:15])
    x = next((x for x in liste if x["id"] == indir), None)
    if not x:
        raise ValueError(f"'{indir}' numaralı kayıt {tur} listesinde yok. Önce arama yapın.")
    ad = x.get("tr") or x.get("t")
    # Wikimedia indiren programdan iletişim bilgisi ister. Kullanıcı ayara yazmadıysa kendiliğinden gönderilmez.
    iletisim = str(ayar("WIKIMEDIA_ILETISIM", " ")).strip()
    kimlik = "NogAiStudio-VideoStudyo/1.3" + (f" ({iletisim})" if iletisim.isascii() and iletisim.isprintable() and iletisim else "")
    adresler, sayfa = _adresler(x, tur)
    kok = cikti_klasoru() / "kutuphane"
    kok.mkdir(exist_ok=True)
    hedef = kok / (re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", ad)[:70].strip(" .") + f"-{x['id']}{Path(x['f']).suffix.lower()}")
    if not hedef.exists():
        gecici, hata = hedef.with_name(".yarim-" + hedef.name), None
        for a in adresler:
            try:
                with urllib.request.urlopen(urllib.request.Request(a, headers={"User-Agent": kimlik}), timeout=60) as r, open(gecici, "wb") as f:
                    n, son = 0, 0
                    while v := r.read(1 << 18):
                        f.write(v)
                        n += len(v)
                        if n - son > 5e6:
                            son = n
                            bildir(f"İndiriliyor: {n / 1e6:.0f} MB")
                gecici.replace(hedef)
                break
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    raise RuntimeError(f"Site şu an programdan indirmeye izin vermiyor (429). Kullanıcı şu sayfadan tarayıcıyla indirip dosyayı çalışma "
                                       f"klasörüne koyabilir: {sayfa} . Lisans: {x['l']}, sahibi: {x.get('by', '')}. Birkaç dakika sonra yeniden denenebilir.") from None
                hata = e
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                hata = e
            finally:
                gecici.unlink(missing_ok=True)
        else:
            raise RuntimeError(f"'{ad}' indirilemedi: {hata}. Başka bir kayıt deneyin.")
    satir = f"{x.get('by', '')} – {ad} ({x['l']}, {urllib.parse.urlsplit(sayfa).netloc})"
    kj = kok / KAYNAK
    k = json.loads(kj.read_text(encoding="utf-8")) if kj.exists() else {}
    k[hedef.name] = {"satir": satir, "sayfa": sayfa, "lisans": x["l"], "atif_zorunlu": x["l"].startswith("CC BY")}
    kj.write_text(json.dumps(k, ensure_ascii=False, indent=1), encoding="utf-8")
    return f"İndirildi: kutuphane/{hedef.name}\nKaynak: {satir}" + (
        "\nBu lisans ad vermeyi zorunlu tutar; slayt_video bunu jeneriğe kendisi yazar." if x["l"].startswith("CC BY") else "")


def kaynak_satiri(yol: Path) -> str:
    """Ad verilmesi zorunlu bir kütüphane dosyasıysa jenerik satırını döndürür."""
    kj = Path(yol).parent / KAYNAK
    if not kj.exists():
        return ""
    k = json.loads(kj.read_text(encoding="utf-8")).get(Path(yol).name)
    if not k or not k.get("satir"):
        return ""
    return k["satir"] if k.get("atif_zorunlu", str(k.get("lisans", "")).upper().startswith("CC BY")) else ""
