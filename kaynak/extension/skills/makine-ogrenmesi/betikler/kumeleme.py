"""Kümeleme: benzer kayıtları gruplar, küme sayısını ve kümelerin kararlılığını denetler."""
import numpy as np
from ortak import *


def is_():
    from sklearn.cluster import HDBSCAN, KMeans
    from sklearn.decomposition import PCA
    from sklearn.metrics import adjusted_rand_score, silhouette_score
    A = ayar_oku()
    d = veri_oku(A)
    X, _ = tarih_ac(d[A["ozellikler"]])
    for c in [c for c in X if not pd.api.types.is_numeric_dtype(X[c]) and X[c].nunique() > 20]:
        A.setdefault("notlar", []).append(f"'{c}' çok çeşitli olduğu için kullanılmadı.")
        X = X.drop(columns=c)
    if X.shape[1] < 2 or len(X) < 20:
        raise ValueError("Kümeleme için en az 2 uygun sütun ve 20 satır gerekir.")
    sayi = [c for c in X if pd.api.types.is_numeric_dtype(X[c])]
    for c in sayi:                                                  # tutar gibi uzun kuyruklu sütunlarda tek uç değer küme olmasın
        if X[c].min() >= 0 and X[c].skew() > 2:
            X[c] = np.log1p(X[c])
            A.setdefault("notlar", []).append(f"'{c}' uzun kuyruklu olduğu için logaritması alındı.")
    Z = on_isleme(X, False).fit_transform(X, np.zeros(len(X)))
    r = np.random.default_rng(TOHUM)
    say = int(A.get("kume_sayisi") or 0)
    sat, mod = [], {}
    for k in range(2, max(9, say + 1)):
        if k >= len(Z) // 5:
            break
        adim(f"{k} küme deneniyor")
        m = KMeans(k, n_init=10, random_state=TOHUM).fit(Z)
        ari = []
        for t in range(8):                                          # yarısıyla yeniden kurulunca aynı kümeler çıkıyor mu
            j = r.choice(len(Z), len(Z) // 2, replace=False)
            ari.append(adjusted_rand_score(m.labels_, KMeans(k, n_init=3, random_state=t).fit(Z[j]).predict(Z)))
        mod[k] = m
        sat.append((k, silhouette_score(Z, m.labels_, sample_size=min(5000, len(Z)), random_state=TOHUM), float(np.mean(ari)), int(np.bincount(m.labels_).min())))
    if say and say not in mod:
        raise ValueError(f"Bu veride küme sayısı 2 ile {max(mod)} arasında olabilir.")
    kararli = [x for x in sat if x[2] >= 0.75] or sat
    k = say or max(kararli, key=lambda x: x[1])[0]
    si, ka = next((x[1], x[2]) for x in sat if x[0] == k)
    et = mod[k].labels_
    yeni = np.empty(k, int)
    yeni[np.argsort(-np.bincount(et))] = np.arange(1, k + 1)         # 1 en büyük küme
    d["küme"] = yeni[et]
    adim("Yoğunluğa göre denetleniyor")
    hd = HDBSCAN(min_cluster_size=max(5, len(Z) // 50), copy=True).fit(Z if len(Z) <= 20000 else Z[r.choice(len(Z), 20000, replace=False)]).labels_
    prof, asil = [], d[A["ozellikler"]]
    for c in X:
        if c in sayi and c in asil:
            v = d.groupby("küme")[c].median()
            g = float(asil[c].std()) or 1
            prof.append((float(d.groupby("küme")[c].mean().std() / g), c, [s3(float(x)) for x in v]))
        elif c in asil:
            prof.append((float(pd.crosstab(d[c], d["küme"], normalize="columns").std(axis=1).max()), c, [f"{q.mode().iloc[0]} (%{100 * (q == q.mode().iloc[0]).mean():.0f})" if q.notna().any() else "" for _, q in d.groupby("küme")[c]]))
    prof.sort(key=lambda x: -(x[0] if np.isfinite(x[0]) else 0))
    p = PCA(2, random_state=TOHUM).fit(Z)
    q = p.transform(Z)
    fig, ax = plt.subplots(figsize=(6.8, 4.6), layout="constrained")
    for i in range(1, k + 1):
        j = (d["küme"] == i).to_numpy()
        ax.scatter(*q[j].T, s=16, alpha=0.6, linewidth=0, color=RENK[(i - 1) % 8], marker="os^DvPX*"[(i - 1) % 8], label=f"Küme {i} ({j.sum()})")
    ax.set(xlabel=f"1. bileşen (%{100 * p.explained_variance_ratio_[0]:.0f})", ylabel=f"2. bileşen (%{100 * p.explained_variance_ratio_[1]:.0f})", title="Kümeler")
    ax.legend(loc="upper left", bbox_to_anchor=(1, 1))
    kaydet(fig, "kumeler")
    f = yaz(d, "kumeli-veri")
    n = np.bincount(d["küme"])[1:]
    b = [f"{len(d)} satır, {X.shape[1]} sütun. **{k} küme** ({'istenen sayı' if say else 'en ayrık seçenek' if ka < 0.75 else 'en ayrık ve kararlı seçenek'}).",
         "## Küme sayısı\n" + md(["Küme", "Siluet", "Kararlılık", "En küçük küme"], [[x[0], s3(x[1]), s3(x[2]), x[3]] for x in sat]) + "\n\nSiluet 1'e yaklaştıkça kümeler ayrıktır. Kararlılık, verinin yarısıyla yeniden kurulunca aynı kümelerin ne kadar çıktığıdır (1: hep aynı).",
         "## Kümelerin özellikleri\nSayılarda ortanca, kategorilerde en sık değer. Kümeleri en çok ayıran sütun üstte.\n\n" + md(["Sütun", *(f"Küme {i + 1} ({x})" for i, x in enumerate(n))], [[c, *v] for _, c, v in prof[:20]])]
    if si < 0.25 or ka < 0.75:
        b.append("**Uyarı:** " + " ve ".join([*(["kümeler iç içe geçiyor"] if si < 0.25 else []), *(["veri biraz değişince kümeler de değişiyor"] if ka < 0.75 else [])]).capitalize() + "; bunları kesin gruplar değil, kaba bir bölme sayın.")
    if len(set(hd) - {-1}) < 2:
        b.append("Yoğunluğa bakan ikinci bir yöntem (HDBSCAN) belirgin grup bulmadı.")
    b += [f"Her satırın kümesi {f} dosyasında.", notlar(A)]
    bitir("Kümeleme", b, {"betik": "kumeleme", "model": f"{k} küme", "hedef": "", "olcu": {"Siluet": si, "Kararlılık": ka}})


if __name__ == "__main__":
    calistir(is_)
