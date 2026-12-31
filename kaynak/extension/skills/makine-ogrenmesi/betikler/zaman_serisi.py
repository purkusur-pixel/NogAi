"""Zaman serisinde geleceği tahmin: geçmişi geriye sararak modelleri dener, en iyisiyle ileriyi tahmin eder."""
import json

import matplotlib.dates
import numpy as np
import pandas as pd
from ortak import *

AD = {"son_deger": "Son değer sürer", "mevsimsel": "Geçen dönemin aynısı", "ets": "Üstel düzeltme (ETS)", "dogrusal": "Doğrusal model (gecikmeli)", "gradyan_artirma": "Gradyan artırma (gecikmeli)", "gru": "GRU sinir ağı"}
MEVSIM = {"h": 24, "D": 7, "W": 52, "MS": 12, "QS": 4, "YS": 1}
SIKLIK = {"h": "saatlik", "D": "günlük", "W": "haftalık", "MS": "aylık", "QS": "üç aylık", "YS": "yıllık"}


def takvim(t: pd.DatetimeIndex, f: str) -> np.ndarray:
    c = [np.sin(2 * np.pi * t.month / 12), np.cos(2 * np.pi * t.month / 12)]
    if f in ("h", "D"):
        c += [(t.dayofweek == i).astype(float) for i in range(7)]
    if f == "h":
        c += [np.sin(2 * np.pi * t.hour / 24), np.cos(2 * np.pi * t.hour / 24)]
    return np.column_stack([np.asarray(x, dtype=float) for x in c])


def gecikmeler(m: int, n: int) -> list:
    l = [1, 2, 3, 4, 6, 8, m, m + 1, 2 * m]
    return sorted({x for x in l if 0 < x <= max(1, n // 3)})


def ozellik(v: np.ndarray, i: np.ndarray, L: list, T: np.ndarray, dayanak: np.ndarray, olcek: float) -> np.ndarray:
    g = np.column_stack([v[i - l] - dayanak for l in L])
    k = max(L)
    ort = np.array([v[max(0, j - k):j].mean() for j in i]) - dayanak
    return np.column_stack([g / olcek, ort / olcek, T[i]])


def gecikmeli(ad: str, seriler: dict, bit: int, ufuk: int, m: int, f: str, tarih) -> dict:
    """Bütün serilerden tek model öğrenir, sonra adım adım ileri gider. Değerin kendisi değil, son değerden farkı tahmin edilir; böylece eğilim sürdürülebilir."""
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.linear_model import RidgeCV
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    L = gecikmeler(m, bit)
    T = takvim(tarih, f)
    X, y, olc_ = [], [], {}
    for a, v in seriler.items():
        v = v[:bit]
        olc_[a] = float(np.std(np.diff(v))) or float(np.std(v)) or 1.0
        i = np.arange(max(L), bit)
        X.append(ozellik(v, i, L, T, v[i - 1], olc_[a]))
        y.append((v[i] - v[i - 1]) / olc_[a])
    X, y = np.vstack(X), np.concatenate(y)
    b = (make_pipeline(StandardScaler(), RidgeCV(np.logspace(-2, 4, 13))) if ad == "dogrusal" else HistGradientBoostingRegressor(learning_rate=0.05, max_iter=250, min_samples_leaf=min(20, max(3, len(y) // 20)), random_state=TOHUM)).fit(X, y)
    adlar = list(seriler)
    G = np.array([np.concatenate([seriler[a][:bit], np.zeros(ufuk)]) for a in adlar])
    o = np.array([olc_[a] for a in adlar])
    for h in range(ufuk):
        i = bit + h
        S = np.vstack([ozellik(G[j], np.array([i]), L, T, G[j, i - 1:i], o[j]) for j in range(len(adlar))])
        G[:, i] = G[:, i - 1] + b.predict(S) * o
    return {a: G[j, bit:] for j, a in enumerate(adlar)}


def ets(v: np.ndarray, ufuk: int, m: int) -> np.ndarray:
    from statsmodels.tsa.holtwinters import ExponentialSmoothing
    mev = "add" if m > 1 and len(v) >= 2 * m + 5 else None
    r = ExponentialSmoothing(v, trend="add", damped_trend=True, seasonal=mev, seasonal_periods=m if mev else None, initialization_method="estimated").fit()
    return np.asarray(r.forecast(ufuk))


def gru(seriler: dict, bit: int, ufuk: int, m: int, f: str, tarih, tur: int) -> dict:
    torch, cihaz, _ = torch_hazirla()
    w = min(max(2 * m, ufuk, 12), max(4, (bit - ufuk) // 2))
    T = takvim(tarih, f).astype(np.float32)
    X, Y, son = [], [], []
    for v in seriler.values():
        for i in range(w, bit - ufuk + 1):
            p = v[i - w:i]
            o, s = p.mean(), p.std() + 1e-6
            X.append(np.column_stack([(p - o) / s, T[i - w:i]]))
            Y.append((v[i:i + ufuk] - o) / s)
            son.append(i)
    if len(X) < 40:
        raise ValueError("GRU için geçmiş yetersiz")
    X, Y, son = torch.tensor(np.array(X, dtype=np.float32)), torch.tensor(np.clip(np.array(Y, dtype=np.float32), -10, 10)), np.array(son)
    esik = np.quantile(son, 0.85)
    a, c = np.flatnonzero(son <= esik - 1), np.flatnonzero(son > esik - 1)

    class Ag(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.g, self.c = torch.nn.GRU(X.shape[2], 48, batch_first=True), torch.nn.Sequential(torch.nn.Dropout(0.1), torch.nn.Linear(48, ufuk))

        def forward(self, x):
            return self.c(self.g(x)[0][:, -1])
    ag = Ag().to(cihaz)
    egit(torch, ag, cihaz, (X[a], Y[a]), (X[c], Y[c]), torch.nn.SmoothL1Loss(), tur, 3e-3, boyut=64, sabir=10, ad="GRU")
    out = {}
    for ad, v in seriler.items():
        p = v[bit - w:bit]
        o, s = p.mean(), p.std() + 1e-6
        x = torch.tensor(np.column_stack([(p - o) / s, T[bit - w:bit]]).astype(np.float32))[None]
        out[ad] = cikti_al(torch, ag, cihaz, x)[0] * s + o
    return out


def is_():
    A = ayar_oku()
    z, h, g, ufuk = A["zaman"], A["hedef"], A.get("grup") or "", int(A["ufuk"])
    d = veri_oku(A)
    d = d[d[z].notna() & d[h].notna()]
    f, ozet = A["siklik"], A["ozet"]
    d["_t"] = d[z].dt.to_period({"MS": "M", "QS": "Q", "YS": "Y"}.get(f, f)).dt.start_time
    d["_g"] = d[g].astype(str) if g else "Toplam" if ozet == "toplam" else "Ortalama"
    p = d.pivot_table(index="_t", columns="_g", values=h, aggfunc="sum" if ozet == "toplam" else "mean")
    p = p.reindex(pd.date_range(p.index.min(), p.index.max(), freq={"W": "W-MON"}.get(f, f)))
    # Yarım kalmış son dönem toplamı düşük gösterir ve tahmini aşağı çeker.
    son_an, son_donem = d[z].max(), p.index[-1]
    sonraki = p.index[-1] + pd.tseries.frequencies.to_offset({"W": "W-MON"}.get(f, f))
    if ozet == "toplam" and f != "D" and f != "h" and len(p) > 12 and (sonraki - son_an).days > max(1, 0.1 * (sonraki - son_donem).days) and d["_t"].nunique() < d[z].dt.date.nunique():
        p = p.iloc[:-1]
        A.setdefault("notlar", []).append(f"{son_donem:%d.%m.%Y} ile başlayan son dönem tamamlanmadığı için kullanılmadı.")
    bosluk = float(p.isna().mean().mean())
    p = p.fillna(0.0) if ozet == "toplam" else p.interpolate(limit_direction="both")
    if bosluk > 0:
        A.setdefault("notlar", []).append(f"Dönemlerin %{100 * bosluk:.1f} kadarında kayıt yoktu; " + ("sıfır sayıldı." if ozet == "toplam" else "aradaki değerlerle dolduruldu."))
    if p.shape[1] > 200:
        kal = p.sum().abs().nlargest(200).index
        A.setdefault("notlar", []).append(f"{p.shape[1]} seriden en büyük 200 tanesi alındı.")
        p = p[kal]
    n, m = len(p), MEVSIM[f]
    ufuk_en = max(1, n // 4)
    if n < 16:
        raise ValueError(f"{SIKLIK[f]} {n} dönem var; tahmin için en az 16 dönem gerekir. Daha sık bir dönem (siklik) seçin.")
    if ufuk > ufuk_en:
        A.setdefault("notlar", []).append(f"Geçmiş kısa olduğu için {ufuk} yerine {ufuk_en} dönem ileri tahmin edildi.")
        ufuk = ufuk_en
    m = m if n >= 2 * m + ufuk + 4 else 1
    S = {c: p[c].to_numpy(dtype=float) for c in p}
    tum = pd.date_range(p.index[0], periods=n + ufuk, freq=p.index.freq)
    eksi_olmaz = all((v >= 0).all() for v in S.values())

    def tahmin(ad, bit):
        if ad == "son_deger":
            o = {a: np.repeat(v[bit - 1], ufuk) for a, v in S.items()}
        elif ad == "mevsimsel":
            o = {a: np.array([v[bit - m + (i % m)] for i in range(ufuk)]) for a, v in S.items()}
        elif ad == "ets":
            o = {a: ets(v[:bit], ufuk, m) for a, v in S.items()}
        elif ad == "gru":
            o = gru(S, bit, ufuk, m, f, tum, int(A.get("tur") or 60))
        else:
            o = gecikmeli(ad, S, bit, ufuk, m, f, tum)
        if any(not np.isfinite(v).all() for v in o.values()):
            raise ValueError("geçersiz tahmin üretti")
        return {a: np.maximum(v, 0) if eksi_olmaz else v for a, v in o.items()}
    adaylar = ["son_deger", *(["mevsimsel"] if m > 1 else []), *(A.get("modeller") or [*(["ets"] if len(S) <= 30 and not (f == "h" and n > 5000) else []), "dogrusal", "gradyan_artirma"])]
    adaylar = list(dict.fromkeys(a for a in adaylar if a in AD and (a != "mevsimsel" or m > 1)))
    ilk = max(2 * m + 4 if m > 1 else 10, n // 2)
    kesim = [k for k in (n - ufuk * i for i in range(5, 0, -1)) if k >= ilk] or [n - ufuk]
    if len(kesim) < 3 and ufuk > 1:            # az geçmişte sınama pencereleri üst üste biner
        kesim = sorted(set(np.linspace(max(ilk, n - 3 * ufuk), n - ufuk, 4).astype(int)))
        kesim = [k for k in kesim if 8 <= k <= n - ufuk]
    hata, artik, adimsay = {}, {a: [] for a in adaylar}, 0
    for k in kesim:
        for a in adaylar:
            adimsay += 1
            if a in hata:
                continue
            adim(f"{AD[a]} geçmişte sınanıyor", adimsay, len(kesim) * len(adaylar))
            try:
                o = tahmin(a, k)
                artik[a].append(np.array([S[c][k:k + ufuk] - o[c] for c in S]))
            except (ValueError, np.linalg.LinAlgError, ModuleNotFoundError) as e:
                hata[a] = "PyTorch kurulu değil" if isinstance(e, ModuleNotFoundError) else str(e).split("\n")[0][:140]
    # Her seri kendi olağan değişimine bölünür; büyük seri ötekileri ezmez.
    olcek = np.array([np.mean(np.abs(v[m:] - v[:-m])) or np.mean(np.abs(v)) or 1.0 for v in S.values()])
    skor = {}
    for a, l in artik.items():
        if a in hata or not l:
            continue
        r = np.array(l)
        gercek = sum(np.abs(np.array([v[k:k + ufuk] for v in S.values()])).sum() for k in kesim)
        skor[a] = {"MASE": float((np.abs(r).mean(axis=(0, 2)) / olcek).mean()), "MAE": float(np.abs(r).mean()), "Toplam hata %": 100 * float(np.abs(r).sum()) / gercek if gercek else float("nan")}
    taban = min((a for a in ("son_deger", "mevsimsel") if a in skor), key=lambda a: skor[a]["MASE"])
    sirali = sorted(skor, key=lambda a: skor[a]["MASE"])
    en = sirali[0]
    adim(f"{AD[en]} ile {ufuk} dönem ileri tahmin ediliyor")
    ileri = tahmin(en, n)
    r = np.array(artik[en])                                        # pencere x seri x adım
    satir = []
    for j, c in enumerate(S):
        yay = np.array([np.quantile(np.abs(r[:, j, :i + 1]), 0.8) for i in range(ufuk)])
        yay = np.maximum.accumulate(yay)
        for i in range(ufuk):
            satir.append({**({g: c} if g else {}), "dönem": tum[n + i], "tahmin": ileri[c][i], "alt": max(0, ileri[c][i] - yay[i]) if eksi_olmaz else ileri[c][i] - yay[i], "üst": ileri[c][i] + yay[i]})
    T = pd.DataFrame(satir)
    yaz(T, "tahmin")
    goster = list(p.sum().abs().nlargest(6).index)
    kol = 1 if len(goster) == 1 else 2
    fig, ek = plt.subplots(int(np.ceil(len(goster) / kol)), kol, figsize=(8.5, 3.2 if len(goster) < 3 else 2.4 * np.ceil(len(goster) / kol)), layout="constrained", squeeze=False)
    for ax, c in zip(ek.flat, goster):
        b = max(0, n - max(6 * ufuk, 2 * m, 40))
        q = T[T[g] == c] if g else T
        ax.plot(p.index[b:], S[c][b:], color=RENK[0], linewidth=1.5, label="Gerçek")
        ax.plot(q["dönem"], q["tahmin"], color=RENK[1], marker="o", markersize=3, label="Tahmin")
        ax.fill_between(q["dönem"], q["alt"], q["üst"], color=RENK[1], alpha=0.18, linewidth=0, label="Beklenen aralık")
        ax.set_title(c if g else h)
        ax.xaxis.set_major_locator(matplotlib.dates.AutoDateLocator(maxticks=6))
        ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter({"MS": "%m.%Y", "QS": "%m.%Y", "YS": "%Y", "h": "%d.%m %H:%M"}.get(f, "%d.%m.%y")))
    for ax in list(ek.flat)[len(goster):]:
        ax.set_visible(False)
    fig.legend(*ek.flat[0].get_legend_handles_labels(), loc="outside lower center", ncols=3, fontsize=9)
    kaydet(fig, "tahmin")
    iyilesme = 1 - skor[en]["MASE"] / skor[taban]["MASE"] if skor[taban]["MASE"] else 0
    bol = [f"{len(d)} kayıt, {SIKLIK[f]} {ozet} olarak {n} dönem ({p.index[0]:%d.%m.%Y} – {p.index[-1]:%d.%m.%Y}){f', {len(S)} seri ({g})' if g else ''}. Hedef: **{h}**.",
           f"## Geçmişte sınama\nHer model {len(kesim)} ayrı tarihte durdurulup yalnızca o güne kadarki veriyle {ufuk} dönem ilerisini tahmin etti.\n\n" + md(["Model", *skor[en]], [["**" + AD[a] + "**" if a == en else AD[a], *(s3(v) for v in skor[a].values())] for a in sirali])
           + "\n\nMASE 1'in altındaysa model, basit tekrardan iyidir.",
           ("**Uyarı:** Hiçbir model basit tekrar yöntemini geçemedi; tahmini kaba bir beklenti sayın." if en == taban else "**Uyarı:** Kazanç küçük; basit tekrar yöntemi neredeyse aynı sonucu veriyor." if iyilesme < 0.05 else f"{AD[en]}, en iyi basit yöntemden %{100 * iyilesme:.0f} daha az hata yaptı."),
           f"## Gelecek {ufuk} dönem\n" + (f"İlk {min(24, len(T))} satır; hepsi tahmin dosyasında.\n" if len(T) > 24 else "") + "\n" + md([*([g] if g else []), "Dönem", "Tahmin", "Alt", "Üst"], [[*([x[g]] if g else []), f"{x['dönem']:%d.%m.%Y}" + (f" {x['dönem']:%H:%M}" if f == "h" else ""), s3(x["tahmin"]), s3(x["alt"]), s3(x["üst"])] for x in T.head(24).to_dict("records")])
           + "\n\nAralık, geçmiş sınamalardaki hataların %80'ini kapsayan genişliktir. Tahmin yalnızca bu serinin geçmişine bakar; kampanya, zam, tatil gibi etkileri bilmez."]
    for a, e in hata.items():
        A.setdefault("notlar", []).append(f"{AD[a]} denenemedi: {e}")
    bol.append(notlar(A))
    bitir(f"{h} için gelecek tahmini", bol, {"betik": "zaman_serisi", "model": AD[en], "hedef": h, "dogrulama": "geriye sarma", "olcu": skor[en], "taban": skor[taban]})


if __name__ == "__main__":
    if "gru" in (json.loads((KOD / "ayar.json").read_text(encoding="utf-8")).get("modeller") or []):
        import torch  # noqa: F401
    calistir(is_)
