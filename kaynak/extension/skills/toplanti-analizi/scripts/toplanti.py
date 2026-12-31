"""Toplantı dökümünden sayılabilen ölçüler: konuşma payı, söz alma, soru, dolgu sözcüğü. Yorumu sohbet modeli yapar."""
from __future__ import annotations

import re
from collections import Counter, defaultdict

from evren_sdk import docx_metni, girdi_yolu

ZAMAN = re.compile(r"(?:(\d{1,2}):)?(\d{1,2}):(\d{2})(?:[.,](\d{1,3}))?")
KISI = re.compile(r"^(?:\[?\(?(?P<z>(?:\d{1,2}:)?\d{1,2}:\d{2}(?:[.,]\d+)?)\)?\]?\s*[-–]?\s*)?(?P<ad>[^\W\d_][\w .'’()-]{0,48}?)\s*(?:\[?\(?(?P<z2>(?:\d{1,2}:)?\d{1,2}:\d{2})\)?\]?)?\s*:\s+(?P<m>.*)$")
DOLGU = ("ıı", "ee", "eee", "ııı", "hmm", "yani", "işte", "şey", "hani", "aslında", "um", "uh", "like", "you know", "actually", "basically")
YUMUSAK = ("belki", "sanırım", "galiba", "bir nevi", "herhalde", "olabilir mi acaba", "maybe", "kind of", "sort of", "i think", "perhaps")
SORU = re.compile(r"\?|\b(?:m[ıiuü](?:y[ıiuü]z|s[ıiuü]n(?:[ıiuü]z)?|y[ıiuü]m)?)\b[.!]?\s*$", re.I)


def _sn(s: str) -> float | None:
    m = ZAMAN.search(s or "")
    return int(m[1] or 0) * 3600 + int(m[2]) * 60 + int(m[3]) + float(f"0.{m[4] or 0}") if m else None


def _kucuk(s: str) -> str:
    return s.replace("I", "ı").replace("İ", "i").lower()


def _sozler(m: str, uz: str) -> list[dict]:
    """[{kisi, metin, bas, son}] söz sırasıyla; aynı kişinin art arda satırları birleşir."""
    l, bas, son = [], None, None
    for s in m.splitlines():
        s = s.strip()
        if not s or s == "WEBVTT" or s.isdigit() or s.startswith("NOTE"):
            continue
        if "-->" in s:
            a, b = s.split("-->", 1)
            bas, son = _sn(a), _sn(b)
            continue
        k, z = None, None
        if v := re.match(r"<v(?:\.[^ >]*)? ([^>]+)>(.*)", s):
            k, s = v[1].strip(), v[2]
        elif (v := KISI.match(s)) and not v["ad"].lower().startswith("http"):
            k, s, z = v["ad"].strip(), v["m"], _sn(v["z"] or v["z2"] or "")
        s = re.sub(r"<[^>]+>", "", s).strip()
        b0 = bas if bas is not None else z
        if k is None and l:
            k = l[-1]["kisi"]
        if l and l[-1]["kisi"] == k:
            l[-1]["metin"] += " " + s
            l[-1]["son"] = son if son is not None else l[-1]["son"]
        else:
            l.append({"kisi": k or "Belirtilmemiş", "metin": s, "bas": b0, "son": son})
        bas = son = None
    return [x for x in l if x["metin"]]


def _an(s: float | None) -> str:
    return "" if s is None else f"{int(s) // 3600:02d}:{int(s) % 3600 // 60:02d}:{int(s) % 60:02d}"


def toplanti_olc(dosya: str) -> str:
    p = girdi_yolu(dosya)
    uz = p.suffix.lower()
    if uz not in (".txt", ".md", ".vtt", ".srt", ".docx"):
        raise ValueError("Döküm txt, md, vtt, srt veya docx olmalı. Ses kaydı varsa önce yazıya çevirin.")
    l = _sozler(docx_metni(p) if uz == ".docx" else p.read_bytes().decode("utf-8-sig", "replace"), uz)
    if not l:
        raise ValueError("Dökümde konuşma bulunamadı.")
    k = defaultdict(lambda: Counter())
    for x in l:
        t, c = _kucuk(x["metin"]), k[x["kisi"]]
        c["soz"] += 1
        c["sozcuk"] += (n := len(re.findall(r"\w+", t)))
        c["uzun"] = max(c["uzun"], n)
        c["soru"] += sum(bool(SORU.search(z)) for z in re.findall(r"[^.!?]+[.!?]?", t) if z.strip())
        c["dolgu"] += sum(len(re.findall(rf"(?<!\w){re.escape(d)}(?!\w)", t)) for d in DOLGU)
        c["yumusak"] += sum(len(re.findall(rf"(?<!\w){re.escape(d)}(?!\w)", t)) for d in YUMUSAK)
        if x["bas"] is not None and x["son"] is not None:
            c["sn"] += max(0, round(x["son"] - x["bas"]))
    top = sum(c["sozcuk"] for c in k.values()) or 1
    s = [f"# {p.name}", f"{len(l)} söz alma, {len(k)} konuşmacı, {top} sözcük" + (f", kayıt {_an(max(x['son'] or x['bas'] or 0 for x in l))} uzunluğunda" if any(x["bas"] is not None for x in l) else ", zaman bilgisi yok"), "",
         "| Konuşmacı | Pay | Sözcük | Söz alma | Ortalama uzunluk | En uzun | Soru | Dolgu (100 sözcükte) | Yumuşatma |", "|---|---|---|---|---|---|---|---|---|"]
    for ad, c in sorted(k.items(), key=lambda x: -x[1]["sozcuk"]):
        s.append(f"| {ad} | %{100 * c['sozcuk'] / top:.0f} | {c['sozcuk']} | {c['soz']} | {c['sozcuk'] / c['soz']:.0f} | {c['uzun']} | {c['soru']} | {100 * c['dolgu'] / max(1, c['sozcuk']):.1f} | {c['yumusak']} |")
    if len(k) == 1:
        s += ["", "Dökümde konuşmacı adı ayrılmamış; kişiler arası karşılaştırma yapılamaz."]
    en = sorted((x for x in l if len(x["metin"].split()) > 60), key=lambda x: -len(x["metin"].split()))[:5]
    if en:
        s += ["", "## En uzun konuşmalar", *[f"- {_an(x['bas'])} {x['kisi']} ({len(x['metin'].split())} sözcük): {x['metin'][:160]}..." for x in en]]
    return "\n".join(s) + "\n\nPay sözcük sayısından hesaplandı. Söz kesme ölçülmedi: döküm bunu güvenilir göstermez. 'Yani', 'işte', 'şey' anlamlı da kullanılabilir; dolgu sayısı yaklaşıktır."
