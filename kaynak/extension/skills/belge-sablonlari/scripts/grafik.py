"""Rapor içi grafik ve akış şeması (matplotlib). Renkler ve açıklama kutuları kullanıcının ML raporundan alındı."""
from __future__ import annotations

import io
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch

RENK = ["#2563EB", "#EA580C", "#059669", "#7C3AED", "#DC2626", "#64748B"]
ADLAR = {"mavi": "#2563EB", "turuncu": "#EA580C", "yesil": "#059669", "mor": "#7C3AED", "kirmizi": "#DC2626", "gri": "#64748B"}
TURLER = ("sutun", "cubuk", "cizgi", "dagilim", "histogram")


def _renk(r, k=0):
    r = str(r or "")
    return ADLAR.get(r) or (r if r.startswith("#") and len(r) == 7 else RENK[k % len(RENK)])


def _acik(r, oran=0.86):
    return tuple(1 - (1 - int(r[i:i + 2], 16) / 255) * (1 - oran) for i in (1, 3, 5))


def _sayi(v):
    return f"{v:g}".replace(".", ",")


def ciz(t: dict, blok: str = "grafik", yazi: str = "Calibri") -> bytes:
    var = {f.name for f in font_manager.fontManager.ttflist}
    aile = [f for f in (yazi, "Calibri", "Carlito", "Arial", "Liberation Sans", "DejaVu Sans") if f in var]
    with plt.rc_context({"font.family": aile or ["DejaVu Sans"], "font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": "#94A3B8", "axes.titleweight": "bold", "axes.titlesize": 13}):
        fig = _akis(t) if blok == "akis" else _grafik(t)
        b = io.BytesIO()
        fig.savefig(b, format="png", dpi=200, bbox_inches="tight", facecolor="white")
        plt.close(fig)
    return b.getvalue()


def _grafik(t):
    tur = str(t.get("tur", "sutun"))
    if tur not in TURLER:
        raise ValueError(f"Grafik türü '{tur}' yok. Seçenekler: {', '.join(TURLER)}")
    et = [str(e) for e in t.get("etiketler") or []]
    seri = t.get("seriler") or [{"ad": "", "degerler": t.get("degerler") or [], "x": t.get("x"), "y": t.get("y")}]
    fig, ax = plt.subplots(figsize=(7.6, max(2.6, 0.42 * len(et) * max(1, len(seri) * 0.7) + 1) if tur == "cubuk" else 4.0))
    nokta = []
    for k, s in enumerate(seri):
        r, ad = _renk(s.get("renk"), k), s.get("ad") or None
        y = s.get("y") or s.get("degerler") or []
        if not y:
            raise ValueError(f"Grafik serisi boş: {s.get('ad') or k + 1}. 'degerler' (veya 'y') listesi verin.")
        x = s.get("x") or t.get("x")
        if tur in ("sutun", "cubuk"):
            if len(et) != len(y):
                raise ValueError(f"'{s.get('ad') or 'seri'}' için {len(y)} değer var ama {len(et)} etiket verilmiş.")
            g = 0.76 / len(seri)
            yer = [i + (k - (len(seri) - 1) / 2) * g for i in range(len(y))]
            vur = t.get("vurgu")
            renk = [(_renk("turuncu") if e == vur else r) for e in et] if vur else r
            c = (ax.bar if tur == "sutun" else ax.barh)(yer, y, g * 0.94, color=renk, label=ad)
            if len(y) * len(seri) <= 24:
                ax.bar_label(c, labels=[_sayi(v) for v in y], padding=2, fontsize=9.5)
            nokta += list(zip(yer, y)) if tur == "sutun" else list(zip(y, yer))
        elif tur == "histogram":
            ax.hist(y, bins=int(t.get("kutu", 20)), color=r, alpha=0.85 if len(seri) == 1 else 0.6, label=ad)
        else:
            x = x or list(range(1, len(y) + 1))
            sayisal = all(isinstance(v, (int, float)) for v in x)
            if len(x) != len(y):
                raise ValueError(f"x ({len(x)}) ile y ({len(y)}) uzunluğu farklı.")
            if tur == "cizgi":
                ax.plot(et if et and len(et) == len(y) else x, y, color=r, lw=2, marker="o" if len(y) <= 25 else None, ms=5, label=ad)
            else:
                ax.scatter(x, y, s=18, color=r, alpha=0.6, label=ad, edgecolors="none")
            nokta += list(zip(range(len(y)), y)) if et or not sayisal else list(zip(x, y))
    if tur == "sutun":
        ax.set_xticks(range(len(et)), [textwrap.fill(e, 14) for e in et]); ax.margins(y=0.12)
    elif tur == "cubuk":
        ax.set_yticks(range(len(et)), [textwrap.fill(e, 28) for e in et]); ax.invert_yaxis(); ax.margins(x=0.1)
    for b in t.get("dogrular") or []:                      # {"y": 0.5, "metin": "eşik"} veya {"x": ...}
        f = ax.axhline if "y" in b else ax.axvline
        f(b.get("y", b.get("x")), color=_renk(b.get("renk"), 5), ls="--", lw=1.3, label=b.get("metin"))
    ax.set_title(t.get("baslik", "")); ax.set_xlabel(t.get("x_ad", "")); ax.set_ylabel(t.get("y_ad", ""))
    ax.grid(axis="x" if tur == "cubuk" else "y", color="#E2E8F0", lw=0.8); ax.set_axisbelow(True)
    if ax.get_legend_handles_labels()[0]:
        ax.legend(frameon=False, fontsize=9.5, loc="upper left", bbox_to_anchor=(1.01, 1), borderaxespad=0)
    _notlar(fig, ax, t.get("notlar") or [], nokta)
    ax.xaxis.set_major_formatter(_virgul()) if tur in ("cizgi", "dagilim", "histogram", "cubuk") and not et or tur == "cubuk" else None
    if tur != "cubuk":
        ax.yaxis.set_major_formatter(_virgul())
    return fig


def _virgul():
    from matplotlib.ticker import FuncFormatter
    return FuncFormatter(lambda v, _: _sayi(round(v, 6)))


def _notlar(fig, ax, notlar, nokta):
    """Oklu açıklama kutuları; veri noktalarından ve birbirinden en uzak yere konur."""
    if not notlar:
        return
    ax.margins(y=0.2); fig.canvas.draw()
    cev = ax.transData + ax.transAxes.inverted()
    dolu = [tuple(cev.transform(p)) for p in nokta]
    for k, n in enumerate(notlar):
        metin = textwrap.fill(str(n.get("metin", "")), 26)
        hedef = tuple(cev.transform((float(n["x"]), float(n["y"]))))
        aday = [(x, y) for x in (0.17, 0.34, 0.5, 0.66, 0.83) for y in (0.1, 0.3, 0.5, 0.7, 0.93)]
        def puan(a):
            d = min((((a[0] - p[0]) / 1.6) ** 2 + (a[1] - p[1]) ** 2) ** 0.5 for p in dolu) if dolu else 1
            return min(d, 0.22) - 0.12 * ((a[0] - hedef[0]) ** 2 + (a[1] - hedef[1]) ** 2) ** 0.5
        yer = max(aday, key=puan)
        dolu += [(yer[0] + dx, yer[1] + dy) for dx in (-0.13, 0, 0.13) for dy in (-0.05, 0.05)]
        r = _renk(n.get("renk"), [4, 2, 0, 3][k % 4])
        ax.annotate(metin, xy=(float(n["x"]), float(n["y"])), xytext=yer, textcoords="axes fraction", ha="center", va="center", fontsize=9,
                    color=r, fontweight="bold", bbox=dict(boxstyle="round,pad=0.35", fc=_acik(r, 0.92), ec=r, lw=1),
                    arrowprops=dict(arrowstyle="->", color=r, lw=1.2, connectionstyle="arc3,rad=0.15"))


def _akis(t):
    og = [{"baslik": o} if isinstance(o, str) else o for o in t.get("adimlar") or []]
    if not og:
        raise ValueError("akis bloğunda 'adimlar' listesi boş.")
    sut = min(len(og), 5)
    sat = -(-len(og) // sut)
    kr = 15 if sut >= 5 else 20 if sut == 4 else 28
    mt = [(textwrap.wrap(str(o.get("baslik", "")), kr - 2), textwrap.wrap(str(o.get("metin", "")), kr)) for o in og]
    yuk = max(len(a) * 0.24 + len(b) * 0.2 for a, b in mt) + 0.36
    H = sat * (yuk + 0.45) - 0.3
    fig, ax = plt.subplots(figsize=(8.2, H + (0.4 if t.get("baslik") else 0)))
    ax.set_xlim(0, 8.2); ax.set_ylim(0, H); ax.axis("off"); ax.set_title(t.get("baslik", ""))
    w = (8.2 - 0.38 * (sut - 1) - 0.1) / sut
    for k, (o, (a, b)) in enumerate(zip(og, mt)):
        r = _renk(o.get("renk"), [0, 5, 2, 1, 4][k % 5])
        x, y = 0.05 + (k % sut) * (w + 0.38), H - (k // sut) * (yuk + 0.45) - yuk - 0.05
        ax.add_patch(FancyBboxPatch((x + 0.06, y + 0.06), w - 0.12, yuk - 0.12, boxstyle="round,pad=0.06,rounding_size=0.1", fc=_acik(r), ec=r, lw=1.3))
        ust = y + yuk - 0.18
        for s in a:
            ax.text(x + w / 2, ust, s, ha="center", va="top", fontsize=10.5, fontweight="bold", color="#0F172A"); ust -= 0.24
        for s in b:
            ax.text(x + w / 2, ust, s, ha="center", va="top", fontsize=9, color="#334155"); ust -= 0.2
        if k < len(og) - 1:
            if (k + 1) % sut:
                ax.annotate("", (x + w + 0.37, y + yuk / 2), (x + w + 0.02, y + yuk / 2), arrowprops=dict(arrowstyle="-|>", color="#475569", lw=1.4))
            else:                                          # satır sonu: alttaki satırın başına
                ax.annotate("", (0.05 + w / 2, y - 0.43), (x + w / 2, y - 0.02), arrowprops=dict(arrowstyle="-|>", color="#475569", lw=1.2))
    return fig
