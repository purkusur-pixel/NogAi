"""Uzun görev planı: hedef, adımlar, bitti ölçütü, kanıt ve çıkarılan dersler proje klasöründe durur; iş sonra kaldığı yerden sürer."""
from __future__ import annotations

import json
import os
import re
from datetime import datetime
from pathlib import Path

from evren_sdk import calisma_klasoru

DURUM = {"bekliyor": "○", "suruyor": "▶", "bitti": "✓", "takildi": "✗", "iptal": "–"}
EN_COK_ADIM, TAKILMA = 12, 3


def _kok() -> Path:
    return calisma_klasoru() / ".nogai" / "gorevler"


def _ad(s: str) -> str:
    s = s.translate(str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")).lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:50] or "gorev"


def _an() -> str:
    return datetime.now().strftime("%d.%m.%Y %H:%M")


def _hepsi() -> list[tuple[Path, dict]]:
    l = []
    for p in _kok().glob("*.json") if _kok().is_dir() else []:
        try:
            l.append((p, json.loads(p.read_text("utf-8"))))
        except (OSError, ValueError):
            continue
    return sorted(l, key=lambda x: x[0].stat().st_mtime, reverse=True)


def _bul(gorev: str) -> tuple[Path, dict]:
    l = _hepsi()
    if gorev:
        l = [x for x in l if x[0].stem == gorev or _ad(gorev) == x[0].stem]
    else:
        l = [x for x in l if not _bitti(x[1])] or l
        if len(l) > 1 and not _bitti(l[1][1]):
            raise ValueError("Birden çok açık görev var, gorev alanına adını yazın: " + ", ".join(x[0].stem for x in l[:10]))
    if not l:
        raise ValueError("Görev bulunamadı. Önce uzun_gorev_basla çağırın.")
    return l[0]


def _bitti(g: dict) -> bool:
    return all(a["durum"] in ("bitti", "iptal") for a in g["adimlar"])


def _adimlar(l: list) -> list[dict]:
    if not l:
        raise ValueError("En az bir adım gerekli.")
    if len(l) > EN_COK_ADIM:
        raise ValueError(f"En çok {EN_COK_ADIM} adım yazın; küçük işleri birleştirin.")
    s = []
    for a in l:
        i, o = str(a.get("is") or "").strip(), str(a.get("olcut") or "").strip()
        if not i or not o:
            raise ValueError("Her adımda 'is' ve 'olcut' (bittiğini nasıl anlayacağız) olmalı.")
        s.append({"is": i[:300], "olcut": o[:300], "durum": "bekliyor", "deneme": 0, "kanit": ""})
    return s


def _metin(ad: str, g: dict) -> str:
    n = sum(a["durum"] in ("bitti", "iptal") for a in g["adimlar"])
    s = [f"# {g['hedef']}", "", f"Görev adı: {ad} · Başlangıç {g['baslangic']} · Son değişiklik {g['degisiklik']} · {n}/{len(g['adimlar'])} adım tamam", ""]
    for i, a in enumerate(g["adimlar"], 1):
        s.append(f"{i}. {DURUM[a['durum']]} {a['is']}\n   Ölçüt: {a['olcut']}" + (f"\n   Kanıt: {a['kanit']}" if a["kanit"] else "") + (f"\n   Başarısız deneme: {a['deneme']}" if a["deneme"] else ""))
    if g["sinirlar"]:
        s += ["", "## Sınırlar", *[f"- {x}" for x in g["sinirlar"]]]
    if g["dersler"]:
        s += ["", "## Çıkarılan dersler", *[f"- {x}" for x in g["dersler"]]]
    if g["gecmis"]:
        s += ["", "## Plan değişiklikleri", *[f"- {x}" for x in g["gecmis"]]]
    return "\n".join(s) + "\n"


def _yaz(p: Path, g: dict) -> str:
    g["degisiklik"] = _an()
    p.parent.mkdir(parents=True, exist_ok=True)
    for y, m in ((p, json.dumps(g, ensure_ascii=False, indent=1)), (p.with_suffix(".md"), _metin(p.stem, g))):
        t = y.with_name(y.name + ".yeni")
        t.write_text(m, "utf-8")
        os.replace(t, y)
    return _metin(p.stem, g)


def uzun_gorev_basla(hedef: str, adimlar: list, sinirlar: list | None = None) -> str:
    hedef = hedef.strip()
    if not hedef:
        raise ValueError("Hedefi yazın.")
    p, n = _kok() / f"{_ad(hedef)}.json", 2
    while p.exists():
        p = _kok() / f"{_ad(hedef)}-{n}.json"
        n += 1
    g = {"hedef": hedef[:500], "baslangic": _an(), "adimlar": _adimlar(adimlar), "sinirlar": [str(x)[:300] for x in sinirlar or []], "dersler": [], "gecmis": []}
    return _yaz(p, g) + f"\nPlan .nogai/gorevler/{p.stem}.md dosyasında."


def uzun_gorev_guncelle(adim: int, durum: str, kanit: str = "", ders: str = "", gorev: str = "") -> str:
    p, g = _bul(gorev)
    if durum not in DURUM:
        raise ValueError("durum: " + ", ".join(DURUM))
    if not 1 <= int(adim) <= len(g["adimlar"]):
        raise ValueError(f"adim 1 ile {len(g['adimlar'])} arasında olmalı.")
    a = g["adimlar"][int(adim) - 1]
    if durum == "bitti" and len(kanit.strip()) < 5:
        raise ValueError(f"Kanıt olmadan bitti yazılamaz. Ölçüt: {a['olcut']}. Denetleyip gördüğünüz sonucu kanit alanına yazın.")
    if durum == "iptal" and not kanit.strip():
        raise ValueError("Neden iptal edildiğini kanit alanına yazın.")
    if durum == "takildi" and not ders.strip():
        raise ValueError("Neyin neden olmadığını ders alanına yazın; sonraki deneme aynı yolu izlemesin.")
    a["durum"], a["kanit"] = durum, kanit.strip()[:600] or a["kanit"]
    if durum == "suruyor":
        for i, b in enumerate(g["adimlar"], 1):
            if b is not a and b["durum"] == "suruyor":
                b["durum"] = "bekliyor"
    if ders.strip() and (x := f"{adim}. adım: {ders.strip()[:400]}") not in g["dersler"]:
        g["dersler"] = (g["dersler"] + [x])[-30:]
    ek = ""
    if durum == "takildi":
        a["deneme"] += 1
        ek = (f"\nBu adım {a['deneme']} kez takıldı. Aynı yolu yeniden denemeyin: uzun_gorev_yeniden_planla ile kalan adımları değiştirin veya kullanıcıya sorun." if a["deneme"] >= TAKILMA
              else "\nDersi uygulayan farklı bir yolla yeniden deneyin.")
    elif _bitti(g):
        ek = "\nBütün adımlar tamam. Hedefi bir kez daha kanıtlarla karşılaştırıp sonucu kullanıcıya yazın."
    return _yaz(p, g) + ek


def uzun_gorev_yeniden_planla(neden: str, adimlar: list, gorev: str = "") -> str:
    p, g = _bul(gorev)
    if not neden.strip():
        raise ValueError("Planın neden değiştiğini yazın.")
    kalan, yeni = [a for a in g["adimlar"] if a["durum"] == "bitti"], _adimlar(adimlar)
    if len(kalan) + len(yeni) > 40:
        raise ValueError("Görev çok büyüdü; yeni bir görev açın.")
    atilan = [a["is"] for a in g["adimlar"] if a["durum"] != "bitti"]
    g["gecmis"].append(f"{_an()}: {neden.strip()[:300]}" + (f" (çıkan adımlar: {'; '.join(atilan)[:400]})" if atilan else ""))
    g["adimlar"] = kalan + yeni
    return _yaz(p, g)


def uzun_gorev_durum(gorev: str = "") -> str:
    l = _hepsi()
    if not l:
        return "Bu klasörde kayıtlı uzun görev yok."
    acik = [x for x in l if not _bitti(x[1])]
    if gorev or len(acik) == 1:
        p, g = _bul(gorev)
        return _metin(p.stem, g)
    return "Kayıtlı görevler:\n" + "\n".join(f"- {p.stem}: {g['hedef'][:120]} ({sum(a['durum'] in ('bitti', 'iptal') for a in g['adimlar'])}/{len(g['adimlar'])})" for p, g in l[:30])
