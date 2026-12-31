"""Kaydedilmiş modeli yeni kayıtlara uygular. Yalnızca bu bilgisayarda üretilen modeli açın: model dosyası kod çalıştırabilir."""
import json
import sys

import numpy as np

if any(p.endswith(".pt") for p in sys.argv[1:2]) or (len(sys.argv) > 4 and sys.argv[4] == "torch"):
    import torch
from ortak import *


def tablo(m: dict, d: pd.DataFrame):
    import joblib  # noqa: F401
    sn = m["siniflar"]
    if m["tur"] == "metin":
        k = str.maketrans({"I": "ı", "İ": "i"})
        X = d[m["metin"]].fillna("").astype(str).map(lambda x: x.translate(k).lower()).to_numpy()
    else:
        X = tarih_ac(d[m["ozellikler"]], m["saatli"])[0]
    if m["tur"] == "derin_tablo":
        from derin_tablo import ag_kur
        torch, cihaz, _ = torch_hazirla()
        T, c = torch.tensor(np.clip(np.asarray(m["on"].transform(X), dtype=np.float32), -10, 10)), []
        for a in m["agirliklar"]:
            ag = ag_kur(torch, m["giris"], len(sn) or 1, m["katman"], m["birak"])
            ag.load_state_dict({k: torch.tensor(v) for k, v in a.items()})
            c.append(cikti_al(torch, ag.to(cihaz).eval(), cihaz, T))
        if not sn:
            return np.mean(c, axis=0)[:, 0] * m["ss"] + m["ort"], None
        p = np.mean([yumusak(z) for z in c], axis=0)
        return [sn[i] for i in p.argmax(1)], p.max(1)
    b = m["boru"]
    t = b.predict(X)
    return ([sn[int(i)] for i in t] if sn else t), (b.predict_proba(X).max(1) if sn and hasattr(b, "predict_proba") else None)


def main(model: str, girdi: str, cikti: str):
    if model.endswith(".pt"):
        import torch
        from resim import UZ, cnn, isle_yap, oku, resnet
        m = torch.load(model, weights_only=True, map_location="cpu")
        y = Path(json.loads(Path(girdi).read_text(encoding="utf-8")))
        l = [y] if y.is_file() else sorted(p for p in y.rglob("*") if p.suffix.lower() in UZ)
        if not l:
            raise ValueError("Klasörde resim yok.")
        ag = (resnet(len(m["siniflar"]), False) if m["ag"] == "resnet18" else cnn(len(m["siniflar"])))
        ag.load_state_dict(m["agirlik"])
        p = np.concatenate([yumusak(cikti_al(torch, ag.eval(), torch.device("cpu"), torch.from_numpy(np.stack([oku(f, m["boy"]) for f in l[i:i + 64]])), isle_yap("cpu", False))) for i in range(0, len(l), 64)])
        d = pd.DataFrame({"dosya": [str(f) for f in l], "tahmin": [m["siniflar"][i] for i in p.argmax(1)], "güven": p.max(1)})
    else:
        import joblib
        m = joblib.load(model)
        d = pd.read_pickle(girdi)
        t, p = tablo(m, d)
        d[f"tahmin: {m['hedef']}"] = t
        if p is not None:
            d["güven"] = p
    d.to_pickle(cikti)


if __name__ == "__main__":
    main(*sys.argv[1:4])
