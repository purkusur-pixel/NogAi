"""Vektör motoru: modelin bir kez indirilmesi ve metnin bu bilgisayarda vektöre çevrilmesi."""
from __future__ import annotations

import hashlib
import os
import shutil
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

MODEL = "embeddinggemma-300m-ONNX"
SURUM = "5090578d9565bb06545b4552f76e6bc2c93e4a66"   # depo değişse de aynı dosya iner
ADRES = f"https://huggingface.co/onnx-community/{MODEL}/resolve/{SURUM}/"
# yerel ad: (depodaki yol, bayt, sha256)
DOSYALAR = {
    "model_q4.onnx": ("onnx/model_q4.onnx", 519322, "ad1dfee81a70f7944b9b9d1cc6e48075b832881cf33fab2f2b248be78f3f0043"),
    "tokenizer.json": ("tokenizer.json", 20323312, "4dda02faaf32bc91031dc8c88457ac272b00c1016cc679757d1c441b248b9c47"),
    "model_q4.onnx_data": ("onnx/model_q4.onnx_data", 196725760, "599962c3143b040de2dd05e5975be3e9091dd067cacc6a8f7186e3203bab9e02"),
}
TOPLAM = sum(b for _, b, _ in DOSYALAR.values())
BOYUT, EN_COK_BELIRTEC = 768, 1024
SORU, BELGE_ON = "task: search result | query: ", "title: none | text: "   # model bu ön eklerle eğitildi


def bildir(m: str) -> None:
    print(m, file=sys.__stderr__, flush=True)


def kok() -> Path:
    """Model ve dizin burada durur; uygulama veya skill güncellenince silinmez."""
    if k := os.environ.get("EVREN_ANLAMSAL_KLASORU"):
        return Path(k)
    if os.environ.get("LOCALAPPDATA"):
        return Path(os.environ["LOCALAPPDATA"]) / "EvrenStudio" / "anlamsal-arama"
    return Path.home() / ".cache" / "evren-studio" / "anlamsal-arama"


def model_klasoru() -> Path:
    return kok() / "model" / SURUM[:12]


def model_var() -> bool:
    """Dosyalar yalnızca özeti doğrulanınca bu adı alır; yarım inen '.yarim' adıyla kalır."""
    return all((p := model_klasoru() / ad).is_file() and p.stat().st_size == b for ad, (_, b, _) in DOSYALAR.items())


def _ac(istek: urllib.request.Request):
    """Sunucu yoğunsa bekleyip yeniden dener."""
    for deneme in range(3):
        try:
            return urllib.request.urlopen(istek, timeout=60)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 502, 503) or deneme == 2:
                raise
            sure = e.headers.get("Retry-After") or ""
            sure = min(120, int(sure) if sure.isdigit() else 20 * (deneme + 1))
            bildir(f"Model sunucusu yoğun, {sure} saniye sonra yeniden denenecek")
            time.sleep(sure)


def _indir(ad: str, onceki: int) -> None:
    yol, boyut, ozet = DOSYALAR[ad]
    hedef = model_klasoru() / ad
    if hedef.is_file() and hedef.stat().st_size == boyut:
        return
    yarim, h = hedef.with_name(ad + ".yarim"), hashlib.sha256()
    n = yarim.stat().st_size if yarim.is_file() else 0
    if n > boyut:
        yarim.unlink()
        n = 0
    if n < boyut:
        istek = urllib.request.Request(ADRES + yol, headers={"User-Agent": "NogAiStudio", **({"Range": f"bytes={n}-"} if n else {})})
        try:
            with _ac(istek) as r:
                if n and r.status != 206:   # sunucu kaldığı yerden vermedi
                    n = 0
                son = -1
                with open(yarim, "ab" if n else "wb") as f:
                    while v := r.read(1 << 20):
                        f.write(v)
                        n += len(v)
                        if n > boyut:
                            break
                        if (y := (onceki + n) * 100 // TOPLAM) != son:
                            son = y
                            bildir(f"Model indiriliyor: %{y} ({(onceki + n) // 10**6} / {TOPLAM // 10**6} MB)")
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"Model sunucusu (huggingface.co) {e.code} yanıtı verdi. Birkaç dakika sonra yeniden deneyin; kaldığı yerden sürer.") from None
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            raise RuntimeError(f"Model indirilemedi: {getattr(e, 'reason', e)}. İnternet bağlantınızı denetleyip yeniden deneyin; kaldığı yerden sürer.") from None
        if n < boyut:
            raise RuntimeError("Model indirmesi yarıda kesildi. Yeniden deneyin; kaldığı yerden sürer.")
    with open(yarim, "rb") as f:
        while v := f.read(1 << 20):
            h.update(v)
    if h.hexdigest() != ozet:
        yarim.unlink()
        raise RuntimeError("Model dosyası bozuk indi, kullanılmadı ve silindi. Yeniden deneyin.")
    os.replace(yarim, hedef)


def model_hazirla() -> None:
    if model_var():
        return
    k = model_klasoru()
    k.mkdir(parents=True, exist_ok=True)
    eksik = sum(b for ad, (_, b, _) in DOSYALAR.items() if not (k / ad).is_file())
    if shutil.disk_usage(k).free < eksik + 200 * 10**6:
        raise RuntimeError(f"Diskte yer yok: model için yaklaşık {(eksik + 200 * 10**6) // 10**6} MB boş alan gerekiyor.")
    onceki = 0
    for ad, (_, b, _) in DOSYALAR.items():
        _indir(ad, onceki)
        onceki += b


class Vektor:
    """Metinleri uzunluğu 1 olan vektörlere çevirir."""

    def __init__(self):
        model_hazirla()
        import onnxruntime as ort
        from tokenizers import Tokenizer
        ayar = ort.SessionOptions()
        ayar.intra_op_num_threads = max(1, min(8, (os.cpu_count() or 4) - 1))
        ayar.log_severity_level = 3
        self.oturum = ort.InferenceSession(str(model_klasoru() / "model_q4.onnx"), ayar, providers=["CPUExecutionProvider"])
        self.kesici = Tokenizer.from_file(str(model_klasoru() / "tokenizer.json"))
        self.kesici.enable_truncation(EN_COK_BELIRTEC)
        self.kesici.no_padding()

    def _bir(self, metin: str):
        import numpy as np
        ids = np.array([self.kesici.encode(metin).ids], "int64")
        v = self.oturum.run(["sentence_embedding"], {"input_ids": ids, "attention_mask": np.ones_like(ids)})[0][0]
        return (v / max(float(np.linalg.norm(v)), 1e-9)).astype("float32")

    def soru(self, metin: str):
        return self._bir(SORU + metin)

    def belge(self, metinler: list[str], ilerle=None):
        """Tek tek hesaplar: ölçümde bu modelde toplu hesap işlemcide daha yavaştı."""
        import numpy as np
        out = np.zeros((len(metinler), BOYUT), "float32")
        for i, m in enumerate(metinler):
            out[i] = self._bir(BELGE_ON + m)
            if ilerle:
                ilerle(i + 1, len(metinler))
        return out
