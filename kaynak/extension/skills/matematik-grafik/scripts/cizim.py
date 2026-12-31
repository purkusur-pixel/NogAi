"""Grafik üretir: Matplotlib ile durağan, D3 veya Three.js ile etkileşimli HTML. Ayrı süreçte çalışır."""
from __future__ import annotations

import json
import re
import sys
import time

if __name__ == "__main__":
    _istek = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    sys.path[:0] = _istek["yollar"]

import numpy as np
import sympy as sp

from ayristir import oku
from yazim import latex, yaz

RENK = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
MUREKKEP, SOLUK, IZGARA = "#191919", "#666666", "#e4e4e4"
x, y, t = sp.symbols("x y t")
IFADELI = {"fonksiyon", "parametrik", "kutupsal", "kapali", "kontur", "vektor", "yuzey", "egri3b"}
VERILI = {"cizgi", "sacilim", "cubuk", "nokta3b"}
UCBOYUT = {"yuzey", "egri3b", "nokta3b"}
ARALIK = {"fonksiyon": (-10, 10), "kapali": (-5, 5), "kontur": (-5, 5), "vektor": (-3, 3), "yuzey": (-3, 3)}


def gercek_kok(e):
    """x^(1/3) gibi tek dereceli kökler çizimde negatif sayılar için de tanımlıdır."""
    return e.replace(lambda k: k.is_Pow and k.exp.is_Rational and k.exp.q % 2 == 1 and k.exp.q > 1 and not k.base.is_nonnegative,
                     lambda k: (sp.sign(k.base) ** (k.exp.p % 2)) * sp.Abs(k.base) ** k.exp)


def sayi(m, notlar=None):
    v = oku(m, notlar=notlar)
    if not v.is_number or not v.is_real or not v.is_finite:
        raise ValueError(f"Aralık ve değerler sonlu gerçek sayı olmalı: {m}")
    return float(v)


def fonk(e, degisken):
    """Dizi alan, karmaşık ve sonsuz değerleri NaN yapan sayısal fonksiyon."""
    f = sp.lambdify(degisken, gercek_kok(e), ["scipy", "numpy"] if e.has(sp.erf, sp.erfc, sp.gamma, sp.besselj, sp.bessely, sp.zeta, sp.beta, sp.factorial, sp.binomial) else "numpy")

    def g(*a):
        a = [np.asarray(k, dtype=float) for k in a]
        with np.errstate(all="ignore"):
            v = np.asarray(f(*[k + 0j for k in a]) if e.has(sp.log, sp.asin, sp.acos, sp.acosh) or any(p.exp.is_integer is not True for p in e.atoms(sp.Pow)) else f(*a))
        v = np.broadcast_to(v, np.broadcast(*a).shape)
        if np.iscomplexobj(v):
            v = np.where(np.abs(v.imag) < 1e-9 * (1 + np.abs(v.real)), v.real, np.nan)
        return np.where(np.isfinite(v), v, np.nan).astype(float)
    try:
        g(*[np.array([0.3, 0.7])] * len(degisken))
        return g
    except (TypeError, ValueError, AttributeError, NameError):      # numpy karşılığı yok ya da karmaşık sayı kabul etmiyor: tek tek hesapla
        h = sp.lambdify(degisken, e, "mpmath")

        def tek(*a):
            try:
                v = complex(h(*map(float, a)))
                return v.real if abs(v.imag) < 1e-9 and np.isfinite(v.real) else np.nan
            except Exception:  # noqa: BLE001
                return np.nan
        return lambda *a: np.vectorize(tek, otypes=[float])(*a)


JS_AD = {"x": "x", "y": "y", "t": "t"}


def js(e, degisken, kaydirici):
    """İfadeyi JavaScript işlevine çevirir; karşılığı yoksa None. Yalnızca bilinen simge ve işlevler yazılır."""
    e = gercek_kok(e).replace(sp.Heaviside, lambda a, *k: sp.Piecewise((0, a < 0), (sp.Rational(1, 2), sp.Eq(a, 0)), (1, True)))
    e = e.replace(sp.cot, lambda a: 1 / sp.tan(a)).replace(sp.sec, lambda a: 1 / sp.cos(a)).replace(sp.csc, lambda a: 1 / sp.sin(a)).replace(sp.coth, lambda a: 1 / sp.tanh(a)).replace(sp.Mod, lambda a, b: a - b * sp.floor(a / b))
    e = e.replace(lambda k: isinstance(k, sp.Piecewise) and k.args[-1][1] != True, lambda k: sp.Piecewise(*k.args, (sp.nan, True)))  # noqa: E712
    e = e.subs({sp.Symbol(k): sp.Symbol(f"p{i}_") for i, k in enumerate(kaydirici)}, simultaneous=True)
    try:
        k = sp.jscode(e)
    except Exception:  # noqa: BLE001
        return None
    if "Not supported" in k or "\n//" in k or k.startswith("//") or e.has(sp.I, sp.zoo):
        return None
    k = re.sub(r"\bp(\d+)_\b", r"p[\1]", k).replace("\n", " ")
    if set(re.findall(r"(?<![\w.])[A-Za-z_]\w*", k)) - {"Math", "NaN", "p", "x", "y", "t", "Number"} or re.search(r"(?<!Math)\.[a-z]", k):
        return None
    return f"({', '.join(map(str, degisken))}, p) => {k}"


def _yanlar(m):
    """'y = x^2' ya da 'f(x) = x^2' yazımında sağ taraf."""
    s = re.match(r"^\s*(?:y|z|r|[a-zA-Z]\s*\(\s*(?:x|t|theta|x\s*,\s*y)\s*\))\s*=(?!=)(.*)$", m)
    return s[1] if s else m


def hazirla(a: dict) -> dict:
    tur, notlar = a["tur"], []
    if tur not in IFADELI | VERILI:
        raise ValueError("tur: " + ", ".join(sorted(IFADELI | VERILI)))
    kay = {}
    for ad, v in (a.get("kaydiricilar") or {}).items():
        v = [sayi(k) for k in (v if isinstance(v, list) else [v])]
        if not re.fullmatch(r"[a-zA-Z]\w{0,11}", ad) or ad in ("x", "y", "t", "e", "i") or len(v) not in (2, 3) or v[0] >= v[1]:
            raise ValueError(f"Kaydırıcı {ad}: [en az, en çok, başlangıç] verin; adı x, y, t, e veya i olamaz.")
        kay["lamda" if ad == "lam" else ad] = {"alt": v[0], "ust": v[1], "deger": min(max(v[2] if len(v) == 3 else (v[0] + v[1]) / 2, v[0]), v[1]), "ad": "λ" if ad in ("lam", "lamda") else ad}
    s = {"tur": tur, "baslik": a.get("baslik") or "", "x_adi": a.get("x_adi") or "", "y_adi": a.get("y_adi") or "", "z_adi": a.get("z_adi") or "", "kaydirici": kay, "seriler": [], "notlar": notlar, "dil": a.get("dil") or "tr"}
    for k in "xyt":
        v = a.get(f"aralik_{k}")
        if v:
            v = [sayi(q, notlar) for q in v]
            if len(v) != 2 or v[0] >= v[1]:
                raise ValueError(f"aralik_{k}: [küçük, büyük] verin.")
        s["a" + k] = v or None
    if tur in VERILI:
        seri = a.get("veri") or []
        if not seri:
            raise ValueError("Bu grafik için veri: [{\"ad\": ..., \"x\": [...], \"y\": [...]}] verin.")
        for i, q in enumerate(seri[:8]):
            n = len(q.get("y") or [])
            ad_l = q.get("x") if q.get("x") else list(range(1, n + 1))
            if tur != "cubuk":
                ad_l = [float(v) for v in ad_l]
            if n == 0 or len(ad_l) != n or (tur == "nokta3b" and len(q.get("z") or []) != n):
                raise ValueError(f"{i + 1}. seride x, y{', z' if tur == 'nokta3b' else ''} aynı uzunlukta olmalı.")
            s["seriler"].append({"ad": str(q.get("ad") or f"Seri {i + 1}"), "x": ad_l, "y": [None if v is None else float(v) for v in q["y"]], **({"z": [float(v) for v in q["z"]]} if tur == "nokta3b" else {})})
        return s
    ifl = a.get("ifadeler") or []
    ifl = [ifl] if isinstance(ifl, str) else ifl
    if not ifl:
        raise ValueError("ifadeler boş.")
    if len(ifl) > (8 if tur in ("fonksiyon", "parametrik", "kutupsal", "kapali", "egri3b") else 1):
        raise ValueError("Bu grafikte bu kadar ifade birlikte okunmaz.")
    if s["ax"] is None and tur in ARALIK:
        s["ax"] = list(map(float, ARALIK[tur]))
    if s["ay"] is None and tur in ("kapali", "kontur", "vektor", "yuzey"):
        s["ay"] = list(s["ax"])
    if s["at"] is None:
        s["at"] = [0.0, 2 * float(np.pi)]
    dg = {"fonksiyon": (x,), "parametrik": (t,), "kutupsal": (t,), "egri3b": (t,)}.get(tur, (x, y))
    adet = {"parametrik": 2, "vektor": 2, "egri3b": 3}.get(tur, 1)
    izinli = set(map(str, dg)) | set(kay)
    for m in ifl:
        p = [k for k in str(m).split(";")] if adet > 1 else [_yanlar(str(m)) if tur != "kapali" else str(m)]
        if len(p) != adet:
            raise ValueError(f"'{m}': bu tür için {adet} bileşeni ';' ile ayırın, ör. {'cos(t); sin(t)' if adet == 2 else 'cos(t); sin(t); t/5'}.")
        e, esit = [oku(k, notlar=notlar) for k in p], None
        if tur == "kutupsal":
            e = [k.subs({sp.Symbol("theta"): t, x: t}) for k in e]
        if tur == "kapali":
            if isinstance(e[0], sp.Eq):
                esit, e = e[0], [e[0].lhs - e[0].rhs]
        if any(isinstance(k, (sp.core.relational.Relational, sp.Tuple)) or k.is_Boolean for k in e):
            raise ValueError(f"'{m}' çizilebilir bir ifade değil.")
        fazla = set().union(*({str(v) for v in k.free_symbols} for k in e)) - izinli
        if fazla:
            raise ValueError(f"'{m}' içinde değeri verilmeyen değişken var: {', '.join(sorted(fazla))}. Değişken {', '.join(map(str, dg))}; diğerleri için kaydiricilar verin.")
        s["seriler"].append({"ad": str(m).strip(), "e": e, "dg": dg, **({"esit": esit} if tur == "kapali" and esit is not None else {})})
    s["noktalar"] = [[sayi(k[0]), sayi(k[1]), str(k[2]) if len(k) > 2 else ""] for k in a.get("noktalar") or []]
    s["alan"] = [sayi(k) for k in a["alan"]] if a.get("alan") and tur == "fonksiyon" else None
    return s


def _basla(s, e):
    return e.subs({sp.Symbol(k): v["deger"] for k, v in s["kaydirici"].items()})


def kopukluk(f, u, v, yayilim):
    """Sıçrama olan yerlere NaN koyar: aralık küçülünce fark küçülmüyorsa eğri orada kopuktur."""
    out_u, out_v = [u[0]], [v[0]]
    for i in range(1, len(u)):
        d = abs(v[i] - v[i - 1])
        if d > 0.02 * yayilim:
            a, b, fa, fb = u[i - 1], u[i], v[i - 1], v[i]
            for _ in range(14):
                m = (a + b) / 2
                fm = float(f(np.array([m]))[0])
                if not np.isfinite(fm):
                    fb = np.inf
                    break
                if abs(fm - fa) > abs(fb - fm):
                    b, fb = m, fm
                else:
                    a, fa = m, fm
            if abs(fb - fa) > 0.5 * d:
                out_u.append((u[i] + u[i - 1]) / 2)
                out_v.append(np.nan)
        out_u.append(u[i])
        out_v.append(v[i])
    return np.array(out_u), np.array(out_v)


def y_araligi(l):
    v = np.concatenate([k[np.isfinite(k)] for k in l] or [np.array([])])
    if not len(v):
        raise ValueError("Bu aralıkta fonksiyonun gerçek değeri yok. Aralığı değiştirin.")
    a, b, q1, q9 = v.min(), v.max(), *np.percentile(v, [10, 90])
    if b - a > 6 * (q9 - q1) and q9 > q1:
        a, b = max(a, q1 - (q9 - q1)), min(b, q9 + (q9 - q1))
    if a == b:
        a, b = a - 1, b + 1
    p = 0.05 * (b - a)
    return float(a - p), float(b + p)


# ---------------------------------------------------------------- durağan (Matplotlib)
def duragan(s, yol, bicim, boyut):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.ticker import MaxNLocator, ScalarFormatter
    from matplotlib import font_manager
    kurulu = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams.update({
        "font.family": [f for f in ("Arial", "Liberation Sans", "DejaVu Sans") if f in kurulu], "mathtext.fontset": "stix", "font.size": 10, "text.color": MUREKKEP, "axes.labelcolor": MUREKKEP, "xtick.color": SOLUK, "ytick.color": SOLUK, "axes.edgecolor": "#b5b5b5",
        "axes.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "axes.axisbelow": True, "grid.color": IZGARA, "grid.linewidth": 0.8, "legend.frameon": False, "lines.linewidth": 2, "lines.solid_capstyle": "round",
        "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left", "svg.fonttype": "none", "pdf.fonttype": 42, "savefig.dpi": 300, "savefig.bbox": "tight", "axes.unicode_minus": True})
    sirali = LinearSegmentedColormap.from_list("s", ["#eef4fc", "#257de0", "#0d3a70"])

    class Virgul(ScalarFormatter):
        def __call__(self, v, pos=None):
            return super().__call__(v, pos).replace(".", ",")

    def etiket(q):
        try:
            if s["tur"] in VERILI:
                return q["ad"]
            on = {"fonksiyon": "y = ", "kutupsal": "r = ", "yuzey": "z = "}.get(s["tur"], "")
            m = ", ".join(latex(_basla(s, k).subs(t, sp.Symbol("theta")) if s["tur"] == "kutupsal" else _basla(s, k)) for k in q["e"])
            if s["tur"] == "kapali":
                m = f"{latex(_basla(s, q['esit'].lhs))} = {latex(_basla(s, q['esit'].rhs))}" if "esit" in q else m + " = 0"
            m = f"${on}{m}$".replace(r"\operatorname", r"\mathrm")
            from matplotlib.mathtext import MathTextParser
            MathTextParser("agg").parse(m)
            return m if len(m) < 140 else q["ad"]
        except Exception:  # noqa: BLE001
            return q["ad"]

    def cetvel(c, **k):
        b = fig.colorbar(c, ax=ax, **k)
        b.outline.set_visible(False)
        if s["dil"] == "tr":
            b.ax.yaxis.set_major_formatter(Virgul())
    tur, uc = s["tur"], s["tur"] in UCBOYUT
    fig = plt.figure(figsize=boyut)
    ax = fig.add_subplot(projection="3d" if uc else "polar" if tur == "kutupsal" else None)
    L = s["seriler"]
    if tur == "fonksiyon":
        u = np.linspace(*s["ax"], 1500)
        f = [fonk(_basla(s, q["e"][0]), (x,)) for q in L]
        v = [k(u) for k in f]
        alt, ust = s["ay"] or y_araligi(v)
        for i, q in enumerate(L):
            p, r = kopukluk(f[i], u, v[i], ust - alt)
            ax.plot(p, r, color=RENK[i], label=etiket(q))
        if s["alan"]:
            w = np.linspace(*s["alan"], 600)
            ax.fill_between(w, np.clip(f[0](w), alt, ust), 0, color=RENK[0], alpha=0.18, linewidth=0)
        ax.set_ylim(alt, ust)
        ax.set_xlim(*s["ax"])
    elif tur in ("parametrik", "egri3b"):
        w = np.linspace(*s["at"], 2000)
        for i, q in enumerate(L):
            ax.plot(*[fonk(_basla(s, k), (t,))(w) for k in q["e"]], color=RENK[i], label=etiket(q))
        if not uc:
            ax.set_aspect("equal", adjustable="datalim")
    elif tur == "kutupsal":
        w = np.linspace(*s["at"], 2000)
        for i, q in enumerate(L):
            ax.plot(w, fonk(_basla(s, q["e"][0]), (t,))(w), color=RENK[i], label=etiket(q))
        ax.set_rlabel_position(68)
        ax.yaxis.set_major_locator(MaxNLocator(4))
        if s["dil"] == "tr":
            ax.yaxis.set_major_formatter(Virgul())
    elif tur in ("kapali", "kontur", "vektor", "yuzey"):
        n = {"vektor": 21, "yuzey": 90}.get(tur, 400)
        X, Y = np.meshgrid(np.linspace(*s["ax"], n), np.linspace(*s["ay"], n))
        if tur == "kapali":
            from matplotlib.lines import Line2D
            kol = []
            for i, q in enumerate(L):
                ax.contour(X, Y, fonk(_basla(s, q["e"][0]), (x, y))(X, Y), levels=[0], colors=[RENK[i]], linewidths=2)
                kol.append(Line2D([], [], color=RENK[i], label=etiket(q)))
            ax.set_aspect("equal")
        elif tur == "kontur":
            Z = fonk(_basla(s, L[0]["e"][0]), (x, y))(X, Y)
            c = ax.contourf(X, Y, Z, levels=12, cmap=sirali)
            ax.contour(X, Y, Z, levels=c.levels, colors="white", linewidths=0.5)
            cetvel(c, label=s["z_adi"] or etiket(L[0]))
            ax.grid(False)
        elif tur == "vektor":
            U, V = (fonk(_basla(s, k), (x, y))(X, Y) for k in L[0]["e"])
            H = np.hypot(U, V)
            with np.errstate(all="ignore"):
                c = ax.quiver(X, Y, U / H, V / H, H, cmap=LinearSegmentedColormap.from_list("v", ["#8bb9ef", "#257de0", "#0d3a70"]), pivot="mid", scale=26, width=0.0035)
            cetvel(c, label="Büyüklük" if s["dil"] == "tr" else "Magnitude")
            ax.set_aspect("equal")
        else:
            c = ax.plot_surface(X, Y, fonk(_basla(s, L[0]["e"][0]), (x, y))(X, Y), cmap=sirali, linewidth=0, antialiased=True, rcount=90, ccount=90)
            cetvel(c, shrink=0.6, pad=0.1, label=s["z_adi"] or etiket(L[0]))
    elif tur == "cubuk":
        adlar = list(dict.fromkeys(str(k) for q in L for k in q["x"]))
        g = 0.8 / len(L)
        for i, q in enumerate(L):
            ax.bar([adlar.index(str(k)) + (i - (len(L) - 1) / 2) * g for k in q["x"]], [np.nan if v is None else v for v in q["y"]], g * 0.94, color=RENK[i], label=q["ad"])
        ax.set_xticks(range(len(adlar)), adlar)
        ax.grid(axis="x", visible=False)
    else:
        for i, q in enumerate(L):
            v = [np.nan if k is None else k for k in q["y"]]
            if tur == "cizgi":
                ax.plot(q["x"], v, color=RENK[i], label=q["ad"], marker="o" if len(v) <= 30 else None, markersize=5)
            else:
                ax.scatter(q["x"], v, *([q["z"]] if uc else []), color=RENK[i], label=q["ad"], s=34, marker="os^Dv PX*"[i] if i < 5 else "o", edgecolors="white", linewidths=0.6)
    if s.get("noktalar") and not uc and tur != "kutupsal":
        for px, py, ad in s["noktalar"]:
            ax.plot(px, py, "o", color=MUREKKEP, markersize=6, markeredgecolor="white", zorder=5)
            if ad:
                ax.annotate(ad, (px, py), xytext=(6, 6), textcoords="offset points", fontsize=9)
    if not uc and tur not in ("kutupsal", "cubuk", "cizgi", "sacilim"):
        a, b, c, d = *ax.get_xlim(), *ax.get_ylim()
        if a < 0 < b:
            ax.axvline(0, color="#9a9a9a", linewidth=0.9, zorder=1)
        if c < 0 < d:
            ax.axhline(0, color="#9a9a9a", linewidth=0.9, zorder=1)
    if tur != "kutupsal":
        ax.set_xlabel(s["x_adi"] or ("x" if tur in IFADELI else ""))
        ax.set_ylabel(s["y_adi"] or ("y" if tur in IFADELI else ""))
        if uc:
            ax.set_zlabel(s["z_adi"] or "z")
        if s["dil"] == "tr":
            for e in [ax.xaxis, ax.yaxis] + ([ax.zaxis] if uc else []):
                if not (tur == "cubuk" and e is ax.xaxis):
                    e.set_major_formatter(Virgul())
    if s["baslik"]:
        ax.set_title(s["baslik"])
    if tur in ("fonksiyon", "parametrik", "kutupsal", "kapali", "egri3b", *VERILI) and (len(L) > 1 or tur in IFADELI):
        ax.legend(handles=kol if tur == "kapali" else None, loc="upper left", bbox_to_anchor=(1.02, 1))
    if uc:
        for e in (ax.xaxis, ax.yaxis, ax.zaxis):
            e.pane.set_facecolor("white")
    fig.savefig(yol, format=bicim)
    plt.close(fig)


# ---------------------------------------------------------------- etkileşimli
def _tam(v, n=5):
    return [None if not np.isfinite(k) else float(f"{k:.{n}g}") for k in np.asarray(v, float).ravel()]


def etkilesimli(s, yol):
    from sayfa import sayfa
    tur, kod, L = s["tur"], [], []
    veri = {k: s[k] for k in ("tur", "baslik", "x_adi", "y_adi", "z_adi", "ax", "ay", "at", "dil")}
    veri |= {"kaydirici": list(s["kaydirici"].values()), "noktalar": s.get("noktalar") or [], "alan": s.get("alan")}
    if tur in VERILI:
        veri["seriler"] = s["seriler"]
    else:
        for q in s["seriler"]:
            m = [js(k, q["dg"], s["kaydirici"]) for k in q["e"]]
            ad = q["ad"]
            if None in m:
                if s["kaydirici"]:
                    raise ValueError(f"'{ad}' içindeki özel fonksiyon tarayıcıda hesaplanamıyor. Kaydırıcı kullanmadan çizin.")
                n = {"fonksiyon": 1500, "yuzey": 90, "vektor": 21}.get(tur, 140 if tur in ("kapali", "kontur") else 1500)
                if tur in ("fonksiyon", "parametrik", "kutupsal", "egri3b"):
                    w = np.linspace(*(s["ax"] if tur == "fonksiyon" else s["at"]), n)
                    L.append({"ad": ad, "ornek": [_tam(w)] + [_tam(fonk(k, q["dg"])(w)) for k in q["e"]]})
                else:
                    X, Y = np.meshgrid(np.linspace(*s["ax"], n), np.linspace(*s["ay"], n))
                    L.append({"ad": ad, "izgara": n, "deger": [_tam(fonk(k, q["dg"])(X, Y)) for k in q["e"]]})
                kod.append("null")
            else:
                L.append({"ad": ad})
                kod.append("[" + ", ".join(m) + "]")
        veri["seriler"] = L
        if tur == "fonksiyon" and s["ay"] is None:
            u = np.linspace(*s["ax"], 800)
            veri["ay"] = list(y_araligi([fonk(_basla(s, q["e"][0]), (x,))(u) for q in s["seriler"]]))
    uc = tur in UCBOYUT
    yol.write_text(sayfa(s["baslik"] or ("  |  ".join(q["ad"] for q in s["seriler"][:3]) if tur in IFADELI else "Grafik"), veri, ["three.min.js", "@grafik3b.js"] if uc else ["d3.min.js", "@grafik2b.js"], css="grafik.css",
                         on_kod="const ISLEV = [" + ",\n".join(kod) + "];"), encoding="utf-8")


def sec(s, cikti):
    """Otomatik yol seçimi. Kaydırıcı veya döndürülecek 3B varsa etkileşimli, yoksa daha hızlı olan durağan."""
    if cikti in ("duragan", "etkilesimli", "ikisi"):
        return cikti, "istek üzerine"
    if s["kaydirici"]:
        return "etkilesimli", "kaydırıcı istendi"
    if s["tur"] in UCBOYUT:
        n = sum(len(q.get("x", [])) for q in s["seriler"])
        return ("duragan", "nokta sayısı tarayıcı için çok") if n > 100000 else ("etkilesimli", "3B şekil döndürülebilsin diye")
    return "duragan", "en hızlı yol"


def ciz(a: dict) -> str:
    from pathlib import Path
    s = hazirla(a)
    yontem, neden = sec(s, a.get("cikti") or "otomatik")
    out = []
    if yontem in ("duragan", "ikisi"):
        b = time.perf_counter()
        yol = Path(a["yol_duragan"])
        duragan(s, yol, yol.suffix[1:], (float(a.get("genislik") or 6.5), float(a.get("yukseklik") or 4.2)))
        out.append(f"Durağan grafik (Matplotlib, {time.perf_counter() - b:.1f} sn): {yol}")
        if s["kaydirici"]:
            out.append("Durağan grafikte kullanılan değerler: " + ", ".join(f"{k} = {v['deger']:g}" for k, v in s["kaydirici"].items()))
    if yontem in ("etkilesimli", "ikisi"):
        b = time.perf_counter()
        etkilesimli(s, Path(a["yol_html"]))
        out.append(f"Etkileşimli grafik ({'Three.js' if s['tur'] in UCBOYUT else 'D3'}, {time.perf_counter() - b:.1f} sn): {a['yol_html']}\nTarayıcıda açılır, internet gerektirmez.")
    out.append(f"Yol seçimi: {neden}.")
    if s["tur"] in IFADELI:
        out.append("Okunan: " + "; ".join(", ".join(yaz(k) for k in q["e"]) for q in s["seriler"]))
    if s["notlar"]:
        out.append("Okuma notu: " + "; ".join(dict.fromkeys(s["notlar"])))
    return "\n".join(out)


if __name__ == "__main__":
    try:
        c = {"ok": True, "sonuc": ciz(_istek["args"])}
    except (ValueError, TypeError, ArithmeticError, OSError, KeyError, IndexError, AttributeError, NotImplementedError) as h:
        c = {"ok": False, "hata": str(h) or type(h).__name__}
    sys.stdout.buffer.write(json.dumps(c, ensure_ascii=False).encode("utf-8"))
