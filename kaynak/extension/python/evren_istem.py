"""İstem şablonunu doldurur: bir metin ve birkaç listeden, her biri ayrı görsel olacak istemler çıkarır.

NogAi Studio, Ayarlar > Görsel modeli > Üret sayfasında kullanır (JSON alır, JSON verir). Tek başına da çalışır:
    python evren_istem.py sablon.txt "sevimli bir kedi"
"""
import itertools
import json
import re
import sys
from pathlib import Path

EN_COK = 200
AYAR = ("istem", "ad", "birleştir")
SATIR = re.compile(r"^([^\W\d_]\w*(?: \w+){0,3})\s*:\s*(.*)$")
YER = re.compile(r"\{([^{}]*)\}")


def kucuk(x):
    return " ".join(x.replace("I", "ı").replace("İ", "i").lower().split())


def oku(yol):
    ham = Path(yol).read_bytes()
    if len(ham) > 200_000:
        raise ValueError("Şablon dosyası çok büyük (en çok 200 KB).")
    if ham[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return ham.decode("utf-16")
    try:
        return ham.decode("utf-8-sig")
    except UnicodeDecodeError:
        return ham.decode("cp1254", "replace")          # eski Not Defteri kayıtları


def ayristir(metin):
    """Satırları {ad: değer} yapar. Girintili satır, üstündeki satırın devamıdır."""
    d, son = {}, None
    for n, ham in enumerate(metin.splitlines(), 1):
        s = ham.strip()
        if not s or s.startswith("#"):
            continue
        if ham[0] in " \t" and son:
            d[son] += " " + s
            continue
        m = SATIR.match(s)
        if not m:
            raise ValueError(f"{n}. satır anlaşılamadı: “{s[:60]}”. Satırlar “ad: değer” biçiminde olmalı; uzun metnin devamını boşlukla başlatın.")
        son = kucuk(m[1])
        if son in d:
            raise ValueError(f"“{son}” iki kez yazılmış ({n}. satır).")
        d[son] = m[2].strip()
    return d


def doldur(metin, konu=""):
    d, konu = ayristir(metin), " ".join(str(konu).split())
    istem, ad = d.get("istem", ""), d.get("ad", "")
    if not istem:
        raise ValueError("Şablonda “istem:” satırı yok.")
    listeler = {k: [x.strip() for x in v.split("|") if x.strip()] for k, v in d.items() if k not in AYAR}
    if "konu" in listeler:
        raise ValueError("“konu” listesi yazılamaz; {konu} yerine Üret sayfasına yazdığınız metin gelir.")
    gecen = list(dict.fromkeys(kucuk(x) for x in YER.findall(istem + ad)))
    for k in gecen:
        if k != "konu" and not listeler.get(k):
            raise ValueError(f"{{{k}}} için liste yok. Şablona “{k}: birinci | ikinci” gibi bir satır ekleyin.")
    if "konu" in gecen and not konu:
        raise ValueError("Şablonda {konu} geçiyor. “Ne çizilsin?” kutusuna konuyu yazın.")
    adlar = [k for k in listeler if k in gecen]
    if not adlar:
        raise ValueError("İstemde liste adı geçmiyor. Örnek: istem: {konu}, {renk}")
    bicim = kucuk(d.get("birleştir", "hepsi"))
    if bicim == "hepsi":
        sayi = 1
        for k in adlar:
            sayi *= len(listeler[k])
        if sayi > EN_COK:
            raise ValueError(f"Bu şablondan {sayi} istem çıkıyor; en çok {EN_COK} olabilir. Listeleri kısaltın.")
        gruplar = itertools.product(*(listeler[k] for k in adlar))
    elif bicim in ("sırayla", "sirayla"):
        if len({len(listeler[k]) for k in adlar}) > 1:
            raise ValueError("“birleştir: sırayla” için listeler eşit uzunlukta olmalı: " + ", ".join(f"{k} {len(listeler[k])}" for k in adlar))
        gruplar = zip(*(listeler[k] for k in adlar))
    else:
        raise ValueError("“birleştir” satırı “hepsi” veya “sırayla” olmalı.")
    out = []
    for g in gruplar:
        yer = {**dict(zip(adlar, g)), "konu": konu}
        koy = lambda t: " ".join(YER.sub(lambda m: yer[kucuk(m[1])], t).split())
        out.append({"ad": (koy(ad) if ad else ", ".join(g))[:60], "istem": koy(istem)})
    if len(out) > EN_COK:
        raise ValueError(f"En çok {EN_COK} istem olabilir.")
    return out


if __name__ == "__main__":
    try:
        if len(sys.argv) > 1:
            for n, x in enumerate(doldur(oku(sys.argv[1]), " ".join(sys.argv[2:])), 1):
                print(f"{n}. [{x['ad']}] {x['istem']}")
        else:
            i = json.load(sys.stdin)
            print(json.dumps({"liste": doldur(oku(i["yol"]), i.get("konu", ""))}, ensure_ascii=False))
    except (ValueError, OSError) as e:
        sys.exit(f"Şablon okunamadı: {e}" if isinstance(e, OSError) else str(e))
