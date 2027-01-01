"""Bir .dmg dosyasının biçimini, sıkıştırılmış ve açılmış boyutunu uzaktan okur (yalnızca son 512 bayt indirilir)."""
import struct
import sys
import urllib.request

UA = {"User-Agent": "NogAi"}
BICIM = {b"UDZO": "zlib", b"ULFO": "lzfse", b"UDBZ": "bzip2", b"UFBI": "sıkıştırmasız", b"UDCO": "ADC"}


def boyut(url: str) -> int:
    req = urllib.request.Request(url, method="HEAD", headers=UA)
    with urllib.request.urlopen(req) as r:
        return int(r.headers["Content-Length"])


def kuyruk(url: str, n: int) -> bytes:
    req = urllib.request.Request(url, headers={**UA, "Range": f"bytes={n - 512}-{n - 1}"})
    with urllib.request.urlopen(req) as r:
        return r.read()


def incele(ad: str, url: str) -> None:
    n = boyut(url)
    k = kuyruk(url, n)
    if k[:4] != b"koly":
        print(f"{ad}: koly imzası yok ({k[:4]!r})")
        return
    sektor = struct.unpack(">Q", k[492:500])[0]
    bicim = k[12:16]
    acik = sektor * 512
    ad_bicim = BICIM.get(bicim, repr(bicim))
    print(f"{ad}: {ad_bicim:12} sıkıştırılmış {n / 1e6:7.0f} MB, açılmış {acik / 1e6:7.0f} MB, oran {n / acik:.2f}")


for satir in sys.argv[1:]:
    ad, url = satir.split("=", 1)
    incele(ad, url)
