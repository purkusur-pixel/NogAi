"""Çekiliş: işletim sisteminin güvenli rastgele kaynağıyla kazanan seçer ve denetlenebilir tutanak yazar."""
from __future__ import annotations

import csv
import hashlib
import io
import secrets
from datetime import datetime

from evren_sdk import cikti_yolu, girdi_yolu


def _oku(dosya: str, sutun: str) -> list[str]:
    p = girdi_yolu(dosya)
    if p.suffix.lower() in (".xlsx", ".xlsm"):
        from openpyxl import load_workbook
        w = load_workbook(p, read_only=True, data_only=True)
        satir = [["" if h is None else str(h) for h in s] for s in w.worksheets[0].iter_rows(values_only=True)]
        w.close()
    else:
        b = p.read_bytes()
        try:
            m = b.decode("utf-8-sig")
        except UnicodeDecodeError:
            m = b.decode("cp1254", "replace")
        if p.suffix.lower() == ".txt":
            return m.splitlines()
        ilk = m.split("\n", 1)[0]
        satir = list(csv.reader(io.StringIO(m), delimiter=max(";,\t", key=ilk.count)))
    satir = [s for s in satir if any(h.strip() for h in s)]
    if not satir:
        return []
    bas = [h.strip() for h in satir[0]]
    if sutun:
        i = next((i for i, h in enumerate(bas) if h.casefold() == sutun.strip().casefold()), None)
        if i is None:
            raise ValueError(f"'{sutun}' sütunu yok. Sütunlar: {', '.join(bas)}")
        return [s[i] if i < len(s) else "" for s in satir[1:]]
    if len(bas) > 1:
        raise ValueError(f"Hangi sütundan seçileceğini yazın. Sütunlar: {', '.join(bas)}")
    if bas[0].casefold() in ("ad", "adı", "ad soyad", "adı soyadı", "isim", "isim soyisim", "katılımcı", "katılımcılar", "e-posta", "eposta", "email", "name", "numara", "öğrenci"):
        satir = satir[1:]      # tek sütunlu listede başlık satırı katılımcı sayılmaz
    return [s[0] for s in satir]


def cekilis_yap(kazanan: int = 1, dosya: str = "", liste: list | None = None, sutun: str = "", yedek: int = 0, haric: list | None = None, tekrar_sayilsin: bool = False) -> str:
    if bool(dosya) == bool(liste):
        raise ValueError("Katılımcıları ya dosya ya da liste olarak verin.")
    ham = [" ".join(str(x).split()) for x in (_oku(dosya, sutun) if dosya else liste)]
    dolu = [x for x in ham if x]
    disi = {" ".join(str(x).split()).casefold() for x in haric or []}
    aday, gorulen, tekrar = [], set(), 0
    for x in dolu:
        a = x.casefold()
        if a in disi:
            continue
        if a in gorulen:
            tekrar += 1
            if not tekrar_sayilsin:
                continue
        gorulen.add(a)
        aday.append(x)
    kazanan, yedek = int(kazanan), int(yedek)
    if kazanan < 1 or yedek < 0:
        raise ValueError("Kazanan en az 1 olmalı, yedek eksi olamaz.")
    if kazanan + yedek > len(gorulen):
        raise ValueError(f"{len(gorulen)} farklı katılımcı var; {kazanan} kazanan ve {yedek} yedek seçilemez.")
    r, secilen, kalan = secrets.SystemRandom(), [], list(aday)
    while len(secilen) < kazanan + yedek:      # aynı kişi iki kez kazanamaz
        x = r.choice(kalan)
        secilen.append(x)
        kalan = [k for k in kalan if k.casefold() != x.casefold()]
    ozet = hashlib.sha256("\n".join(aday).encode()).hexdigest()
    s = ["# Çekiliş tutanağı", "", f"- Tarih: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}", f"- Kaynak: {dosya or 'sohbette verilen liste'}" + (f", {sutun} sütunu" if sutun else ""),
         f"- Okunan satır: {len(ham)}, çekilişe giren: {len(aday)}", f"- Yinelenen: {tekrar} ({'ayrı hak sayıldı' if tekrar_sayilsin else 'tek hak sayıldı'}), hariç tutulan: {len(disi)}, boş: {len(ham) - len(dolu)}",
         "- Yöntem: işletim sisteminin güvenli rastgele kaynağı (Python secrets), eşit olasılık", f"- Katılımcı listesinin SHA-256 özeti: {ozet}", "", "## Kazananlar", *[f"{i}. {x}" for i, x in enumerate(secilen[:kazanan], 1)]]
    s += ["", "## Yedekler", *[f"{i}. {x}" for i, x in enumerate(secilen[kazanan:], 1)]] if yedek else []
    y = cikti_yolu("cekilis-tutanagi", "md")
    y.write_text("\n".join(s) + "\n", "utf-8")
    return "\n".join(s) + f"\n\nTutanak: {y.name}"
