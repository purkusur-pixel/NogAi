"""Anlamsal arama: kullanıcının dosyalarını bölümlere ayırır, vektörlerini bu bilgisayarda hesaplar ve anlamca arar."""
from __future__ import annotations

import functools
import json
import math
import os
import re
import shutil
import sqlite3
import time
from pathlib import Path

from evren_rag import BELGE, METIN, _kelimeler, ad_duzelt, metin_cikar, parcala
from evren_sdk import _baglam, calisma_klasoru, cikti_klasoru, girdi_yolu
from motor import MODEL, SURUM, TOPLAM, Vektor, bildir, kok, model_hazirla, model_klasoru, model_var

KLASORDE = BELGE | {".txt", ".md", ".html", ".htm", ".tex", ".csv"}   # kod ve ayar dosyaları yalnızca adıyla verilirse
ATLA = {"node_modules", "__pycache__", "venv", "env", "dist", "build"}
EN_COK_DOSYA, EN_COK_BOLUM = 3000, 6000
ISARET = re.compile(r"^\[((?:Sayfa|Slayt) [^\]\n]{1,80})\][ \t]*$", re.M)
SOZCUK = 0.1    # özel ad, madde no ve kısaltmalarda aynı sözcüğün geçmesi de sayılır; ölçümde en iyi oran
ZAYIF = 0.30   # en iyi bölüm bunun altındaysa konu büyük olasılıkla belgelerde yok


@functools.cache
def _vektor() -> Vektor:
    return Vektor()


# ------------------------------------------------------------------ dizin
def _dizin() -> sqlite3.Connection:
    kok().mkdir(parents=True, exist_ok=True)
    d = sqlite3.connect(kok() / "dizin.db", timeout=120)
    d.execute("PRAGMA foreign_keys=ON")
    d.execute("PRAGMA secure_delete=ON")   # listeden çıkarılan belgenin metni dosyada kalmasın
    with d:
        d.execute("CREATE TABLE IF NOT EXISTS bilgi(ad TEXT PRIMARY KEY, deger TEXT)")
        d.execute("CREATE TABLE IF NOT EXISTS dosya(id INTEGER PRIMARY KEY, yol TEXT UNIQUE, ad TEXT, imza TEXT, bolum INTEGER, uyari TEXT)")
        d.execute("CREATE TABLE IF NOT EXISTS bolum(id INTEGER PRIMARY KEY, dosya INTEGER, yer TEXT, metin TEXT, v BLOB)")
        d.execute("CREATE INDEX IF NOT EXISTS bolum_dosya ON bolum(dosya)")
        d.execute("CREATE VIRTUAL TABLE IF NOT EXISTS kelime USING fts5(k)")
        d.execute("CREATE TABLE IF NOT EXISTS kaynak(proje TEXT, yol TEXT, PRIMARY KEY(proje, yol))")
        if (x := d.execute("SELECT deger FROM bilgi WHERE ad='model'").fetchone()) is None or x[0] != MODEL + SURUM:
            for t in ("dosya", "bolum", "kelime"):      # başka modelin vektörleri karşılaştırılamaz
                d.execute(f"DELETE FROM {t}")
            d.execute("INSERT OR REPLACE INTO bilgi VALUES('model', ?)", (MODEL + SURUM,))
    return d


def _dosya_sil(d: sqlite3.Connection, no: int) -> None:
    d.execute("DELETE FROM kelime WHERE rowid IN (SELECT id FROM bolum WHERE dosya=?)", (no,))
    d.execute("DELETE FROM bolum WHERE dosya=?", (no,))
    d.execute("DELETE FROM dosya WHERE id=?", (no,))


# ------------------------------------------------------------------ kaynaklar
def _koleksiyon_koku() -> Path | None:
    k = _baglam.get("belge_klasoru")
    return Path(k) if k and Path(k).is_dir() else None


def _koleksiyonlar() -> list[Path]:
    k = _koleksiyon_koku()
    return sorted(x for x in k.iterdir() if x.is_dir()) if k else []


def _tara(klasor: Path) -> list[Path]:
    cikti = cikti_klasoru().resolve()
    out: list[Path] = []
    for yol, altlar, adlar in os.walk(klasor):
        altlar[:] = sorted(a for a in altlar if not a.startswith(".") and a.lower() not in ATLA
                           and ((Path(yol) / a).resolve() != cikti))
        out += [Path(yol) / a for a in sorted(adlar) if not a.startswith((".", "~$")) and Path(a).suffix.lower() in KLASORDE]
        if len(out) > EN_COK_DOSYA:
            raise ValueError(f"'{klasor}' içinde {EN_COK_DOSYA} belgeden fazlası var. Daha dar bir klasör verin.")
    return out


def _kaynak_coz(ad: str) -> Path:
    """Dosya veya klasör yolu, yoksa Belgeler sayfasındaki koleksiyonun adı."""
    try:
        p = girdi_yolu(ad)
    except FileNotFoundError:
        if k := next((k for k in _koleksiyonlar() if k.name == ad_duzelt(ad)), None):
            return k
        raise FileNotFoundError(f"'{ad}' adında dosya, klasör veya belge koleksiyonu yok.") from None
    if p.is_dir() and (p == p.parent or p == Path.home().resolve()):
        raise ValueError(f"'{p}' çok geniş. Belgelerin bulunduğu klasörü verin.")
    if p.is_file() and p.suffix.lower() not in METIN | BELGE:
        raise ValueError(f"{p.name}: {p.suffix or 'uzantısız'} dosyalar okunamıyor. Desteklenenler: PDF, Word (.docx), PowerPoint (.pptx), "
                         "Excel (.xlsx) ve metin dosyaları. Eski .doc, .ppt ve .xls dosyalarını yeni biçimde kaydedin.")
    return p


def _dosyalar(kaynak: Path) -> list[tuple[Path, str]]:
    """Kaynaktaki [(okunacak dosya, görünen ad)]."""
    kk = _koleksiyon_koku()
    if kk and kaynak.parent == kk:
        out = []
        for f in sorted([*kaynak.glob("basit/*.json"), *kaynak.glob("fallback/*.json")]):
            try:
                j = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            out.append((f, f"{j.get('ad') or j.get('name') or f.stem} ({kaynak.name})"))
        return out
    if kaynak.is_dir():
        return [(p, str(p.relative_to(kaynak))) for p in _tara(kaynak)]
    return [(kaynak, kaynak.name)] if kaynak.is_file() else []


def _bolumler(p: Path) -> list[tuple[str, str]]:
    """[(sayfa veya slayt, metin)]"""
    kk = _koleksiyon_koku()
    if kk and kk in p.parents:
        j = json.loads(p.read_text(encoding="utf-8"))
        out, yer = [], ""
        for m in j.get("parcalar") or j.get("chunks") or []:
            isaretler = ISARET.findall(m)
            bas = ISARET.match(m)
            bu = bas[1] if bas else yer or (isaretler[0] if isaretler else "")
            yer = isaretler[-1] if isaretler else yer
            if t := ISARET.sub("", m).strip():
                out.append((bu, t))
        return out
    metin = metin_cikar(p)
    if p.suffix.lower() not in BELGE:
        return [("", x) for x in parcala(metin)]
    out, dilim = [], ISARET.split(metin)       # [önceki, yer, metin, yer, metin, ...]
    for yer, t in [("", dilim[0]), *zip(dilim[1::2], dilim[2::2])]:
        out += [(yer, x) for x in parcala(t)]
    return out


# ------------------------------------------------------------------ eşitleme
def _esitle(d: sqlite3.Connection, kaynaklar: list[Path]) -> tuple[list[int], dict]:
    """Yeni ve değişen dosyaların vektörlerini hesaplar. Kapsamdaki dosyaların numaralarını döndürür."""
    hedef: dict[str, tuple[Path, str]] = {}
    for k in kaynaklar:
        for p, ad in _dosyalar(k):
            hedef.setdefault(str(p.resolve()), (p, ad))
    kayitli = {y: (i, z) for i, y, z in d.execute("SELECT id, yol, imza FROM dosya")}
    with d:      # silinen dosyaların kaydı da silinir
        for k in kaynaklar:
            on = str(k.resolve()) + os.sep
            for y in [y for y in kayitli if k.is_dir() and y.startswith(on) and not os.path.exists(y)]:
                _dosya_sil(d, kayitli.pop(y)[0])
    is_ = []
    for y, (p, ad) in hedef.items():
        try:
            s = p.stat()
        except OSError:
            continue
        imza = f"{s.st_mtime_ns}:{s.st_size}"
        if y not in kayitli or kayitli[y][1] != imza:
            is_.append((y, p, ad, imza, s.st_size))
    ozet = {"yeni": 0, "bolum": 0, "sorun": []}
    vektor = None
    for n, (y, p, ad, imza, boy) in enumerate(is_, 1):
        bildir(f"Okunuyor ({n}/{len(is_)}): {ad}")
        uyari, b = "", []
        try:
            if boy > (300 if p.suffix.lower() in BELGE else 30) * 10**6:
                uyari = "dosya çok büyük, atlandı"
            else:
                b = _bolumler(p)
                if not b:
                    uyari = "içinde okunabilir yazı yok (taranmış belge olabilir, önce OCR gerekir)" if p.suffix.lower() == ".pdf" else "içinde yazı yok"
                elif len(b) > EN_COK_BOLUM:
                    uyari = f"çok uzun, ilk {EN_COK_BOLUM} bölümü ({len(b)} içinden) eklendi"
                    b = b[:EN_COK_BOLUM]
        except (PermissionError, BlockingIOError) as e:   # Word'de açık olabilir: sonraki aramada yeniden denenir
            ozet["sorun"].append(f"{ad}: açılamadı ({e.strerror or e})")
            continue
        except Exception as e:  # noqa: BLE001 - bir bozuk belge ötekileri durdurmasın
            uyari = f"okunamadı ({type(e).__name__}: {str(e)[:120]})"
        v = []
        if b:
            vektor = vektor or _vektor()
            son = [time.time()]

            def ilerle(i, t, son=son, ad=ad):
                if time.time() - son[0] > 2:
                    son[0] = time.time()
                    bildir(f"Vektörler hesaplanıyor: {ad} %{i * 100 // t}")
            v = vektor.belge([m for _, m in b], ilerle).astype("float16")
        with d:
            if (e := d.execute("SELECT id FROM dosya WHERE yol=?", (y,)).fetchone()):
                _dosya_sil(d, e[0])
            no = d.execute("INSERT INTO dosya(yol, ad, imza, bolum, uyari) VALUES(?,?,?,?,?)", (y, ad, imza, len(b), uyari)).lastrowid
            for (yer, m), x in zip(b, v):
                i = d.execute("INSERT INTO bolum(dosya, yer, metin, v) VALUES(?,?,?,?)", (no, yer, m, x.tobytes())).lastrowid
                d.execute("INSERT INTO kelime(rowid, k) VALUES(?,?)", (i, " ".join(_kelimeler(m))))
        ozet["yeni"] += bool(b)
        ozet["bolum"] += len(b)
    kapsam = {y: i for i, y in d.execute("SELECT id, yol FROM dosya")}
    nolar = [kapsam[y] for y in hedef if y in kapsam]
    for i in nolar:
        ad, u = d.execute("SELECT ad, uyari FROM dosya WHERE id=?", (i,)).fetchone()
        if u:
            ozet["sorun"].append(f"{ad}: {u}")
    ozet["dosya"] = len(nolar)
    return nolar, ozet


def _kapsam(d: sqlite3.Connection, kaynaklar) -> list[Path]:
    """Verilen kaynaklar; verilmemişse bu projede daha önce eklenenler ile bütün belge koleksiyonları."""
    proje = str(calisma_klasoru().resolve())
    if isinstance(kaynaklar, str):
        kaynaklar = [kaynaklar]
    if kaynaklar:
        l = [_kaynak_coz(str(k)) for k in kaynaklar]
        kk = _koleksiyon_koku()
        with d:
            d.executemany("INSERT OR IGNORE INTO kaynak VALUES(?,?)", [(proje, str(p)) for p in l if not (kk and p.parent == kk)])
        return l
    l = [Path(y) for y, in d.execute("SELECT yol FROM kaynak WHERE proje=? ORDER BY yol", (proje,))]
    return [p for p in l if p.exists()] + _koleksiyonlar()


def _ozet_yaz(o: dict) -> str:
    s = f"{o['yeni']} yeni veya değişen dosya işlendi ({o['bolum']} bölüm)." if o["yeni"] else ""
    if o["sorun"]:
        s += ("\n" if s else "") + "Aranamayan veya eksik dosyalar:\n" + "\n".join(f"- {x}" for x in o["sorun"][:15])
        if len(o["sorun"]) > 15:
            s += f"\n- ve {len(o['sorun']) - 15} dosya daha"
    return s


def _sozcuk_payi(d: sqlite3.Connection, soru: str, no):
    """Her bölüm için, sorudaki sözcüklerin (az geçen sözcük daha ağır) ne kadarının geçtiği: 0-1."""
    import numpy as np
    pay, toplam = np.zeros(len(no), "float32"), 0.0
    for k in sorted(set(_kelimeler(soru)))[:60]:
        var_ = np.isin(no, [i for i, in d.execute("SELECT rowid FROM kelime WHERE kelime MATCH ?", (f'"{k}"',))])
        n = int(var_.sum())
        agirlik = math.log(1 + (len(no) - n + 0.5) / (n + 0.5))
        pay += agirlik * var_
        toplam += agirlik
    return pay / toplam if toplam else pay


# ------------------------------------------------------------------ araçlar
def anlamsal_ara(soru: str, kaynaklar: list = None, adet: int = 6) -> str:
    import numpy as np
    if not str(soru).strip():
        raise ValueError("Soru boş.")
    adet = max(1, min(int(adet or 6), 20))
    d = _dizin()
    kapsam = _kapsam(d, kaynaklar)
    if not kapsam:
        raise ValueError("Bu projede aranacak dosya yok. Kullanıcının verdiği dosya veya klasörün yolunu 'kaynaklar' alanına yazın; "
                         "çalışma klasöründeki bütün belgeler için '.' yazın.")
    nolar, ozet = _esitle(d, kapsam)
    satir = []
    for i in range(0, len(nolar), 500):
        g = nolar[i:i + 500]
        satir += d.execute(f"SELECT id, v FROM bolum WHERE dosya IN ({','.join('?' * len(g))})", g).fetchall()
    if not satir:
        return "\n".join(x for x in ("Aranabilecek metin bulunamadı.", _ozet_yaz(ozet)) if x)
    no = np.array([x[0] for x in satir])
    yakin = np.frombuffer(b"".join(x[1] for x in satir), "float16").reshape(len(satir), -1).astype("float32") @ _vektor().soru(str(soru))
    puan = yakin + SOZCUK * _sozcuk_payi(d, str(soru), no)
    out, gorulen = [], set()
    for s in np.argsort(-puan):
        i = int(no[s])
        ad, yer, m = d.execute("SELECT f.ad, b.yer, b.metin FROM bolum b JOIN dosya f ON f.id=b.dosya WHERE b.id=?", (i,)).fetchone()
        if m in gorulen:
            continue
        gorulen.add(m)
        out.append(f"[{len(out) + 1}] Kaynak: {ad}{', ' + yer if yer else ''} (yakınlık {yakin[s]:.2f})\n{m}")
        if len(out) >= adet:
            break
    bas = f"{ozet['dosya']} dosyada, {len(satir)} bölümde arandı."
    if float(yakin.max()) < ZAYIF:
        bas += " DİKKAT: Hiçbir bölüm soruya yakın değil; yanıt bu dosyalarda olmayabilir."
    return "\n\n".join(x for x in (bas, _ozet_yaz(ozet), *out) if x)


def anlamsal_ekle(kaynaklar: list) -> str:
    if not kaynaklar:
        raise ValueError("Eklenecek dosya veya klasör yazılmadı.")
    d = _dizin()
    _, ozet = _esitle(d, _kapsam(d, kaynaklar))
    return "\n".join(x for x in (f"{ozet['dosya']} dosya aramaya hazır.", _ozet_yaz(ozet)) if x)


def anlamsal_durum() -> str:
    d = _dizin()
    proje = str(calisma_klasoru().resolve())
    l = [y for y, in d.execute("SELECT yol FROM kaynak WHERE proje=? ORDER BY yol", (proje,))]
    n, b = d.execute("SELECT count(*), coalesce(sum(bolum), 0) FROM dosya").fetchone()
    return "\n".join([
        f"Model: {'hazır' if model_var() else f'inmemiş, ilk aramada {TOPLAM // 10**6} MB iner'}",
        "Bu projede eklenenler:" if l else "Bu projede eklenen dosya veya klasör yok.", *(f"- {y}{'' if os.path.exists(y) else ' (bulunamıyor)'}" for y in l),
        "Belge koleksiyonları: " + (", ".join(k.name for k in _koleksiyonlar()) or "yok"),
        f"Bütün projelerde vektörü hazır: {n} dosya, {b} bölüm ({(kok() / 'dizin.db').stat().st_size / 1e6:.1f} MB)"])


def anlamsal_cikar(kaynak: str) -> str:
    """Kaynağı aramadan çıkarır ve başka projede kullanılmayan vektörlerini siler. Asıl dosyaya dokunmaz."""
    d = _dizin()
    proje = str(calisma_klasoru().resolve())
    hepsi = [y for y, in d.execute("SELECT yol FROM kaynak WHERE proje=?", (proje,))]
    try:
        aranan = str(girdi_yolu(kaynak))
    except FileNotFoundError:
        aranan = str(kaynak)
    secilen = [y for y in hepsi if y == aranan] or [y for y in hepsi if Path(y).name == Path(str(kaynak)).name]
    if len(secilen) != 1:
        raise ValueError(f"'{kaynak}' bu projede eklenenler arasında {'birden çok kez geçiyor, tam yolu yazın' if secilen else 'yok'}. "
                         "Belgeler sayfasındaki koleksiyonlar oradan silinir.")
    y = secilen[0]
    altinda = lambda f, k: f == k or f.startswith(k.rstrip(os.sep) + os.sep)  # noqa: E731
    with d:
        d.execute("DELETE FROM kaynak WHERE proje=? AND yol=?", (proje, y))
        kalan = [k for k, in d.execute("SELECT yol FROM kaynak")]
        sil = [i for i, f in d.execute("SELECT id, yol FROM dosya").fetchall() if altinda(f, y) and not any(altinda(f, k) for k in kalan)]
        for i in sil:
            _dosya_sil(d, i)
    d.execute("VACUUM")
    return f"'{Path(y).name}' aramadan çıkarıldı, {len(sil)} dosyanın vektörleri silindi. Asıl dosyalar yerinde duruyor."


# ------------------------------------------------------------------ Skill'ler sayfasındaki kutu
def hazirla() -> str:
    """Kutu işaretlenince: modeli indirir ve bu bilgisayarda çalıştığını dener."""
    model_hazirla()
    bildir("Model deneniyor")
    v = Vektor()
    s, b = v.soru("Araba neden bozuldu?"), v.belge(["Otomobil motor arızası yüzünden yolda kaldı.", "Bugün mercimek çorbası pişirdik."])
    if not float(b[0] @ s) > float(b[1] @ s):
        raise RuntimeError("Model indi ama bu bilgisayarda doğru sonuç vermedi.")
    return "Anlamsal arama hazır."


def kaldir() -> str:
    """Modeli ve hesaplanan bütün vektörleri siler. Asıl dosyalara dokunmaz."""
    boy = sum(p.stat().st_size for p in kok().rglob("*") if p.is_file()) if kok().is_dir() else 0
    shutil.rmtree(model_klasoru().parent, ignore_errors=True)
    for ad in ("dizin.db", "dizin.db-journal"):
        (kok() / ad).unlink(missing_ok=True)
    return f"Model ve vektörler silindi ({boy // 10**6} MB). Belgeleriniz yerinde duruyor."
