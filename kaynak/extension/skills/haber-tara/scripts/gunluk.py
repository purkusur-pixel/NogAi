"""Zamanlayıcının (Windows Görev Zamanlayıcı, cron, launchd) çalıştırdığı günlük toplama. Model ve anahtar kullanmaz."""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import toplama as T  # noqa: E402

if __name__ == "__main__":
    f = T.kok() / "gunluk.txt"
    try:
        d = T.topla(T.kaynaklar())
        s = f"{d['okunan']} kaynak okundu, {d['yeni']} yeni haber, {len(d['hatalar'])} kaynak okunamadı"
    except Exception as e:  # noqa: BLE001 - ekran yok, hata kayda yazılır
        s = f"HATA: {type(e).__name__}: {e}"
    eski = f.read_text(encoding="utf-8").splitlines()[-60:] if f.exists() else []
    f.write_text("\n".join([*eski, f"{dt.datetime.now():%d.%m.%Y %H:%M} {s}"]) + "\n", encoding="utf-8")
