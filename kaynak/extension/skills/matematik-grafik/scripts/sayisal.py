"""Kısa sayı listeleri ve dağılımlar için istatistik (SciPy), birim dönüşümü (Pint)."""
from __future__ import annotations

import math
import re


def _s(v, n=10) -> str:
    v = float(v)
    return f"{v:.{n}g}"


def _liste(v, ad="veri"):
    if isinstance(v, str):
        ay = ";" if ";" in v else r"[,\s]+" if "." in v or not re.search(r"\d,\d", v) or re.search(r", ", v) else r"\s+"
        v = [t.strip().replace(",", ".") for t in re.split(ay, v.strip(" []")) if t.strip()]
        if len(v) == 1:
            raise ValueError(f"{ad} tek sayı olarak okundu. Sayıları liste olarak verin: [1.5, 2, 3].")
    try:
        out = [float(t) for t in v or []]
    except (TypeError, ValueError):
        raise ValueError(f"{ad} yalnızca sayılardan oluşmalı.") from None
    if any(not math.isfinite(t) for t in out):
        raise ValueError(f"{ad} içinde sonsuz veya boş değer var.")
    return out


def _p(p):
    return "p < 0.001" if p < 0.001 else f"p = {p:.4f}"


DAGILIM = {
    "normal": ("norm", ("ortalama", "ss"), lambda m=0, s=1: dict(loc=m, scale=s)), "t": ("t", ("sd",), lambda n: dict(df=n)), "kikare": ("chi2", ("sd",), lambda n: dict(df=n)),
    "f": ("f", ("sd1", "sd2"), lambda a, b: dict(dfn=a, dfd=b)), "binom": ("binom", ("n", "p"), lambda n, p: dict(n=n, p=p)), "poisson": ("poisson", ("lambda",), lambda k: dict(mu=k)),
    "ustel": ("expon", ("lambda",), lambda k: dict(scale=1 / k)), "duzgun": ("uniform", ("alt", "ust"), lambda a, b: dict(loc=a, scale=b - a)), "geometrik": ("geom", ("p",), lambda p: dict(p=p)),
    "hipergeometrik": ("hypergeom", ("evren", "basari", "cekilis"), lambda N, K, n: dict(M=N, n=K, N=n)),
}


def istatistik(a: dict) -> str:
    import numpy as np
    from scipy import stats
    tur, out = a["islem"], []
    if tur == "dagilim":
        ad = str(a.get("dagilim") or "normal").lower().replace("-", "").replace(" ", "")
        ad = {"kikare": "kikare", "chi2": "kikare", "norm": "normal", "binomial": "binom", "üstel": "ustel", "düzgün": "duzgun"}.get(ad, ad)
        if ad not in DAGILIM:
            raise ValueError("Dağılım: " + ", ".join(DAGILIM))
        sci, adlar, kur = DAGILIM[ad]
        p = a.get("parametreler") or {}
        if ad == "normal":
            p = {"ortalama": 0, "ss": 1, **p}
        if eksik := [k for k in adlar if k not in p]:
            raise ValueError(f"{ad} dağılımı için gereken parametreler: {', '.join(adlar)}. Eksik: {', '.join(eksik)}")
        d = getattr(stats, sci)(**kur(*[float(p[k]) for k in adlar]))
        if not np.isfinite(d.mean()) and ad not in ("t", "f") or np.isnan(d.cdf(1)):
            raise ValueError("Parametreler bu dağılım için geçersiz.")
        out.append(f"{ad} dağılımı ({', '.join(f'{k} = {p[k]}' for k in adlar)}): ortalama {_s(d.mean())}, varyans {_s(d.var())}")
        kesik = hasattr(d.dist, "pmf") and ad in ("binom", "poisson", "geometrik", "hipergeometrik")
        alt, ust = a.get("alt"), a.get("ust")
        if alt is not None and ust is not None:
            alt, ust = float(alt), float(ust)
            v = d.cdf(ust) - d.cdf(alt) + (d.pmf(alt) if kesik else 0)
            out.append(f"P({alt:g} ≤ X ≤ {ust:g}) = {_s(v)}")
        elif ust is not None:
            out.append(f"P(X ≤ {float(ust):g}) = {_s(d.cdf(float(ust)))}")
        elif alt is not None:
            out.append(f"P(X ≥ {float(alt):g}) = {_s(d.sf(float(alt)) + (d.pmf(float(alt)) if kesik else 0))}")
        if a.get("deger") is not None:
            x = float(a["deger"])
            out.append(f"P(X = {x:g}) = {_s(d.pmf(x))}" if kesik else f"f({x:g}) = {_s(d.pdf(x))} (yoğunluk, olasılık değil)")
            out.append(f"P(X ≤ {x:g}) = {_s(d.cdf(x))}, P(X > {x:g}) = {_s(d.sf(x))}")
        if a.get("olasilik") is not None:
            q = float(a["olasilik"])
            out.append(f"P(X ≤ k) = {q:g} için k = {_s(d.ppf(q))}")
        return "\n".join(out)
    x = _liste(a.get("veri"))
    if len(x) < 2:
        raise ValueError("En az iki sayı gerekir.")
    X, n = np.array(x), len(x)
    if tur == "betimsel":
        ss, q = X.std(ddof=1), np.percentile(X, [25, 50, 75])
        d, k = np.unique(X, return_counts=True)
        out += [f"n = {n}", f"Toplam = {_s(X.sum())}", f"Ortalama = {_s(X.mean())}", f"Ortanca = {_s(q[1])}", "Mod = " + (", ".join(_s(t) for t in d[k == k.max()][:6]) + f" ({k.max()} kez)" if k.max() > 1 else "yok"),
                f"Standart sapma (örneklem, n-1) = {_s(ss)}", f"Standart sapma (evren, n) = {_s(X.std())}", f"Varyans (örneklem) = {_s(ss ** 2)}", f"En küçük = {_s(X.min())}, en büyük = {_s(X.max())}, açıklık = {_s(np.ptp(X))}",
                f"Çeyrekler: Q1 = {_s(q[0])}, Q3 = {_s(q[2])}, çeyrekler arası = {_s(q[2] - q[0])} (doğrusal aradeğer yöntemi)"]
        if n > 2 and ss > 0:
            h = stats.t.ppf(.975, n - 1) * ss / math.sqrt(n)
            out += [f"Ortalamanın %95 güven aralığı = [{_s(X.mean() - h)}, {_s(X.mean() + h)}] (t dağılımı)", f"Çarpıklık = {_s(stats.skew(X, bias=False), 5)}" + (f", basıklık = {_s(stats.kurtosis(X, bias=False), 5)}" if n > 3 else "")]
        if min(x) > 0:
            out.append(f"Geometrik ortalama = {_s(stats.gmean(X))}, harmonik ortalama = {_s(stats.hmean(X))}")
        return "\n".join(out)
    if tur == "tek_t":
        r = stats.ttest_1samp(X, float(a.get("deger") or 0))
        return f"Tek örneklem t testi (karşılaştırılan değer {float(a.get('deger') or 0):g}): ortalama = {_s(X.mean(), 6)}, t({n - 1}) = {r.statistic:.4f}, {_p(r.pvalue)} (iki yönlü), Cohen d = {(X.mean() - float(a.get('deger') or 0)) / X.std(ddof=1):.3f}"
    y = _liste(a.get("veri2"), "veri2")
    Y = np.array(y)
    if tur == "bagimsiz_t":
        r = stats.ttest_ind(X, Y, equal_var=False)
        sp = math.sqrt(((n - 1) * X.var(ddof=1) + (len(y) - 1) * Y.var(ddof=1)) / (n + len(y) - 2))
        return f"Bağımsız örneklem t testi (Welch): ortalamalar {_s(X.mean(), 6)} ve {_s(Y.mean(), 6)}, t({r.df:.2f}) = {r.statistic:.4f}, {_p(r.pvalue)} (iki yönlü), Cohen d = {(X.mean() - Y.mean()) / sp:.3f}, n = {n} ve {len(y)}"
    if n != len(y):
        raise ValueError(f"veri ({n}) ve veri2 ({len(y)}) aynı uzunlukta olmalı.")
    if tur == "bagimli_t":
        r, f = stats.ttest_rel(X, Y), X - Y
        return f"Bağımlı örneklem t testi: ortalama fark = {_s(f.mean(), 6)}, t({n - 1}) = {r.statistic:.4f}, {_p(r.pvalue)} (iki yönlü), Cohen dz = {f.mean() / f.std(ddof=1):.3f}, n = {n}"
    if tur == "korelasyon":
        r, s = stats.pearsonr(X, Y), stats.spearmanr(X, Y)
        return f"Pearson r = {r.statistic:.6f}, {_p(r.pvalue)}; Spearman rho = {s.statistic:.6f}, {_p(s.pvalue)}; n = {n}"
    if tur == "regresyon":
        d = int(a.get("derece") or 1)
        if not 1 <= d <= 6 or n <= d + 1:
            raise ValueError("Derece 1 ile 6 arasında ve veri sayısından küçük olmalı.")
        k = np.polyfit(X, Y, d)
        kal = Y - np.polyval(k, X)
        r2 = 1 - (kal @ kal) / ((Y - Y.mean()) @ (Y - Y.mean()))
        out.append("y = " + " ".join(f"{'-' if c < 0 else '+'} {_s(abs(c), 8)}" + (f"·x^{d - i}" if d - i > 1 else "·x" if d - i == 1 else "") for i, c in enumerate(k)).removeprefix("+ "))
        out.append(f"R² = {r2:.6f}, kalan standart hata = {_s(math.sqrt((kal @ kal) / (n - d - 1)), 6)}, n = {n}")
        if d == 1:
            r = stats.linregress(X, Y)
            out.append(f"Eğim için: standart hata = {_s(r.stderr, 6)}, {_p(r.pvalue)}")
        if a.get("deger") is not None:
            v = float(a["deger"])
            out.append(f"x = {v:g} için kestirim: {_s(np.polyval(k, v), 8)}" + (" (veri aralığının dışında)" if not X.min() <= v <= X.max() else ""))
        return "\n".join(out)
    raise ValueError("islem: betimsel, dagilim, tek_t, bagimsiz_t, bagimli_t, korelasyon, regresyon")


# ---------------------------------------------------------------- birimler
BIRIM = {
    "metre": "meter", "santim": "centimeter", "santimetre": "centimeter", "milimetre": "millimeter", "kilometre": "kilometer", "mikron": "micrometer", "mikrometre": "micrometer", "nanometre": "nanometer", "inç": "inch", "inc": "inch", "ayak": "foot", "fit": "foot", "yarda": "yard", "mil": "mile", "denizmili": "nautical_mile", "ışıkyılı": "light_year",
    "gram": "gram", "kilogram": "kilogram", "kilo": "kilogram", "miligram": "milligram", "ton": "metric_ton", "libre": "pound", "ons": "ounce",
    "saniye": "second", "sn": "second", "dakika": "minute", "dk": "minute", "saat": "hour", "sa": "hour", "gün": "day", "gun": "day", "hafta": "week", "yıl": "year", "yil": "year",
    "litre": "liter", "mililitre": "milliliter", "galon": "gallon", "dekar": "decare_", "dönüm": "decare_", "donum": "decare_", "hektar": "hectare", "metrekare": "meter**2", "metreküp": "meter**3", "metrekup": "meter**3", "santimetreküp": "centimeter**3",
    "santigrat": "degC", "celsius": "degC", "°c": "degC", "c": "degC", "fahrenhayt": "degF", "fahrenheit": "degF", "°f": "degF", "f": "degF", "kelvin": "kelvin", "k": "kelvin",
    "derece": "degree", "radyan": "radian", "newton": "newton", "joule": "joule", "jul": "joule", "kalori": "calorie", "kilokalori": "kilocalorie", "watt": "watt", "vat": "watt", "kilovat": "kilowatt", "kilovatsaat": "kilowatt_hour", "beygir": "metric_horsepower", "hp": "horsepower", "bg": "metric_horsepower",
    "pascal": "pascal", "paskal": "pascal", "atm": "atmosphere", "mmhg": "millimeter_Hg", "kph": "kilometer/hour", "kmh": "kilometer/hour", "kmsa": "kilometer/hour", "mph": "mile/hour", "knot": "knot", "lt": "liter", "kgf": "kilogram_force",
}
_kayit = None


def _birim_metni(b: str) -> str:
    b = b.strip().replace("²", "^2").replace("³", "^3").replace("·", "*").replace("µ", "u")
    if len(b) > 80 or not re.fullmatch(r"[\w°ğüşıöçİ/*^ ().+-]+", b):
        raise ValueError(f"Birim anlaşılmadı: {b}")
    kisa = b.replace("İ", "i").replace("I", "ı") if b.isupper() and len(b) > 3 else b
    if b in ("F", "C", "K") or b.lower() in ("km/sa", "km/s̈"):
        return {"F": "degF", "C": "degC", "K": "kelvin"}.get(b, "kilometer/hour")
    return re.sub(r"°?[^\W\d_]+", lambda m: BIRIM.get(m[0].lower(), m[0]) if len(m[0]) > 1 else m[0], kisa).replace("^", "**")


def birim(a: dict) -> str:
    global _kayit
    import pint
    if _kayit is None:
        _kayit = pint.UnitRegistry(autoconvert_offset_to_baseunit=True, cache_folder=None)
        _kayit.define("decare_ = 1000 * meter ** 2")
    deger, kaynak = a.get("deger", 1), str(a["kaynak"])
    if isinstance(deger, str):
        deger = float(deger.strip().replace(",", ".") if deger.count(",") == 1 and "." not in deger else deger)
    try:
        k, h = _kayit.Unit(_birim_metni(kaynak)), _kayit.Unit(_birim_metni(str(a["hedef"])))
        s = _kayit.Quantity(deger, k).to(h).magnitude
    except pint.DimensionalityError as e:
        raise ValueError(f"Bu birimler birbirine çevrilemez: {kaynak} ({e.dim1}) → {a['hedef']} ({e.dim2})") from None
    except (pint.UndefinedUnitError, pint.errors.DefinitionSyntaxError) as e:
        raise ValueError(f"Birim tanınmadı: {e}. Uluslararası kısaltmayı deneyin (km/hour, kWh, psi).") from None
    ters = _kayit.Quantity(s, h).to(k).magnitude
    return f"{deger:g} {kaynak} = {_s(s)} {a['hedef']}\nOkunan birimler: {k} → {h}\nDoğrulama: {'tamam' if abs(ters - deger) <= 1e-9 * max(1, abs(deger)) else 'TUTMADI'} (geri çevirme)"
