"""Aykırı kayıtlar: olağan dışı satırları bulur ve hangi sütunun sıra dışı olduğunu söyler."""
import numpy as np
from ortak import *


def iliski(X: pd.DataFrame, sayi: list) -> dict:
    """Her sayı sütununu diğerlerinden tahmin eder. Olağan bağı bozan satırları (KDV tutara uymuyor gibi) yakalar: {sütun: (beklenen, sapma puanı)}."""
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.impute import SimpleImputer
    from sklearn.linear_model import HuberRegressor
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.model_selection import KFold, cross_val_predict
    Y, out = X.copy(), {}
    for c in Y:
        if not pd.api.types.is_numeric_dtype(Y[c]):
            Y[c] = pd.factorize(Y[c])[0].astype(float)
    j = np.arange(len(Y)) if len(Y) <= 50000 else np.sort(np.random.default_rng(TOHUM).choice(len(Y), 50000, replace=False))
    for i, c in enumerate(sayi[:25], 1):
        adim(f"Sütunlar arası bağlar: {c}", i, min(25, len(sayi)))
        var = j[Y[c].iloc[j].notna().to_numpy()]
        y = Y[c].iloc[var].to_numpy()
        if len(y) < 50 or Y.shape[1] < 2:
            continue
        # Doğrusal bağda (KDV = tutar x oran) ağaçlar uçlarda yanılır; iki yöntemden daha isabetli olan kullanılır.
        yon = [HistGradientBoostingRegressor(loss="absolute_error", max_iter=120, random_state=TOHUM), make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler(), HuberRegressor(max_iter=500))]
        p = min((cross_val_predict(m, Y.drop(columns=c).iloc[var], y, cv=KFold(5, shuffle=True, random_state=TOHUM)) for m in yon), key=lambda p: np.median(np.abs(y - p)))
        a = np.abs(y - p)
        if np.median(a) > 0.5 * np.median(np.abs(y - np.median(y))):    # diğer sütunlar bunu açıklamıyor
            continue
        z, b = np.zeros(len(Y)), np.full(len(Y), np.nan)
        z[var], b[var] = a / max(1.48 * np.median(a), 0.02 * float(np.std(y)), 1e-9), p
        out[c] = (b, z)
    return out


def is_():
    from sklearn.ensemble import IsolationForest
    from sklearn.neighbors import LocalOutlierFactor
    A = ayar_oku()
    d = veri_oku(A)
    if len(d) < 50:
        raise ValueError(f"{len(d)} satır var; olağan olanı öğrenmek için en az 50 satır gerekir.")
    X, _ = tarih_ac(d[A["ozellikler"]])
    X = X[[c for c in X if "(yıl)" not in c and "(gün)" not in c]]
    Z = on_isleme(X, False)
    M = Z.fit_transform(X, np.zeros(len(X)))
    adim("Yalıtma ormanı kuruluyor")
    r1 = pd.Series(-IsolationForest(n_estimators=400, random_state=TOHUM, n_jobs=-1).fit(M).score_samples(M)).rank(pct=True)
    adim("Komşularla karşılaştırılıyor")
    if len(M) <= 30000:
        L = LocalOutlierFactor(n_neighbors=min(35, len(M) // 4)).fit(M)
        r2 = pd.Series(-L.negative_outlier_factor_).rank(pct=True)
    else:
        r2 = r1
    skor = ((r1 + r2) / 2).to_numpy()
    oran = float(A.get("oran") or 0.01)
    k = max(5, min(int(round(oran * len(d))), 5000))
    sayi = [c for c in X if pd.api.types.is_numeric_dtype(X[c]) and X[c].nunique() > 2]
    bag = iliski(X, sayi)
    zz = np.max([z for _, z in bag.values()], axis=0) if bag else np.zeros(len(X))
    skor = np.where(zz > 8, 1 + np.minimum(zz, 1000) / 1000, skor)       # bozuk bağ, tek başına uç değerden önce gelir
    sira = np.argsort(-skor)[:k]
    ort = X[sayi].median()
    yay = (X[sayi].quantile(0.75) - X[sayi].quantile(0.25)).replace(0, np.nan).fillna(X[sayi].std()).replace(0, 1)
    sik = {c: X[c].value_counts(normalize=True) for c in X if not pd.api.types.is_numeric_dtype(X[c])}
    neden = []
    for i in sira:
        z = ((X[sayi].iloc[i] - ort) / yay).dropna()
        n = [(abs(v), f"{c} {'yüksek' if v > 0 else 'düşük'}: {s3(float(X[c].iloc[i]))} (olağan {s3(float(ort[c]))})") for c, v in z.items() if abs(v) > 1.5]
        n += [(4 if p[X[c].iloc[i]] < 0.01 else 2, f"{c} seyrek görülen değer: {X[c].iloc[i]}") for c, p in sik.items() if isinstance(X[c].iloc[i], str) and p[X[c].iloc[i]] < 0.03]
        # Bağ iki yönlü bozulur; tek başına da olağan dışı olan sütun suçlanır.
        u = max(((z_[i], abs(X[c].iloc[i] - ort[c]) / yay[c], c) for c, (_, z_) in bag.items() if z_[i] > 8), key=lambda q: q[1], default=(0, 0, ""))
        n += [(100, f"{c} öteki sütunlarla uyuşmuyor: {s3(float(X[c].iloc[i]))} (beklenen yaklaşık {s3(float(b_[i]))})") for c, (b_, _) in bag.items() if c == u[2]]
        neden.append("; ".join(x for _, x in sorted(n, key=lambda q: -q[0])[:3]) or "tek tek olağan, birlikte seyrek görülen değerler")
    T = d.iloc[sira].copy()
    T.insert(0, "neden", neden)
    T.insert(0, "sıra dışılık", np.round(skor[sira], 3))
    T.insert(0, "satır", sira + 2)
    f = yaz(T, "aykiri-kayitlar")
    en = sorted(sayi, key=lambda c: -abs(((X[c].iloc[sira] - ort[c]) / yay[c])).mean())[:2]
    if len(en) == 2:
        fig, ax = plt.subplots(figsize=(6.4, 4.4), layout="constrained")
        o = np.setdiff1d(np.arange(len(d)), sira)
        ax.scatter(X[en[0]].iloc[o], X[en[1]].iloc[o], s=12, color="#b5b5b5", alpha=0.5, linewidth=0, label="Olağan")
        ax.scatter(X[en[0]].iloc[sira], X[en[1]].iloc[sira], s=30, color=RENK[1], marker="D", label="Sıra dışı")
        ax.set(xlabel=en[0], ylabel=en[1], title="En çok ayrışan iki sütun")
        ax.legend()
        kaydet(fig, "aykiri-kayitlar")
    b = [f"{len(d)} satır, {X.shape[1]} sütun incelendi; en sıra dışı **{k} kayıt** listelendi.", "## En sıra dışı kayıtlar\n" + md(["Satır", "Neden"], [[i + 2, n] for i, n in list(zip(sira, neden))[:15]]) + "\n\nSatır numarası, başlığı ilk satır sayan tablodaki yerdir.",
         f"Bu yöntem her veride bir liste çıkarır; listede olmak hata veya usulsüzlük demek değildir, elle bakılacak kayıtları sıralar. Kaç kaydın listeleneceğini oran belirler (şu an %{100 * oran:g}). Hepsi {f} dosyasında.", notlar(A)]
    bitir("Aykırı kayıtlar", b, {"betik": "anomali", "model": "Yalıtma ormanı ve yerel yoğunluk", "hedef": "", "olcu": {"Kayıt": k}})


if __name__ == "__main__":
    calistir(is_)
