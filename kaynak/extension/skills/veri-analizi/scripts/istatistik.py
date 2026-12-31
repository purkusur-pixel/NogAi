"""Veri inceleme ve istatistik testleri. Bütün sayılar scipy ve statsmodels ile hesaplanır."""
from __future__ import annotations

import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evren_sdk import cikti_yolu
from veri_oku import hazirla, md, oku, sayisal, sutun


def s2(x, n=2):
    return "" if x is None or pd.isna(x) else f"{x:.{n}f}"


def p_yaz(p):
    return "p < ,001" if p < 0.001 else f"p = {p:.3f}".replace("0.", ",", 1) if p < 1 else "p = 1,000"


def p_h(p):
    return "" if pd.isna(p) else "< 0.001" if p < 0.001 else f"{p:.3f}"


def veri_incele(dosya: str, tablo: str = "", satir: int = 5) -> str:
    """Verinin yapısını, eksiklerini ve ilk satırlarını gösterir."""
    d, b = oku(dosya, tablo)
    out = [f"{len(d)} satır, {len(d.columns)} sütun." + (f" Tablolar: {', '.join(b['tablolar'])}. Seçilen: {b['secilen']}." if b["tablolar"] else "") + f" Yinelenen satır: {int(d.astype(str).duplicated().sum())}."]
    l = []
    for c in d.columns[:120]:
        v = d[c].dropna()
        if pd.api.types.is_numeric_dtype(v) and not pd.api.types.is_bool_dtype(v):
            tur, oz = "sayı", f"{v.min():g} – {v.max():g}, ort. {v.mean():.2f}" if len(v) else ""
        else:
            tur, oz = "tarih" if pd.api.types.is_datetime64_any_dtype(v) else "metin", ", ".join(f"{k} ({n})" for k, n in v.astype(str).value_counts().head(4).items())
        if c in b["degerler"]:
            oz += " | kodlar: " + ", ".join(f"{k:g}={x}" if isinstance(k, float) else f"{k}={x}" for k, x in list(b["degerler"][c].items())[:8])
        l.append([c, b["etiketler"].get(c, ""), tur, int(d[c].isna().sum()), v.astype(str).nunique(), oz[:160]])
    out.append(md(["Sütun", "Açıklama", "Tür", "Eksik", "Farklı değer", "Özet"], l))
    if len(d.columns) > 120:
        out.append(f"İlk 120 sütun gösterildi. Kalanlar: {', '.join(d.columns[120:300])}")
    k = d.iloc[:max(0, min(20, int(satir))), :15]
    out.append("İlk satırlar:\n" + md(list(k.columns), [[str(x)[:40] for x in r] for r in k.itertuples(index=False)]))
    return "\n\n".join(out)


def _gruplar(d, y, g):
    y, g = sutun(d, y), sutun(d, g)
    a = pd.DataFrame({"y": sayisal(d, y), "g": d[g]}).dropna()
    k = [(str(ad), v["y"].to_numpy(float)) for ad, v in a.groupby("g", observed=True)]
    if len(k) < 2:
        raise ValueError(f"'{g}' sütununda en az iki grup olmalı.")
    if len(k) > 30:
        raise ValueError(f"'{g}' sütununda {len(k)} farklı değer var; grup değişkeni olarak uygun görünmüyor.")
    az = [ad for ad, v in k if len(v) < 2]
    if az:
        raise ValueError(f"Şu gruplarda 2'den az gözlem var: {', '.join(az)}")
    return k


def _bet_grup(k):
    return md(["Grup", "n", "Ort.", "SS", "Medyan", "Min", "Maks"], [[ad, len(v), s2(v.mean()), s2(v.std(ddof=1)), s2(np.median(v)), s2(v.min()), s2(v.max())] for ad, v in k])


def _normal(v):
    v = np.asarray(v, float)
    if len(v) < 3 or np.ptp(v) == 0:
        return None
    return stats.shapiro(v) if len(v) <= 5000 else stats.normaltest(v)


def _norm_not(k):
    r = [(ad, _normal(v)) for ad, v in k]
    kotu = [ad for ad, t in r if t is not None and t.pvalue < 0.05]
    l = "; ".join(f"{ad}: W = {t.statistic:.3f}, {p_yaz(t.pvalue)}" for ad, t in r if t is not None)
    return f"Normallik (Shapiro-Wilk): {l}." + (f" {', '.join(kotu)} için normallikten sapma var; parametrik olmayan testle de bakın." if kotu else " Normallikten anlamlı sapma yok.")


def _betimsel(d, x, g, **_):
    x = x or [c for c in d.columns if pd.api.types.is_numeric_dtype(d[c])]
    bolum = [("", d)] if not g else [(str(a), v) for a, v in d.groupby(sutun(d, g), observed=True)]
    l = []
    for c in x:
        for ad, v in bolum:
            s = sayisal(v, c).dropna()
            if len(s):
                l.append([sutun(d, c), *([ad] if g else []), len(s), s2(s.mean()), s2(s.std()), s2(s.median()), s2(s.min()), s2(s.max()), s2(s.skew()) if len(s) > 2 else "", s2(s.kurt()) if len(s) > 3 else ""])
    return md(["Değişken", *(["Grup"] if g else []), "n", "Ort.", "SS", "Medyan", "Min", "Maks", "Çarpıklık", "Basıklık"], l)


def _siklik(d, x, g, **_):
    out = []
    for c in x or []:
        s = d[sutun(d, c)]
        v = s.value_counts()
        out.append(f"**{sutun(d, c)}** (eksik: {int(s.isna().sum())})\n" + md(["Değer", "f", "%"], [[str(a), int(n), s2(100 * n / v.sum(), 1)] for a, n in v.head(50).items()] + [["Toplam", int(v.sum()), "100.0"]]))
    return "\n\n".join(out) or "Değişken seçin."


def _normallik(d, x, g, **_):
    l = []
    for c in x:
        for ad, v in ([("Tümü", sayisal(d, c).dropna())] if not g else [(str(a), sayisal(w, c).dropna()) for a, w in d.groupby(sutun(d, g), observed=True)]):
            t = _normal(v)
            l.append([c, ad, len(v), s2(t.statistic, 3) if t else "", p_h(t.pvalue) if t else "", s2(v.skew()), s2(v.kurt())])
    return md(["Değişken", "Grup", "n", "W", "p", "Çarpıklık", "Basıklık"], l) + "\n\np < 0.05 normallikten sapmayı gösterir. n > 5000 ise D'Agostino-Pearson K² kullanıldı. Büyük örneklemde küçük sapmalar da anlamlı çıkar; çarpıklık ve basıklığa da bakın."


def _d_ga(d, n1, n2):
    se = np.sqrt((n1 + n2) / (n1 * n2) + d * d / (2 * (n1 + n2)))
    return f"%95 GA [{d - 1.96 * se:.2f}, {d + 1.96 * se:.2f}]"


def _t(d, x, g, **_):
    out = []
    for c in x:
        k = _gruplar(d, c, g)
        if len(k) != 2:
            raise ValueError(f"t testi iki grup ister, '{g}' {len(k)} grup içeriyor. ANOVA kullanın veya süzgeçle iki grup seçin.")
        (a1, v1), (a2, v2) = k
        lev = stats.levene(v1, v2, center="median")
        t, w = stats.ttest_ind(v1, v2), stats.ttest_ind(v1, v2, equal_var=False)
        sec, ad = (w, "Welch t testi") if lev.pvalue < 0.05 else (t, "bağımsız örneklem t testi")
        n1, n2 = len(v1), len(v2)
        sp = np.sqrt(((n1 - 1) * v1.var(ddof=1) + (n2 - 1) * v2.var(ddof=1)) / (n1 + n2 - 2))
        dd, ga = (v1.mean() - v2.mean()) / sp if sp else np.nan, sec.confidence_interval()
        out.append(f"**{c}** ({a1} – {a2})\n{_bet_grup(k)}\n\n{_norm_not(k)}\nVaryans eşitliği (Levene, medyan): F = {lev.statistic:.2f}, {p_yaz(lev.pvalue)}; buna göre {ad} raporlandı.\n"
                   f"Sonuç: t({sec.df:.2f}) = {sec.statistic:.2f}, {p_yaz(sec.pvalue)}, ortalama farkı = {v1.mean() - v2.mean():.2f}, %95 GA [{ga.low:.2f}, {ga.high:.2f}], Cohen d = {dd:.2f} ({_d_ga(dd, n1, n2)}).")
    return "\n\n".join(out)


def _iki(d, x):
    if len(x or []) != 2:
        raise ValueError("Bu test iki sayısal sütun ister (ör. ön test, son test).")
    a = pd.DataFrame({"a": sayisal(d, x[0]), "b": sayisal(d, x[1])}).dropna()
    if len(a) < 3:
        raise ValueError("En az 3 tam çift gerekir.")
    return a["a"].to_numpy(float), a["b"].to_numpy(float)


def _t_es(d, x, g, **_):
    a, b = _iki(d, x)
    t, f = stats.ttest_rel(a, b), a - b
    ga = t.confidence_interval()
    return f"{_bet_grup([(x[0], a), (x[1], b)])}\n\n{_norm_not([('farklar', f)])}\nEşleştirilmiş t testi: t({len(a) - 1}) = {t.statistic:.2f}, {p_yaz(t.pvalue)}, ortalama farkı = {f.mean():.2f}, %95 GA [{ga.low:.2f}, {ga.high:.2f}], Cohen dz = {f.mean() / f.std(ddof=1):.2f}, n = {len(a)}."


def _wilcoxon(d, x, g, **_):
    a, b = _iki(d, x)
    f = a - b
    f = f[f != 0]
    t = stats.wilcoxon(a, b)
    r = stats.rankdata(abs(f))
    rb = (r[f > 0].sum() - r[f < 0].sum()) / r.sum()
    return f"{_bet_grup([(x[0], a), (x[1], b)])}\n\nWilcoxon işaretli sıralar testi: W = {t.statistic:.1f}, {p_yaz(t.pvalue)}, sıra-iki serili r = {rb:.2f}, n = {len(a)} (farkı sıfır olmayan {len(f)})."


def _t_tek(d, x, g, deger=0, **_):
    out = []
    for c in x:
        v = sayisal(d, c).dropna().to_numpy(float)
        t = stats.ttest_1samp(v, deger)
        ga = t.confidence_interval()
        out.append(f"{_bet_grup([(c, v)])}\n\nTek örneklem t testi (karşılaştırma değeri {deger:g}): t({len(v) - 1}) = {t.statistic:.2f}, {p_yaz(t.pvalue)}, ortalamanın %95 GA'sı [{ga.low:.2f}, {ga.high:.2f}], Cohen d = {(v.mean() - deger) / v.std(ddof=1):.2f}.")
    return "\n\n".join(out)


def _mwu(d, x, g, **_):
    out = []
    for c in x:
        k = _gruplar(d, c, g)
        if len(k) != 2:
            raise ValueError("Mann-Whitney U iki grup ister. Kruskal-Wallis kullanın.")
        (a1, v1), (a2, v2) = k
        t = stats.mannwhitneyu(v1, v2, alternative="two-sided")
        out.append(f"**{c}**\n{_bet_grup(k)}\n\nMann-Whitney U = {t.statistic:.1f}, {p_yaz(t.pvalue)}, sıra-iki serili r = {2 * t.statistic / (len(v1) * len(v2)) - 1:.2f} (artı değer {a1} grubunun daha yüksek olduğunu gösterir).")
    return "\n\n".join(out)


def _anova(d, x, g, **_):
    from statsmodels.stats.oneway import anova_oneway
    out = []
    for c in x:
        k = _gruplar(d, c, g)
        v = [b for _, b in k]
        n, m = sum(map(len, v)), np.concatenate(v).mean()
        ssb, ssw = sum(len(b) * (b.mean() - m) ** 2 for b in v), sum(((b - b.mean()) ** 2).sum() for b in v)
        dfb, dfw = len(v) - 1, n - len(v)
        t, lev = stats.f_oneway(*v), stats.levene(*v, center="median")
        msw = ssw / dfw
        s = f"**{c}**\n{_bet_grup(k)}\n\n{_norm_not(k)}\nVaryans eşitliği (Levene, medyan): F({dfb}, {dfw}) = {lev.statistic:.2f}, {p_yaz(lev.pvalue)}.\n"
        s += md(["Kaynak", "KT", "sd", "KO", "F", "p"], [["Gruplar arası", s2(ssb), dfb, s2(ssb / dfb), s2(t.statistic), p_h(t.pvalue)], ["Gruplar içi", s2(ssw), dfw, s2(msw), "", ""], ["Toplam", s2(ssb + ssw), n - 1, "", "", ""]])
        s += f"\n\nTek yönlü ANOVA: F({dfb}, {dfw}) = {t.statistic:.2f}, {p_yaz(t.pvalue)}, η² = {ssb / (ssb + ssw):.3f}, ω² = {max(0, (ssb - dfb * msw) / (ssb + ssw + msw)):.3f}."
        if lev.pvalue < 0.05:
            w = anova_oneway(v, use_var="unequal")
            s += f"\nVaryanslar eşit olmadığı için Welch ANOVA: F({w.df_num:.0f}, {w.df_denom:.2f}) = {w.statistic:.2f}, {p_yaz(w.pvalue)}."
        if len(v) > 2:
            esit = bool(lev.pvalue >= 0.05)
            h = stats.tukey_hsd(*v, equal_var=esit)
            ga = h.confidence_interval()
            s += f"\n\nİkili karşılaştırma ({'Tukey HSD' if esit else 'Games-Howell'}):\n" + md(["Karşılaştırma", "Ort. farkı", "%95 GA", "p"], [[f"{k[i][0]} – {k[j][0]}", s2(h.statistic[i, j]), f"[{ga.low[i, j]:.2f}, {ga.high[i, j]:.2f}]", p_h(h.pvalue[i, j])] for i, j in combinations(range(len(v)), 2)])
        out.append(s)
    return "\n\n".join(out)


def _kruskal(d, x, g, **_):
    from statsmodels.stats.multitest import multipletests
    out = []
    for c in x:
        k = _gruplar(d, c, g)
        v = [b for _, b in k]
        t, n = stats.kruskal(*v), sum(map(len, v))
        s = f"**{c}**\n{_bet_grup(k)}\n\nKruskal-Wallis: H({len(v) - 1}) = {t.statistic:.2f}, {p_yaz(t.pvalue)}, ε² = {t.statistic / (n - 1):.3f}."
        if len(v) > 2:
            r = stats.rankdata(np.concatenate(v))
            _, bag = np.unique(r, return_counts=True)
            duz = 1 - (bag ** 3 - bag).sum() / (n ** 3 - n)
            b = np.split(r, np.cumsum([len(q) for q in v])[:-1])
            c2 = list(combinations(range(len(v)), 2))
            z = [(b[i].mean() - b[j].mean()) / np.sqrt(duz * n * (n + 1) / 12 * (1 / len(b[i]) + 1 / len(b[j]))) for i, j in c2]
            p = multipletests([2 * stats.norm.sf(abs(q)) for q in z], method="holm")[1]
            s += "\n\nDunn testi (Holm düzeltmeli):\n" + md(["Karşılaştırma", "z", "p"], [[f"{k[i][0]} – {k[j][0]}", s2(q), p_h(w)] for (i, j), q, w in zip(c2, z, p)])
        out.append(s)
    return "\n\n".join(out)


def _q(c):
    return 'Q("' + c.replace("\\", "\\\\").replace('"', '\\"') + '")'


def _anova2(d, x, g, bagimsiz=None, **_):
    import statsmodels.formula.api as smf
    from statsmodels.stats.anova import anova_lm
    e = [sutun(d, z) for z in (bagimsiz or [])]
    if len(e) != 2:
        raise ValueError("İki yönlü ANOVA için bagimsiz alanına iki kategorik sütun yazın.")
    out = []
    for c in x:
        a = pd.DataFrame({"y": sayisal(d, c), "a": d[e[0]].astype("string"), "b": d[e[1]].astype("string")}).dropna()
        if (a.groupby(["a", "b"]).size().unstack(fill_value=0) == 0).any().any():
            raise ValueError("Bazı grup birleşimlerinde hiç gözlem yok; iki yönlü ANOVA hesaplanamaz.")
        t = anova_lm(smf.ols("y ~ C(a, Sum) * C(b, Sum)", a).fit(), typ=3)
        ad, ss = {"C(a, Sum)": e[0], "C(b, Sum)": e[1], "C(a, Sum):C(b, Sum)": f"{e[0]} × {e[1]}", "Residual": "Hata"}, t.loc["Residual", "sum_sq"]
        bet = a.groupby(["a", "b"])["y"].agg(["size", "mean", "std"]).reset_index()
        out.append(f"**{c}**\n" + md([*e, "n", "Ort.", "SS"], [[r.a, r.b, r.size if isinstance(r.size, int) else r[2], s2(r.mean) if not callable(r.mean) else s2(r[4]), s2(r[-1])] for r in bet.itertuples()]) + "\n\n"
                   + md(["Kaynak", "KT (Tip III)", "sd", "F", "p", "Kısmi η²"], [[ad[i], s2(r["sum_sq"]), int(r["df"]), s2(r["F"]), p_h(r["PR(>F)"]), "" if i == "Residual" else s2(r["sum_sq"] / (r["sum_sq"] + ss), 3)] for i, r in t.iterrows() if i in ad]))
    return "\n\n".join(out)


def _ki(d, x, g, **_):
    l = [*(x or []), *([g] if g else [])]
    if len(l) != 2:
        raise ValueError("Ki-kare testi iki kategorik sütun ister.")
    a, b = sutun(d, l[0]), sutun(d, l[1])
    t = pd.crosstab(d[a], d[b])
    if min(t.shape) < 2:
        raise ValueError("Her iki sütunda da en az iki farklı değer olmalı.")
    k, n = stats.chi2_contingency(t, correction=False), t.to_numpy().sum()
    s = md([f"{a} \\ {b}", *map(str, t.columns), "Toplam"], [[str(i), *(f"{int(v)} (%{100 * v / r.sum():.1f})" for v in r), int(r.sum())] for i, r in t.iterrows()])
    az = 100 * (k.expected_freq < 5).mean()
    s += f"\n\nPearson ki-kare: χ²({k.dof}, N = {n}) = {k.statistic:.2f}, {p_yaz(k.pvalue)}, Cramér V = {np.sqrt(k.statistic / (n * (min(t.shape) - 1))):.3f}. Beklenen frekansı 5'ten küçük hücre: %{az:.0f}."
    if t.shape == (2, 2):
        f = stats.fisher_exact(t)
        s += f"\nFisher kesin testi: {p_yaz(f.pvalue)}, odds oranı = {f.statistic:.2f}."
    elif az > 20:
        s += "\nHücrelerin %20'sinden fazlasında beklenen frekans 5'in altında; ki-kare sonucu güvenilir değil, kategorileri birleştirmeyi düşünün."
    return s


def _kor(d, x, g, yontem="pearson", **_):
    if len(x or []) < 2:
        raise ValueError("Korelasyon için en az iki sayısal sütun seçin.")
    yontem = yontem if yontem in ("pearson", "spearman", "kendall") else "pearson"
    fn = {"pearson": stats.pearsonr, "spearman": stats.spearmanr, "kendall": stats.kendalltau}[yontem]
    l, satir = [sutun(d, c) for c in x], []
    for i, a in enumerate(l):
        r = [f"{i + 1}. {a}"]
        for j, b in enumerate(l):
            if j >= i:
                r.append("1" if i == j else "")
                continue
            q = pd.DataFrame({"a": sayisal(d, a), "b": sayisal(d, b)}).dropna()
            t = fn(q["a"], q["b"])
            r.append(f"{t.statistic:.3f}{'***' if t.pvalue < .001 else '**' if t.pvalue < .01 else '*' if t.pvalue < .05 else ''} (p {p_h(t.pvalue)}, n {len(q)})")
        satir.append(r)
    return f"{yontem.capitalize()} korelasyonu\n" + md(["Değişken", *(str(i + 1) for i in range(len(l)))], satir) + "\n\n* p < .05, ** p < .01, *** p < .001. Eksik değerler çift bazında çıkarıldı."


def _tasarim(d, y, x):
    import statsmodels.api as sm
    y, x = sutun(d, y), [sutun(d, c) for c in x or []]
    if not x:
        raise ValueError("bagimsiz alanına en az bir sütun yazın.")
    a = d[[y, *x]].dropna()
    par = []
    for c in x:
        if pd.api.types.is_numeric_dtype(a[c]):
            par.append(a[[c]].astype(float))
        else:
            if a[c].nunique() > 20:
                raise ValueError(f"'{c}' {a[c].nunique()} farklı metin değeri içeriyor; açıklayıcı değişken olarak uygun değil.")
            par.append(pd.get_dummies(a[c].astype(str), prefix=c, prefix_sep=": ", drop_first=True, dtype=float))
    X = sm.add_constant(pd.concat(par, axis=1), has_constant="add")
    if len(a) <= X.shape[1] + 1:
        raise ValueError(f"Eksiksiz {len(a)} satır, {X.shape[1]} katsayı için yetersiz.")
    if np.linalg.matrix_rank(X.to_numpy()) < X.shape[1]:
        raise ValueError("Açıklayıcı değişkenler birbirinin tam doğrusal birleşimi; birini çıkarın.")
    return a[y], X, len(d) - len(a)


def _reg(d, x, g, bagimsiz=None, **_):
    import statsmodels.api as sm
    from statsmodels.stats.diagnostic import het_breuschpagan
    from statsmodels.stats.outliers_influence import variance_inflation_factor as vif
    from statsmodels.stats.stattools import durbin_watson
    out = []
    for c in x:
        y, X, eksik = _tasarim(d, c, bagimsiz)
        y = pd.to_numeric(y, errors="raise").astype(float)
        m = sm.OLS(y, X).fit()
        ga, sx = m.conf_int(), X.std() / y.std()
        l = [["Sabit" if k == "const" else k, s2(m.params[k], 3), s2(m.bse[k], 3), "" if k == "const" else s2(m.params[k] * sx[k], 3), s2(m.tvalues[k]), p_h(m.pvalues[k]), f"[{ga.loc[k, 0]:.3f}, {ga.loc[k, 1]:.3f}]", "" if k == "const" else s2(vif(X.to_numpy(), i))] for i, k in enumerate(X.columns)]
        bp = het_breuschpagan(m.resid, X)
        s = f"**Bağımlı değişken: {c}** (n = {int(m.nobs)}{f', eksik nedeniyle çıkarılan {eksik}' if eksik else ''})\n" + md(["Değişken", "B", "SH", "β", "t", "p", "%95 GA", "VIF"], l)
        s += f"\n\nModel: F({m.df_model:.0f}, {m.df_resid:.0f}) = {m.fvalue:.2f}, {p_yaz(m.f_pvalue)}, R² = {m.rsquared:.3f}, düzeltilmiş R² = {m.rsquared_adj:.3f}.\nVarsayımlar: Durbin-Watson = {durbin_watson(m.resid):.2f}; Breusch-Pagan {p_yaz(bp[1])}; {_norm_not([('artıklar', m.resid)])}"
        if bp[1] < 0.05:
            r = m.get_robustcov_results("HC3")
            s += "\nDeğişen varyans var. Dayanıklı (HC3) p değerleri: " + ", ".join(f"{'Sabit' if k == 'const' else k} {p_h(p)}" for k, p in zip(X.columns, r.pvalues)) + "."
        out.append(s)
    return "\n\n".join(out)


def _loj(d, x, g, bagimsiz=None, **_):
    import warnings
    import statsmodels.api as sm
    from statsmodels.tools.sm_exceptions import PerfectSeparationWarning
    y, X, eksik = _tasarim(d, x[0], bagimsiz)
    sinif = sorted(y.unique(), key=str)
    if len(sinif) != 2:
        raise ValueError(f"Lojistik regresyon iki değerli bağımlı değişken ister; '{x[0]}' {len(sinif)} değer içeriyor.")
    y = (y == sinif[1]).astype(int)
    with warnings.catch_warnings():
        warnings.simplefilter("error", PerfectSeparationWarning)
        try:
            m = sm.Logit(y, X).fit(disp=0, maxiter=200)
        except (PerfectSeparationWarning, np.linalg.LinAlgError):
            raise ValueError("Değişkenler sınıfları kusursuz ayırıyor; lojistik katsayılar hesaplanamaz.") from None
    ga = np.exp(m.conf_int())
    l = [["Sabit" if k == "const" else k, s2(m.params[k], 3), s2(m.bse[k], 3), s2(m.tvalues[k]), p_h(m.pvalues[k]), s2(np.exp(m.params[k]), 3), f"[{ga.loc[k, 0]:.3f}, {ga.loc[k, 1]:.3f}]"] for k in X.columns]
    n = len(y)
    cs = 1 - np.exp(2 * (m.llnull - m.llf) / n)
    t = pd.crosstab(y, (m.predict(X) >= 0.5).astype(int)).reindex(index=[0, 1], columns=[0, 1], fill_value=0).to_numpy()
    return (f"**Bağımlı değişken: {x[0]}**, tahmin edilen sınıf: {sinif[1]} (n = {n}{f', çıkarılan {eksik}' if eksik else ''})\n" + md(["Değişken", "B", "SH", "z", "p", "Odds oranı", "%95 GA"], l)
            + f"\n\nModel: χ²({m.df_model:.0f}) = {m.llr:.2f}, {p_yaz(m.llr_pvalue)}, Nagelkerke R² = {cs / (1 - np.exp(2 * m.llnull / n)):.3f}, McFadden R² = {m.prsquared:.3f}. Doğru sınıflama (aynı veride): %{100 * np.trace(t) / n:.1f}." + ("" if m.mle_retvals.get("converged", True) else " Uyarı: model yakınsamadı, sonuçları kullanmayın."))


def _alfa(a):
    k = a.shape[1]
    return k / (k - 1) * (1 - a.var(ddof=1).sum() / a.sum(axis=1).var(ddof=1))


def _cronbach(d, x, g, **_):
    if len(x or []) < 2:
        raise ValueError("Güvenirlik için en az iki madde seçin.")
    a = pd.DataFrame({sutun(d, c): sayisal(d, c) for c in x}).dropna()
    al = _alfa(a)
    l = []
    for c in a.columns:
        kalan = a.drop(columns=c)
        l.append([c, s2(a[c].mean()), s2(a[c].std()), s2(a[c].corr(kalan.sum(axis=1)), 3), s2(_alfa(kalan), 3) if kalan.shape[1] > 1 else ""])
    ters = [r[0] for r in l if r[3] and float(r[3]) < 0]
    return f"Cronbach α = {al:.3f} ({a.shape[1]} madde, n = {len(a)}).\n\n" + md(["Madde", "Ort.", "SS", "Düzeltilmiş madde-toplam r", "Madde çıkarılırsa α"], l) + (f"\n\nMadde-toplam korelasyonu eksi: {', '.join(ters)}. Ters maddeyse önce ters kodlanmalı." if ters else "")


def _faktor(d, x, g, faktor=0, **_):
    from sklearn.decomposition import FactorAnalysis
    if len(x or []) < 3:
        raise ValueError("Faktör analizi için en az üç madde seçin.")
    a = pd.DataFrame({sutun(d, c): sayisal(d, c) for c in x}).dropna().astype(float)
    n, k = a.shape
    if n <= k:
        raise ValueError(f"Eksiksiz {n} satır, {k} madde için yetersiz.")
    R = a.corr().to_numpy()
    _, ld = np.linalg.slogdet(R)
    ki, sd = -(n - 1 - (2 * k + 5) / 6) * ld, k * (k - 1) / 2
    ters = np.linalg.pinv(R)
    kis = -ters / np.sqrt(np.outer(np.diag(ters), np.diag(ters)))
    r2, p2 = (R ** 2).sum() - k, (kis ** 2).sum() - k
    oz = np.sort(np.linalg.eigvalsh(R))[::-1]
    f = int(faktor) or max(1, int((oz > 1).sum()))
    z = (a - a.mean()) / a.std()
    m = FactorAnalysis(f, rotation="varimax" if f > 1 else None, random_state=0, max_iter=5000, tol=1e-6).fit(z)
    y = m.components_.T
    y = y[:, np.argsort(-(y ** 2).sum(axis=0))] * 1.0
    y *= np.where(y.sum(axis=0) < 0, -1, 1)
    return (f"n = {n}, KMO = {r2 / (r2 + p2):.3f}, Bartlett χ²({sd:.0f}) = {ki:.2f}, {p_yaz(stats.chi2.sf(ki, sd))}.\nÖzdeğerler: {', '.join(f'{o:.2f}' for o in oz[:12])}. {f} faktör ({'istenen' if faktor else 'özdeğer > 1'}).\n\nEn çok olabilirlik, {'varimax döndürmesi' if f > 1 else 'döndürmesiz'}:\n"
            + md(["Madde", *(f"F{i + 1}" for i in range(f)), "Ortak varyans"], [[c, *(s2(v, 3) for v in y[i]), s2((y[i] ** 2).sum(), 3)] for i, c in enumerate(a.columns)]) + f"\n\nAçıklanan varyans: {', '.join(f'F{i + 1} %{100 * v / k:.1f}' for i, v in enumerate((y ** 2).sum(axis=0)))}, toplam %{100 * (y ** 2).sum() / k:.1f}. Bu açımlayıcı analizdir; doğrulayıcı faktör analizi değildir.")


ANALIZ = {"betimsel": ("Betimsel istatistik", _betimsel), "siklik": ("Sıklık tablosu", _siklik), "normallik": ("Normallik", _normallik), "t_testi": ("Bağımsız örneklem t testi", _t), "eslestirilmis_t": ("Eşleştirilmiş t testi", _t_es), "tek_orneklem_t": ("Tek örneklem t testi", _t_tek), "mann_whitney": ("Mann-Whitney U", _mwu),
          "wilcoxon": ("Wilcoxon", _wilcoxon), "anova": ("Tek yönlü ANOVA", _anova), "iki_yonlu_anova": ("İki yönlü ANOVA", _anova2), "kruskal": ("Kruskal-Wallis", _kruskal), "ki_kare": ("Ki-kare", _ki), "korelasyon": ("Korelasyon", _kor), "regresyon": ("Doğrusal regresyon", _reg), "lojistik": ("Lojistik regresyon", _loj),
          "cronbach": ("Cronbach alfa", _cronbach), "faktor": ("Açımlayıcı faktör analizi", _faktor)}


def istatistik(dosya: str, analiz: str, degiskenler: list[str] | None = None, grup: str = "", bagimsiz: list[str] | None = None, tablo: str = "", filtre: list | None = None, yontem: str = "pearson", karsilastirma_degeri: float = 0, faktor_sayisi: int = 0) -> str:
    """Seçilen istatistik testini gerçek veride hesaplar."""
    if analiz not in ANALIZ:
        raise ValueError(f"Bilinmeyen analiz: {analiz}. Seçenekler: {', '.join(ANALIZ)}")
    d, b = hazirla(dosya, tablo, filtre)
    x = [degiskenler] if isinstance(degiskenler, str) else list(degiskenler or [])
    if analiz != "betimsel" and not x:
        raise ValueError("degiskenler alanına en az bir sütun yazın.")
    if analiz in ("t_testi", "mann_whitney", "anova", "kruskal") and not grup:
        raise ValueError("grup alanına gruplama sütununu yazın.")
    r = ANALIZ[analiz][1](d, [sutun(d, c) for c in x], grup, bagimsiz=bagimsiz, yontem=yontem, deger=float(karsilastirma_degeri or 0), faktor=faktor_sayisi)
    return f"### {ANALIZ[analiz][0]}\nVeri: {dosya}{f' ({b['secilen']})' if b['secilen'] else ''}, {len(d)} satır" + (f", süzgeç: {'; '.join(str(f.get('sutun')) + ' ' + f.get('islem', '=') + ' ' + str(f.get('deger', '')) for f in filtre)}" if filtre else "") + f"\n\n{r}"


def veri_donustur(dosya: str, bicim: str = "xlsx", tablo: str = "", filtre: list | None = None) -> str:
    """Veriyi başka biçimde kaydeder."""
    d, b = hazirla(dosya, tablo, filtre, etiketle=bicim != "sav")
    f = cikti_yolu(Path(dosya).stem, bicim)
    if bicim == "xlsx":
        d.to_excel(f, index=False)
    elif bicim == "csv":
        d.to_csv(f, index=False, encoding="utf-8-sig")
    elif bicim == "sav":
        import re
        import pyreadstat
        ad = {c: re.sub(r"\W", "_", c)[:60] if re.match(r"[^\W\d]", c) else "d_" + re.sub(r"\W", "_", c)[:58] for c in d.columns}
        pyreadstat.write_sav(d.rename(columns=ad), str(f), column_labels={ad[c]: b["etiketler"].get(c, c) for c in d.columns}, variable_value_labels={ad[c]: v for c, v in b["degerler"].items() if c in ad})
    else:
        raise ValueError("Biçim xlsx, csv veya sav olmalı.")
    return f"{len(d)} satır kaydedildi: {f}"


def ekran_veri(dosya: str, tablo: str = "") -> dict:
    d, b = oku(dosya, tablo)
    k = d.head(50)
    return {"satir": len(d), "tablolar": b["tablolar"], "secilen": b["secilen"], "analizler": {a: v[0] for a, v in ANALIZ.items()},
            "sutunlar": [{"ad": c, "etiket": b["etiketler"].get(c, ""), "sayi": bool(pd.api.types.is_numeric_dtype(d[c])), "eksik": int(d[c].isna().sum()), "farkli": int(d[c].astype(str).nunique())} for c in d.columns[:400]], "ornek": [["" if pd.isna(x) else str(x)[:60] for x in r[:40]] for r in k.itertuples(index=False)]}
