"""Tablodan tahmin: klasik modelleri karşılaştırır, en iyisini hiç görmediği veride sınar ve kaydeder."""
import joblib
import numpy as np
import pandas as pd
from ortak import *
from sklearn.base import clone
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.pipeline import Pipeline

AD = {"dogrusal": "Doğrusal model", "knn": "En yakın komşu", "naive_bayes": "Naive Bayes", "karar_agaci": "Karar ağacı", "rastgele_orman": "Rastgele orman",
      "gradyan_artirma": "Gradyan artırma", "svm": "Destek vektör makinesi", "xgboost": "XGBoost"}


def model(ad: str, sinif: bool, dengele: bool):
    from sklearn import ensemble as E, linear_model as L, naive_bayes as B, neighbors as N, svm as S, tree as T
    w = {"class_weight": "balanced"} if dengele else {}
    t = {"random_state": TOHUM}
    if ad == "xgboost":
        import xgboost as X
        return (X.XGBClassifier if sinif else X.XGBRegressor)(n_estimators=400, learning_rate=0.05, max_depth=5, subsample=0.8, colsample_bytree=0.8, **t)
    return {
        "dogrusal": lambda: L.LogisticRegression(max_iter=3000, **w) if sinif else L.RidgeCV(np.logspace(-3, 3, 13)),
        "knn": lambda: N.KNeighborsClassifier(11, weights="distance") if sinif else N.KNeighborsRegressor(11, weights="distance"),
        "naive_bayes": lambda: B.GaussianNB(),
        "karar_agaci": lambda: T.DecisionTreeClassifier(max_depth=5, min_samples_leaf=5, **w, **t) if sinif else T.DecisionTreeRegressor(max_depth=6, min_samples_leaf=5, **t),
        "rastgele_orman": lambda: E.RandomForestClassifier(300, min_samples_leaf=2, n_jobs=-1, **w, **t) if sinif else E.RandomForestRegressor(300, min_samples_leaf=2, max_features=0.5, n_jobs=-1, **t),
        "gradyan_artirma": lambda: E.HistGradientBoostingClassifier(learning_rate=0.06, **w, **t) if sinif else E.HistGradientBoostingRegressor(learning_rate=0.06, **t),
        "svm": lambda: S.SVC(**w, **t) if sinif else S.SVR(C=10),
    }[ad]()


ARAMA = {
    "dogrusal": {"C": np.logspace(-3, 2, 30)}, "knn": {"n_neighbors": range(3, 60, 2), "p": [1, 2]}, "karar_agaci": {"max_depth": range(2, 16), "min_samples_leaf": range(2, 60)},
    "rastgele_orman": {"max_features": [0.2, 0.35, 0.5, 0.8, "sqrt"], "min_samples_leaf": [1, 2, 4, 8, 16], "max_depth": [None, 6, 12, 20]},
    "gradyan_artirma": {"learning_rate": [0.02, 0.04, 0.07, 0.12], "max_leaf_nodes": [7, 15, 31, 63], "min_samples_leaf": [5, 10, 20, 50], "l2_regularization": [0, 0.1, 1, 10], "max_iter": [150, 300, 500]},
    "svm": {"C": np.logspace(-1, 2, 20), "gamma": ["scale", 0.003, 0.01, 0.03, 0.1]},
    "xgboost": {"learning_rate": [0.02, 0.05, 0.1], "max_depth": [3, 4, 6, 8], "min_child_weight": [1, 3, 8], "subsample": [0.6, 0.8, 1], "n_estimators": [200, 400, 700]}}


def sozel(m, sinif):
    """Bazı modeller sınıf adı yerine boş kalan sınıf numarası istemez; tahminler sınıf sırasıyla döner."""
    return m.astype(int) if sinif else m


def olasilik(b, X, n):
    if not hasattr(b, "predict_proba"):
        return None
    p, out = b.predict_proba(X), np.zeros((len(X), n))
    out[:, b.classes_.astype(int)] = p
    return out


def is_():
    A = ayar_oku()
    d, bos, y, sinif, sn = hedef_hazirla(veri_oku(A), A)
    X, saatli = tarih_ac(d[A["ozellikler"]])
    e, s, ic, aciklama = ayir(d, y, sinif, A)
    ana = ANA(sinif)
    dengele = sinif and np.bincount(y).min() / len(y) < 0.5 / len(sn)
    secili = A.get("modeller") or ["dogrusal", "knn", "karar_agaci", "rastgele_orman", "gradyan_artirma"] + (["svm"] if len(e) <= 5000 else [])
    if len(e) > 20000:
        cik = [m for m in secili if m in ("svm", "knn")]
        secili = [m for m in secili if m not in cik] or ["gradyan_artirma"]
        if cik:
            A.setdefault("notlar", []).append(f"Veri büyük olduğu için {', '.join(AD[m] for m in cik)} denenmedi.")
    # Çok büyük veride karşılaştırma örneklemle yapılır; seçilen model bütün eğitim verisiyle kurulur.
    kis = 40000
    if len(e) > kis:
        r = np.random.default_rng(TOHUM)
        ic = [(a if len(a) <= kis else np.sort(r.choice(a, kis, replace=False)), b) for a, b in ic]
        A.setdefault("notlar", []).append(f"Karşılaştırma her katta {kis} satırlık örneklemle yapıldı, seçilen model bütün eğitim verisiyle kuruldu.")
    on, Xe, ye = on_isleme(X.iloc[e], sinif), X.iloc[e], y[e]
    # Ön işleme her katta bir kez yapılır; modeller aynı hazır veriyi paylaşır.
    adaylar = {"taban": DummyClassifier() if sinif else DummyRegressor(), **{m: model(m, sinif, dengele) for m in secili if sinif or m != "naive_bayes"}}
    skor, hata, son = {a: [] for a in adaylar}, {}, len(ic) * len(adaylar)
    for k, (a, b) in enumerate(ic):
        o = clone(on)
        Xa, Xb = o.fit_transform(Xe.iloc[a], ye[a]), o.transform(Xe.iloc[b])
        for j, (ad, m) in enumerate(adaylar.items()):
            if ad in hata:
                continue
            if ad != "taban":
                adim(f"{AD[ad]} deneniyor, kat {k + 1}/{len(ic)}", k * len(adaylar) + j + 1, son)
            try:
                skor[ad].append(olc(ye[b], sozel(clone(m).fit(Xa, ye[a]).predict(Xb), sinif), sinif))
            except ValueError as h:
                hata[ad] = str(h).split("\n")[0][:160]
    ort = {a: {o: float(np.nanmean([v[o] for v in l])) for o in l[0]} for a, l in skor.items() if a not in hata}
    sirali = sorted((a for a in ort if a != "taban"), key=lambda a: ort[a][ana], reverse=sinif)
    if not sirali:
        raise ValueError("Hiçbir model kurulamadı: " + "; ".join(f"{AD[a]}: {h}" for a, h in hata.items()))
    en = sirali[0]
    boru = Pipeline([("on", clone(on)), ("model", clone(adaylar[en]))])
    arama_notu = ""
    if A.get("ince_ayar"):
        uz = dict(ARAMA.get(en, {}))
        if en == "dogrusal" and not sinif:
            uz = {}
        if uz:
            from sklearn.model_selection import ParameterSampler
            P = list(ParameterSampler(uz, int(A.get("deneme") or 20), random_state=TOHUM))
            hazir = []
            for a, b in ic:
                o = clone(on)
                hazir.append((o.fit_transform(Xe.iloc[a], ye[a]), ye[a], o.transform(Xe.iloc[b]), ye[b]))
            iyi, iyi_p = ort[en][ana], {}
            for i, p in enumerate(P, 1):
                v = float(np.mean([olc(yb, sozel(clone(adaylar[en]).set_params(**p).fit(Xa, ya).predict(Xb), sinif), sinif)[ana] for Xa, ya, Xb, yb in hazir]))
                adim(f"{AD[en]} ayarları aranıyor, en iyi {ana} {s3(iyi)}", i, len(P))
                if iyi_mi(v, iyi, sinif):
                    iyi, iyi_p = v, p
            boru.set_params(**{f"model__{k}": v for k, v in iyi_p.items()})
            arama_notu = f"{len(P)} ayar denendi. " + (f"En iyisi {ana} değerini {s3(ort[en][ana])} yerine {s3(iyi)} yaptı: {', '.join(f'{k}={v}' for k, v in iyi_p.items())}." if iyi_p else "Varsayılan ayarlardan iyisi bulunamadı.")
    adim("Seçilen model test verisinde sınanıyor")
    boru.fit(Xe, ye)
    t = sozel(boru.predict(X.iloc[s]), sinif)
    tb = adaylar["taban"].fit(Xe, ye).predict(X.iloc[s])
    test, m = test_raporu(y[s], t, tb, olasilik(boru, X.iloc[s], len(sn)) if sinif else None, sinif, sn, A, AD[en])

    b = ["", f"{len(d)} satır, {len(A['ozellikler'])} sütun, hedef: **{A['hedef']}** ({'sınıflandırma, ' + str(len(sn)) + ' sınıf' if sinif else 'sayı tahmini'}). {aciklama}" + (" Az görülen sınıfa eğitimde daha çok ağırlık verildi." if dengele else ""), test]
    kars = [[("**" + AD[a] + "**" if a == en else AD.get(a, "Taban")), *(f"{s3(ort[a][o])} ± {s3(float(np.nanstd([v[o] for v in skor[a]])))}" for o in ort[a])] for a in [*sirali, "taban"]]
    b.append("## Model karşılaştırması\nEğitim verisindeki doğrulama katlarının ortalaması ± standart sapması.\n\n" + md(["Model", *ort[en]], kars) + (f"\n\n{arama_notu}" if arama_notu else ""))
    if len(sirali) > 1:
        fark = np.array([p[ana] - q[ana] for p, q in zip(skor[en], skor[sirali[1]])]) * (1 if sinif else -1)
        if len(fark) > 1 and fark.mean() < 2 * fark.std(ddof=1) / np.sqrt(len(fark)):
            b.append(f"{AD[en]} ile {AD[sirali[1]]} arasındaki fark, katlar arasındaki oynamadan ayırt edilemiyor; ikisi de seçilebilir.")
    for a, h in hata.items():
        A.setdefault("notlar", []).append(f"{AD[a]} çalışmadı: {h}")

    if A["dogrulama"] == "grup":
        from sklearn.model_selection import GroupKFold, LeaveOneGroupOut
        g = d[A["grup"]].astype(str).to_numpy()
        ng = len(np.unique(g))
        bol = list((LeaveOneGroupOut() if ng <= 30 else GroupKFold(10)).split(X, y, g))
        tah = np.empty(len(y))
        for i, (a, c) in enumerate(bol, 1):
            adim("Her grup sırayla dışarıda bırakılıyor", i, len(bol))
            tah[c] = clone(boru).fit(X.iloc[a], y[a]).predict(X.iloc[c])
        sat = sorted(((x, int((g == x).sum()), olc(y[g == x], sozel(tah[g == x], sinif), sinif)) for x in np.unique(g)), key=lambda z: z[2][ana], reverse=sinif)
        hepsi_ = olc(y, sozel(tah, sinif), sinif)
        cok = len(sat) > 30
        goster = sat[:10] + sat[-10:] if cok else sat
        b.append(f"## Gruplara göre başarı ({A['grup']})\nHer grup, modelin onu hiç görmediği durumda tahmin edildi." + (" En iyi ve en kötü 10 grup:" if cok else "") + "\n\n" + md([A["grup"], "Satır", *hepsi_], [[x, n, *(s3(v) for v in o.values())] for x, n, o in goster] + [["**Hepsi**", len(y), *(s3(v) for v in hepsi_.values())]]) + ("" if sinif else f"\n\n'Hepsi' satırındaki R², gruplar arasındaki farkı da içerir; bir {A['grup']} içindeki başarı için satırlara bakın."))
        yaz(pd.DataFrame([{A["grup"]: x, "satır": n, **o} for x, n, o in sat]), "gruplara-gore")

    adim("Sütunların etkisi ölçülüyor")
    from sklearn.inspection import permutation_importance
    i = s if len(s) <= 2000 else np.random.default_rng(TOHUM).choice(s, 2000, replace=False)
    o = permutation_importance(boru, X.iloc[i], y[i], n_repeats=8, random_state=TOHUM, scoring="f1_macro" if sinif else "neg_root_mean_squared_error")
    sira = np.argsort(-o.importances_mean)[:15]
    b.append(f"## Hangi sütun ne kadar etkili\nSütun karıştırılınca {ana} değerinin ne kadar kötüleştiği (test verisinde). Etki, neden-sonuç anlamına gelmez; birbirine benzeyen sütunlar etkiyi paylaşır.\n\n" + md(["Sütun", "Kötüleşme", "SS"], [[X.columns[j], s3(o.importances_mean[j]), s3(o.importances_std[j])] for j in sira]))
    fig, ax = plt.subplots(figsize=(6.4, 1.2 + 0.3 * len(sira)), layout="constrained")
    ax.barh([X.columns[j][:38] for j in sira[::-1]], o.importances_mean[sira[::-1]], xerr=o.importances_std[sira[::-1]], height=0.6, color=RENK[0], error_kw={"ecolor": SOLUK, "elinewidth": 1})
    ax.grid(axis="y", visible=False)
    ax.set(xlabel=f"{ana} kötüleşmesi", title="Sütunların etkisi")
    kaydet(fig, "sutun-etkisi")
    if en == "karar_agaci":
        from sklearn.tree import export_text
        adlar = [x.split("__", 1)[1] for x in boru["on"].get_feature_names_out()]
        A.setdefault("notlar", []).append("Karar ağacının kuralları kurallar.txt dosyasında; sayılar ölçeklenmiş değerlerdir.")
        (CIKTI / "kurallar.txt").write_text(export_text(boru["model"], feature_names=adlar), encoding="utf-8")

    tt = d.iloc[s].copy()
    tt["tahmin"] = [sn[v] for v in t] if sinif else t
    if not sinif:
        tt["hata"] = t - y[s]
    yaz(tt, "test-tahminleri")
    adim("Model bütün veriyle yeniden kurulup kaydediliyor")
    boru.fit(X, y)
    joblib.dump({"tur": "tablo", "boru": boru, "ozellikler": A["ozellikler"], "turler": {c: A["turler"][c] for c in A["ozellikler"]}, "saatli": saatli, "hedef": A["hedef"], "siniflar": sn, "model": AD[en]}, CIKTI / "model.joblib", compress=3)
    if len(bos):
        q = bos.copy()
        v = sozel(boru.predict(tarih_ac(bos[A["ozellikler"]], saatli)[0]), sinif)
        q[A["hedef"]] = [sn[i] for i in v] if sinif else v
        yaz(q, "bos-hedef-tahminleri")
        b.append(f"Hedefi boş olan {len(bos)} satır için tahmin üretildi: bos-hedef-tahminleri.xlsx.")
    b.append(notlar(A))
    b.append("Kaydedilen model, sınamadan sonra bütün satırlarla yeniden eğitildi.")
    bitir(f"{A['hedef']} tahmini", b, {"betik": "tablo", "model": AD[en], "hedef": A["hedef"], "dogrulama": A["dogrulama"], "olcu": m, "taban": olc(y[s], tb, sinif)})


if __name__ == "__main__":
    calistir(is_)
