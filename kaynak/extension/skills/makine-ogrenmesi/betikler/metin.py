"""Metin sınıflandırma: sözcük ve harf parçalarından (TF-IDF) sınıfı öğrenir."""
import joblib
import numpy as np
from ortak import *
from sklearn.base import clone
from sklearn.pipeline import make_pipeline, make_union

AD = {"dogrusal": "Lojistik regresyon", "svm": "Doğrusal SVM", "naive_bayes": "Naive Bayes"}
KUCUK = str.maketrans({"I": "ı", "İ": "i"})


def is_():
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.naive_bayes import ComplementNB
    from sklearn.svm import LinearSVC
    A = ayar_oku()
    A["gorev"] = "siniflandirma"
    m_ = A["metin"]
    d, bos, y, _, sn = hedef_hazirla(veri_oku(A), A)
    duz = lambda s: s.fillna("").astype(str).map(lambda x: x.translate(KUCUK).lower()).to_numpy()
    X = duz(d[m_])
    e, s, ic, aciklama = ayir(d, y, True, A)
    tekrar = len(set(X[e]) & set(X[s]))
    if tekrar and A["dogrulama"] == "rastgele":
        A.setdefault("notlar", []).append(f"{tekrar} metin hem eğitimde hem testte birebir geçiyor; gerçek başarı daha düşük olabilir.")
    on = lambda: make_union(TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=60000, sublinear_tf=True, lowercase=False, token_pattern=r"(?u)\b\w\w+\b"),
                            TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2, max_features=60000, sublinear_tf=True, lowercase=False))
    adaylar = {"dogrusal": LogisticRegression(C=5, max_iter=2000, class_weight="balanced"), "svm": LinearSVC(C=0.5, class_weight="balanced"), "naive_bayes": ComplementNB(alpha=0.3)}
    adaylar = {a: m for a, m in adaylar.items() if a in (A.get("modeller") or adaylar)} or adaylar
    skor = {a: [] for a in adaylar}
    for k, (a, b) in enumerate(ic):
        o = on()
        Xa, Xb = o.fit_transform(X[e][a]), o.transform(X[e][b])
        for ad, m in adaylar.items():
            adim(f"{AD[ad]} deneniyor, kat {k + 1}/{len(ic)}")
            skor[ad].append(olc(y[e][b], clone(m).fit(Xa, y[e][a]).predict(Xb), True))
    ort = {a: {o: float(np.mean([v[o] for v in l])) for o in l[0]} for a, l in skor.items()}
    sirali = sorted(ort, key=lambda a: -ort[a]["F1 (makro)"])
    en = sirali[0]
    boru = make_pipeline(on(), clone(adaylar[en])).fit(X[e], y[e])
    t = boru.predict(X[s])
    test, m = test_raporu(y[s], t, np.full(len(s), np.bincount(y[e]).argmax()), boru.predict_proba(X[s]) if hasattr(boru[-1], "predict_proba") else None, True, sn, A, AD[en])
    tt = d.iloc[s].copy()
    tt["tahmin"] = [sn[i] for i in t]
    tt["doğru mu"] = np.where(t == y[s], "evet", "hayır")
    yaz(tt.sort_values("doğru mu", ascending=False), "test-tahminleri")
    # Okunur olsun diye yalnızca sözcüklerle kurulan ayrı bir modelin en ağır sözcükleri.
    v = TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=60000, sublinear_tf=True, lowercase=False, token_pattern=r"(?u)\b\w\w+\b")
    k = LogisticRegression(max_iter=2000, class_weight="balanced").fit(v.fit_transform(X[e]), y[e]).coef_
    ad, K = np.array(v.get_feature_names_out()), np.vstack([-k[0], k[0]]) if len(k) == 1 else k
    soz = [[c, ", ".join(ad[np.argsort(-K[i])[:10]])] for i, c in enumerate(sn[:25])]
    boru.fit(X, y)
    joblib.dump({"tur": "metin", "boru": boru, "metin": m_, "ozellikler": [m_], "turler": {m_: "metin"}, "hedef": A["hedef"], "siniflar": sn, "model": AD[en]}, CIKTI / "model.joblib", compress=3)
    b = [f"{len(d)} metin ({m_}), hedef: **{A['hedef']}**, {len(sn)} sınıf. {aciklama}", test,
         "## Model karşılaştırması\n" + md(["Model", *ort[en]], [["**" + AD[a] + "**" if a == en else AD[a], *(s3(x) for x in ort[a].values())] for a in sirali]),
         "## Sınıfı belirleyen sözcükler\n" + md(["Sınıf", "Sözcükler"], soz), "Yanlış tahmin edilen metinler test-tahminleri dosyasının başında."]
    if len(bos):
        q = bos.copy()
        q[A["hedef"]] = [sn[i] for i in boru.predict(duz(bos[m_]))]
        b.append(f"Hedefi boş olan {len(bos)} metin için tahmin üretildi: {yaz(q, 'bos-hedef-tahminleri')}.")
    bitir(f"{A['hedef']} (metin sınıflandırma)", [*b, notlar(A)], {"betik": "metin", "model": AD[en], "hedef": A["hedef"], "dogrulama": A["dogrulama"], "olcu": m})


if __name__ == "__main__":
    calistir(is_)
