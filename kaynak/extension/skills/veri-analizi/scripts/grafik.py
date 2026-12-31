"""Veriden yayın kalitesinde grafik (matplotlib, 300 dpi PNG, SVG veya PDF)."""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evren_sdk import cikti_yolu
from veri_oku import hazirla, sayisal, sutun

# Renk körlüğü ayrımı denetlenmiş sabit sıra; seri sayısı arttıkça renk üretilmez.
RENK = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
MUREKKEP, SOLUK, IZGARA = "#191919", "#666666", "#e4e4e4"
SIRALI = LinearSegmentedColormap.from_list("s", ["#eef4fc", "#257de0", "#0d3a70"])
IKI_UC = LinearSegmentedColormap.from_list("i", ["#c2410c", "#f7a376", "#f0f0f0", "#7db2ee", "#155bb0"])
ISARET = ["o", "s", "^", "D", "v", "P", "X", "*"]


def stil():
    plt.rcParams.update({
        "font.family": ["Arial", "Liberation Sans", "DejaVu Sans"], "font.size": 10, "text.color": MUREKKEP, "axes.labelcolor": MUREKKEP, "xtick.color": SOLUK, "ytick.color": SOLUK, "axes.edgecolor": "#b5b5b5", "axes.linewidth": 0.8,
        "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "axes.axisbelow": True, "grid.color": IZGARA, "grid.linewidth": 0.8, "legend.frameon": False, "lines.linewidth": 2, "lines.solid_capstyle": "round",
        "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left", "svg.fonttype": "none", "pdf.fonttype": 42, "figure.dpi": 100, "savefig.dpi": 300, "savefig.bbox": "tight"})


def bitir(fig, ad: str, bicim: str) -> str:
    bicim = bicim if bicim in ("png", "svg", "pdf") else "png"
    f = cikti_yolu(ad, bicim)
    fig.savefig(f)
    plt.close(fig)
    return str(f)


def _sirala(s: pd.Series, en_cok: int, ad: str) -> list:
    v = [x for x in s.dropna().unique()]
    if len(v) > en_cok:
        raise ValueError(f"'{ad}' sütununda {len(v)} farklı değer var; bu grafikte en çok {en_cok} grup okunur. Süzgeç kullanın veya kategorileri birleştirin.")
    try:
        return sorted(v)
    except TypeError:
        return sorted(v, key=str)


def _efsane(ax, n, baslik):
    if n > 1:
        ax.legend(title=baslik, loc="upper left", bbox_to_anchor=(1.01, 1), alignment="left")


def grafik_ciz(dosya: str, tur: str, x: str = "", y: list[str] | None = None, grup: str = "", baslik: str = "", x_adi: str = "", y_adi: str = "", hata: str = "ga95", tablo: str = "", filtre: list | None = None, bicim: str = "png", genislik: float = 6.5, yukseklik: float = 4.2, dosya_adi: str = "") -> str:
    """Veri dosyasından grafik çizer."""
    d, _ = hazirla(dosya, tablo, filtre)
    y = [y] if isinstance(y, str) else [c for c in (y or []) if c]
    x, y, grup = sutun(d, x) if x else "", [sutun(d, c) for c in y], sutun(d, grup) if grup else ""
    stil()
    fig, ax = plt.subplots(figsize=(min(14, max(3, genislik)), min(12, max(2.5, yukseklik))))
    not_ = []
    if grup == x:
        grup = ""
    if tur in ("sutun", "cizgi") and x:
        if y:
            seri = {}
            if grup:
                if len(y) > 1:
                    raise ValueError("grup verildiğinde y alanına tek sütun yazın.")
                seri = {str(g): (d[d[grup] == g], y[0]) for g in _sirala(d[grup], 8, grup)}
            else:
                if len(y) > 8:
                    raise ValueError("En çok 8 seri çizilebilir.")
                seri = {c: (d, c) for c in y}
            sayi_x = tur == "cizgi" and (pd.api.types.is_numeric_dtype(d[x]) or pd.api.types.is_datetime64_any_dtype(d[x]))
            kat = sorted(d[x].dropna().unique()) if sayi_x else _sirala(d[x], 40, x)
            yer = np.array(kat) if sayi_x else np.arange(len(kat))
            w = min(0.8 / len(seri), 0.5)
            tek = True
            for i, (ad, (v, c)) in enumerate(seri.items()):
                g = pd.DataFrame({"x": v[x], "y": sayisal(v, c)}).dropna().groupby("x")["y"]
                o, n, sd = (s.reindex(kat) for s in (g.mean(), g.size(), g.std()))
                tek &= bool((n.fillna(1) <= 1).all())
                se = sd / np.sqrt(n)
                h = {"ss": sd, "sh": se, "ga95": se * stats.t.ppf(0.975, np.maximum(n - 1, 1))}.get(hata)
                h = None if h is None or h.isna().all() else h.where(n > 1).to_numpy(float)
                if tur == "sutun":
                    ax.bar(yer + (i - (len(seri) - 1) / 2) * w, o, w, color=RENK[i], label=ad, edgecolor="white", linewidth=1.2, yerr=h, error_kw={"ecolor": MUREKKEP, "elinewidth": 1, "capsize": 3})
                else:
                    m = o.notna().to_numpy()
                    ax.plot(yer[m], o[m], color=RENK[i], label=ad, marker=ISARET[i] if len(kat) <= 30 else None, markersize=6.5, markeredgecolor="white", markeredgewidth=1.2)
                    if h is not None:
                        ax.fill_between(yer[m], (o - h)[m].astype(float), (o + h)[m].astype(float), color=RENK[i], alpha=0.12, linewidth=0)
            if not tek:
                not_.append("Değerler grup ortalamasıdır" + {"ss": "; çubuklar standart sapma", "sh": "; çubuklar standart hata", "ga95": "; çubuklar %95 güven aralığı"}.get(hata, "") + ".")
            y_adi = y_adi or (y[0] if len(y) == 1 else "")
            _efsane(ax, len(seri), grup)
        else:
            sayi_x, g2 = False, _sirala(d[grup], 8, grup) if grup else [None]
            kat = _sirala(d[x], 40, x)
            yer, w = np.arange(len(kat)), min(0.8 / len(g2), 0.5)
            for i, g in enumerate(g2):
                n = (d if g is None else d[d[grup] == g])[x].value_counts().reindex(kat, fill_value=0)
                b = ax.bar(yer + (i - (len(g2) - 1) / 2) * w, n, w, color=RENK[i], label=str(g), edgecolor="white", linewidth=1.2)
                if len(kat) * len(g2) <= 12:
                    ax.bar_label(b, padding=2, fontsize=9)
            y_adi = y_adi or "Sıklık"
            _efsane(ax, len(g2), grup)
        if not sayi_x:
            uzun = max(len(str(k)) for k in kat) * len(kat) > 60
            ax.set_xticks(yer, [str(k) for k in kat], rotation=35 if uzun else 0, ha="right" if uzun else "center")
            ax.grid(axis="x", visible=False)
    elif tur == "histogram":
        if not y:
            y = [x]
        g2 = _sirala(d[grup], 3, grup) if grup else [None]
        if len(y) != 1 or not y[0]:
            raise ValueError("Histogram için y alanına tek sayısal sütun yazın.")
        s = sayisal(d, y[0]).dropna()
        ara = np.histogram_bin_edges(s, bins="auto" if len(s) > 1 else 5)
        for i, g in enumerate(g2):
            v = s if g is None else s[d.loc[s.index, grup] == g]
            ax.hist(v, bins=ara, color=RENK[i], alpha=1 if len(g2) == 1 else 0.55, edgecolor="white", linewidth=1.2, label=f"{g} (n = {len(v)})")
        ax.grid(axis="x", visible=False)
        x, x_adi, y_adi = "", x_adi or y[0], y_adi or "Sıklık"
        _efsane(ax, len(g2), grup)
    elif tur in ("kutu", "keman"):
        if x and len(y) == 1:
            kat = _sirala(d[x], 20, x)
            v = [sayisal(d[d[x] == k], y[0]).dropna().to_numpy(float) for k in kat]
        elif y:
            kat, v, x = y, [sayisal(d, c).dropna().to_numpy(float) for c in y], ""
        else:
            raise ValueError("y alanına sayısal sütun yazın.")
        dolu = [(k, a) for k, a in zip(kat, v) if len(a)]
        kat, v = [k for k, _ in dolu], [a for _, a in dolu]
        yer = np.arange(1, len(v) + 1)
        if tur == "keman":
            for b in ax.violinplot(v, yer, widths=0.7, showextrema=False)["bodies"]:
                b.set(facecolor=RENK[0], alpha=0.25, edgecolor="none")
        ax.boxplot(v, positions=yer, widths=0.12 if tur == "keman" else min(0.5, 0.45), patch_artist=True, showfliers=tur == "kutu", boxprops={"facecolor": RENK[0] if tur == "keman" else "#cfe1f8", "edgecolor": RENK[0]}, medianprops={"color": "white" if tur == "keman" else MUREKKEP, "linewidth": 2}, whiskerprops={"color": RENK[0]}, capprops={"color": RENK[0]}, flierprops={"marker": "o", "markersize": 4, "markerfacecolor": RENK[0], "markeredgecolor": "white"})
        ax.set_xticks(yer, [f"{k}\n(n = {len(a)})" for k, a in zip(kat, v)])
        ax.grid(axis="x", visible=False)
        y_adi = y_adi or (y[0] if len(y) == 1 else "")
        not_.append("Kutu çeyrekler arası aralığı, çizgi medyanı, bıyıklar 1,5 × ÇAA sınırını gösterir.")
    elif tur == "sacilim":
        if not x or len(y) != 1:
            raise ValueError("Saçılım için x ve tek y sütunu yazın.")
        a = pd.DataFrame({"x": sayisal(d, x), "y": sayisal(d, y[0]), "g": d[grup] if grup else ""}).dropna()
        g2 = _sirala(a["g"], 3, grup)
        for i, g in enumerate(g2):
            v = a[a["g"] == g]
            ax.scatter(v["x"], v["y"], s=34, color=RENK[i], marker=ISARET[i], alpha=0.8, edgecolor="white", linewidth=0.8, label=str(g))
            if len(v) > 2 and v["x"].nunique() > 1:
                r = stats.linregress(v["x"], v["y"])
                u = np.linspace(v["x"].min(), v["x"].max(), 50)
                ax.plot(u, r.intercept + r.slope * u, color=RENK[i], linewidth=2)
                not_.append(f"{str(g) + ': ' if grup else ''}y = {r.slope:.3f}x {'+' if r.intercept >= 0 else '−'} {abs(r.intercept):.3f}, r = {r.rvalue:.3f}, p {'< 0.001' if r.pvalue < 0.001 else f'= {r.pvalue:.3f}'}, n = {len(v)}")
        y_adi = y_adi or y[0]
        _efsane(ax, len(g2), grup)
    elif tur == "korelasyon":
        y = y or [c for c in d.columns if pd.api.types.is_numeric_dtype(d[c])]
        if not 2 <= len(y) <= 20:
            raise ValueError("Korelasyon haritası için 2 ile 20 arası sayısal sütun seçin.")
        r = pd.DataFrame({c: sayisal(d, c) for c in y}).corr().to_numpy()
        b = ax.imshow(np.ma.masked_where(np.triu(np.ones_like(r, bool), 1), r), cmap=IKI_UC, vmin=-1, vmax=1)
        ax.set_xticks(range(len(y)), y, rotation=45, ha="right"); ax.set_yticks(range(len(y)), y)
        ax.grid(False); ax.spines[:].set_visible(False); ax.tick_params(length=0)
        if len(y) <= 12:
            for i in range(len(y)):
                for j in range(i + 1):
                    ax.text(j, i, f"{r[i, j]:.2f}", ha="center", va="center", fontsize=9, color="white" if abs(r[i, j]) > 0.65 else MUREKKEP)
        fig.colorbar(b, ax=ax, shrink=0.8, label="Pearson r").outline.set_visible(False)
        x = ""
    elif tur == "qq":
        if len(y) != 1:
            raise ValueError("Q-Q grafiği için y alanına tek sütun yazın.")
        (u, v), (m, c, _) = stats.probplot(sayisal(d, y[0]).dropna())
        ax.scatter(u, v, s=30, color=RENK[0], edgecolor="white", linewidth=0.7)
        ax.plot(u, m * u + c, color=SOLUK, linewidth=1.5, linestyle=(0, (6, 4)))
        x, x_adi, y_adi = "", x_adi or "Kuramsal normal çeyreklikler", y_adi or f"{y[0]} (gözlenen)"
    else:
        raise ValueError("Grafik türü sutun, cizgi, histogram, kutu, keman, sacilim, korelasyon veya qq olmalı; sutun ve cizgi için x yazın.")
    if tur == "sutun":
        ax.axhline(0, color="#b5b5b5", linewidth=0.8)
    ax.set(xlabel=x_adi or x, ylabel=y_adi)
    if baslik:
        ax.set_title(baslik, pad=12)
    f = bitir(fig, dosya_adi or baslik or f"{tur}-{'-'.join([*y, x, grup]).strip('-')}"[:60], bicim)
    return f"Grafik kaydedildi: {f}\nVeri: {dosya}, {len(d)} satır." + ("\n" + "\n".join(not_) if not_ else "")
