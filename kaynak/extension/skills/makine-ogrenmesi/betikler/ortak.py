"""Makine öğrenmesi betiklerinin ortak parçaları.

Her çalışmanın klasöründe `kod` alt klasörü vardır: betik, bu dosya, ayar.json ve veri.csv.
`python tablo.py` yazılınca aynı ayarlarla yeniden çalışır; sonuçlar bir üst klasöre yazılır.
"""
from __future__ import annotations

import json
import math
import sys
import time
import traceback
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd

KOD = Path(__file__).resolve().parent
CIKTI = KOD.parent
TOHUM = 42
BAS = time.time()

_YAZI = {f.name for f in font_manager.fontManager.ttflist}
RENK = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
MUREKKEP, SOLUK = "#191919", "#666666"
plt.rcParams.update({
    "font.family": [f for f in ("Arial", "Liberation Sans", "DejaVu Sans") if f in _YAZI], "font.size": 10, "text.color": MUREKKEP, "axes.labelcolor": MUREKKEP,
    "xtick.color": SOLUK, "ytick.color": SOLUK, "axes.edgecolor": "#b5b5b5", "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "axes.axisbelow": True, "grid.color": "#e4e4e4", "legend.frameon": False, "lines.linewidth": 2,
    "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left", "savefig.dpi": 200, "savefig.bbox": "tight"})


# ------------------------------------------------------------------ çalışma
def sure_yaz(sn: float) -> str:
    sn = int(sn)
    return f"{sn} sn" if sn < 60 else f"{sn // 60} dk {sn % 60} sn" if sn < 3600 else f"{sn // 3600} sa {sn % 3600 // 60} dk"


def adim(metin: str, i: int = 0, n: int = 0) -> None:
    """Sohbette canlı görünen ilerleme satırı."""
    print(f"{metin}{f' ({i}/{n})' if n else ''} · {sure_yaz(time.time() - BAS)}", file=sys.stderr, flush=True)


def ayar_oku() -> dict:
    return json.loads((KOD / "ayar.json").read_text(encoding="utf-8"))


def veri_oku(A: dict) -> pd.DataFrame:
    """veri.csv dosyasını, incelemede belirlenen sütun türleriyle okur."""
    tur = A["turler"]
    d = pd.read_csv(KOD / "veri.csv", dtype={c: str for c, t in tur.items() if t != "sayi"}, keep_default_na=False, na_values=[""], low_memory=False)
    for c, t in tur.items():
        if t == "tarih" and c in d:
            d[c] = pd.to_datetime(d[c], errors="coerce")
    return d


def calistir(is_) -> None:
    """Betiği çalıştırır; anlaşılır hatayı hata.txt dosyasına yazar."""
    (KOD / "hata.txt").unlink(missing_ok=True)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            is_()
    except Exception as e:  # noqa: BLE001
        (KOD / "hata.txt").write_text(str(e) if isinstance(e, ValueError) else "".join(traceback.format_exception(e))[-3000:], encoding="utf-8")
        raise SystemExit(2)


def md(bas: list, satir: list) -> str:
    h = lambda x: "" if x is None else str(x).replace("|", "/").replace("\n", " ")
    return "\n".join("| " + " | ".join(map(h, r)) + " |" for r in [bas, ["---"] * len(bas), *satir])


def s3(x) -> str:
    """Okunur sayı: 0,1234 -> 0.123; 123456.7 -> 123457."""
    if x is None or not np.isfinite(x):
        return "hesaplanamadı"
    x = x if abs(x) >= 0.0005 else 0.0
    return f"{x:.0f}" if abs(x) >= 1000 else f"{x:.1f}" if abs(x) >= 100 else f"{x:.2f}" if abs(x) >= 10 else f"{x:.3f}"


def bitir(baslik: str, bolumler: list, ozet: dict) -> None:
    """rapor.md ile sonuc.json yazar; raporu ekrana basar."""
    metin = f"# {baslik}\n\n" + "\n\n".join(b for b in bolumler if b)
    (CIKTI / "rapor.md").write_text(metin + "\n", encoding="utf-8")
    (KOD / "sonuc.json").write_text(json.dumps({"baslik": baslik, "sure": round(time.time() - BAS), **ozet}, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    print(metin)
    adim("Bitti")


def kaydet(fig, ad: str) -> None:
    fig.savefig(CIKTI / f"{ad}.png")
    plt.close(fig)


def yaz(d: pd.DataFrame, ad: str) -> str:
    """Tabloyu Excel, çok satırlıysa CSV olarak kaydeder; dosya adını döndürür."""
    if len(d) > 50000:
        d.to_csv(CIKTI / f"{ad}.csv", index=False, encoding="utf-8-sig")
        return f"{ad}.csv"
    d = d.copy()
    for c in d.select_dtypes(include=["object", "string"]):          # Excel, = ile başlayan metni formül sayar
        d[c] = d[c].map(lambda x: "'" + x if isinstance(x, str) and x[:1] == "=" else x)
    d.to_excel(CIKTI / f"{ad}.xlsx", index=False)
    return f"{ad}.xlsx"


# ------------------------------------------------------------------ özellikler
def tarih_ac(X: pd.DataFrame, saatli: list | None = None) -> tuple[pd.DataFrame, list]:
    """Tarih sütunlarını yıl, ay, gün, haftanın günü ve varsa saat sütunlarına ayırır."""
    X = X.copy()
    t = [c for c in X if pd.api.types.is_datetime64_any_dtype(X[c])]
    if saatli is None:
        saatli = [c for c in t if (X[c].dt.hour.fillna(0) != 0).any()]
    for c in t:
        for ad, d in (("yıl", X[c].dt.year), ("ay", X[c].dt.month), ("gün", X[c].dt.day), ("haftanın günü", X[c].dt.dayofweek + 1), *([("saat", X[c].dt.hour)] if c in saatli else [])):
            X[f"{c} ({ad})"] = d.astype(float)
        X = X.drop(columns=c)
    for c in X:
        X[c] = X[c].astype(float) if pd.api.types.is_numeric_dtype(X[c]) else X[c].astype(object).where(X[c].notna(), np.nan)
    return X, saatli


def on_isleme(X: pd.DataFrame, sinif: bool):
    """Eksik doldurma, ölçekleme ve kodlama. Boru hattının içinde durduğu için yalnızca eğitim verisinden öğrenir."""
    from sklearn.compose import ColumnTransformer
    from sklearn.impute import SimpleImputer
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import OneHotEncoder, StandardScaler, TargetEncoder
    sayi = [c for c in X if pd.api.types.is_numeric_dtype(X[c])]
    kat = [c for c in X if c not in sayi]
    az, cok = [c for c in kat if X[c].nunique() <= 20], [c for c in kat if X[c].nunique() > 20]
    dol = lambda: SimpleImputer(strategy="constant", fill_value="(boş)")
    return ColumnTransformer([
        ("sayi", make_pipeline(SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True), StandardScaler()), sayi),
        ("az", make_pipeline(dol(), OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=5, sparse_output=False)), az),
        ("cok", make_pipeline(dol(), TargetEncoder(random_state=TOHUM), StandardScaler()), cok)])


# ------------------------------------------------------------------ bölme
def ayir(d: pd.DataFrame, y: np.ndarray, sinif: bool, A: dict, kat: int = 5):
    """(eğitim, test, [(eğitim içi, doğrulama)], açıklama). Sıra numaralarıyla çalışır."""
    from sklearn.model_selection import GroupKFold, GroupShuffleSplit, KFold, LeaveOneGroupOut, StratifiedKFold, train_test_split
    n, hepsi = len(d), np.arange(len(d))
    if A["dogrulama"] == "grup":
        g = d[A["grup"]].astype(str).to_numpy()
        ng = len(np.unique(g))
        if ng < 3:
            raise ValueError(f"'{A['grup']}' sütununda {ng} grup var; gruba göre doğrulama için en az 3 grup gerekir.")
        for t in range(50):
            e, s = next(GroupShuffleSplit(1, test_size=max(1, round(0.2 * ng)), random_state=TOHUM + t).split(hepsi, groups=g))
            if not sinif or (len(np.unique(y[e])) == len(np.unique(y)) and len(np.unique(y[s])) > 1):
                break
        ge = g[e]
        k = len(np.unique(ge))
        bol = LeaveOneGroupOut() if k <= 20 else GroupKFold(kat)
        ic = list(bol.split(e, y[e], ge))
        return e, s, ic, f"Test için {len(np.unique(g[s]))} grup ({A['grup']}: {', '.join(sorted(np.unique(g[s]))[:6])}{'…' if len(np.unique(g[s])) > 6 else ''}) hiç gösterilmedi. Model seçimi kalan {k} grupta, " + ("her seferinde bir grup dışarıda bırakılarak" if k <= 20 else f"gruplar bölünmeden {kat} katla") + " yapıldı."
    if A["dogrulama"] == "zaman":
        z = pd.Series(d[A["zaman"]].to_numpy())
        if z.isna().any():
            raise ValueError(f"'{A['zaman']}' sütununda boş veya okunamayan tarih var.")
        sira = z.rank(method="max", pct=True).to_numpy()          # aynı andaki satırlar birlikte kalır
        test = sira > 0.8
        e, s = np.flatnonzero(~test), np.flatnonzero(test)
        if len(s) < 5 or len(e) < 20:
            raise ValueError("Zamana göre bölmek için yeterince farklı tarih yok.")
        r = pd.Series(sira[e]).rank(method="max", pct=True).to_numpy()
        kenar = np.linspace(0.4, 1, kat + 1)
        ic = [(np.flatnonzero(r <= a), np.flatnonzero((r > a) & (r <= b))) for a, b in zip(kenar, kenar[1:])]
        ic = [(a, b) for a, b in ic if len(a) >= 10 and len(b) >= 2 and (not sinif or len(np.unique(y[e][a])) > 1)]
        if not ic:
            raise ValueError("Zamana göre bölmek için yeterince farklı tarih yok.")
        yaz = lambda i: f"{z.iloc[i].min():%d.%m.%Y} – {z.iloc[i].max():%d.%m.%Y}" if pd.api.types.is_datetime64_any_dtype(z) else f"{z.iloc[i].min()} – {z.iloc[i].max()}"
        return e, s, ic, f"Eğitim {yaz(e)}, test {yaz(s)}. Model seçiminde de hep geçmişle eğitilip sonrası tahmin edildi."
    e, s = train_test_split(hepsi, test_size=0.2, random_state=TOHUM, stratify=y if sinif else None)
    k = min(kat, int(np.bincount(y[e]).min())) if sinif else kat
    if k < 2:
        raise ValueError("Bir sınıfta çok az örnek var; doğrulama yapılamıyor.")
    bol = StratifiedKFold(k, shuffle=True, random_state=TOHUM) if sinif else KFold(k, shuffle=True, random_state=TOHUM)
    return e, s, list(bol.split(e, y[e] if sinif else None)), f"Verinin %20'si test için rastgele ayrıldı ve model seçiminde kullanılmadı. Seçim kalan bölümde {k} katlı çapraz doğrulamayla yapıldı."


# ------------------------------------------------------------------ hedef ve ölçüler
def hedef_hazirla(d: pd.DataFrame, A: dict) -> tuple[pd.DataFrame, pd.DataFrame, np.ndarray, bool, list]:
    """(hedefi dolu satırlar, hedefi boş satırlar, y, sınıflandırma mı, sınıflar)."""
    h = A["hedef"]
    bos, d = d[d[h].isna()], d[d[h].notna()].reset_index(drop=True)
    if len(d) < 30:
        raise ValueError(f"'{h}' sütunu dolu {len(d)} satır var; model kurmak için en az 30 satır gerekir.")
    sayi, sinif = A["turler"].get(h) == "sayi", A["gorev"] == "siniflandirma"
    if not sinif:
        if not sayi:
            raise ValueError(f"'{h}' sayısal değil; sayı tahmini yapılamaz.")
        return d, bos, d[h].astype(float).to_numpy(), False, []
    e = d[h].map(lambda x: str(int(x)) if isinstance(x, float) and x == int(x) else str(x)) if sayi else d[h].astype(str)
    say = e.value_counts()
    if len(say) < 2:
        raise ValueError(f"'{h}' sütununda tek değer var; öğrenilecek bir şey yok.")
    az = say[say < 6]
    if len(az):
        if len(say) - len(az) < 2 or az.sum() > 0.1 * len(d):
            raise ValueError(f"'{h}' sütununda {len(say)} sınıf var ve {len(az)} tanesinde 6'dan az örnek var. Sınıfları birleştirin veya gorev alanına regresyon yazın.")
        A.setdefault("notlar", []).append(f"6'dan az örneği olan {len(az)} sınıf ({', '.join(az.index[:5])}) ve {int(az.sum())} satır dışarıda bırakıldı.")
        d, e = d[~e.isin(az.index)].reset_index(drop=True), e[~e.isin(az.index)].reset_index(drop=True)
    sn = sorted(e.unique(), key=lambda x: (0, float(x), "") if sayi else (1, 0, x))
    return d, bos, e.map({s: i for i, s in enumerate(sn)}).to_numpy(), True, sn


def olc(y, t, sinif: bool) -> dict:
    from sklearn import metrics as M
    if sinif:
        return {"F1 (makro)": M.f1_score(y, t, average="macro", zero_division=0), "Doğruluk": M.accuracy_score(y, t), "Dengeli doğruluk": M.recall_score(y, t, labels=np.unique(y), average="macro", zero_division=0)}
    return {"RMSE": math.sqrt(M.mean_squared_error(y, t)), "MAE": M.mean_absolute_error(y, t), "R²": M.r2_score(y, t) if len(y) > 1 else float("nan")}


ANA = lambda sinif: "F1 (makro)" if sinif else "RMSE"
iyi_mi = lambda a, b, sinif: a > b if sinif else a < b


def ornekle(olcu, n_satir: int, n: int = 600) -> np.ndarray:
    """Satırlar yeniden örneklenince ölçünün %95 aralığı."""
    r = np.random.default_rng(TOHUM)
    return np.percentile([olcu(r.integers(0, n_satir, n_satir)) for _ in range(n)], [2.5, 97.5])


def ise_yariyor(y, t, taban, sinif: bool) -> bool:
    """Şanstan ayırt edilebiliyor mu. F1 burada kullanılmaz: hep aynı sınıfı söyleyen tabanın F1 değeri düşüktür, yazı tura bile onu geçer."""
    if sinif:
        k = len(np.unique(y))
        return ornekle(lambda i: olc(y[i], t[i], True)["Dengeli doğruluk"] - 1 / k, len(y))[0] > 0
    hata = lambda i, v: float(np.mean((y[i] - v[i]) ** 2))
    return ornekle(lambda i: hata(i, taban) - hata(i, t), len(y))[0] > 0 and olc(y, t, False)["RMSE"] < 0.95 * olc(y, taban, False)["RMSE"]


def _aralik(y, t, sinif, n=600):
    return ornekle(lambda i: olc(y[i], t[i], sinif)[ANA(sinif)], len(y), n)


def test_raporu(y, t, taban, olas, sinif: bool, sn: list, A: dict, ad: str) -> tuple[str, dict]:
    """Ayrılmış test verisindeki başarı ve şekil."""
    from sklearn import metrics as M
    m, b, ana = olc(y, t, sinif), olc(y, taban, sinif), ANA(sinif)
    s = [f"## Test sonucu: {ad}"]
    # Grup ve zaman bölmesinde satırlar birbirine bağlıdır; satır seçerek hesaplanan aralık olduğundan dar çıkar.
    ga = "" if A["dogrulama"] != "rastgele" else " (%95 aralık {} – {})".format(*map(s3, _aralik(y, t, sinif)))
    s.append(md(["Ölçü", "Model", "Taban"], [[k, s3(m[k]) + (ga if k == ana else ""), s3(b[k])] for k in m]) + f"\n\n{len(y)} test satırı. Taban: " + ("hep en sık sınıfı" if sinif else "hep ortalamayı") + " söyleyen tahmin." + (f" Yazı tura atmanın dengeli doğruluğu {s3(1 / len(np.unique(y)))} olur." if sinif else ""))
    if sinif:
        P, R, F, N = M.precision_recall_fscore_support(y, t, labels=range(len(sn)), zero_division=0)
        s.append(md(["Sınıf", "Kesinlik", "Duyarlılık", "F1", "Satır"], [[c, s3(P[i]), s3(R[i]), s3(F[i]), N[i]] for i, c in enumerate(sn)][:30]))
        if len(sn) == 2 and olas is not None and len(np.unique(y)) == 2:
            az = int(np.mean(y == 1) <= 0.5)                      # ilgilenilen, az görülen sınıftır
            m["ROC AUC"], m["Ortalama kesinlik"] = M.roc_auc_score(y == az, olas[:, az]), M.average_precision_score(y == az, olas[:, az])
            s.append(f"'{sn[az]}' sınıfı için ROC AUC {s3(m['ROC AUC'])}, ortalama kesinlik {s3(m['Ortalama kesinlik'])} (rastgele tahminde {s3(float(np.mean(y == az)))}).")
        n = min(len(sn), 20)
        c = M.confusion_matrix(y, t, labels=range(len(sn)))[:n, :n]
        fig, ax = plt.subplots(figsize=(3.2 + 0.45 * n, 2.8 + 0.4 * n), layout="constrained")
        ax.imshow(c, cmap=matplotlib.colors.LinearSegmentedColormap.from_list("s", ["#eef4fc", "#257de0", "#0d3a70"]))
        ax.grid(False)
        ax.spines[:].set_visible(False)
        kis = [x[:16] for x in sn[:n]]
        ax.set_xticks(range(n), kis, rotation=45 if n > 4 else 0, ha="right" if n > 4 else "center")
        ax.set_yticks(range(n), kis)
        for i in range(n):
            for j in range(n):
                ax.text(j, i, c[i, j], ha="center", va="center", fontsize=9 if n < 12 else 7, color="white" if c[i, j] > c.max() / 2 else MUREKKEP)
        ax.set(xlabel="Tahmin edilen", ylabel="Gerçek", title="Test verisinde doğru ve yanlışlar")
        kaydet(fig, "karisiklik")
    else:
        fig, ax = plt.subplots(figsize=(5, 4.4), layout="constrained")
        u = [min(y.min(), t.min()), max(y.max(), t.max())]
        ax.plot(u, u, color=SOLUK, linewidth=1.2, linestyle="--", label="Tam isabet")
        ax.scatter(y, t, s=18, color=RENK[0], alpha=0.55, linewidth=0)
        ax.set(xlabel=f"Gerçek {A['hedef']}", ylabel="Tahmin", title="Test verisinde tahmin ve gerçek")
        ax.legend()
        kaydet(fig, "tahmin-gercek")
    if not ise_yariyor(y, t, taban, sinif):
        s.append("**Uyarı:** Sonuç şanstan ayırt edilemiyor. Bu sütunlar hedefi açıklamıyor olabilir; sonucu tahmin için kullanmayın.")
    elif A["betik"] in ("tablo", "derin_tablo") and (m[ana] > 0.98 if sinif else m["R²"] > 0.995):
        s.append("**Uyarı:** Sonuç şüphe uyandıracak kadar iyi. Hedeften türetilmiş veya sonucu önceden söyleyen bir sütun olabilir; önem sıralamasının başındaki sütunları denetleyin.")
    return "\n\n".join(s), m


def notlar(A: dict) -> str:
    return "## Notlar\n" + "\n".join(f"- {x}" for x in A["notlar"]) if A.get("notlar") else ""


# ------------------------------------------------------------------ derin öğrenme
def torch_hazirla():
    import torch
    torch.manual_seed(TOHUM)
    np.random.seed(TOHUM)
    c = "cuda" if torch.cuda.is_available() else "cpu"
    return torch, torch.device(c), ("ekran kartı (" + torch.cuda.get_device_name(0) + ")" if c == "cuda" else "işlemci")


def bas_harf(s: str) -> str:
    return {"i": "İ", "ı": "I"}.get(s[0], s[0].upper()) + s[1:]


def egit(torch, ag, cihaz, egitim, dogrulama, kayip, tur: int, hiz: float, boyut: int = 128, sabir: int = 12, ad: str = "Sinir ağı", isle=None, sure: float = 5400) -> list:
    """Erken durdurmalı eğitim. egitim ve dogrulama: (girdi, hedef) tensörleri. En iyi ağırlıklarla bırakır."""
    en_iyi, en, bekle, gecmis = None, float("inf"), 0, []
    op = torch.optim.AdamW([p for p in ag.parameters() if p.requires_grad], lr=hiz, weight_decay=1e-3)
    plan = torch.optim.lr_scheduler.ReduceLROnPlateau(op, factor=0.4, patience=max(2, sabir // 3))
    u, (Xe, ye), (Xd, yd), bas, son = torch.Generator().manual_seed(TOHUM), egitim, dogrulama, time.time(), 0.0
    isle = isle or (lambda x, eg: x)
    for t in range(1, tur + 1):
        ag.train()
        top, sira = 0.0, torch.randperm(len(Xe), generator=u)
        for i in range(0, len(Xe), boyut):
            j = sira[i:i + boyut]
            if len(j) < 2:
                continue
            op.zero_grad()
            l = kayip(ag(isle(Xe[j].to(cihaz), True)), ye[j].to(cihaz))
            l.backward()
            torch.nn.utils.clip_grad_norm_(ag.parameters(), 5.0)
            op.step()
            top += l.item() * len(j)
        ag.eval()
        with torch.no_grad():
            dk = sum(kayip(ag(isle(Xd[i:i + 512].to(cihaz), False)), yd[i:i + 512].to(cihaz)).item() * len(Xd[i:i + 512]) for i in range(0, len(Xd), 512)) / len(Xd)
        if not np.isfinite(dk):
            raise ValueError("Eğitim ıraksadı. Verideki aşırı uç değerleri denetleyin veya klasik modelleri kullanın.")
        gecmis.append((top / len(Xe), dk))
        plan.step(dk)
        if dk < en - 1e-5:
            en, bekle, en_iyi = dk, 0, {k: v.detach().cpu().clone() for k, v in ag.state_dict().items()}
        else:
            bekle += 1
        if time.time() - son > 2 or t == tur or bekle >= sabir:
            son = time.time()
            adim(f"{ad}: tur {t}/{tur}, doğrulama kaybı {dk:.4f}")
        if bekle >= sabir or time.time() - bas > sure:
            break
    ag.load_state_dict(en_iyi)
    ag.eval()
    return gecmis


def kayip_sekli(gecmis: list) -> None:
    fig, ax = plt.subplots(figsize=(6, 3.6), layout="constrained")
    x = range(1, len(gecmis) + 1)
    ax.plot(x, [g[0] for g in gecmis], color=RENK[0], label="Eğitim")
    ax.plot(x, [g[1] for g in gecmis], color=RENK[1], label="Doğrulama")
    ax.set(xlabel="Tur", ylabel="Kayıp", title="Öğrenme eğrisi")
    ax.legend()
    kaydet(fig, "ogrenme-egrisi")


def cikti_al(torch, ag, cihaz, X, isle=None) -> np.ndarray:
    isle = isle or (lambda x, eg: x)
    with torch.no_grad():
        return np.concatenate([ag(isle(X[i:i + 512].to(cihaz), False)).cpu().numpy() for i in range(0, len(X), 512)])


def yumusak(z: np.ndarray) -> np.ndarray:
    z = np.exp(z - z.max(axis=1, keepdims=True))
    return z / z.sum(axis=1, keepdims=True)
