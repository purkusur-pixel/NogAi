"""Birden çok dosya ve tabloyu birlikte tanır, aralarındaki bağlantıları bulur, salt okunur SQL çalıştırır.

Dosyalar geçici klasördeki bir SQLite önbelleğine alınır; asıl dosyalara hiçbir zaman yazılmaz.
"""
from __future__ import annotations

import datetime as dt
import difflib
import hashlib
import json
import os
import re
import sqlite3
import statistics
import sys
import tempfile
import time
from collections import Counter
from itertools import combinations
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evren_sdk import calisma_klasoru, cikti_klasoru, cikti_yolu, girdi_yolu, turbo
import sunucu
from veri_oku import hepsi, md

SURUM = 2
SQLITE = {".db", ".sqlite", ".sqlite3", ".db3"}
UZANTI = {".csv", ".tsv", ".xlsx", ".xlsm", ".xls", ".sav", ".zsav", ".por", ".dta", ".sas7bdat"} | SQLITE
EN_COK_DOSYA, EN_COK_TABLO, ORNEK, ANAHTAR_TAVAN = 40, 80, 200_000, 1_000_000
SUNUCU_TABLO, SUNUCU_ORNEK, SUNUCU_YAS = 50, 20_000, 3600
METIN_TAVAN = 8200
EK = "__anahtar"
TIRNAK = lambda a: '"' + str(a).replace('"', '""') + '"'

# ------------------------------------------------------------------ adlar ve değerler
TR = str.maketrans("İIıŞşĞğÜüÖöÇçÂâÎîÛû", "iiissgguuooccaaiiuu")
KIMLIK = {"id", "no", "nosu", "kod", "kodu", "numara", "numarasi", "num", "number", "ref", "key", "fk", "pk", "code", "kimlik", "kimligi", "uid", "guid", "uuid"}
BOYUT = {"yil", "ay", "hafta", "gun", "donem", "yariyil", "tarih", "year", "month", "week", "date", "il", "ilce", "plaka", "ulke", "sehir", "sinif", "sube", "bolum", "fakulte", "birim"}
GENEL = {"ad", "adi", "isim", "name", "title", "baslik", "aciklama", "description", "durum", "status", "tur", "tip", "type", "sira", "not", "deger", "value", "miktar", "adet", "tutar", "toplam", "fiyat", "puan"}
UST = {"ust", "parent", "amir", "yonetici", "bagli", "ana", "manager"}
KISISEL = {"tc", "tckn", "telefon", "tel", "gsm", "cep", "eposta", "email", "mail", "iban", "sifre", "parola", "password", "adres", "soyad", "soyadi", "adsoyad", "phone", "address", "surname"}


def sade(s: str) -> str:
    return str(s).translate(TR).lower()


def parcala(s: str) -> list[str]:
    s = re.sub(r"([a-zçğıöşü0-9])([A-ZÇĞİÖŞÜ])", r"\1 \2", str(s))
    out = []
    for p in re.findall(r"[a-z0-9]+", sade(s)):
        m = re.fullmatch(r"([a-z]{4,}?)(id|no|kod|kodu|numarasi|numara)", p)
        out += [m[1], m[2]] if m and p not in KIMLIK else [p]
    return out


def _govde(p: str) -> str:
    for ek in ("lari", "leri", "lar", "ler"):
        if p.endswith(ek) and len(p) > len(ek) + 2:
            p = p[:-len(ek)]
            break
    for ek in ("si", "su", "i", "u", "s"):
        if p.endswith(ek) and len(p) > len(ek) + 2:
            return p[:-len(ek)]
    return p


kokler = lambda ad: frozenset(_govde(p) for p in parcala(ad) if p not in KIMLIK)
_BOYUT, _GENEL, _UST = ({_govde(x) for x in k} for k in (BOYUT, GENEL, UST))


def anahtar(x):
    """Aynı kaydı gösteren farklı yazımları birleştirir: ' a12 ' = 'A12', '007' = 7 = 7.0."""
    if x is None:
        return None
    if isinstance(x, float):
        x = int(x) if x == x and abs(x) < 2 ** 53 and x == int(x) else x
    if isinstance(x, bytes):
        return x.hex()
    s = re.sub(r"\s+", " ", sade(x)).strip()
    if re.fullmatch(r"\d+(\.0+)?", s):
        s = s.split(".")[0].lstrip("0") or "0"
    return s or None


def _tc(s: str) -> bool:
    if not re.fullmatch(r"[1-9]\d{10}", s):
        return False
    h = [int(c) for c in s]
    return (sum(h[0:9:2]) * 7 - sum(h[1:8:2])) % 10 == h[9] and sum(h[:10]) % 10 == h[10]


def kisisel_mi(ad: str, degerler: list) -> bool:
    if set(parcala(ad)) & KISISEL:
        return True
    d = [str(x).strip() for x in degerler[:200]]
    return bool(d) and sum(_tc(x) or bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.\w+|(\+?90|0)?\s?\(?5\d\d\)?[\s-]?\d{3}[\s-]?\d\d[\s-]?\d\d", x)) for x in d) >= len(d) / 2


# ------------------------------------------------------------------ kaynaklar ve bağlam
def _baglam_yolu() -> Path:
    return calisma_klasoru() / ".evren" / "veri-baglami.json"


def baglam_oku() -> dict:
    try:
        b = json.loads(_baglam_yolu().read_text(encoding="utf-8"))
        return b if isinstance(b, dict) else {}
    except (OSError, ValueError):
        return {}


def baglam_yaz(**k) -> dict:
    b = {**baglam_oku(), **{a: d for a, d in k.items() if d is not None}}
    f = _baglam_yolu()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(b, ensure_ascii=False, indent=1), encoding="utf-8")
    return b


def _goreli(f: Path) -> str:
    try:
        return str(f.relative_to(calisma_klasoru().resolve()))
    except ValueError:
        return str(f)


def _klasor(kok: Path) -> list[Path]:
    """Klasörde ve iki düzey altında veri dosyaları; uygulamanın kendi çıktıları alınmaz."""
    kok, cikti, out = kok.resolve(), cikti_klasoru().resolve(), []
    for d, alt, ad in os.walk(kok):
        p = Path(d)
        alt[:] = sorted(a for a in alt if not re.match(r"^[.~]|^(node_modules|__pycache__|venv)$", a) and (p / a).resolve() != cikti) if len(p.relative_to(kok).parts) < 2 else []
        out += [p / a for a in sorted(ad) if not a.startswith((".", "~")) and Path(a).suffix.lower() in UZANTI]
    return out


def kaynak_bul(kaynaklar=None, sakli=True) -> list[Path]:
    k = [kaynaklar] if isinstance(kaynaklar, str) else list(kaynaklar or [])
    sunucu.sunucu_mu(k)
    if not k and sakli:
        k = [x for x in baglam_oku().get("kaynaklar") or [] if (calisma_klasoru() / x).exists()]
    l: list[Path] = []
    for x in k or ["."]:
        f = girdi_yolu(x)
        l += _klasor(f) if f.is_dir() else [f]
    l = sorted({f.resolve() for f in l}, key=str)
    if not l:
        raise ValueError("Klasörde veri dosyası yok. CSV, Excel, SPSS, Stata, SAS veya SQLite dosyası ekleyin ya da dosya yolunu yazın.")
    if len(l) > EN_COK_DOSYA:
        raise ValueError(f"{len(l)} veri dosyası bulundu, bir seferde en çok {EN_COK_DOSYA} dosya incelenir. kaynaklar alanına gerekenleri yazın.")
    return l


# ------------------------------------------------------------------ önbellek
def _iz(l: list[Path]) -> str:
    h = hashlib.sha256(str(SURUM).encode())
    for f in l:
        for g in (f, Path(str(f) + "-wal")):
            if g.exists():
                s = g.stat()
                h.update(f"{g}|{s.st_mtime_ns}|{s.st_size}\n".encode())
    return h.hexdigest()[:24]


def _tablo_adi(ham: str, var: set) -> str:
    a = "_".join(re.findall(r"[a-z0-9]+", sade(re.sub(r"([a-zçğıöşü0-9])([A-ZÇĞİÖŞÜ])", r"\1 \2", ham))))[:50] or "tablo"
    a = "t_" + a if a[0].isdigit() else a
    ad, i = a, 2
    while ad in var:
        ad, i = f"{a}_{i}", i + 1
    var.add(ad)
    return ad


TARIH = re.compile(r"\d{1,2}[./-]\d{1,2}[./-]\d{4}( \d{1,2}:\d\d(:\d\d)?)?")


def _tarih_cevir(s: pd.Series):
    """Metin olarak duran 31.12.2024 tarihlerini sıralanabilir 2024-12-31 yapar. (seri, not) döner."""
    v = s.dropna().astype(str).str.strip()
    if not len(v) or not v.str.fullmatch(TARIH.pattern).all():
        return None
    n = v.str.replace(r"[./-]", "-", n=2, regex=True)
    for sira, notu in (("%d-%m-%Y", ""), ("%m-%d-%Y", "ay/gün/yıl olarak okundu")):
        for saat in ("", " %H:%M", " %H:%M:%S"):
            t = pd.to_datetime(n, format=sira + saat, errors="coerce")
            if t.notna().all():
                return t.dt.strftime("%Y-%m-%d" + (" %H:%M:%S" if saat else "")).reindex(s.index), notu
    return None


def _sql_hazir(d: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """pandas türlerini SQLite'ın doğru saklayacağı türlere çevirir."""
    out, notlar, var = {}, {}, set()
    for i, c in enumerate(d.columns):
        s, ad, k = d.iloc[:, i], str(c).strip() or f"sutun_{i + 1}", 2
        taban = ad
        while ad.lower() in var:      # SQLite sütun adında büyük/küçük harf ayırmaz
            ad, k = f"{taban}_{k}", k + 1
        var.add(ad.lower())
        if pd.api.types.is_bool_dtype(s):
            s = s.astype("Int64")
        elif pd.api.types.is_datetime64_any_dtype(s):
            v = s.dropna()
            s = s.dt.strftime("%Y-%m-%d" if len(v) and (v == v.dt.normalize()).all() else "%Y-%m-%d %H:%M:%S")
        elif pd.api.types.is_float_dtype(s):
            v = s.dropna()
            if len(v) and (v.abs() < 2 ** 53).all() and (v == v.round()).all():
                s = s.astype("Int64")
        elif not pd.api.types.is_numeric_dtype(s):
            t = _tarih_cevir(s)
            if t:
                s, notlar[ad] = t[0], t[1]
            else:
                s = s.astype(object).where(s.notna(), None).map(lambda x: x if x is None or isinstance(x, (int, float, str)) else x.isoformat(sep=" ") if isinstance(x, dt.datetime) else str(x))
        out[ad] = s.astype(object).where(s.notna(), None)
    return pd.DataFrame(out, index=d.index), notlar


def _onbellek_klasoru() -> Path:
    p = Path(tempfile.gettempdir()) / "evren-veri"
    p.mkdir(mode=0o700, exist_ok=True)
    for f in p.iterdir():
        try:
            if time.time() - f.stat().st_mtime > 2 * 86400:
                f.unlink()
        except OSError:
            pass
    return p


def _ekle(b: sqlite3.Connection, f: Path, ad: str):
    b.execute(f"attach database ? as {ad}", (f.resolve().as_uri() + "?mode=ro",))


def _tablo_yaz(b: sqlite3.Connection, ad: str, d: pd.DataFrame):
    b.execute(f"create table {TIRNAK(ad)} ({', '.join(TIRNAK(c) for c in d.columns)})")
    b.executemany(f"insert into {TIRNAK(ad)} values ({','.join('?' * len(d.columns))})", d.itertuples(index=False, name=None))


def _kur(l: list[Path], hedef: Path) -> dict:
    gecici = hedef.with_name(f"{hedef.stem}-{os.getpid()}.tmp")
    gecici.unlink(missing_ok=True)
    b = sqlite3.connect(gecici.as_uri(), uri=True)
    b.create_function("anahtar", 1, anahtar, deterministic=True)
    tablolar, uyari, var, bagli, tanimli = {}, [], set(), [], []
    try:
        os.chmod(gecici, 0o600)
        for f in l:
            g = _goreli(f)
            try:
                if f.suffix.lower() in SQLITE:
                    takma = f"k{len(bagli)}"
                    tasi = len(bagli) >= 8
                    _ekle(b, f, takma)
                    es = {}
                    for (t,) in b.execute(f"select name from {takma}.sqlite_master where type in ('table','view') and name not like 'sqlite_%' order by type, name").fetchall():
                        es[t] = ad = _tablo_adi(t, var)
                        kaynak = f"{takma}.{TIRNAK(t)}"
                        if tasi:
                            b.execute(f"create table {TIRNAK(ad)} as select * from {kaynak}")
                        tablolar[ad] = {"dosya": g, "tablo": t, "yer": None if tasi else [len(bagli), t]}
                    for t, ad in es.items():
                        for r in b.execute(f"pragma {takma}.foreign_key_list({TIRNAK(t)})").fetchall():
                            if r[2] in es:
                                pk = r[4] or next((c[1] for c in b.execute(f"pragma {takma}.table_info({TIRNAK(r[2])})") if c[5] == 1), None)
                                if pk:
                                    tanimli.append((ad, r[3], es[r[2]], pk))
                    if tasi:
                        b.commit()
                        b.execute(f"detach database {takma}")
                    else:
                        bagli.append(str(f))
                    continue
                parca = hepsi(str(f))
            except Exception as e:  # bozuk tek dosya bütün incelemeyi durdurmasın
                m = "dosya boş" if isinstance(e, pd.errors.EmptyDataError) else "dosya bozuk veya uzantısı içeriğine uymuyor" if re.search(r"not a database|file format cannot be determined|not a zip file", str(e)) else str(e)[:200]
                uyari.append(f"{g} okunamadı: {m}.")
                continue
            for t, d in parca.items():
                if not len(d.columns) or not len(d):
                    uyari.append(f"{g}{f' / {t}' if t else ''} boş, atlandı.")
                    continue
                ad = _tablo_adi(t if t and len(parca) > 1 and not re.fullmatch(r"(sheet|sayfa|tablo)\s*\d+", t, re.I) else f.stem + (f" {t}" if len(parca) > 1 else ""), var)
                d, notlar = _sql_hazir(d)
                _tablo_yaz(b, ad, d)
                tablolar[ad] = {"dosya": g, "tablo": t, "yer": None}
                uyari += [f"{ad}.{c}: tarihler {n}." for c, n in notlar.items() if n]
        if not tablolar:
            raise ValueError("Okunabilen tablo bulunamadı. " + " ".join(uyari))
        if len(tablolar) > EN_COK_TABLO:
            raise ValueError(f"{len(tablolar)} tablo var; bir seferde en çok {EN_COK_TABLO} tablo incelenir. kaynaklar alanıyla daraltın.")
        bilgi = _cozumle(b, tablolar, uyari, tanimli)
    except BaseException:
        b.close()
        gecici.unlink(missing_ok=True)
        raise
    b.close()
    return _bitir(gecici, hedef, {**bilgi, "bagli": bagli})


def _bitir(gecici: Path, hedef: Path, bilgi: dict) -> dict:
    os.replace(gecici, hedef)
    hedef.with_suffix(".json").write_text(json.dumps(bilgi, ensure_ascii=False, default=str), encoding="utf-8")
    return bilgi


def _cozumle(b, tablolar: dict, uyari: list, tanimli: list, uzak=None) -> dict:
    """Profil ve bağlantılar. uzak: tabloların yalnızca örneği okunduysa sunucu denetimi."""
    b.commit()
    y = lambda t: f"k{tablolar[t]['yer'][0]}.{TIRNAK(tablolar[t]['yer'][1])}" if tablolar[t]["yer"] else f"main.{TIRNAK(t)}"
    profil = _profiller(b, tablolar, y)
    iliskiler, ayni, u2 = _iliskiler(b, tablolar, profil, y, tanimli, uzak)
    uyari += u2
    for r in [] if uzak else iliskiler:      # yazımı farklı anahtarlar için hızlı eşleşen yardımcı sütun
        if r["donusum"]:
            for t, c in [(r["sol"], c) for c in r["sol_sutun"]] + [(r["sag"], c) for c in r["sag_sutun"]]:
                if tablolar[t]["yer"]:
                    kaynak, tablolar[t]["yer"] = y(t), None
                    b.execute(f"create table main.{TIRNAK(t)} as select * from {kaynak}")
                if c + EK not in [x[1] for x in b.execute(f"pragma main.table_info({TIRNAK(t)})")]:
                    b.execute(f"alter table main.{TIRNAK(t)} add column {TIRNAK(c + EK)}")
                    b.execute(f"update main.{TIRNAK(t)} set {TIRNAK(c + EK)} = anahtar({TIRNAK(c)})")
                    b.execute(f"create index main.{TIRNAK('i_' + t + c)} on {TIRNAK(t)} ({TIRNAK(c + EK)})")
    b.commit()
    return {"tablolar": tablolar, "profil": profil, "iliskiler": iliskiler, "ayni_yapi": ayni, "uyarilar": uyari}


# ------------------------------------------------------------------ veritabanı sunucusu
class _Uzak:
    """Örneklenen tablolarda tekillik ve eşleşmeyi sunucunun kendisine sorar."""

    def __init__(self, s, yapi, ref, tablolar):
        self.s, self.yapi, self.ref, self.tablolar = s, yapi, ref, tablolar

    def tekil(self, t, c) -> bool:
        return c in self.yapi["tablolar"][tuple(self.tablolar[t]["kimlik"])]["tekil"]

    def kapsam(self, degerler, t, c) -> float | None:
        try:
            v = list(degerler)[:300]
            return self.s.eslesen(self.ref[t], c, v) / len(v)
        except Exception:
            return None


def _kur_sunucu(ad: str, k: dict, istenen: list, hedef: Path) -> dict:
    s = sunucu.Sunucu(k)
    gecici = hedef.with_name(f"{hedef.stem}-{os.getpid()}.tmp")
    gecici.unlink(missing_ok=True)
    b = sqlite3.connect(gecici.as_uri(), uri=True)
    b.create_function("anahtar", 1, anahtar, deterministic=True)
    try:
        os.chmod(gecici, 0o600)
        yapi, uyari = s.yapi(), []
        T = yapi["tablolar"]
        if not T:
            raise ValueError("Bu veritabanında okuyabildiğiniz tablo yok. Veritabanı adını ve hesabın yetkisini denetleyin.")
        gorunen = lambda x: x[1] if x[0] == s.sema else f"{x[0]}.{x[1]}"
        derece = Counter(u for f in yapi["fk"] for u in (f[0], f[2]))
        if istenen:
            sec = []
            for i in istenen:
                e = [x for x in T if sade(i.replace('"', "").replace("[", "").replace("]", "")) in (sade(gorunen(x)), sade(".".join(x)))] or [x for x in T if sade(i) == sade(x[1])]
                if not e:
                    raise ValueError(f"'{i}' tablosu yok. Yakın adlar: {', '.join(difflib.get_close_matches(i, map(gorunen, T), 8, 0.3)) or ', '.join(list(map(gorunen, T))[:20])}")
                sec += e[:1]
            sec = list(dict.fromkeys(sec))
        else:
            sec = [x for x in T if not T[x]["gorunum"] and T[x]["satir"] != 0 and not re.search(r"^(__|sysdiagrams$|spt_)", x[1])]
            sec.sort(key=lambda x: (-derece[x], -(T[x]["satir"] or 0), gorunen(x)))
            sec = sec[:SUNUCU_TABLO] or list(T)[:SUNUCU_TABLO]
        if len(sec) > SUNUCU_TABLO:
            raise ValueError(f"Bir seferde en çok {SUNUCU_TABLO} tablo incelenir.")
        tablolar, ref, var = {}, {}, set()
        for x in sec:
            g = gorunen(x)
            print(f"{g} okunuyor…", file=sys.stderr)
            kaynak = ".".join(TIRNAK(p) for p in x if p)
            try:
                sut = T[x]["sutunlar"][:250]
                l = s.ornek(kaynak, sut, SUNUCU_ORNEK)
                n = len(l) if len(l) < SUNUCU_ORNEK else T[x]["satir"] if s.tur == "mssql" and T[x]["satir"] else T[x]["satir"] if (T[x]["satir"] or 0) > 5_000_000 else s.say(kaynak)
            except Exception as e:
                uyari.append(f"{g} okunamadı: {str(e)[:160]}")
                continue
            kol, say = [], set()
            for c, _, _ in sut:      # SQLite sütun adında büyük/küçük harf ayırmaz
                kol.append(c if c.lower() not in say else c + "_2")
                say.add(c.lower())
            b.execute(f"create table {TIRNAK(g)} ({', '.join(map(TIRNAK, kol))})")
            b.executemany(f"insert into {TIRNAK(g)} values ({','.join('?' * len(kol))})", l)
            tablolar[g] = {"dosya": sunucu.ON_EK + ad, "tablo": "", "yer": None, "kimlik": list(x), "ref": TIRNAK(x[1]) if x[0] == s.sema else kaynak, "toplam": n}
            ref[g] = kaynak
        if not tablolar:
            raise ValueError("Hiçbir tablo okunamadı. " + " ".join(uyari[:3]))
        icinde = lambda f: gorunen(f[0]) in tablolar and gorunen(f[2]) in tablolar
        tanimli = [(gorunen(f[0]), f[1] if len(f[1]) > 1 else f[1][0], gorunen(f[2]), f[3] if len(f[3]) > 1 else f[3][0]) for f in yapi["fk"] if icinde(f)]
        bilgi = _cozumle(b, tablolar, uyari, tanimli, _Uzak(s, yapi, ref, tablolar))
        kalan = [gorunen(x) + (" (görünüm)" if T[x]["gorunum"] else " (boş)" if T[x]["satir"] == 0 else "") for x in T if gorunen(x) not in tablolar]
        bilgi |= {"bagli": [], "sunucu": {"ad": ad, "tur": s.tur, "veritabani": k.get("veritabani", "")}, "kalan": kalan}
        if s.yazabilir():
            bilgi["uyarilar"].append("Bu hesap veritabanına yazabiliyor. NogAi yalnızca okur; yine de yalnızca okuma yetkili bir hesap daha güvenlidir.")
    except BaseException as e:
        b.close()
        gecici.unlink(missing_ok=True)
        if isinstance(e, Exception) and not isinstance(e, ValueError):
            raise sunucu._hata(e, k) from None
        raise
    finally:
        s.kapat()
    b.close()
    return _bitir(gecici, hedef, bilgi)


def _ac_sunucu(ad: str, istenen: list | None = None, yas: int = SUNUCU_YAS) -> tuple[dict, dict]:
    """(bağlantı bilgisi, tanıma sonucu). Tanıma kısa süre saklanır; sorgular her zaman canlı veride çalışır."""
    l = sunucu.baglantilar()
    g = next((a for a in l if sade(a) == sade(ad)), None) or (next(iter(l)) if not ad and len(l) == 1 else None)
    if g is None:
        raise ValueError((f"'{ad}' adlı kayıtlı sunucu yok. " if ad else "") + (f"Kayıtlı olanlar: {', '.join(l)}. " if l else "") + sunucu.YOL)
    k = l[g]
    if not k.get("veritabani"):
        raise ValueError(f"'{g}' bağlantısında veritabanı seçilmemiş. " + sunucu.YOL)
    c = baglam_oku()
    if istenen is None:
        istenen = c.get("tablolar") or [] if (c.get("kaynaklar") or []) == [sunucu.ON_EK + g] else []
    iz = hashlib.sha256(json.dumps([SURUM, "sunucu", {a: d for a, d in k.items() if a != "parola"}, sorted(istenen)], sort_keys=True).encode()).hexdigest()[:24]
    f = _onbellek_klasoru() / f"{iz}.sqlite"
    try:
        if f.exists() and time.time() - f.stat().st_mtime < yas:
            return k, json.loads(f.with_suffix(".json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    return k, _kur_sunucu(g, k, istenen, f)


def _sunucu_adi(kaynaklar) -> str | None:
    """Kaynak sunucuysa adı, değilse None. Boş kaynakta en son incelenene bakar."""
    k = kaynaklar or baglam_oku().get("kaynaklar")
    return sunucu.sunucu_mu(k) if k and any(str(x).lower().startswith(sunucu.ON_EK) for x in ([k] if isinstance(k, str) else k)) else None


def ac(kaynaklar=None, sakli=True) -> tuple[sqlite3.Connection, dict, list[Path]]:
    """Bütün tablolar tek bağlantıda, görünüm olarak. Bağlantı yalnızca okur."""
    l = kaynak_bul(kaynaklar, sakli)
    f = _onbellek_klasoru() / f"{_iz(l)}.sqlite"
    try:
        bilgi = json.loads(f.with_suffix(".json").read_text(encoding="utf-8")) if f.exists() else None
    except (OSError, ValueError):
        bilgi = None
    if bilgi is None:
        print("Veri dosyaları okunuyor ve bağlantılar aranıyor…", file=sys.stderr)
        bilgi = _kur(l, f)
    b = sqlite3.connect(":memory:", uri=True)
    _ekle(b, f, "o")
    for i, x in enumerate(bilgi["bagli"]):
        _ekle(b, Path(x), f"k{i}")
    for t, x in bilgi["tablolar"].items():
        b.execute(f"create temp view {TIRNAK(t)} as select * from " + (f"k{x['yer'][0]}.{TIRNAK(x['yer'][1])}" if x["yer"] else f"o.{TIRNAK(t)}"))
    return b, bilgi, l


# ------------------------------------------------------------------ profil
def _tur(v: list) -> str:
    if not v:
        return "boş"
    if all(isinstance(x, (int, float)) for x in v):
        return "tam sayı" if all(isinstance(x, int) or x == int(x) for x in v if x == x and abs(x) != float("inf")) else "ondalık"
    s = [str(x).strip() for x in v[:5000]]
    if all(re.fullmatch(r"\d{4}-\d\d-\d\d([ T]\d\d:\d\d(:\d\d(\.\d+)?)?)?", x) for x in s):
        return "tarih"
    if sum(bool(re.fullmatch(r"[%₺$€]?\s*-?\d[\d.,]*\s*(%|tl|₺|\$|€|usd|eur)?", x, re.I)) for x in s) >= 0.9 * len(s):
        return "metin (sayı gibi)"
    return "metin"


def _profiller(b, tablolar, y) -> dict:
    out = {}
    for t in tablolar:
        n = tablolar[t].get("toplam")
        n = b.execute(f"select count(*) from {y(t)}").fetchone()[0] if n is None else n
        im = b.execute(f"select * from {y(t)} limit {ORNEK}")
        ad, satir = [x[0] for x in im.description], im.fetchall()
        sut = []
        for i, c in enumerate(ad):
            v = [r[i] for r in satir if r[i] is not None and r[i] != ""]
            say, tur = Counter(v), _tur(v)
            gizli = kisisel_mi(c, v)
            s = {"ad": c, "tur": tur, "eksik": len(satir) - len(v), "farkli": len(say), "gizli": gizli}
            if gizli or not v:
                s["ozet"] = "kişisel veri olabilir, örnek gösterilmiyor" if gizli else ""
            elif tur in ("tam sayı", "ondalık") and len(say) > 8:
                s["ozet"] = f"{min(v):g} – {max(v):g}, ort. {statistics.fmean(v):.4g}" if tur == "ondalık" else f"{min(v)} – {max(v)}"
            elif tur == "tarih":
                s["ozet"] = f"{min(v)} – {max(v)}"
            else:
                s["ozet"] = ", ".join(str(k)[:28] + (f" ({m})" if m > 1 else "") for k, m in say.most_common(6 if len(say) <= 12 else 3))
            sut.append(s)
        out[t] = {"satir": n, "orneklendi": len(satir) if n > len(satir) else 0, "sutunlar": sut, "yinelenen": len(satir) - len(set(satir)),
                  "ornek": [["•••" if s["gizli"] else x if not isinstance(x, bytes) else "(ikili)" for x, s in zip(r, sut)] for r in satir[:3]]}
    return out


# ------------------------------------------------------------------ bağlantı bulma
def ad_benzer(t1: str, c1: str, t2: str, c2: str) -> float:
    """t1.c1, t2.c2 anahtarını gösteriyor olabilir mi? 0..1"""
    a, p = kokler(c1), kokler(c2)
    if a and a == p:
        return 0.3 if a <= _GENEL else 1.0
    if a and not p:                       # musteri_id -> musteriler.id
        t = kokler(t2)
        return 1.0 if a == t else 0.9 if a & t and (a <= t or t <= a) else 0
    if a & p - _GENEL:
        return 0.7 if a <= p or p <= a else 0.4
    return 0


def _anahtar_adayi(s: dict, satir: int) -> bool:
    return s["farkli"] >= 2 and s["tur"] in ("tam sayı", "tarih", "metin", "metin (sayı gibi)")


def _belirgin(k: set) -> bool:
    """Değerler rastlantıyla çakışmayacak kadar özgün mü (öğrenci no, ürün kodu, ad)?"""
    o = list(k)[:500]
    return len(k) >= 5 and statistics.fmean(len(str(x)) for x in o) >= 4.5 and not all(re.fullmatch(r"\d{4}(-\d\d-\d\d)?", str(x)) for x in o)


def _iliskiler(b, tablolar, profil, y, tanimli, uzak=None):
    A, uyari = {}, []
    for t, p in profil.items():
        for s in p["sutunlar"]:
            if not _anahtar_adayi(s, p["satir"]):
                continue
            c = s["ad"]
            r = b.execute(f"select {TIRNAK(c)}, count(*) from {y(t)} where {TIRNAK(c)} is not null and {TIRNAK(c)} <> '' group by 1 limit {ANAHTAR_TAVAN}").fetchall()
            if not r or statistics.fmean(len(str(x)) for x, _ in r[:300]) > 60:
                continue
            say = Counter()
            for x, m in r:
                k = anahtar(x)
                if k is not None:
                    say[k] += m
            dolu = sum(say.values())
            A[t, c] = {"say": say, "ham": {x for x, _ in r}, "tekil": len(say) == dolu, "teklik": len(say) / max(1, dolu), "dolu": dolu, "tur": s["tur"], "kim": bool(set(parcala(c)) & KIMLIK) or bool(kokler(c) and kokler(c) <= _BOYUT), "belirgin": _belirgin(set(say))}
    yapi = {}
    for t, p in profil.items():
        yapi.setdefault(tuple(sorted(sade(s["ad"]) for s in p["sutunlar"])), []).append(t)
    ayni = [g for g in yapi.values() if len(g) > 1]
    es = {t: i for i, g in enumerate(ayni) for t in g}
    tan, birlesik_tan = {x for x in tanimli if isinstance(x[1], str)}, [x for x in tanimli if not isinstance(x[1], str)]
    yarim = {t for t, p in profil.items() if uzak and p["orneklendi"]}      # yalnızca ilk satırları okunan tablolar

    def olc(c, p):
        a, q = A[c], A[p]
        ort = a["say"].keys() & q["say"].keys()
        kap, bos = len(ort) / len(a["say"]), sum(m for k, m in a["say"].items() if k not in q["say"])
        if uzak and p[0] in yarim and kap < 1:
            u = uzak.kapsam(a["ham"], *p)
            kap, bos = (kap, 0) if u is None else (min(1, u), round((1 - min(1, u)) * a["dolu"]))
        return {"kapsam": kap, "karsiliksiz": bos}

    def kayit(c, p, m, ad, guven):
        a, q = A[c], A[p]
        return {"sol": c[0], "sol_sutun": [c[1]], "sag": p[0], "sag_sutun": [p[1]], "tur": "bir-bir" if a["tekil"] and q["tekil"] and (c[0] not in yarim or uzak.tekil(*c)) else "çok-bir", "guven": guven, "ad": ad, "kapsam": round(m["kapsam"], 4), "karsiliksiz": m["karsiliksiz"], "satir": a["dolu"],
                "yinelenen": sum(q["say"].values()) - len(q["say"]), "donusum": False if uzak and (p[0] in yarim or uzak.s.tur != "postgres" and a["tur"] == q["tur"]) else ham_fark(a, q), "ornek": c[0] in yarim, "sag_fazla": sum(1 for k in q["say"] if k not in a["say"]) if a["tekil"] and q["tekil"] and not {c[0], p[0]} & yarim else 0}
    aday = []
    for c, a in A.items():
        for p, q in A.items():
            if c == p or q["teklik"] < 0.95 or (q["tur"] == "tarih") != (a["tur"] == "tarih"):
                continue
            if p[0] in yarim and not uzak.tekil(*p):      # örnekte tekil görünmesi yetmez
                continue
            if (c[0], c[1], p[0], p[1]) in tan:
                aday.append(kayit(c, p, olc(c, p), 1.0, "tanımlı"))
                continue
            if es.get(c[0], -1) == es.get(p[0], -2):      # aynı yapıdaki dosyalar bağlanmaz, alt alta eklenir
                continue
            if c[0] == p[0]:
                if not (_UST & kokler(c[1])) or not q["kim"] or not q["tekil"]:
                    continue
                ad = 0.9
            else:
                ad = ad_benzer(*c, *p)
            ayni_ad = ad == 1 and q["tekil"] and a["say"].keys() <= q["say"].keys()      # iki tabloda da "ogrenci" gibi
            # "danisman" > "hoca_id" gibi adı tutmayan ama değerleri bütünüyle anahtarın içinde kalan numaralar
            sayi = q["kim"] and q["tekil"] and not a["kim"] and {a["tur"], q["tur"]} == {"tam sayı"} and len(a["say"]) >= max(5, len(q["say"]) / 2) and all(isinstance(x, int) or str(x).isdigit() for x in q["say"]) and min(int(x) for x in q["say"]) >= 100 and a["say"].keys() <= q["say"].keys()
            if sayi and ad < 0.6:
                aday.append(kayit(c, p, olc(c, p), ad, "orta"))
                continue
            anahtarimsi = a["kim"] or q["kim"] or (a["belirgin"] and q["belirgin"]) or ayni_ad
            if ad < 0.6 and not (a["belirgin"] and q["belirgin"]) or not anahtarimsi and a["tur"] == "tam sayı":
                continue
            if ad < 0.9 and a["say"].keys().isdisjoint(q["say"]):
                continue
            m = olc(c, p)
            if not q["tekil"] and ad < 0.9:
                continue
            if ad >= 0.9 and m["kapsam"] >= 0.9 and (a["tur"] != "tam sayı" or a["kim"] or q["kim"] or a["belirgin"]):
                g = "yüksek"
            elif (ad >= 0.6 and m["kapsam"] >= 0.5) or (a["belirgin"] and q["belirgin"] and m["kapsam"] >= 0.9):
                g = "orta"
            else:
                if ad >= 0.9 and a["kim"] and m["kapsam"] < 0.5:
                    uyari.append(f"{c[0]}.{c[1]} ile {p[0]}.{p[1]} adları uyuşuyor ama eşleşen değer oranı yalnızca %{100 * m['kapsam']:.0f}; bağlantı kurulmadı.")
                continue
            aday.append(kayit(c, p, m, ad, g))
    sira = {"tanımlı": 0, "yüksek": 1, "orta": 2}
    aday.sort(key=lambda r: (sira[r["guven"]], -r["ad"], -r["kapsam"], r["sol"], r["sag"]))
    secilen, cift = [], {}
    for r in aday:
        iki = frozenset(((r["sol"], r["sol_sutun"][0]), (r["sag"], r["sag_sutun"][0])))
        tab = frozenset((r["sol"], r["sag"]))
        var = cift.get(tab, [])
        if any(iki == v["_i"] for v in var):
            continue
        # Aynı iki tablo arasında ikinci bağ yalnızca ayrı bir anahtar sütunuysa tutulur (gönderen_id, alıcı_id).
        if var and (r["guven"] == "orta" or any(v["sol"] == r["sol"] and v["sol_sutun"] == r["sol_sutun"] for v in var) or not A[r["sol"], r["sol_sutun"][0]]["kim"] or any(v["tur"] == "bir-bir" for v in var)):
            continue
        # Bir sütunun güçlü bir hedefi varken zayıf hedefleri gösterme.
        if r["guven"] == "orta" and any(v["sol"] == r["sol"] and v["sol_sutun"] == r["sol_sutun"] and sira[v["guven"]] < 2 for v in secilen):
            continue
        r["_i"] = iki
        cift.setdefault(tab, []).append(r)
        secilen.append(r)
    for t1, c1, t2, c2 in birlesik_tan:
        r = {"sol": t1, "sol_sutun": c1, "sag": t2, "sag_sutun": c2, "tur": "çok-bir", "guven": "tanımlı", "ad": 1.0, "kapsam": 1.0, "karsiliksiz": 0, "satir": profil[t1]["satir"], "yinelenen": 0, "sag_fazla": 0, "donusum": False}
        cift.setdefault(frozenset((t1, t2)), []).append(r)
        secilen.append(r)
    secilen += _birlesik(b, profil, y, A, cift, es, yarim)
    # Ortak anahtarı iki yanda da yinelenen tablolar: doğrudan birleştirilirse satırlar çarpılır.
    komsu = {}
    for r in secilen:
        komsu.setdefault(r["sol"], set()).add(r["sag"])
    cc = []
    for c, p in combinations(A, 2):
        if c[0] == p[0] or frozenset((c[0], p[0])) in cift or es.get(c[0], -1) == es.get(p[0], -2) or A[c]["teklik"] >= 0.95 or A[p]["teklik"] >= 0.95:
            continue
        if ad_benzer(*c, *p) < 1 or not A[c]["kim"] or komsu.get(c[0], set()) & komsu.get(p[0], set()) or any(set(r["sol_sutun"]) & {c[1], p[1]} and len(r["sol_sutun"]) > 1 and {r["sol"], r["sag"]} == {c[0], p[0]} for r in secilen):
            continue
        m = olc(c, p)
        if m["kapsam"] >= 0.5:
            cc.append({**kayit(c, p, m, 1.0, "orta"), "tur": "çok-çok"})
    secilen += sorted(cc, key=lambda r: -r["kapsam"])[:8]
    for r in secilen:
        r.pop("_i", None)
        if uzak:
            r |= {"sol_ad": tablolar[r["sol"]]["ref"], "sag_ad": tablolar[r["sag"]]["ref"], "lehce": uzak.s.tur}
        r["id"] = f"{r['sol']}.{'+'.join(r['sol_sutun'])} > {r['sag']}.{'+'.join(r['sag_sutun'])}"
    return secilen, ayni, list(dict.fromkeys(uyari))[:12]


def ham_fark(a: dict, q: dict) -> bool:
    """Değerler ancak yazımı sadeleştirilince mi eşleşiyor?"""
    return len(a["ham"] & q["ham"]) / max(1, len(a["ham"])) < len(a["say"].keys() & q["say"].keys()) / len(a["say"]) - 1e-9


def _birlesik(b, profil, y, A, cift, es, yarim=frozenset()) -> list:
    """Tek sütunla bağlanmayan tablolarda (il + yıl gibi) iki veya üç sütunlu anahtar arar."""
    out = []
    sut = {}
    for (t, c), a in A.items():
        if t in yarim:
            continue
        if a["kim"] or a["tur"] in ("metin", "tarih"):
            sut.setdefault(t, {})[kokler(c)] = c
    for t1, t2 in combinations(sut, 2):
        if frozenset((t1, t2)) in cift or es.get(t1, -1) == es.get(t2, -2):
            continue
        ortak = [k for k in sut[t1] if k and k in sut[t2] and not k <= _GENEL][:6]
        bulundu = None
        for boy in (2, 3):
            for secim in combinations(ortak, boy):
                L = []
                for t in (t1, t2):
                    r = b.execute(f"select {', '.join(TIRNAK(sut[t][k]) for k in secim)} from {y(t)} limit {ANAHTAR_TAVAN}").fetchall()
                    L.append(Counter(tuple(map(anahtar, x)) for x in r if None not in x))
                tek = [bool(c) and max(c.values()) == 1 for c in L]
                if not any(tek):
                    continue
                i, j = (0, 1) if tek[1] and (not tek[0] or len(L[0].keys() - L[1].keys()) <= len(L[1].keys() - L[0].keys())) else (1, 0)
                kap = len(L[i].keys() & L[j].keys()) / max(1, len(L[i]))
                if kap >= 0.5 and (not bulundu or kap > bulundu["kapsam"]):
                    T = (t1, t2)
                    bulundu = {"sol": T[i], "sol_sutun": [sut[T[i]][k] for k in secim], "sag": T[j], "sag_sutun": [sut[T[j]][k] for k in secim], "tur": "bir-bir" if all(tek) else "çok-bir", "guven": "yüksek" if kap >= 0.9 else "orta", "ad": 1.0, "kapsam": round(kap, 4),
                               "karsiliksiz": sum(m for k, m in L[i].items() if k not in L[j]), "satir": sum(L[i].values()), "yinelenen": 0, "sag_fazla": len(L[j].keys() - L[i].keys()) if all(tek) else 0, "donusum": any(ham_fark(A[T[i], sut[T[i]][k]], A[T[j], sut[T[j]][k]]) for k in secim)}
            if bulundu:
                break
        if bulundu:
            out.append(bulundu)
    return out


# ------------------------------------------------------------------ anlatım
def kosul(r: dict, sol: str = "", sag: str = "") -> str:
    sol, sag = sol or r.get("sol_ad") or TIRNAK(r["sol"]), sag or r.get("sag_ad") or TIRNAK(r["sag"])
    if r["donusum"] and r.get("lehce"):      # sunucuda yardımcı sütun yok, yazım yerinde sadeleştirilir
        m = {"mssql": "nvarchar(200)", "mysql": "char(200)", "postgres": "varchar(200)"}[r["lehce"]]
        return " and ".join(f"lower(trim(cast({sol}.{TIRNAK(a)} as {m}))) = lower(trim(cast({sag}.{TIRNAK(c)} as {m})))" for a, c in zip(r["sol_sutun"], r["sag_sutun"]))
    ek = EK if r["donusum"] else ""
    return " and ".join(f"{sol}.{TIRNAK(a + ek)} = {sag}.{TIRNAK(c + ek)}" for a, c in zip(r["sol_sutun"], r["sag_sutun"]))


def _iliski_yaz(r: dict) -> str:
    n = [f"{r['tur']}, güven {r['guven']}", f"eşleşen farklı değer %{100 * r['kapsam']:.4g}"]
    if r["tur"] == "çok-çok":
        n.append("ANAHTAR İKİ YANDA DA YİNELENİYOR: doğrudan birleştirme, önce birini grupla")
    else:
        if r["karsiliksiz"]:
            n.append(f"{r['sol']} içinde {r['karsiliksiz']}/{r['satir']} satır karşılıksız" + (" (ilk satırlarda)" if r.get("ornek") else ""))
        if r["sag_fazla"]:
            n.append(f"{r['sag']} içinde {r['sag_fazla']} kayıt {r['sol']} tablosunda yok")
        if r["yinelenen"]:
            n.append(f"{r['sag']} içinde {r['yinelenen']} yinelenen anahtar, birleştirme satır çoğaltır")
    if r["donusum"]:
        n.append("yazımları farklı")
    return f"- {r['id']} ({'; '.join(n)})\n  ON {kosul(r)}"


def _gecerli(bilgi: dict) -> list:
    red = set(baglam_oku().get("reddedilen") or [])
    return [r for r in bilgi["iliskiler"] if r["id"] not in red]


def veri_tani(kaynaklar: list[str] | None = None, konu: str = "", soru: str = "", cikar: list[str] | None = None, tablolar: list[str] | None = None) -> str:
    """Dosyaların hepsini birlikte inceler, tabloları tanır ve aralarındaki bağlantıları bulur."""
    vt, eski = _sunucu_adi(kaynaklar), baglam_oku()
    if vt is not None:
        _, bilgi = _ac_sunucu(vt, tablolar, 300)
        l, k = [], [sunucu.ON_EK + bilgi["sunucu"]["ad"]]
    else:
        b, bilgi, l = ac(kaynaklar, sakli=not kaynaklar)
        b.close()
        k = [_goreli(f) for f in l] if kaynaklar else None
    bos = "" if k and set(k) != set(eski.get("kaynaklar") or k) else None      # başka verinin konusu taşınmasın
    c = baglam_yaz(kaynaklar=k, tablolar=tablolar if vt is not None else [] if k else None, konu=konu.strip() or bos, soru=soru.strip() or bos, reddedilen=sorted({*(eski.get("reddedilen") or []), *cikar}) if cikar else None)
    il, prof = _gecerli(bilgi), bilgi["profil"]
    vt = bilgi.get("sunucu")
    bas = [f"{len(l)} dosya, {len(prof)} tablo." if not vt else f"{sunucu.TURLER[vt['tur']]} veritabanı {vt['veritabani']}, {len(prof)} tablo incelendi. Sorgular sunucuda canlı veride çalışır.\n{sunucu.LEHCE[vt['tur']]}",
           f"İncelenmeyen {len(bilgi['kalan'])} tablo ve görünüm (gerekirse tablolar alanına yaz): {', '.join(bilgi['kalan'][:60])}" if bilgi.get("kalan") else "",
           f"Konu (kullanıcının yazdığı): {c['konu']}" if c.get("konu") else "Konu: kullanıcı yazmadı. " + ("Turbo açık: sorma, tablolardan çıkardığın konuyu varsayım olarak yaz ve sürdür." if turbo() else "Önce kullaniciya_sor ile verinin ne ile ilgili olduğunu ve neyi öğrenmek istediğini sor."),
           f"Yanıt aranan soru: {c['soru']}" if c.get("soru") else "",
           "\nBağlantılar:\n" + ("\n".join(_iliski_yaz(r) for r in il[:40]) or "Tablolar arasında güvenilir bağlantı bulunmadı." if len(prof) > 1 else "tek tablo var."),
           "\n".join(f"- Aynı yapıda, UNION ALL ile alt alta eklenebilir: {', '.join(g)}" for g in bilgi["ayni_yapi"]),
           "\nUyarılar:\n" + "\n".join(f"- {u}" for u in bilgi["uyarilar"]) if bilgi["uyarilar"] else ""]
    out = "\n".join(x for x in bas if x)
    for ayrinti in (3, 2, 1, 0):
        parca = []
        for t, p in prof.items():
            k = bilgi["tablolar"][t]
            s = p["sutunlar"]
            satir = f"\n### {t} ({k['dosya'] if not vt else k['ref']}{' / ' + k['tablo'] if k['tablo'] else ''}): {p['satir']} satır, {len(s)} sütun" + (f", {p['yinelenen']} yinelenen satır" if p["yinelenen"] else "") + (f". Özetler ilk {p['orneklendi']} satırdan" if p["orneklendi"] else "")
            if ayrinti >= 2:
                satir += "".join(f"\n- {x['ad']}: {x['tur']}, {x['farkli']} farklı" + (f", {x['eksik']} eksik" if x["eksik"] else "") + (f"; {x['ozet'][:110]}" if x["ozet"] else "") for x in s[:60]) + (f"\n- … ve {len(s) - 60} sütun daha" if len(s) > 60 else "")
            elif ayrinti == 1:
                satir += "\nSütunlar: " + ", ".join(f"{x['ad']} ({x['tur']})" for x in s[:40]) + (" …" if len(s) > 40 else "")
            else:
                satir += "\nSütunlar: " + ", ".join(x["ad"] for x in s[:15]) + (" …" if len(s) > 15 else "")
            if ayrinti == 3 and len(s) <= 15:
                satir += "\n" + md([x["ad"] for x in s], [[_hucre(round(h, 4) if isinstance(h, float) else h)[:30] for h in r] for r in p["ornek"]])
            parca.append(satir)
        tam = out + "\n" + "\n".join(parca)
        if len(tam) <= METIN_TAVAN:
            break
    if ayrinti < 2:
        tam = tam[:METIN_TAVAN] + "\n\n(Çok tablo var, ayrıntı kısaltıldı. Bir tablonun ayrıntısı için " + ("tablolar alanına yalnızca onu yaz.)" if vt else "yalnızca o dosyayı kaynaklar alanına yaz.)")
    return tam


# ------------------------------------------------------------------ sorgu
class _Medyan:
    def __init__(self): self.v = []
    def step(self, x):
        if x is not None: self.v.append(float(x))
    def finalize(self): return statistics.median(self.v) if self.v else None


class _Sapma(_Medyan):
    def finalize(self): return statistics.stdev(self.v) if len(self.v) > 1 else None


def _kapat(b: sqlite3.Connection, sure: int):
    """Bundan sonra yalnızca SELECT çalışır."""
    b.create_function("anahtar", 1, anahtar, deterministic=True)
    b.create_function("kucuk", 1, lambda x: None if x is None else str(x).replace("I", "ı").replace("İ", "i").lower(), deterministic=True)
    b.create_aggregate("medyan", 1, _Medyan)
    b.create_aggregate("std_sapma", 1, _Sapma)
    izin = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE}
    b.set_authorizer(lambda e, x, y, d, t: sqlite3.SQLITE_OK if e in izin and str(y).lower() != "load_extension" else sqlite3.SQLITE_DENY)
    son = time.monotonic() + sure
    b.set_progress_handler(lambda: 1 if time.monotonic() > son else 0, 100_000)


def _temiz(sql: str) -> str:
    """Açıklama ve metin sabitlerini çıkarır; yalnızca denetim için."""
    return re.sub(r"--[^\n]*|/\*.*?\*/|'(?:[^']|'')*'", " ", sql, flags=re.S)


def _denetle(sql: str, bilgi: dict) -> list[str]:
    s, prof, vt = _temiz(sql), bilgi["profil"], (bilgi.get("sunucu") or {}).get("tur")
    takma, KW = {}, r"on|where|join|left|inner|cross|full|right|group|order|using|limit|union|natural"
    for m in re.finditer(r"\b(?:from|join)\s+(?:(?:\"[^\"]+\"|\[[^\]]+\]|`[^`]+`|\w+)\s*\.\s*)?(?:\"([^\"]+)\"|\[([^\]]+)\]|(\w+))(?:\s+(?:as\s+)?(?!(?:" + KW + r")\b)\"?(\w+)\"?)?", s, re.I):
        t = next((k for k in prof if k.lower().rsplit(".", 1)[-1 if vt else 0] == (m[1] or m[2] or m[3]).lower()), None) if vt else next((k for k in prof if k.lower() == (m[1] or m[2] or m[3]).lower()), None)
        if t:
            takma[t] = {*takma.get(t, ()), t.lower().rsplit(".", 1)[-1 if vt else 0], (m[4] or t).lower()}
    out, il = [], [r for r in _gecerli(bilgi) if r["sol"] in takma and r["sag"] in takma and r["sol"] != r["sag"]]
    if len(takma) > 1:
        ic = lambda t: not re.search(r"\b(left|full)\s+(outer\s+)?join\s+[\"\[]?" + re.escape(t) + r"\b", re.sub(r"(?i)(join\s+)[\"\[`]?\w+[\"\]`]?\s*\.\s*", r"\1", s), re.I)
        for r in il:
            if r["tur"] == "çok-çok":
                out.append(f"{r['sol']} ve {r['sag']} ortak anahtarda ikisi de yineleniyor. Önceden gruplanmadan birleştirildiyse satırlar çarpılmıştır.")
            elif r["karsiliksiz"] and ic(r["sag"].rsplit(".", 1)[-1] if vt else r["sag"]):
                out.append(f"{r['sol']} tablosunda {r['karsiliksiz']} satırın {r['sag']} içinde karşılığı yok; INNER JOIN bunları atar.")
        for t in takma:       # iki ayrı ayrıntı tablosu aynı ana tabloya bağlıysa birbirlerini çarpar
            cocuk = sorted({r["sol"] for r in il if r["sag"] == t and r["tur"] == "çok-bir"})
            if len(cocuk) > 1:
                out.append(f"{' ve '.join(cocuk)} aynı {t} kaydına bağlı. Gruplanmadan birlikte birleştirildilerse toplamlar şişer; her birini ayrı alt sorguda toplayın.")
        ust = {}                # ana tablo sorguda yokken de iki ayrıntı tablosu doğrudan birbirine bağlanmış olabilir
        for r in _gecerli(bilgi):
            if r["sol"] in takma and r["sag"] not in takma and r["tur"] == "çok-bir" and len(r["sol_sutun"]) == 1:
                ust.setdefault((r["sag"], r["sag_sutun"][0]), []).append((r["sol"], r["sol_sutun"][0].lower()))
        esit = {frozenset(((m[1].lower(), m[2].lower()), (m[3].lower(), m[4].lower()))) for m in re.finditer(r"[\"\[`]?(\w+)[\"\]`]?\.[\"\[`]?(\w+)[\"\]`]?\s*=\s*[\"\[`]?(\w+)[\"\]`]?\.[\"\[`]?(\w+)", s)}
        for (t, _), l in ust.items():
            for i, (a, c1) in enumerate(l):
                for d, c2 in l[i + 1:]:
                    if a != d and any(frozenset(((x, c1), (z, c2))) in esit for x in takma[a] for z in takma[d]):
                        out.append(f"{a} ve {d} doğrudan birbirine bağlanmış; ikisinde de aynı {t} kaydı yinelenebildiği için satırlar çarpılır ve toplamlar şişer. Her birini ayrı alt sorguda gruplayıp sonra birleştirin.")
        for m in re.finditer(r"\b(sum|avg|total|medyan|std_sapma)\s*\(\s*(?:\"?(\w+)\"?\s*\.\s*)?(?:\"([^\"]+)\"|(\w+))\s*\)", s, re.I):
            c = (m[3] or m[4]).lower()
            for r in il:
                p = r["sag"]
                if r["tur"] == "çok-bir" and (m[2] or "").lower() in ({""} | takma[p]) and any(x["ad"].lower() == c for x in prof[p]["sutunlar"]) and (m[2] or not any(x["ad"].lower() == c for x in prof[r["sol"]]["sutunlar"])):
                    out.append(f"{m[0]}: {p} satırları {r['sol']} ile birleşince yinelenir, bu hesap aynı değeri birden çok kez sayabilir.")
    if vt != "mysql" and re.search(r"/", s) and not re.search(r"\d\.\d|\bcast\b|\bavg\b", s, re.I):
        out.append("Sorguda bölme var. İki tam sayı bölününce kesir atılır; oran için 1.0 * ile çarpın.")
    return list(dict.fromkeys(out))


def _hucre(x):
    return "" if x is None else f"{x:.10g}" if isinstance(x, float) else "(ikili)" if isinstance(x, bytes) else str(x)[:120]


def _kaydet(d: pd.DataFrame, ad: str, bicim: str) -> Path:
    if bicim == "xlsx" and len(d) >= 1_048_575:
        bicim = "csv"
    f = cikti_yolu(ad, bicim)
    d.to_excel(f, index=False) if bicim == "xlsx" else d.to_csv(f, index=False, encoding="utf-8-sig")
    return f


def veri_sorgula(sql: str, kaynaklar: list[str] | None = None, satir: int = 50, kaydet: str = "", dosya_adi: str = "") -> str:
    """Tanınan tablolarda salt okunur SQL çalıştırır, sonucu ve denetim notlarını verir."""
    sql = sql.strip().rstrip(";").strip()
    if not re.match(r"(select|with)\b", re.sub(r"^(\s|--[^\n]*\n|/\*.*?\*/)+", "", sql, flags=re.S), re.I):
        raise ValueError("Yalnızca SELECT veya WITH ile başlayan sorgu çalışır; veri değiştirilmez.")
    vt = _sunucu_adi(kaynaklar)
    if vt is not None:
        k, bilgi = _ac_sunucu(vt)
        ad, l = _sunucuda(sunucu.denetim(sql, k["tur"]), k, bilgi)
        return _sonuc(sql, bilgi, ad, l, satir, kaydet, dosya_adi, SUNUCU_TAVAN)
    b, bilgi, _ = ac(kaynaklar)
    try:
        _kapat(b, 240)
        try:
            im = b.execute(sql)
            ad = [x[0] for x in im.description]
            l = im.fetchmany(2_000_000)
        except sqlite3.Error as e:
            m = str(e)
            if "interrupted" in m:
                raise ValueError("Sorgu 4 dakikada bitmedi. Birleştirme koşulunu denetleyin veya önce gruplayın.") from None
            if re.search("not authorized|prohibited|cannot modify", m):
                raise ValueError("Bu sorguya izin yok; yalnızca okuma yapılabilir.") from None
            k = re.search(r"no such (column|table): (?:\w+\.)?(.+)", m)
            sec = [] if not k else list(bilgi["profil"]) if k[1] == "table" else [f"{t}.{s['ad']}" for t, p in bilgi["profil"].items() for s in p["sutunlar"]]
            yakin = [x for x in sec if sade(k[2].strip('"')) in sade(x)][:8] or difflib.get_close_matches(k[2], sec, 6, 0.3) if k else []
            raise ValueError(f"SQL hatası: {m}." + (f" Yakın adlar: {', '.join(yakin)}." if yakin else "") + f" Tablolar: {', '.join(list(bilgi['profil'])[:40])}. Boşluklu adları çift tırnağa alın.") from None
    finally:
        b.close()
    return _sonuc(sql, bilgi, ad, l, satir, kaydet, dosya_adi, 2_000_000)


SUNUCU_TAVAN = 1_000_000


def _sunucuda(sql: str, k: dict, bilgi: dict, tavan: int = SUNUCU_TAVAN) -> tuple[list, list]:
    s = sunucu.Sunucu(k)
    try:
        return s.sor(sql, tavan)
    except Exception as e:
        m = re.sub(r"\s+", " ", str(e)).replace(k.get("parola") or "\0", "•••")
        if re.search(r"timeout|timed out|max_statement|maximum statement execution|HYT00", m, re.I):
            raise ValueError(f"Sorgu {sunucu.SURE // 60} dakikada bitmedi. Birleştirme koşulunu denetleyin, süzün veya önce gruplayın.") from None
        m = re.sub(r"^Driver Error:.*?DDBC Error:\s*(\[[^\]]*\])*", "", m)
        x = re.search(r"""(?:invalid (?:column|object) name|unknown column|table|column|relation) ['"]?([^'"\s]+)""", m, re.I)
        sec = [f"{t}.{c['ad']}" for t, p in bilgi["profil"].items() for c in p["sutunlar"]] + list(bilgi["profil"])
        ara = sade(x[1].split(".")[-1]) if x else ""
        yakin = [y for y in sec if ara and ara in sade(y)][:8] or (difflib.get_close_matches(ara, sec, 6, 0.3) if ara else [])
        raise ValueError(f"SQL hatası: {m[:400]}" + (f" Yakın adlar: {', '.join(yakin)}." if yakin else "") + f" {sunucu.LEHCE[k['tur']]}") from None
    finally:
        s.kapat()


def _sonuc(sql, bilgi, ad, l, satir, kaydet, dosya_adi, tavan) -> str:
    gizle = [i for i, a in enumerate(ad) if a.endswith(EK)]      # select * ile gelen yardımcı sütunlar
    if gizle and len(gizle) < len(ad):
        ad, l = [a for i, a in enumerate(ad) if i not in gizle], [tuple(x for i, x in enumerate(r) if i not in gizle) for r in l]
    n, goster = len(l), max(1, min(200, int(satir)))
    tablo, boy = [], 0
    for r in l[:goster]:
        h = [_hucre(x) for x in r]
        boy += sum(map(len, h)) + 3 * len(h)
        if boy > 6500:
            break
        tablo.append(h)
    out = [f"{n} satır, {len(ad)} sütun" + (f"; ilk {len(tablo)} satır gösteriliyor." if len(tablo) < n else ".") + (f" Sonuç {tavan} satırda kesildi; toplamları sorgunun içinde hesaplayın." if n == tavan else ""), md(ad, tablo) if n else "Sonuç boş. Koşulları ve değerlerin yazımını denetleyin."]
    d = _denetle(sql, bilgi)
    d += [f"'{a}' sütununun bütün değerleri boş." for i, a in enumerate(ad) if n and all(r[i] is None for r in l)][:5]
    if len(set(ad)) < len(ad):
        d.append("Aynı adda sütunlar var; AS ile ad verin.")
    if d:
        out.append("Denetim:\n" + "\n".join(f"- {x}" for x in d))
    if kaydet and n:
        if kaydet not in ("xlsx", "csv"):
            raise ValueError("kaydet alanı xlsx veya csv olmalı.")
        yeni = [a if ad[:i].count(a) == 0 else f"{a}_{ad[:i].count(a) + 1}" for i, a in enumerate(ad)]
        out.append(f"Kaydedildi: {_kaydet(pd.DataFrame(l, columns=yeni), dosya_adi or 'sorgu-sonucu', kaydet)}\nİstatistik ve grafik araçlarında bu dosyayı kullanabilirsin.")
    return "\n\n".join(out)


def veri_birlestir(ana_tablo: str = "", tablolar: list[str] | None = None, kaynaklar: list[str] | None = None, bicim: str = "xlsx", dosya_adi: str = "") -> str:
    """Bağlantıları izleyerek bilgileri ana tablonun yanına ekler; ana tablonun satır sayısı değişmez."""
    vt = _sunucu_adi(kaynaklar)
    if vt is not None:
        b, (vt, bilgi) = None, _ac_sunucu(vt)
    else:
        b, bilgi, _ = ac(kaynaklar)
    prof, T = bilgi["profil"], bilgi["tablolar"]
    try:
        komsu, atlanan = {}, []
        for r in _gecerli(bilgi):
            if r["tur"] == "çok-çok" or r["yinelenen"]:
                atlanan.append(f"{r['id']}: " + ("anahtar iki yanda da yineleniyor" if r["tur"] == "çok-çok" else f"{r['sag']} içinde yinelenen anahtar var"))
            elif r["sol"] != r["sag"]:
                komsu.setdefault(r["sol"], []).append(r)
                if r["tur"] == "bir-bir":
                    komsu.setdefault(r["sag"], []).append({**r, "sol": r["sag"], "sag": r["sol"], "sol_sutun": r["sag_sutun"], "sag_sutun": r["sol_sutun"], "sol_ad": r.get("sag_ad"), "sag_ad": r.get("sol_ad")})

        def bul(ad):
            t = next((k for k in prof if sade(k) == sade(ad)), None)
            if not t:
                raise ValueError(f"'{ad}' tablosu yok. Tablolar: {', '.join(prof)}")
            return t

        def yuru(ana):
            out, kuyruk = [], [(ana, "a0", (ana,))]
            while kuyruk and len(out) < 20:
                t, takma, yol = kuyruk.pop(0)
                for r in komsu.get(t, []):
                    if r["sag"] in yol or (istenen and r["sag"] not in istenen) or any(x["sag"] == r["sag"] and (x["sol"] != t or x["_ust"] != takma) for x in out):
                        continue
                    y = f"a{len(out) + 1}"
                    out.append({**r, "_ust": takma, "_ad": y})
                    kuyruk.append((r["sag"], y, (*yol, r["sag"])))
            return out
        istenen = {bul(t) for t in tablolar or []}
        ana = bul(ana_tablo) if ana_tablo else max(prof, key=lambda t: (len(yuru(t)), prof[t]["satir"]))
        adim = yuru(ana)
        if not adim:
            raise ValueError(f"{ana} tablosuna satırları çoğaltmadan eklenebilecek bağlantı yok." + (" " + "; ".join(atlanan[:5]) if atlanan else ""))
        sec, adlar = [], set()

        def ekle(takma, t, on, haric=()):
            for s in prof[t]["sutunlar"]:
                if s["ad"] in haric:
                    continue
                a = s["ad"] if s["ad"].lower() not in adlar else f"{on}.{s['ad']}"
                i, taban = 2, a
                while a.lower() in adlar:
                    a, i = f"{taban}_{i}", i + 1
                adlar.add(a.lower())
                sec.append(f"{takma}.{TIRNAK(s['ad'])} as {TIRNAK(a)}")
        ekle("a0", ana, ana)
        cok = Counter(r["sag"] for r in adim)
        for r in adim:
            ekle(r["_ad"], r["sag"], r["sag"] if cok[r["sag"]] == 1 else f"{r['sag']}({r['sol_sutun'][0]})", r["sag_sutun"])
        sql = f"select {', '.join(sec + ['case when ' + r['_ad'] + '.' + TIRNAK(r['sag_sutun'][0]) + ' is null then 1 else 0 end' for r in adim])} from {T[ana].get('ref') or TIRNAK(ana)} a0" + "".join(f" left join {T[r['sag']].get('ref') or TIRNAK(r['sag'])} {r['_ad']} on {kosul(r, r['_ust'], r['_ad'])}" for r in adim)
        # Sondaki yardımcı sütunlar her bağlantıda kaç satırın karşılıksız kaldığını sayar.
        beklenen = prof[ana]["satir"]
        if vt:
            if beklenen >= SUNUCU_TAVAN:
                raise ValueError(f"{ana} {beklenen} satır; bir dosyaya sığmaz. veri_sorgula ile gruplayın veya süzün.")
            beklenen = _sunucuda(f"select count(*) from {T[ana]['ref']}", vt, bilgi)[1][0][0]
            l = _sunucuda(sql, vt, bilgi)[1]
        else:
            _kapat(b, 600)
            l = b.execute(sql).fetchall()
        bos = [sum(x[len(sec) + i] for x in l) for i in range(len(adim))]
        l = [x[:len(sec)] for x in l]
        if len(l) != beklenen:
            raise ValueError(f"Birleştirme satır sayısını değiştirdi ({beklenen} → {len(l)}); dosya yazılmadı.")
    finally:
        if b:
            b.close()
    f = _kaydet(pd.DataFrame(l, columns=[re.search(r' as "((?:[^"]|"")*)"$', x)[1].replace('""', '"') for x in sec]), dosya_adi or f"{ana}-birlesik", bicim if bicim in ("xlsx", "csv") else "xlsx")
    return (f"Birleşik tablo kaydedildi: {f}\nAna tablo: {ana}. {len(l)} satır, birleştirmeden önceki sayıyla aynı. {len(sec)} sütun.\nEklenen bağlantılar:\n" + "\n".join(f"- {r['id']}" + (f": {n} satırda {r['sag']} bilgisi yok, o sütunlar boş kaldı" if n else "") for r, n in zip(adim, bos))
            + ("\nEklenmeyenler:\n" + "\n".join(f"- {x}" for x in atlanan[:8]) if atlanan else ""))


# ------------------------------------------------------------------ uygulama ekranı
def ekran_tani(kaynaklar: list[str] | None = None) -> dict:
    vt = sunucu.sunucu_mu(kaynaklar)
    if vt:
        _, bilgi = _ac_sunucu(vt, None, 300)
        k = [sunucu.ON_EK + bilgi["sunucu"]["ad"]]
    else:
        b, bilgi, l = ac(kaynaklar, sakli=False)
        b.close()
        k = [_goreli(f) for f in l]
    c = baglam_oku()
    if c.get("kaynaklar") and set(c["kaynaklar"]) != set(k):      # başka verinin konusu yeni veriye taşınmasın
        c = {}
    return {"kaynaklar": k, "konu": c.get("konu", ""), "soru": c.get("soru", ""), "reddedilen": c.get("reddedilen") or [], "kalan": bilgi.get("kalan") or [], "uyarilar": bilgi["uyarilar"] + [f"{', '.join(g)} aynı yapıda; alt alta eklenebilir." for g in bilgi["ayni_yapi"]],
            "tablolar": [{"ad": t, "dosya": bilgi["tablolar"][t]["dosya"], "tablo": bilgi["tablolar"][t]["tablo"], "satir": p["satir"], "sutunlar": [{a: s[a] for a in ("ad", "tur", "eksik", "farkli", "ozet")} for s in p["sutunlar"][:200]]} for t, p in bilgi["profil"].items()],
            "iliskiler": [{a: r[a] for a in ("id", "sol", "sol_sutun", "sag", "sag_sutun", "tur", "guven", "kapsam", "karsiliksiz", "satir", "yinelenen", "donusum")} for r in bilgi["iliskiler"]]}


def ekran_baglam(kaynaklar: list[str], konu: str = "", soru: str = "", reddedilen: list[str] | None = None) -> str:
    k = [x if x.startswith(sunucu.ON_EK) else _goreli(girdi_yolu(x)) for x in kaynaklar]
    baglam_yaz(kaynaklar=k, tablolar=None if baglam_oku().get("kaynaklar") == k else [], konu=konu.strip()[:4000], soru=soru.strip()[:4000], reddedilen=list(reddedilen or []))
    return "tamam"
