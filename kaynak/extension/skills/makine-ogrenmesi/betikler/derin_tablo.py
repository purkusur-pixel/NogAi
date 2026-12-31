"""Tablodan derin öğrenmeyle tahmin (PyTorch) ve aynı test verisinde gradyan artırmayla karşılaştırma."""
import torch  # noqa: F401 - Windows'ta diğer kütüphanelerden önce yüklenmeli
import joblib
import numpy as np
from ortak import *
from sklearn.base import clone


def ag_kur(torch, giris: int, cikis: int, katman: list, birak: float):
    k, n = [], giris
    for g in katman:
        k += [torch.nn.Linear(n, g), torch.nn.LayerNorm(g), torch.nn.GELU(), torch.nn.Dropout(birak)]
        n = g
    return torch.nn.Sequential(*k, torch.nn.Linear(n, cikis))


def is_():
    from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
    A = ayar_oku()
    adim("PyTorch yükleniyor")
    torch, cihaz, cihaz_adi = torch_hazirla()
    d, bos, y, sinif, sn = hedef_hazirla(veri_oku(A), A)
    X, saatli = tarih_ac(d[A["ozellikler"]])
    e, s, ic, aciklama = ayir(d, y, sinif, A)
    # Erken durdurma için eğitimin bir bölümü; zamanda en son bölüm, grupta ayrı gruplar.
    if A["dogrulama"] == "grup" and len(ic) > 5:
        c = np.concatenate([b for _, b in ic[:max(1, len(ic) // 5)]])
        a = np.setdiff1d(np.arange(len(e)), c)
    else:
        a, c = ic[-1]
    ei, di = e[a], e[c]
    on = on_isleme(X.iloc[ei], sinif)
    Z = on.fit_transform(X.iloc[ei], y[ei])
    ten = lambda M: torch.tensor(np.clip(np.asarray(M, dtype=np.float32), -10, 10))
    ort, ss = (0.0, 1.0) if sinif else (float(y[ei].mean()), float(y[ei].std()) or 1.0)
    hed = lambda v: torch.tensor(v, dtype=torch.long) if sinif else torch.tensor((v - ort) / ss, dtype=torch.float32)
    say = np.bincount(y[ei], minlength=len(sn)) if sinif else None
    dengele = sinif and np.bincount(y).min() / len(y) < 0.5 / len(sn)
    agirlik = torch.tensor(len(ei) / (len(sn) * np.maximum(say, 1)), dtype=torch.float32).to(cihaz) if dengele else None
    f_s, f_r = torch.nn.CrossEntropyLoss(weight=agirlik), torch.nn.SmoothL1Loss()
    kayip = (lambda p, t: f_s(p, t)) if sinif else (lambda p, t: f_r(p[:, 0], t))
    katman = A.get("katmanlar") or ([64, 32] if len(ei) < 2000 else [128, 64] if len(ei) < 20000 else [256, 128, 64])
    birak = 0.3 if len(ei) < 2000 else 0.15
    # Tek ağın sonucu başlangıç değerine göre oynar; üç ağın ortalaması alınır.
    aglar, gecmis = [], []
    for i in range(3):
        torch.manual_seed(TOHUM + i)
        ag = ag_kur(torch, Z.shape[1], len(sn) if sinif else 1, katman, birak).to(cihaz)
        g = egit(torch, ag, cihaz, (ten(Z), hed(y[ei])), (ten(on.transform(X.iloc[di])), hed(y[di])), kayip, int(A.get("tur") or 200), 2e-3, boyut=min(256, max(16, len(ei) // 30)), sabir=20, ad=f"Ağ {i + 1}/3")
        aglar.append(ag)
        gecmis = gecmis or g

    def tahmin(D):
        T = ten(on.transform(D))
        c = [cikti_al(torch, g, cihaz, T) for g in aglar]
        if sinif:
            p = np.mean([yumusak(k) for k in c], axis=0)
            return p.argmax(1), p
        return np.mean(c, axis=0)[:, 0] * ss + ort, None
    t, p = tahmin(X.iloc[s])
    tb = np.full(len(s), np.bincount(y[e]).argmax() if sinif else y[e].mean())
    rapor, m = test_raporu(y[s], t, tb, p, sinif, sn, A, "Sinir ağı")
    adim("Gradyan artırma ile karşılaştırılıyor")
    o2 = clone(on)
    w = {"class_weight": "balanced"} if dengele else {}
    gb = (HistGradientBoostingClassifier(learning_rate=0.06, random_state=TOHUM, **w) if sinif else HistGradientBoostingRegressor(learning_rate=0.06, random_state=TOHUM)).fit(o2.fit_transform(X.iloc[e], y[e]), y[e])
    tg = gb.predict(o2.transform(X.iloc[s]))
    mg, ana, ys = olc(y[s], tg, sinif), ANA(sinif), y[s]
    alt, ust = ornekle(lambda i: (olc(ys[i], t[i], sinif)[ana] - olc(ys[i], tg[i], sinif)[ana]) * (1 if sinif else -1), len(s))
    kayip_sekli(gecmis)
    tt = d.iloc[s].copy()
    tt["tahmin"] = [sn[v] for v in t] if sinif else t
    yaz(tt, "test-tahminleri")
    joblib.dump({"tur": "derin_tablo", "on": on, "katman": katman, "birak": birak, "giris": Z.shape[1], "agirliklar": [{k: v.cpu().numpy() for k, v in g.state_dict().items()} for g in aglar], "ort": ort, "ss": ss,
                 "ozellikler": A["ozellikler"], "turler": {c: A["turler"][c] for c in A["ozellikler"]}, "saatli": saatli, "hedef": A["hedef"], "siniflar": sn, "model": "Sinir ağı"}, CIKTI / "model.joblib", compress=3)
    b = [f"{len(d)} satır, {len(A['ozellikler'])} sütun, hedef: **{A['hedef']}** ({'sınıflandırma' if sinif else 'sayı tahmini'}). {aciklama}",
         f"Ağ: {' → '.join(map(str, [Z.shape[1], *katman, len(sn) if sinif else 1]))} nöron, üç ağın ortalaması. {len(ei)} satırla eğitildi, {len(di)} satırla ne zaman durulacağına karar verildi. {bas_harf(cihaz_adi)} kullanıldı.", rapor,
         "## Klasik modelle karşılaştırma\nAynı test satırlarında.\n\n" + md(["Model", *mg], [["Sinir ağı", *(s3(m[k]) for k in mg)], ["Gradyan artırma", *(s3(v) for v in mg.values())]])
         + ("\n\nSinir ağı bu veride gradyan artırmadan iyi." if alt > 0 else "\n\nBu veride gradyan artırma sinir ağından iyi; `tablo` betiğinin modeli tercih edilmeli." if ust < 0 else "\n\nİkisi arasındaki fark bu test verisiyle ayırt edilemiyor. Daha hızlı ve açıklaması daha kolay olan `tablo` betiğinin modeli yeterli olabilir."), notlar(A)]
    if len(bos):
        q, v = bos.copy(), tahmin(tarih_ac(bos[A["ozellikler"]], saatli)[0])[0]
        q[A["hedef"]] = [sn[i] for i in v] if sinif else v
        yaz(q, "bos-hedef-tahminleri")
        b.append(f"Hedefi boş olan {len(bos)} satır için tahmin üretildi: bos-hedef-tahminleri.xlsx.")
    bitir(f"{A['hedef']} tahmini (derin öğrenme)", b, {"betik": "derin_tablo", "model": "Sinir ağı", "hedef": A["hedef"], "dogrulama": A["dogrulama"], "olcu": m, "taban": olc(y[s], tb, sinif)})


if __name__ == "__main__":
    calistir(is_)
