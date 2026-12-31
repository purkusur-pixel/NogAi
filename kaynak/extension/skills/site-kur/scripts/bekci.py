"""NogAi Studio kapanınca arkada çalışan site sunucusunu durdurur: bekci.py <uygulama pid> <sunucu pid> <sunucu başlangıcı> <evren_sdk klasörü>

Sunucu açık kalırsa programın Python'unu kilitler, güncelleme ve kaldırma yapılamaz. Program çökse de çalışır.
"""
import sys
import time
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), *sys.argv[4:5]]
from ortak import agac_durdur, surec_baslangici  # noqa: E402


def bekle(uygulama: int, sunucu: int, bas: str, ara: float = 1) -> None:
    ilk = surec_baslangici(uygulama)
    while surec_baslangici(sunucu) == bas:
        if ilk is None or surec_baslangici(uygulama) != ilk:
            agac_durdur(sunucu)
            return
        time.sleep(ara)


if __name__ == "__main__":
    bekle(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], 3 if sys.platform == "darwin" else 1)
