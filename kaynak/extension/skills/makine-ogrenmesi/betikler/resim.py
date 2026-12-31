"""Resim sınıflandırma (PyTorch). Klasör adları sınıftır: resimler/kedi/1.jpg, resimler/kopek/2.jpg."""
import torch  # noqa: F401 - Windows'ta diğer kütüphanelerden önce yüklenmeli
import numpy as np
from ortak import *
from PIL import Image, ImageOps, UnidentifiedImageError

UZ = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}
ORT, SS = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)


def oku(f, boy: int) -> np.ndarray:
    with Image.open(f) as g:
        return np.asarray(ImageOps.fit(ImageOps.exif_transpose(g).convert("RGB"), (boy, boy), Image.Resampling.BILINEAR))


def cnn(sinif: int):
    n = torch.nn
    b = lambda a, c: [n.Conv2d(a, c, 3, padding=1, bias=False), n.BatchNorm2d(c), n.ReLU(), n.MaxPool2d(2)]
    return n.Sequential(*b(3, 32), *b(32, 64), *b(64, 128), *b(128, 128), n.AdaptiveAvgPool2d(1), n.Flatten(), n.Dropout(0.3), n.Linear(128, sinif))


def resnet(sinif: int, hazir: bool = True):
    from torchvision.models import ResNet18_Weights, resnet18
    if hazir:
        adim("Hazır ResNet18 ağırlığı yükleniyor (ilk seferde 45 MB iner)")
    ag = resnet18(weights=ResNet18_Weights.DEFAULT if hazir else None, progress=False)
    ag.fc = torch.nn.Linear(ag.fc.in_features, sinif)
    return ag


def isle_yap(cihaz, cevir: bool):
    o, s = (torch.tensor(v, device=cihaz).view(1, 3, 1, 1) for v in (ORT, SS))

    def isle(x, egitim):
        x = x.permute(0, 3, 1, 2).float() / 255
        if egitim:
            if cevir and torch.rand(1) < 0.5:
                x = x.flip(3)
            k = max(2, x.shape[-1] // 12)                           # rastgele kaydırma ve parlaklık
            dx, dy = torch.randint(-k, k + 1, (2,)).tolist()
            x = (torch.roll(x, (dy, dx), (2, 3)) * (0.8 + 0.4 * torch.rand(len(x), 1, 1, 1, device=x.device))).clamp(0, 1)
        return (x - o) / s
    return isle


def is_():
    from sklearn.model_selection import train_test_split
    A = ayar_oku()
    _, cihaz, cihaz_adi = torch_hazirla()
    kok = Path(A["klasor"])
    sn = sorted(p.name for p in kok.iterdir() if p.is_dir() and any(q.suffix.lower() in UZ for q in p.rglob("*")))
    if len(sn) < 2:
        raise ValueError("Klasörde en az iki alt klasör olmalı; her alt klasörün adı bir sınıf sayılır.")
    dosya, y = [], []
    for i, c in enumerate(sn):
        l = sorted(p for p in (kok / c).rglob("*") if p.suffix.lower() in UZ)
        dosya += l
        y += [i] * len(l)
    y = np.array(y)
    if np.bincount(y).min() < 10:
        raise ValueError(f"'{sn[int(np.bincount(y).argmin())]}' sınıfında {np.bincount(y).min()} resim var; her sınıfta en az 10 resim gerekir.")
    ad = (A.get("modeller") or ["resnet18"])[0]
    boy = 224 if ad == "resnet18" else 96
    if len(dosya) * boy * boy * 3 > 6e9:
        boy = 128
        if len(dosya) * boy * boy * 3 > 6e9:
            raise ValueError(f"{len(dosya)} resim belleğe sığmaz. Sınıf başına resim sayısını azaltın.")
    X, tut, ozet = [], [], {}
    for i, f in enumerate(dosya):
        if i % 200 == 0:
            adim("Resimler okunuyor", i, len(dosya))
        try:
            X.append(oku(f, boy))
            tut.append(i)
            ozet.setdefault(X[-1].tobytes(), []).append(len(tut) - 1)
        except (OSError, UnidentifiedImageError, ValueError):
            A.setdefault("notlar", []).append(f"Okunamadı: {f.name}")
    X, y, dosya = np.stack(X), y[tut], [dosya[i] for i in tut]
    ayni = [l[1:] for l in ozet.values() if len(l) > 1]
    if ayni:                                                        # aynı resim hem eğitimde hem testte olursa başarı şişer
        kal = np.setdiff1d(np.arange(len(y)), np.concatenate(ayni))
        A.setdefault("notlar", []).append(f"Birebir aynı {len(y) - len(kal)} resim çıkarıldı.")
        X, y, dosya = X[kal], y[kal], [dosya[i] for i in kal]
    e, s = train_test_split(np.arange(len(y)), test_size=0.2, stratify=y, random_state=TOHUM)
    a, c = train_test_split(e, test_size=0.15, stratify=y[e], random_state=TOHUM)
    ten = lambda i: (torch.from_numpy(X[i]), torch.tensor(y[i], dtype=torch.long))
    say = np.bincount(y[a], minlength=len(sn))
    w = torch.tensor(len(a) / (len(sn) * np.maximum(say, 1)), dtype=torch.float32, device=cihaz)
    kayip, isle = torch.nn.CrossEntropyLoss(weight=w, label_smoothing=0.05), isle_yap(cihaz, A.get("cevir", ad == "resnet18"))
    tur = int(A.get("tur") or (12 if ad == "resnet18" else 40))
    if ad == "resnet18":
        try:
            ag = resnet(len(sn)).to(cihaz)
        except OSError as h:
            raise ValueError(f"Hazır ResNet ağırlıkları indirilemedi ({h}). İnternet bağlantısını denetleyin veya modeller alanına cnn yazarak sıfırdan eğitin.") from None
        for q in ag.parameters():
            q.requires_grad = False
        for q in ag.fc.parameters():
            q.requires_grad = True
        gecmis = egit(torch, ag, cihaz, ten(a), ten(c), kayip, max(3, tur // 3), 3e-3, 32, 3, "Son katman", isle)
        for q in [*ag.layer4.parameters(), *ag.fc.parameters()]:
            q.requires_grad = True
        gecmis += egit(torch, ag, cihaz, ten(a), ten(c), kayip, tur, 1e-4, 32, 5, "İnce ayar", isle)
    elif ad == "cnn":
        ag = cnn(len(sn)).to(cihaz)
        gecmis = egit(torch, ag, cihaz, ten(a), ten(c), kayip, tur, 2e-3, 32, 10, "CNN", isle)
    else:
        raise ValueError("Resim için modeller: resnet18 veya cnn.")
    p = yumusak(cikti_al(torch, ag, cihaz, torch.from_numpy(X[s]), isle))
    t = p.argmax(1)
    A.update(dogrulama="rastgele", hedef="sınıf")
    MA = {"resnet18": "ResNet18 (hazır ağırlıklardan ince ayar)", "cnn": "CNN (sıfırdan)"}[ad]
    test, m = test_raporu(y[s], t, np.full(len(s), say.argmax()), p, True, sn, A, MA)
    kayip_sekli(gecmis)
    yan = np.flatnonzero(t != y[s])
    yan = yan[np.argsort(-p[yan].max(1))][:12]
    if len(yan):
        fig, ek = plt.subplots(int(np.ceil(len(yan) / 4)), 4, figsize=(8, 2.3 * np.ceil(len(yan) / 4)), layout="constrained", squeeze=False)
        for ax in ek.flat:
            ax.axis("off")
        for ax, i in zip(ek.flat, yan):
            ax.imshow(X[s][i])
            ax.set_title(f"{sn[t[i]]} dedi\ngerçek: {sn[y[s][i]]}", fontsize=8, fontweight="normal")
        kaydet(fig, "en-emin-yanlislar")
    yaz(pd.DataFrame({"dosya": [str(dosya[i]) for i in s], "gerçek": [sn[i] for i in y[s]], "tahmin": [sn[i] for i in t], "güven": p.max(1)}), "test-tahminleri")
    torch.save({"tur": "resim", "ag": ad, "boy": boy, "siniflar": sn, "agirlik": ag.state_dict()}, CIKTI / "model.pt")
    bitir("Resim sınıflandırma", [f"{len(y)} resim, {len(sn)} sınıf: {', '.join(f'{c} ({n})' for c, n in list(zip(sn, np.bincount(y)))[:20])}. Resimlerin %20'si test için ayrıldı. {bas_harf(cihaz_adi)} kullanıldı.", test, notlar(A)],
          {"betik": "resim", "model": MA, "hedef": "sınıf", "dogrulama": "rastgele", "olcu": m})


if __name__ == "__main__":
    calistir(is_)
