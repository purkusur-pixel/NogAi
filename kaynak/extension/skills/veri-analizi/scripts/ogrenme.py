"""Temel makine öğrenmesi: sınıflandırma, regresyon, kümeleme, boyut indirgeme (scikit-learn)."""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grafik as G
from evren_sdk import cikti_yolu, girdi_yolu
from grafik import plt
from veri_oku import hazirla, md, sayisal, sutun

TOHUM = 42
MODEL = {"dogrusal": "Doğrusal / lojistik", "karar_agaci": "Karar ağacı", "rastgele_orman": "Rastgele orman", "gradyan_artirma": "Gradyan artırma", "svm": "Destek vektör makinesi", "knn": "k en yakın komşu", "naive_bayes": "Naive Bayes", "sinir_agi": "Yapay sinir ağı"}


def _model(ad, sinif):
    from sklearn import ensemble as E, linear_model as L, naive_bayes, neighbors as N, neural_network as NN, svm, tree
    return {
        "dogrusal": lambda: L.LogisticRegression(max_iter=3000) if sinif else L.Ridge(alpha=1e-6),
        "karar_agaci": lambda: tree.DecisionTreeClassifier(min_samples_leaf=5, random_state=TOHUM) if sinif else tree.DecisionTreeRegressor(min_samples_leaf=5, random_state=TOHUM),
        "rastgele_orman": lambda: E.RandomForestClassifier(300, random_state=TOHUM) if sinif else E.RandomForestRegressor(300, random_state=TOHUM),
        "gradyan_artirma": lambda: E.GradientBoostingClassifier(random_state=TOHUM) if sinif else E.GradientBoostingRegressor(random_state=TOHUM),
        "svm": lambda: svm.SVC(random_state=TOHUM) if sinif else svm.SVR(),
        "knn": lambda: N.KNeighborsClassifier() if sinif else N.KNeighborsRegressor(),
        "naive_bayes": lambda: naive_bayes.GaussianNB(),
        "sinir_agi": lambda: NN.MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=2000, random_state=TOHUM) if sinif else NN.MLPRegressor(hidden_layer_sizes=(64, 32), max_iter=2000, random_state=TOHUM),
    }[ad]()


def _on_isleme(X):
    from sklearn.compose import ColumnTransformer
    from sklearn.impute import SimpleImputer
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import OneHotEncoder, StandardScaler
    sayi = [c for c in X if pd.api.types.is_numeric_dtype(X[c])]
    kat = [c for c in X if c not in sayi]
    return ColumnTransformer([("s", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), sayi), ("k", make_pipeline(SimpleImputer(strategy="most_frequent"), OneHotEncoder(handle_unknown="ignore", sparse_output=False)), kat)])


def _ozellikler(d, l, hedef=""):
    if l:
        l = [sutun(d, c) for c in l]
        if hedef in l:
            raise ValueError("Hedef sütun özellikler arasında olamaz.")
        return l, []
    out, atilan = [], []
    for c in d.columns:
        if c == hedef:
            continue
        s, n = d[c], d[c].astype(str).nunique()
        sayi = pd.api.types.is_numeric_dtype(s)
        kimlik = n == len(d) and (not sayi or pd.api.types.is_integer_dtype(s))
        (atilan if n < 2 or kimlik or (not sayi and n > 30) or s.isna().mean() > 0.6 else out).append(c)
    if not out:
        raise ValueError("Kullanılabilecek özellik sütunu bulunamadı.")
    return out, atilan


def makine_ogrenmesi(dosya: str, hedef: str, ozellikler: list[str] | None = None, gorev: str = "", modeller: list[str] | None = None, test_orani: float = 0.2, kat: int = 5, tablo: str = "", filtre: list | None = None) -> str:
    """Modelleri çapraz doğrulamayla karşılaştırır, en iyisini ayrılmış test verisinde sınar."""
    import joblib
    from sklearn import metrics as M
    from sklearn.base import clone
    from sklearn.dummy import DummyClassifier, DummyRegressor
    from sklearn.inspection import permutation_importance
    from sklearn.model_selection import KFold, StratifiedKFold, cross_validate, train_test_split
    from sklearn.pipeline import Pipeline
    d, _ = hazirla(dosya, tablo, filtre)
    hedef = sutun(d, hedef)
    d = d[d[hedef].notna()]
    oz, atilan = _ozellikler(d, ozellikler, hedef)
    sayi = pd.api.types.is_numeric_dtype(d[hedef])
    sinif = gorev == "siniflandirma" or (gorev != "regresyon" and (not sayi or d[hedef].nunique() <= 10))
    X, y = d[oz].copy(), d[hedef].astype(str) if sinif else sayisal(d, hedef).astype(float)
    for c in X:
        if not pd.api.types.is_numeric_dtype(X[c]):
            X[c] = X[c].astype(object).where(X[c].notna(), np.nan)
    if sinif:
        n = y.value_counts()
        if len(n) < 2 or len(n) > 20:
            raise ValueError(f"Sınıflandırma için hedefte 2 ile 20 arası sınıf gerekir, {len(n)} var.")
        if n.min() < 4:
            raise ValueError(f"'{n.idxmin()}' sınıfında yalnızca {n.min()} örnek var; model kurmak için yetersiz.")
        if gorev == "" and sayi and d[hedef].nunique() <= 10:
            atilan_not = "Hedef az sayıda farklı sayı içerdiği için sınıflandırma yapıldı; sürekli bir ölçümse gorev alanına regresyon yazın."
        else:
            atilan_not = ""
    else:
        atilan_not = ""
    if len(d) < 30:
        raise ValueError(f"{len(d)} satır makine öğrenmesi için yetersiz (en az 30).")
    secili = [m for m in (modeller or ["dogrusal", "karar_agaci", "rastgele_orman", "gradyan_artirma", "svm", "knn"]) if sinif or m != "naive_bayes"]
    kotu = [m for m in secili if m not in MODEL]
    if kotu or not secili:
        raise ValueError(f"Bilinmeyen model: {', '.join(kotu)}. Seçenekler: {', '.join(MODEL)}")
    Xe, Xt, ye, yt = train_test_split(X, y, test_size=min(0.5, max(0.1, test_orani)), random_state=TOHUM, stratify=y if sinif else None)
    k = max(2, min(int(kat), 10, int(ye.value_counts().min()) if sinif else 10))
    bol = (StratifiedKFold if sinif else KFold)(k, shuffle=True, random_state=TOHUM)
    olcu = {"Doğruluk": "accuracy", "Dengeli doğruluk": "balanced_accuracy", "F1 (makro)": "f1_macro"} if sinif else {"R²": "r2", "OMH (MAE)": "neg_mean_absolute_error", "KOKH (RMSE)": "neg_root_mean_squared_error"}
    ana = "F1 (makro)" if sinif else "R²"
    on, tablo_, boru = _on_isleme(X), [], {}
    adaylar = {"taban": ("Taban çizgisi (" + ("en sık sınıf" if sinif else "ortalama") + ")", DummyClassifier() if sinif else DummyRegressor()), **{m: (MODEL[m], _model(m, sinif)) for m in secili}}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for a, (ad, m) in adaylar.items():
            print(f"{ad} deneniyor", file=sys.stderr)
            boru[a] = Pipeline([("on", clone(on)), ("m", m)])
            r = cross_validate(boru[a], Xe, ye, cv=bol, scoring=olcu)
            tablo_.append((a, ad, {o: (abs(r[f"test_{o}"].mean()) if olcu[o].startswith("neg") else r[f"test_{o}"].mean(), r[f"test_{o}"].std()) for o in olcu}))
        en = max((t for t in tablo_ if t[0] != "taban"), key=lambda t: t[2][ana][0])
        b = boru[en[0]].fit(Xe, ye)
        tah = b.predict(Xt)
        onem = permutation_importance(b, Xt, yt, n_repeats=20, random_state=TOHUM, scoring=olcu[ana])
    s = [f"### {'Sınıflandırma' if sinif else 'Regresyon'}: {hedef}", f"{len(d)} satır, {len(oz)} özellik. Eğitim {len(Xe)}, test {len(Xt)}. {k} katlı çapraz doğrulama yalnızca eğitim verisinde yapıldı. Rastgelelik tohumu {TOHUM}." + (f" Kullanılmayan sütunlar: {', '.join(atilan)}." if atilan else "") + (f"\n{atilan_not}" if atilan_not else ""),
         "**Çapraz doğrulama (ortalama ± SS)**\n" + md(["Model", *olcu], [[ad, *(f"{v[o][0]:.3f} ± {v[o][1]:.3f}" for o in olcu)] for _, ad, v in tablo_])]
    if sinif:
        sn = sorted(y.unique())
        r = M.classification_report(yt, tah, labels=sn, output_dict=True, zero_division=0)
        s.append(f"**En iyi model: {en[1]}. Test verisindeki başarısı**\nDoğruluk {M.accuracy_score(yt, tah):.3f}, dengeli doğruluk {M.balanced_accuracy_score(yt, tah):.3f}, F1 (makro) {M.f1_score(yt, tah, average='macro'):.3f}"
                 + (f", ROC AUC {M.roc_auc_score(yt == sn[1], b.predict_proba(Xt)[:, 1] if hasattr(b, 'predict_proba') else b.decision_function(Xt)):.3f}" if len(sn) == 2 else "") + ".\n" + md(["Sınıf", "Kesinlik", "Duyarlılık", "F1", "n"], [[c, *(f"{r[c][z]:.3f}" for z in ("precision", "recall", "f1-score")), int(r[c]["support"])] for c in sn]))
    else:
        s.append(f"**En iyi model: {en[1]}. Test verisindeki başarısı**\nR² {M.r2_score(yt, tah):.3f}, OMH {M.mean_absolute_error(yt, tah):.3f}, KOKH {M.root_mean_squared_error(yt, tah):.3f}.")
    G.stil()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10.5, 4.4), layout="constrained")
    if sinif:
        c = M.confusion_matrix(yt, tah, labels=sn)
        a1.imshow(c, cmap=G.SIRALI); a1.grid(False); a1.spines[:].set_visible(False)
        a1.set_xticks(range(len(sn)), sn, rotation=30 if len(sn) > 4 else 0); a1.set_yticks(range(len(sn)), sn)
        for i in range(len(sn)):
            for j in range(len(sn)):
                a1.text(j, i, c[i, j], ha="center", va="center", color="white" if c[i, j] > c.max() / 2 else G.MUREKKEP)
        a1.set(xlabel="Tahmin edilen", ylabel="Gerçek"); a1.set_title("Karışıklık matrisi (test)")
    else:
        u = [min(yt.min(), tah.min()), max(yt.max(), tah.max())]
        a1.plot(u, u, color=G.SOLUK, linewidth=1.5, linestyle=(0, (6, 4))); a1.scatter(yt, tah, s=34, color=G.RENK[0], edgecolor="white", linewidth=0.8)
        a1.set(xlabel=f"Gerçek {hedef}", ylabel=f"Tahmin edilen {hedef}"); a1.set_title("Tahmin ve gerçek (test)")
    i = np.argsort(onem.importances_mean)[-12:]
    a2.barh([oz[j] for j in i], onem.importances_mean[i], height=0.55, color=G.RENK[0], xerr=onem.importances_std[i], error_kw={"ecolor": G.MUREKKEP, "elinewidth": 1, "capsize": 2})
    a2.grid(axis="y", visible=False); a2.set(xlabel=f"Karıştırılınca {ana} düşüşü"); a2.set_title("Özellik önemi (test)")
    f = G.bitir(fig, f"model-{hedef}", "png")
    m = cikti_yolu(f"model-{hedef}", "joblib")
    joblib.dump({"boru": b, "ozellikler": oz, "hedef": hedef, "model": en[1]}, m)
    s.append("**Özellik önemi (test, permütasyon)**\n" + md(["Özellik", f"{ana} düşüşü", "SS"], [[oz[j], f"{onem.importances_mean[j]:.4f}", f"{onem.importances_std[j]:.4f}"] for j in np.argsort(-onem.importances_mean)[:15]]))
    tb = tablo_[0][2][ana][0]
    if en[2][ana][0] - tb < 0.05:
        s.append("Uyarı: en iyi model taban çizgisinden belirgin biçimde iyi değil; bu özellikler hedefi açıklamıyor olabilir.")
    s.append(f"Şekil: {f}\nModel dosyası: {m}")
    return "\n\n".join(s)


def model_tahmin(model: str, dosya: str, tablo: str = "") -> str:
    """Kaydedilmiş modelle yeni veride tahmin yapar."""
    import joblib
    # joblib dosyası kod çalıştırabilir; yalnızca bu projede üretilen modeller açılır.
    f = girdi_yolu(model).resolve()
    from evren_sdk import calisma_klasoru, cikti_klasoru
    if f.suffix != ".joblib" or not any(k.resolve() in f.parents for k in (calisma_klasoru(), cikti_klasoru())):
        raise ValueError("Yalnızca bu çalışma klasöründe üretilen .joblib modeli kullanılabilir.")
    m = joblib.load(f)
    d, _ = hazirla(dosya, tablo)
    X = d[[sutun(d, c) for c in m["ozellikler"]]].copy()
    d[f"tahmin_{m['hedef']}"] = m["boru"].predict(X)
    c = cikti_yolu(f"tahmin-{Path(dosya).stem}", "xlsx")
    d.to_excel(c, index=False)
    return f"{len(d)} satır için tahmin yapıldı ({m['model']}): {c}"


def kumeleme(dosya: str, ozellikler: list[str] | None = None, kume_sayisi: int = 0, tablo: str = "", filtre: list | None = None) -> str:
    """K-ortalamalar kümeleme; küme sayısı verilmezse siluet skoruyla seçer."""
    from sklearn.cluster import KMeans
    from sklearn.decomposition import PCA
    from sklearn.metrics import silhouette_score
    from sklearn.preprocessing import StandardScaler
    d, _ = hazirla(dosya, tablo, filtre)
    l = [sutun(d, c) for c in ozellikler] if ozellikler else [c for c in _ozellikler(d, None)[0] if pd.api.types.is_numeric_dtype(d[c])]
    a = pd.DataFrame({c: sayisal(d, c) for c in l}).dropna()
    if len(l) < 2 or len(a) < 10:
        raise ValueError("Kümeleme için en az 2 sayısal sütun ve 10 eksiksiz satır gerekir.")
    z = StandardScaler().fit_transform(a)
    skor = {}
    for k in range(2, min(9, len(a) - 1)):
        m = KMeans(k, n_init=20, random_state=TOHUM).fit(z)
        skor[k] = (silhouette_score(z, m.labels_, sample_size=min(5000, len(z)), random_state=TOHUM), m)
    k = int(kume_sayisi) or max(skor, key=lambda i: skor[i][0])
    if k not in skor:
        raise ValueError(f"Küme sayısı 2 ile {max(skor)} arasında olmalı.")
    si, m = skor[k]
    a["küme"] = m.labels_ + 1
    p = PCA(2).fit(z)
    q = p.transform(z)
    G.stil()
    fig, ax = plt.subplots(figsize=(6.8, 4.6))
    for i in range(k):
        s = m.labels_ == i
        ax.scatter(*q[s].T, s=34, color=G.RENK[i], marker=G.ISARET[i], alpha=0.85, edgecolor="white", linewidth=0.7, label=f"Küme {i + 1} (n = {s.sum()})")
    ax.set(xlabel=f"1. bileşen (%{100 * p.explained_variance_ratio_[0]:.0f})", ylabel=f"2. bileşen (%{100 * p.explained_variance_ratio_[1]:.0f})")
    G._efsane(ax, k, "")
    f = G.bitir(fig, "kumeler", "png")
    c = cikti_yolu(f"kumeler-{Path(dosya).stem}", "xlsx")
    d.join(a["küme"]).to_excel(c, index=False)
    return (f"### K-ortalamalar kümeleme\n{len(a)} satır, {len(l)} özellik (standartlaştırıldı). {k} küme ({'istenen' if kume_sayisi else 'en yüksek siluet'}), siluet = {si:.3f}.\n\n" + md(["k", "Siluet"], [[i, f"{v[0]:.3f}"] for i, v in skor.items()]) + "\n\nKüme ortalamaları:\n" + md(["Küme", "n", *l], [[i, len(g), *(f"{g[c].mean():.2f}" for c in l)] for i, g in a.groupby("küme")])
            + ("\n\nSiluet 0.25'in altında; veride belirgin bir küme yapısı görünmüyor." if si < 0.25 else "") + f"\n\nŞekil: {f}\nKüme etiketli veri: {c}")


def boyut_indirgeme(dosya: str, ozellikler: list[str] | None = None, renk: str = "", tablo: str = "", filtre: list | None = None) -> str:
    """Temel bileşenler analizi (PCA)."""
    from sklearn.decomposition import PCA
    from sklearn.preprocessing import StandardScaler
    d, _ = hazirla(dosya, tablo, filtre)
    renk = sutun(d, renk) if renk else ""
    l = [sutun(d, c) for c in ozellikler] if ozellikler else [c for c in _ozellikler(d, None, renk)[0] if pd.api.types.is_numeric_dtype(d[c])]
    a = pd.DataFrame({c: sayisal(d, c) for c in l}).dropna()
    if len(l) < 2 or len(a) < 5:
        raise ValueError("PCA için en az 2 sayısal sütun ve 5 eksiksiz satır gerekir.")
    p = PCA(min(len(l), len(a), 10)).fit(StandardScaler().fit_transform(a))
    q = p.transform(StandardScaler().fit_transform(a))
    v, n = p.explained_variance_ratio_, min(5, p.n_components_)
    G.stil()
    fig, ax = plt.subplots(figsize=(6.8, 4.6))
    g = d.loc[a.index, renk].astype(str) if renk else pd.Series("", index=a.index)
    gl = G._sirala(g, 3, renk)
    for i, x in enumerate(gl):
        s = (g == x).to_numpy()
        ax.scatter(q[s, 0], q[s, 1], s=34, color=G.RENK[i], marker=G.ISARET[i], alpha=0.85, edgecolor="white", linewidth=0.7, label=x)
    ax.set(xlabel=f"1. bileşen (%{100 * v[0]:.1f})", ylabel=f"2. bileşen (%{100 * v[1]:.1f})")
    G._efsane(ax, len(gl), renk)
    f = G.bitir(fig, "pca", "png")
    return f"### Temel bileşenler analizi\n{len(a)} satır, {len(l)} değişken (standartlaştırıldı).\n\n" + md(["Bileşen", "Özdeğer", "Açıklanan %", "Birikimli %"], [[i + 1, f"{p.explained_variance_[i]:.3f}", f"{100 * v[i]:.1f}", f"{100 * v[:i + 1].sum():.1f}"] for i in range(len(v))]) + "\n\nBileşen katsayıları:\n" + md(["Değişken", *(f"B{i + 1}" for i in range(n))], [[c, *(f"{p.components_[i, j]:.3f}" for i in range(n))] for j, c in enumerate(l)]) + f"\n\nŞekil: {f}"
