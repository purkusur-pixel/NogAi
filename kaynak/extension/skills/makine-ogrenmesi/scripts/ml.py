"""Veriyi inceleyip uygun makine öğrenmesi betiğini öneren, başlatan ve sonucunu toplayan araçlar."""
from __future__ import annotations

import importlib.metadata as im
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evren_sdk import calisma_klasoru, cikti_klasoru, girdi_yolu
from veri_oku import hazirla, hepsi, md, sutun

SKILL = Path(__file__).resolve().parent.parent
BETIK = SKILL / "betikler"
WIN = os.name == "nt"
ANA_KLASOR = "makine-ogrenmesi"
ACIKLAMA = {"tablo": "tablodan tahmin (sınıf veya sayı), klasik modeller", "derin_tablo": "tablodan derin öğrenmeyle tahmin", "zaman_serisi": "tarihli veride geleceği tahmin",
            "metin": "metni sınıflandırma", "resim": "klasörlere ayrılmış resimleri sınıflandırma", "kumeleme": "benzer kayıtları gruplama", "anomali": "sıra dışı kayıtları bulma"}
MODELLER = {"tablo": {"dogrusal", "knn", "naive_bayes", "karar_agaci", "rastgele_orman", "gradyan_artirma", "svm", "xgboost"}, "derin_tablo": set(), "zaman_serisi": {"ets", "dogrusal", "gradyan_artirma", "gru"},
            "metin": {"dogrusal", "svm", "naive_bayes"}, "resim": {"resnet18", "cnn"}, "kumeleme": set(), "anomali": set()}
SURUM = {"torch": "2.16.0", "torchvision": "0.29.2", "xgboost": "3.5.0"}
CUDA = "https://download.pytorch.org/whl/cu132"
SIKLIK = {"saat": "h", "gun": "D", "hafta": "W", "ay": "MS", "ceyrek": "QS", "yil": "YS"}
SIKLIK_AD = {v: k for k, v in SIKLIK.items()}

_TR = str.maketrans("İIıŞşĞğÜüÖöÇçÂâÎîÛû", "iiissgguuooccaaiiuu")
sade = lambda s: str(s).translate(_TR).lower()
sozcukler = lambda s: re.findall(r"[a-z]+|\d+", sade(re.sub(r"([a-zçğıöşü])([A-ZÇĞİÖŞÜ])", r"\1 \2", str(s))))
KIMLIK = {"id", "no", "nosu", "numara", "numarasi", "kimlik", "tc", "tckn", "uuid", "guid", "barkod", "seri"}
VARLIK = ("istasyon", "ogrenci", "hasta", "musteri", "kisi", "personel", "calisan", "cihaz", "sensor", "makine", "arac", "denek", "katilimci", "sube", "magaza", "okul", "station", "student", "patient", "customer", "user", "kullanici", "subject", "device", "store", "uye", "sporcu", "firma")
SONUC = ("sonuc", "hedef", "durum", "etiket", "sinif", "basari", "gecti", "kaldi", "ayril", "iptal", "risk", "target", "label", "class", "outcome", "churn", "fiyat", "tutar", "puan", "ortalama", "satis", "miktar", "adet", "talep", "price", "score", "sales", "duygu", "kategori")
TOPLANAN = ("tutar", "adet", "satis", "miktar", "gelir", "gider", "ciro", "sayi", "sales", "amount", "quantity", "count", "talep", "yagis", "tuketim", "uretim")


# ------------------------------------------------------------------ sütunları tanıma
def _tarih(s: pd.Series):
    """Tarih yazan metin sütununu çevirir; tarih değilse None."""
    v = s.dropna().astype(str).str.strip()
    if not len(v):
        return None
    o = v.sample(min(300, len(v)), random_state=0)
    if not (o.str.contains(r"[-./]").mean() > 0.95 and o.str.fullmatch(r"(\d{4}[-./]\d{1,2}[-./]\d{1,2}|\d{1,2}[-./]\d{1,2}[-./]\d{4})([ T]\d{1,2}:\d{2}(:\d{2}(\.\d+)?)?)?(Z|[+-]\d\d:?\d\d)?").mean() > 0.95):
        return None
    m = s.astype("string").str.strip().str.replace(r"(Z|[+-]\d\d:?\d\d)$", "", regex=True) if o.str.contains(":").any() else s.astype("string").str.strip()
    # Yıl başta değilse Türkçe yazım: gün.ay.yıl
    r = pd.to_datetime(m, errors="coerce", format="mixed", dayfirst=not bool(o.str.match(r"\d{4}").mean() > 0.5))
    return r if r.notna().sum() >= 0.95 * s.notna().sum() else None


def _tamsayi(s: pd.Series) -> bool:
    v = s.dropna()
    return bool(len(v)) and bool(np.isclose(v, v.round()).all())


def tani(d: pd.DataFrame) -> tuple[pd.DataFrame, dict, dict]:
    """(tarihleri çevrilmiş veri, {sütun: tür}, {kullanılmayacak sütun: neden}). Türler: sayi, kategori, tarih, metin."""
    d, tur, disla = d.copy(), {}, {}
    for c in d.columns:
        s = d[c]
        n, k, ad = int(s.notna().sum()), int(s.nunique()), set(sozcukler(c))
        if pd.api.types.is_datetime64_any_dtype(s):
            tur[c] = "tarih"
            if s.dt.tz is not None:
                d[c] = s.dt.tz_localize(None)
        elif pd.api.types.is_bool_dtype(s):
            d[c], tur[c] = s.astype(int), "sayi"
        elif pd.api.types.is_numeric_dtype(s):
            tur[c] = "sayi"
            v = s.dropna()
            if _tamsayi(s) and k > 0.95 * n and n > 20 and (ad & KIMLIK or (v.diff().dropna() == 1).mean() > 0.95):
                disla[c] = "kayıt numarası"
            elif _tamsayi(s) and ad & (KIMLIK | {"kod", "kodu", "code"}):
                tur[c] = "kategori"                     # numara büyüklük değil, addır
                if k > 50:
                    disla[c] = "kod veya numara"
        else:
            t = _tarih(s)
            if t is not None:
                d[c], tur[c] = t, "tarih"
            else:
                v = s.dropna().astype(str)
                boy, soz = v.str.len().mean() if n else 0, v.str.split().str.len().mean() if n else 0
                tur[c] = "metin" if soz >= 4 and boy > 20 and k > 0.3 * n else "kategori"
                if tur[c] == "kategori" and k > 0.5 * n and n > 20 or (ad & KIMLIK and k > 50):
                    disla[c] = "ad veya kayıt numarası"
        if n and k == 1:
            disla[c] = "tek değer"
        elif n < 0.3 * len(d):
            disla[c] = f"%{100 - 100 * n / max(1, len(d)):.0f} boş"
    return d, tur, disla


def duz(d: pd.DataFrame, tur: dict) -> pd.DataFrame:
    """Kategori ve metni, eğitimde ve tahminde aynı yazımla metne çevirir (1.0 ile 1 aynıdır)."""
    d = d.copy()
    for c, t in tur.items():
        if c not in d:
            continue
        s = d[c]
        if t == "sayi":
            d[c] = pd.to_numeric(s if pd.api.types.is_numeric_dtype(s) or pd.api.types.is_bool_dtype(s) else s.astype("string").str.replace(",", ".", regex=False), errors="coerce").astype(float)
        elif t == "tarih":
            y = s if pd.api.types.is_datetime64_any_dtype(s) else _tarih(s)
            d[c] = y if y is not None else pd.to_datetime(s, errors="coerce")
        else:
            d[c] = s.map(lambda x: None if pd.isna(x) else str(int(x)) if isinstance(x, (float, np.floating)) and x == int(x) else str(x).strip() or None).astype(object)
    return d


def _varlik(d, tur, en_az: int = 3) -> str:
    """Aynı kişi, istasyon veya cihazın birden çok satırda geçtiği sütun."""
    for c in d.columns:
        if tur[c] in ("kategori", "sayi") and any(any(p.startswith(v) for v in VARLIK) for p in sozcukler(c)) and (tur[c] == "kategori" or _tamsayi(d[c])):
            k = d[c].nunique()
            if en_az <= k <= d[c].notna().sum() / 2 and not any(p in ("tur", "turu", "tip", "tipi", "sayisi", "yasi", "yas", "cinsiyet", "grubu", "durum", "durumu", "segment") for p in sozcukler(c)):
                return c
    return ""


def _gorev(d, tur, h: str) -> str:
    return "regresyon" if tur[h] == "sayi" and not (d[h].nunique() <= 10 and _tamsayi(d[h])) else "siniflandirma"


def _siklik(t: pd.Series) -> str:
    f = pd.Series(np.sort(t.dropna().unique())).diff().dropna()
    if not len(f):
        return "D"
    g = f.median().total_seconds() / 86400
    return "h" if g < 0.9 else "D" if g < 5 else "W" if g < 20 else "MS" if g < 60 else "QS" if g < 200 else "YS"


def _sizinti(d, tur, h: str, gorev: str, adaylar: list) -> list:
    """Hedefi tek başına neredeyse eksiksiz söyleyen sütunlar."""
    from sklearn.model_selection import cross_val_score
    from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
    q = d[d[h].notna()]
    q = q.sample(min(3000, len(q)), random_state=0)
    if len(q) < 40:
        return []
    y, out = q[h], []
    if gorev == "siniflandirma":
        y = y.astype(str)
        if y.nunique() < 2 or y.value_counts().min() < 3:
            return []
    taban = y.value_counts(normalize=True).iloc[0] if gorev == "siniflandirma" else 0
    if taban > 0.97:
        return []
    for c in adaylar[:80]:
        x = q[c]
        if tur[c] == "tarih" or x.nunique() > 0.9 * len(x) and tur[c] != "sayi":
            continue
        x = x.astype(float).fillna(-1e9) if tur[c] == "sayi" else pd.Series(pd.factorize(x.astype(str))[0], index=x.index)
        m = DecisionTreeClassifier(max_depth=6, class_weight="balanced", random_state=0) if gorev == "siniflandirma" else DecisionTreeRegressor(max_depth=8, random_state=0)
        s = cross_val_score(m, x.to_frame(), y, cv=3, scoring="balanced_accuracy" if gorev == "siniflandirma" else "r2").mean()
        if s > 0.98:
            out.append(c)
    return out


# ------------------------------------------------------------------ inceleme ve öneri
def _torch_var() -> bool:
    return "torch" in _kurulu()


def _oner(betik: str, dosya: str, tablo: str, **k) -> str:
    a = {"betik": betik, "dosya": dosya, **({"tablo": tablo} if tablo else {}), **{x: y for x, y in k.items() if y not in ("", None, [])}}
    return "`ml_calistir` " + json.dumps(a, ensure_ascii=False)


def ml_incele(dosya: str = "", tablo: str = "", hedef: str = "", klasor: str = "") -> str:
    """Veriyi makine öğrenmesi açısından inceler ve hazır çağrı önerir."""
    if klasor:
        k = girdi_yolu(klasor)
        alt = {p.name: sum(q.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"} for q in p.rglob("*")) for p in sorted(k.iterdir()) if p.is_dir()}
        alt = {a: n for a, n in alt.items() if n}
        if len(alt) < 2:
            raise ValueError("Resim sınıflandırma için her sınıfın resimleri ayrı bir alt klasörde olmalı; en az iki alt klasör gerekir.")
        az = [a for a, n in alt.items() if n < 10]
        return "### Resim klasörü\n" + md(["Sınıf", "Resim"], alt.items()) + (f"\n\nEn az 10 resim gerekir, eksik olanlar: {', '.join(az)}." if az else "") + "\n\nÖneri: `ml_calistir` " + json.dumps({"betik": "resim", "klasor": klasor}, ensure_ascii=False) + "\nİnternet yoksa veya resimler doğal fotoğraf değilse (rakam, simge) `modeller: [\"cnn\"]` ver." + ("" if _torch_var() else "\nPyTorch kurulu değil: önce `ml_kur` paket=torch.")
    if not dosya:
        raise ValueError("dosya veya klasor ver.")
    if not tablo and not hedef:
        h = hepsi(dosya) if girdi_yolu(dosya).suffix.lower() not in (".db", ".sqlite", ".sqlite3", ".db3") else {}
        if not h:
            import sqlite3
            b = sqlite3.connect(f"file:{girdi_yolu(dosya).as_posix()}?mode=ro", uri=True) if girdi_yolu(dosya).suffix.lower() in (".db", ".sqlite", ".sqlite3", ".db3") else None
            if b:
                ad = [r[0] for r in b.execute("select name from sqlite_master where type in ('table','view') and name not like 'sqlite_%' order by name")]
                h = {a: pd.read_sql_query('select * from "' + a.replace('"', '""') + '" limit 5', b).assign() for a in ad}
                say = {a: b.execute('select count(*) from "' + a.replace('"', '""') + '"').fetchone()[0] for a in ad}
                b.close()
        else:
            say = {a: len(x) for a, x in h.items()}
        if len(h) > 1:
            return "### Dosyada birden çok tablo var\n" + md(["Tablo", "Satır", "Sütunlar"], [[a, say[a], ", ".join(map(str, x.columns[:25]))] for a, x in h.items()]) + "\n\nTek tablo yetiyorsa `tablo` alanıyla yeniden çağır. Bilgi birden çok tabloya yayılmışsa önce veri-analizi skill'inin `veri_tani`, sonra `veri_sorgula` (kaydet: csv) veya `veri_birlestir` aracıyla her satırı bir örnek olan tek tablo üret ve o dosyayı ver."
    d, bilgi = hazirla(dosya, tablo)
    d, tur, disla = tani(d)
    d = duz(d, tur)
    tablo = tablo if tablo else ""
    sat = []
    for c in d.columns[:80]:
        s = d[c]
        if tur[c] == "sayi":
            o = f"{s.min():g} – {s.max():g}, ortanca {s.median():g}" if s.notna().any() else ""
        elif tur[c] == "tarih":
            o = f"{s.min():%d.%m.%Y} – {s.max():%d.%m.%Y}" if s.notna().any() else ""
        elif tur[c] == "metin":
            o = f"ortalama {s.dropna().str.split().str.len().mean():.0f} sözcük"
        elif c in disla:
            o = ""
        else:
            o = ", ".join(f"{a[:20]} %{100 * v:.0f}" for a, v in s.value_counts(normalize=True).head(4).items())
        sat.append([c, tur[c], s.nunique(), f"%{100 * s.isna().mean():.0f}", o, disla.get(c, "")])
    out = [f"### {Path(dosya).name}{f' / {tablo[:60]}' if tablo else ''}\n{len(d)} satır, {d.shape[1]} sütun.", md(["Sütun", "Tür", "Farklı", "Boş", "Değerler", "Kullanılmaz"], sat)]
    var, zaman = _varlik(d, tur), next((c for c in d.columns if tur[c] == "tarih"), "")
    tek = int(d.duplicated().sum())
    if tek:
        out.append(f"Birebir aynı {tek} satır var. Aynı kaydın kopyalarıysa sonucu yüksek gösterir.")
    if not hedef:
        ad = [c for c in d.columns if c not in disla and tur[c] in ("sayi", "kategori") and (tur[c] == "sayi" or 2 <= d[c].nunique() <= 20)]
        sir = sorted(ad, key=lambda c: (-any(any(p.startswith(x) for x in SONUC) for p in sozcukler(c)), -list(d.columns).index(c)))[:6]
        out.append("**Hedef verilmedi.** Tahmin isteniyorsa hedef sütunu kullanıcının isteğinden seç ve `hedef` ile yeniden çağır. Olası hedefler: " + (", ".join(sir) or "yok") + ".")
        on = [_oner("kumeleme", dosya, tablo) + " (benzer kayıtları grupla)", _oner("anomali", dosya, tablo) + " (sıra dışı kayıtları bul)"]
        out.append("Hedefsiz öneriler:\n- " + "\n- ".join(on))
        return "\n\n".join(out)
    h = sutun(d, hedef)
    g = _gorev(d, tur, h)
    y = d[h].dropna()
    metin = [c for c in d.columns if tur[c] == "metin" and c != h]
    aday = [c for c in d.columns if c != h and c not in disla and tur[c] != "metin"]
    sz = _sizinti(d, tur, h, g, aday)
    b = [f"**Hedef: {h}**, {'sınıflandırma' if g == 'siniflandirma' else 'sayı tahmini (regresyon)'}. " + (f"{len(y)} dolu, {len(d) - len(y)} boş satır" + ("; boşlar için de tahmin üretilir." if len(y) < len(d) else "."))]
    if h in disla and disla[h] not in ("tek değer",) and "boş" not in disla[h]:
        b.append(f"Uyarı: bu sütun {disla[h]} gibi görünüyor, hedef olmaya uygun olmayabilir.")
    if g == "siniflandirma":
        v = y.value_counts(normalize=True)
        b.append("Sınıflar: " + ", ".join(f"{a} %{100 * p:.1f}" for a, p in v.head(12).items()) + ("…" if len(v) > 12 else "") + (". Dengesiz: doğruluk yanıltır, F1 ve duyarlılığa bak." if v.iloc[-1] < 0.5 / len(v) else "."))
    if sz:
        b.append(f"**Sızıntı kuşkusu:** {', '.join(sz)} hedefi tek başına neredeyse eksiksiz söylüyor. Hedeften türetilmiş veya sonuçtan sonra yazılmış olabilir; tahmin anında bilinmiyorsa `cikar` ile çıkar. Öneride çıkarıldı.")
    if var:
        b.append(f"**Tekrarlanan varlık:** {var} ({d[var].nunique()} farklı, satırların çoğu tekrar). Rastgele bölünürse aynı {var} hem eğitimde hem testte olur ve başarı şişer; yeni bir {var} için tahmin gerekiyorsa `dogrulama: grup` kullan.")
    if zaman:
        b.append(f"**Tarih:** {zaman}. Model gelecekteki kayıtlar için kullanılacaksa `dogrulama: zaman` gerçekçi sonuç verir.")
    out.append("\n".join(f"- {x}" for x in b))
    ort = {"hedef": h, "cikar": sz}
    on = []
    if metin and g == "siniflandirma":
        on.append(_oner("metin", dosya, tablo, hedef=h, metin=metin[0]) + f" (sınıfı {metin[0]} metninden öğren)")
    if aday and [c for c in aday if c not in sz]:
        dg = {"dogrulama": "grup", "grup": var} if var and var != h else {"dogrulama": "zaman", "zaman": zaman} if zaman else {}
        on.append(_oner("tablo", dosya, tablo, **ort, **dg) + " (başlangıç için en uygun)")
        if len(y) >= 1000:
            on.append(_oner("derin_tablo", dosya, tablo, **ort, **dg) + " (yalnızca derin öğrenme istenirse; tabloda çoğu zaman klasik modeller yeter)")
    if zaman and tur[h] == "sayi":
        f, seri = _siklik(d[zaman]), _varlik(d, tur, 2)
        seri = seri if seri and seri != h and d[seri].nunique() <= 200 else ""
        on.insert(0 if len([c for c in aday if c not in (zaman, seri)]) < 2 else len(on), _oner("zaman_serisi", dosya, tablo, hedef=h, zaman=zaman, grup=seri, siklik=SIKLIK_AD[f], ufuk={"h": 24, "D": 14, "W": 8, "MS": 6, "QS": 4, "YS": 2}[f], ozet=_ozet(h)) + " (önümüzdeki dönemlerin tahmini" + (f"; {seri} ayrımı istenmiyorsa grup verme)" if seri else ")"))
    out.append("**Öneriler**\n- " + "\n- ".join(on) if on else "Bu hedef için kullanılabilecek sütun kalmadı.")
    if len(y) < 100:
        out.append(f"Yalnızca {len(y)} örnek var; sonuç çok oynak olur.")
    return "\n\n".join(out)


def _ozet(h: str) -> str:
    return "toplam" if any(any(p.startswith(t) for t in TOPLANAN) for p in sozcukler(h)) else "ortalama"


# ------------------------------------------------------------------ kütüphaneler
def _kutuphane() -> Path:
    if os.environ.get("EVREN_ML_KUTUPHANE"):
        return Path(os.environ["EVREN_ML_KUTUPHANE"])
    kok = os.environ.get("LOCALAPPDATA") if WIN else None
    return (Path(kok, "EvrenStudio") if kok else Path.home() / ".local/share/EvrenStudio") / "kutuphaneler" / SKILL.name


def _yollar() -> list[str]:
    """Kendi klasörü; PyTorch burada yoksa Python araçları skill'inin kurduğu kopya."""
    k = _kutuphane()
    return [str(k), *([str(k.parent / "python-araclari")] if not (k / "torch").is_dir() and (k.parent / "python-araclari" / "torch").is_dir() else [])]


def _kurulu() -> set:
    return {re.sub(r"[-_.]+", "-", d.metadata["Name"] or "").lower() for d in im.distributions(path=[y for y in [*_yollar(), *sys.path] if y and os.path.isdir(y)])}


def _nvidia() -> bool:
    return bool(shutil.which("nvidia-smi"))


def _eksik(betik: str, modeller: list) -> str:
    var = _kurulu()
    if betik in ("derin_tablo", "resim") or "gru" in modeller:
        if "torch" not in var or (betik == "resim" and "torchvision" not in var):
            return "torch"
    return "xgboost" if "xgboost" in modeller and "xgboost" not in var else ""


def ml_kur(paket: str = "torch", ekran_karti: bool = False) -> str:
    """PyTorch veya XGBoost kurar."""
    if paket not in ("torch", "xgboost"):
        raise ValueError("paket: torch veya xgboost.")
    k = _kutuphane()
    k.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "PYTHONPATH": str(k), "PYTHONUTF8": "1"}
    pip = [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "--no-input"]

    def kos(*a):
        p = subprocess.Popen([*pip, *a], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", creationflags=subprocess.CREATE_NO_WINDOW if WIN else 0)
        son = []
        for s in p.stdout:
            son = [*son, s.rstrip()][-8:]
            if s.startswith(("Collecting", "Downloading", "Installing")):
                print(s.strip()[:120], file=sys.stderr, flush=True)
        if p.wait():
            raise RuntimeError("Kurulamadı:\n" + "\n".join(son))
    istek = [f"{p}=={SURUM[p]}" for p in (["torch", "torchvision"] if paket == "torch" else ["xgboost"])]

    def kur(*ek):
        with tempfile.TemporaryDirectory() as g:                    # uygulamada olan kütüphaneler ikinci kez inmesin
            r = Path(g, "r.json")
            kos("--dry-run", "--report", str(r), *ek, *istek)
            l = [f"{x['metadata']['name']}=={x['metadata']['version']}" for x in json.loads(r.read_text(encoding="utf-8"))["install"]]
        if l:
            kos("--no-deps", "--upgrade", "--target", str(k), *ek, *l)
        return l
    if paket == "torch" and ekran_karti:
        if not _nvidia():
            raise ValueError("NVIDIA ekran kartı sürücüsü bulunamadı. ekran_karti vermeden kurun; işlemciyle çalışır.")
        try:
            return "Kuruldu (ekran kartı sürümü): " + ", ".join(kur("--index-url", CUDA, "--extra-index-url", "https://pypi.org/simple"))
        except RuntimeError as e:
            print(f"Ekran kartı sürümü kurulamadı, işlemci sürümü kuruluyor.\n{e}", file=sys.stderr)
            return "Ekran kartı sürümü kurulamadı; işlemci sürümü kuruldu: " + ", ".join(kur())
    l = kur()
    return ("Kuruldu: " + ", ".join(l) if l else "Zaten kurulu.") + " Şimdi aynı ml_calistir çağrısını yinele."


# ------------------------------------------------------------------ çalıştırma
def _python(kod: Path, betik: str, *arg, sure: float = 7000) -> tuple[int, str]:
    """Betiği ayrı süreçte çalıştırır; ilerleme satırları sohbete akar."""
    bas = "import sys,runpy;y=sys.argv[1].split('|');sys.path[:0]=[y[0]];sys.path+=y[1:];sys.argv=sys.argv[2:];runpy.run_path(sys.argv[0],run_name='__main__')"
    yol = "|".join([str(kod), *_yollar(), *[p for p in sys.path if "kutuphaneler" in p and p not in _yollar()]])
    env = {**os.environ, "PYTHONUTF8": "1", "MPLBACKEND": "Agg", "PYTHONDONTWRITEBYTECODE": "1", "OMP_WAIT_POLICY": "PASSIVE"}
    p = subprocess.Popen([sys.executable, "-X", "utf8", "-c", bas, yol, str(kod / f"{betik}.py"), *arg], cwd=str(kod), env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=None, text=True, encoding="utf-8", errors="replace", creationflags=subprocess.CREATE_NO_WINDOW if WIN else 0)
    try:
        cik, _ = p.communicate(timeout=sure)
    except subprocess.TimeoutExpired:
        p.kill()
        p.communicate()
        raise ValueError("Süre doldu. Daha az satır, sütun veya model ile yeniden deneyin.") from None
    return p.returncode, cik


def _yeni_klasor(ad: str) -> Path:
    kok = cikti_klasoru() / ANA_KLASOR
    kok.mkdir(exist_ok=True)
    ad = re.sub(r"[^a-z0-9]+", "-", sade(ad)).strip("-")[:50] or "calisma"
    k, i = kok / ad, 2
    while k.exists():
        k, i = kok / f"{ad}-{i}", i + 1
    (k / "kod").mkdir(parents=True)
    return k


def ml_calistir(betik: str, dosya: str = "", hedef: str = "", tablo: str = "", filtre: list | None = None, ozellikler: list[str] | None = None, cikar: list[str] | None = None, gorev: str = "", dogrulama: str = "", grup: str = "", zaman: str = "",
                modeller: list[str] | None = None, ince_ayar: bool = False, metin: str = "", klasor: str = "", ufuk: int = 0, siklik: str = "", ozet: str = "", kume_sayisi: int = 0, oran: float = 0.01, tur: int = 0, ad: str = "") -> str:
    """Hazır betiği kullanıcının verisiyle çalıştırır."""
    betik = str(betik).removesuffix(".py")
    if betik not in ACIKLAMA:
        raise ValueError("Betikler: " + "; ".join(f"{k} ({v})" for k, v in ACIKLAMA.items()))
    modeller = [modeller] if isinstance(modeller, str) and modeller else list(modeller or [])
    kotu = [m for m in modeller if m not in MODELLER[betik]]
    if kotu:
        raise ValueError(f"{betik} için bilinmeyen model: {', '.join(kotu)}. " + (f"Seçenekler: {', '.join(sorted(MODELLER[betik]))}." if MODELLER[betik] else "Bu betikte model seçilmez."))
    if e := _eksik(betik, modeller):
        raise RuntimeError(f"Bu iş için {'PyTorch' if e == 'torch' else 'XGBoost'} gerekiyor ve kurulu değil. ml_kur aracını paket={e!r} ile çağır; kullanıcı onaylar." + (" NVIDIA ekran kartı bulundu: ekran_karti=true ile kurulursa eğitim hızlanır ama indirme birkaç GB olur; kullanıcıya sor." if e == "torch" and _nvidia() else ""))
    A: dict = {"betik": betik, "modeller": modeller, "ince_ayar": bool(ince_ayar), "tur": int(tur or 0), "notlar": []}
    d = None
    if betik == "resim":
        if not klasor:
            raise ValueError("klasor ver: her sınıfın resimleri ayrı alt klasörde olmalı.")
        A["klasor"] = str(girdi_yolu(klasor))
    else:
        if not dosya:
            raise ValueError("dosya ver.")
        d, _ = hazirla(dosya, tablo, filtre)
        d, turler, disla = tani(d.reset_index(drop=True))
        sut = lambda c: sutun(d, c) if c else ""
        hedef, grup, zaman, metin = sut(hedef), sut(grup), sut(zaman), sut(metin)
        cikar = [sut(c) for c in cikar or []]
        ozellikler = [sut(c) for c in ozellikler or []]
        if hedef and hedef in ozellikler:
            raise ValueError("Hedef sütun özellikler arasında olamaz.")
        if betik in ("tablo", "derin_tablo", "zaman_serisi", "metin") and not hedef:
            raise ValueError(f"{betik} için hedef sütunu ver. Sütunlar: {', '.join(d.columns[:60])}")
        if gorev not in ("", "siniflandirma", "regresyon"):
            raise ValueError("gorev: siniflandirma veya regresyon.")
        if hedef:
            A["gorev"] = gorev or _gorev(d, turler, hedef)
            if not gorev and turler[hedef] == "sayi" and A["gorev"] == "siniflandirma" and betik != "zaman_serisi":
                A["notlar"].append("Hedef az sayıda tam sayı içerdiği için sınıf sayıldı; bir ölçümse gorev: regresyon ile yeniden çalıştırın.")
            if A["gorev"] == "siniflandirma" and turler[hedef] in ("tarih",):
                raise ValueError(f"'{hedef}' tarih sütunu, hedef olamaz.")
            if A["gorev"] == "siniflandirma" and turler[hedef] == "metin":
                turler[hedef] = "kategori"
        dogrulama = dogrulama or ("grup" if grup and betik != "zaman_serisi" else "zaman" if zaman else "rastgele")
        if dogrulama not in ("rastgele", "grup", "zaman"):
            raise ValueError("dogrulama: rastgele, grup veya zaman.")
        if dogrulama == "grup" and not grup:
            raise ValueError("dogrulama grup ise grup sütununu da ver.")
        if dogrulama == "zaman":
            zaman = zaman or next((c for c in d.columns if turler[c] == "tarih"), "")
            if not zaman:
                raise ValueError("Zamana göre doğrulama için zaman sütununu ver.")
        if zaman and turler[zaman] != "tarih" and (betik == "zaman_serisi" or turler[zaman] != "sayi"):
            raise ValueError(f"'{zaman}' sütunu tarih olarak okunamadı; örnek değer: {next(iter(d[zaman].dropna()), 'yok')}. Tarih 2026-12-31 veya 31.12.2026 biçiminde olmalı.")
        if betik == "zaman_serisi":
            if not zaman:
                raise ValueError("zaman_serisi için tarih sütununu (zaman) ver.")
            if turler[hedef] != "sayi":
                raise ValueError(f"'{hedef}' sayısal değil.")
            f = SIKLIK.get(sade(siklik)) if siklik else _siklik(d[zaman])
            if not f:
                raise ValueError("siklik: " + ", ".join(SIKLIK))
            if ozet not in ("", "toplam", "ortalama"):
                raise ValueError("ozet: toplam veya ortalama.")
            A.update(siklik=f, ozet=ozet or _ozet(hedef), ufuk=int(ufuk) or {"h": 24, "D": 14, "W": 8, "MS": 6, "QS": 4, "YS": 2}[f])
            oz = []
        elif betik == "metin":
            metin = metin or next((c for c in d.columns if turler[c] == "metin" and c != hedef), "")
            if not metin:
                raise ValueError("Metin sütununu metin alanında ver.")
            turler[metin], oz = "metin", [metin]
        else:
            atla = {hedef, *cikar, *([grup] if dogrulama == "grup" else [])}
            if ozellikler:
                oz = [c for c in dict.fromkeys(ozellikler) if c not in atla]
            else:
                oz = [c for c in d.columns if c not in atla and c not in disla and turler[c] != "metin"]
                if atlanan := [f"{c} ({disla.get(c, 'uzun metin')})" for c in d.columns if c not in atla and c not in oz]:
                    A["notlar"].append("Kullanılmayan sütunlar: " + ", ".join(atlanan[:20]) + ("…" if len(atlanan) > 20 else "") + ".")
            if cikar:
                A["notlar"].append("İstek üzerine çıkarılan sütunlar: " + ", ".join(cikar) + ".")
            for c in oz:
                if turler[c] == "metin":
                    turler[c] = "kategori"
            if not oz:
                raise ValueError("Kullanılabilecek sütun kalmadı.")
            var = _varlik(d, turler)
            if hedef and dogrulama == "rastgele" and var and var != hedef:
                A["notlar"].append(f"'{var}' birden çok satırda tekrarlanıyor. Rastgele bölmede aynı {var} hem eğitimde hem testte olabilir; yeni bir {var} için başarı bundan düşük çıkabilir (dogrulama: grup ile ölçülür).")
        d = duz(d, turler)
        if betik != "zaman_serisi":
            n = len(d)
            t = int(d.duplicated().sum())
            if 0 < t <= 0.05 * n:
                d = d.drop_duplicates().reset_index(drop=True)
                A["notlar"].append(f"Birebir aynı {t} satır çıkarıldı.")
            elif t:                                                 # az sütunlu veride aynılık olağandır
                A["notlar"].append(f"Birebir aynı {t} satır var ve tutuldu. Bunlar aynı kaydın kopyasıysa veriyi temizleyip yeniden çalıştırın; kopyalar başarıyı yüksek gösterir.")
        if grup:
            d = d[d[grup].notna()].reset_index(drop=True)
        if betik == "zaman_serisi":
            d = d[[c for c in dict.fromkeys([zaman, hedef, grup]) if c]]
        A.update(hedef=hedef, ozellikler=oz, turler={c: turler[c] for c in d.columns}, dogrulama=dogrulama, grup=grup, zaman=zaman, metin=metin, kume_sayisi=int(kume_sayisi or 0), oran=min(0.2, max(0.0001, float(oran or 0.01))),
                 kaynak={"dosya": str(dosya), "tablo": tablo, "filtre": filtre or []})
    k = _yeni_klasor(ad or f"{hedef or Path(dosya or klasor).stem}-{betik}")
    kod, tamam = k / "kod", False
    try:
        for f in ("ortak", betik):
            shutil.copyfile(BETIK / f"{f}.py", kod / f"{f}.py")
        (kod / "ayar.json").write_text(json.dumps(A, ensure_ascii=False, indent=1), encoding="utf-8")
        if d is not None:
            d.to_csv(kod / "veri.csv", index=False, encoding="utf-8")
        print(f"{betik}.py başlatıldı" + (f": {len(d)} satır, {d.shape[1]} sütun" if d is not None else ""), file=sys.stderr, flush=True)
        durum, cik = _python(kod, betik)
        if durum:
            h = kod / "hata.txt"
            raise ValueError(h.read_text(encoding="utf-8").strip() if h.exists() else f"{betik}.py {durum} koduyla kapandı. Bellek yetmemiş olabilir.")
        tamam = True
    finally:
        if not tamam:
            shutil.rmtree(k, ignore_errors=True)
    try:
        yer = k.relative_to(calisma_klasoru()).as_posix()
    except ValueError:
        yer = str(k)
    return f"{cik.strip()}\n\nKlasör: {yer} (kod/{betik}.py ayni ayarla yeniden çalıştırılabilir)".replace("ayni", "aynı") + (f"\nYeni kayıtlar için: ml_tahmin calisma={k.name!r}" if any((k / m).exists() for m in ("model.joblib", "model.pt")) else "")


# ------------------------------------------------------------------ kaydedilmiş çalışmalar
def _calismalar() -> list[Path]:
    kok = cikti_klasoru() / ANA_KLASOR
    return sorted((p.parent.parent for p in kok.glob("*/kod/sonuc.json")), key=lambda p: -(p / "kod/sonuc.json").stat().st_mtime) if kok.is_dir() else []


def ml_gecmis() -> str:
    """Bu projedeki çalışmaları ve sonuçlarını listeler."""
    s = []
    for p in _calismalar()[:40]:
        r = json.loads((p / "kod/sonuc.json").read_text(encoding="utf-8"))
        s.append([p.name, r.get("betik"), r.get("hedef"), r.get("model"), r.get("dogrulama", ""), ", ".join(f"{k} {v:.3g}" for k, v in list(r["olcu"].items())[:3]), time.strftime("%d.%m %H:%M", time.localtime((p / "kod/sonuc.json").stat().st_mtime))])
    return md(["Çalışma", "Betik", "Hedef", "Model", "Doğrulama", "Test sonucu", "Zaman"], s) + "\n\nFarklı doğrulama yöntemiyle ölçülen sonuçlar birbiriyle karşılaştırılamaz." if s else "Bu projede henüz çalışma yok."


def ml_tahmin(calisma: str = "", dosya: str = "", tablo: str = "", kayitlar: list[dict] | None = None, klasor: str = "") -> str:
    """Eğitilmiş modeli yeni kayıtlara uygular."""
    modelli = [p for p in _calismalar() if (p / "model.joblib").exists() or (p / "model.pt").exists()]
    if not modelli:
        raise ValueError("Bu projede eğitilmiş model yok. Önce ml_calistir.")
    k = next((p for p in modelli if p.name == Path(calisma).name), None) if calisma else modelli[0]
    if not k:
        raise ValueError(f"'{calisma}' adlı modelli çalışma yok. Olanlar: {', '.join(p.name for p in modelli[:20])}")
    A = json.loads((k / "kod/ayar.json").read_text(encoding="utf-8"))
    kod, notu = k / "kod", ""
    if e := _eksik(A["betik"], A["modeller"]):
        raise RuntimeError(f"Bu model için {e} kurulu olmalı: ml_kur paket={e!r}.")
    shutil.copyfile(BETIK / "tahmin.py", kod / "tahmin.py")
    with tempfile.TemporaryDirectory(dir=str(kod)) as g:
        gir, cik = Path(g, "girdi"), Path(g, "cikti")
        if A["betik"] == "resim":
            if not (klasor or dosya):
                raise ValueError("Resim dosyası (dosya) veya klasörü (klasor) ver.")
            gir.write_text(json.dumps(str(girdi_yolu(klasor or dosya))), encoding="utf-8")
        else:
            if kayitlar:
                d = pd.DataFrame(json.loads(kayitlar) if isinstance(kayitlar, str) else kayitlar)
            elif dosya:
                d = hazirla(dosya, tablo)[0].reset_index(drop=True)
            else:
                raise ValueError("Yeni kayıtları dosya veya kayitlar ile ver. Gereken sütunlar: " + ", ".join(A["ozellikler"]))
            for c in A["ozellikler"]:                               # Yaş ile yaş aynı sütundur
                for e in [e for e in d.columns if e != c and str(e).casefold() == c.casefold() and e not in A["ozellikler"]]:
                    d[c] = d[c].combine_first(d[e]) if c in d else d[e]
                    d = d.drop(columns=e)
            yok = [c for c in A["ozellikler"] if c not in d]
            if len(yok) > (len(A["ozellikler"]) / 2 if kayitlar else 0):
                raise ValueError(f"Eksik sütunlar: {', '.join(yok)}. Modelin sütunları: {', '.join(A['ozellikler'])}")
            for c in yok:
                d[c] = np.nan
            if yok:
                notu = f"\nVerilmeyen sütunlar olağan değerle dolduruldu: {', '.join(yok)}."
            bos = d[A["ozellikler"]].isna().sum()
            d = duz(d, {c: A["turler"][c] for c in A["ozellikler"]})
            bozuk = [c for c in A["ozellikler"] if d[c].isna().sum() > bos[c]]
            if bozuk:
                notu += f"\nUyarı: {', '.join(bozuk)} sütununda okunamayan değerler boş sayıldı."
            v = pd.read_csv(kod / "veri.csv", usecols=A["ozellikler"], dtype={c: str for c in A["ozellikler"] if A["turler"][c] != "sayi"}, keep_default_na=False, na_values=[""], low_memory=False)
            for c in A["ozellikler"]:
                if A["turler"][c] == "sayi" and d[c].notna().any() and (d[c].min() < v[c].min() or d[c].max() > v[c].max()):
                    notu += f"\nUyarı: {c} eğitimde görülen aralığın ({v[c].min():g} – {v[c].max():g}) dışında; tahmin güvenilir olmayabilir."
                elif A["turler"][c] == "kategori" and len(yeni := set(d[c].dropna()) - set(v[c].dropna())):
                    notu += f"\nUyarı: {c} sütununda eğitimde olmayan değer var: {', '.join(sorted(yeni)[:5])}."
            d.to_pickle(gir)
        m = k / ("model.pt" if A["betik"] == "resim" else "model.joblib")
        durum, _ = _python(kod, "tahmin", str(m), str(gir), str(cik), *(["torch"] if A["betik"] == "derin_tablo" else []))
        if durum:
            raise RuntimeError("Tahmin yapılamadı; ayrıntı yukarıdaki çıktıda.")
        r = pd.read_pickle(cik)
    f = k / f"yeni-tahminler-{time.strftime('%Y%m%d-%H%M%S')}.{'csv' if len(r) > 50000 else 'xlsx'}"
    r.to_csv(f, index=False, encoding="utf-8-sig") if f.suffix == ".csv" else r.to_excel(f, index=False)
    sut = [c for c in r if c.startswith("tahmin") or c == "güven"]
    on = [c for c in r if c not in sut][:6]
    yaz = lambda x: "" if x is None or x is pd.NaT or x != x else f"{x:.4g}" if isinstance(x, (float, np.floating)) else f"{x:%d.%m.%Y}" if isinstance(x, pd.Timestamp) else str(x)[:60]
    return f"{len(r)} kayıt için tahmin ({k.name}).\n\n" + md([*on, *sut], [[yaz(x) for x in q] for q in r[[*on, *sut]].head(15).itertuples(index=False)]) + notu + ("\ngüven, modelin kendi verdiği olasılıktır; gerçekleşme oranı olarak denetlenmedi." if "güven" in r else "") + f"\n\nHepsi: {f}"
