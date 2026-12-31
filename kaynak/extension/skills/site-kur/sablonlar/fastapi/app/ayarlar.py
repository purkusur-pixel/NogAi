"""Ayarlar ortam değişkenlerinden veya .env dosyasından okunur. Gizli değerleri koda yazmayın."""
import json
import os
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent


def _env_yukle(dosya: Path) -> None:
    if dosya.is_file():
        for satir in dosya.read_text(encoding="utf-8-sig").splitlines():
            ad, esit, deger = satir.partition("=")
            if esit and not ad.lstrip().startswith("#"):
                os.environ.setdefault(ad.strip(), deger.strip().strip("\"'"))


_env_yukle(KOK / ".env")

GELISTIRME = os.environ.get("GELISTIRME") == "1"
GIZLI_ANAHTAR = os.environ.get("GIZLI_ANAHTAR", "")
IZINLI_ADRESLER = [a.strip() for a in os.environ.get("IZINLI_ADRESLER", "localhost,127.0.0.1").split(",") if a.strip()]
VERI_KLASORU = Path(os.environ.get("VERI_KLASORU") or KOK / "veri")
VERI_KLASORU.mkdir(parents=True, exist_ok=True)
SITE = json.loads((KOK / "site.json").read_text(encoding="utf-8"))

if not GIZLI_ANAHTAR:
    raise RuntimeError("GIZLI_ANAHTAR tanımlı değil. .env.example dosyasını .env adıyla kopyalayıp doldurun.")
