"""Soru listesini okur ve tek biçime getirir. Bütün üreticiler bu biçimi kullanır."""
from __future__ import annotations

import json
import re

from evren_sdk import girdi_yolu

SECMELI = ("coktan_secmeli", "onay_kutusu", "acilir", "dogru_yanlis")
TURLER = SECMELI + ("kisa", "paragraf", "olcek", "yildiz", "izgara", "onay_izgara", "tarih", "saat", "bolum", "aciklama")
ES = {"test": "coktan_secmeli", "çoktan_seçmeli": "coktan_secmeli", "tek_secim": "coktan_secmeli", "coklu_secim": "onay_kutusu", "liste": "acilir",
      "acik_uclu": "paragraf", "uzun": "paragraf", "metin": "kisa", "kisa_cevap": "kisa", "likert": "olcek", "puanlama": "yildiz", "matris": "izgara", "doğru_yanlış": "dogru_yanlis"}


def liste(x) -> list:
    if isinstance(x, str) and x.strip()[:1] == "[":
        x = json.loads(x)
    return x if isinstance(x, list) else [] if x in (None, "") else [x]


def _dogrular(s: dict, sec: list[str], yer: str) -> list[int]:
    """Doğru yanıtları 0'dan başlayan sıraya çevirir. Metin, harf (A) veya 1'den başlayan sıra kabul eder."""
    out = []
    for d in liste(s.get("dogru")):
        if d is True or d is False:
            d = "Doğru" if d else "Yanlış"
        t = str(d).strip()
        if t in sec:
            i = sec.index(t)
        elif t.isdigit() and not all(re.fullmatch(r"[\d.,\s-]+", x) for x in sec):   # seçenekler sayıysa "2" sıra mı değer mi belli olmaz
            i = int(t) - 1
        elif re.fullmatch(r"[A-Ha-h]\)?", t):
            i = ord(t[0].upper()) - 65
        else:
            i = -1
        if not 0 <= i < len(sec):
            raise ValueError(f"{yer}: doğru yanıt '{t}' seçeneklerde yok. Seçenek metnini, harfini (A) veya, seçenekler sayı değilse, 1'den başlayan sırasını yazın.")
        if i not in out:
            out.append(i)
    return sorted(out)


def sorulari_al(sorular=None, dosya: str = "") -> list[dict]:
    if dosya:
        v = json.loads(girdi_yolu(dosya).read_text(encoding="utf-8-sig"))
        sorular = v.get("sorular") if isinstance(v, dict) else v
    out = []
    for n, s in enumerate(liste(sorular), 1):
        yer = f"{n}. soru"
        if not isinstance(s, dict) or not str(s.get("soru") or "").strip():
            raise ValueError(f"{yer}: 'soru' metni yok.")
        tur = str(s.get("tur") or ("coktan_secmeli" if s.get("secenekler") else "kisa")).strip().lower().replace(" ", "_")
        tur = ES.get(tur, tur)
        if tur not in TURLER:
            raise ValueError(f"{yer}: '{tur}' türü yok. Türler: {', '.join(TURLER)}")
        y = {"tur": tur, "soru": str(s["soru"]).strip(), "zorunlu": s.get("zorunlu", True) is not False, "puan": int(s.get("puan") or 0),
             "aciklama": str(s.get("aciklama") or "").strip(), "yardim": str(s.get("yardim") or "").strip(), "sure": int(s.get("sure") or 0)}
        if tur in SECMELI:
            sec = ["Doğru", "Yanlış"] if tur == "dogru_yanlis" else [str(x).strip() for x in liste(s.get("secenekler")) if str(x).strip()]
            if len(sec) < 2:
                raise ValueError(f"{yer}: en az 2 seçenek gerekir.")
            if len(set(sec)) != len(sec):
                raise ValueError(f"{yer}: aynı seçenek iki kez yazılmış.")
            y |= {"secenekler": sec, "dogru": _dogrular(s, sec, yer), "diger": bool(s.get("diger"))}
            if tur != "onay_kutusu" and len(y["dogru"]) > 1:
                raise ValueError(f"{yer}: birden çok doğru varsa tur 'onay_kutusu' olmalı.")
            if y["diger"] and tur == "acilir":
                raise ValueError(f"{yer}: açılır listede 'Diğer' seçeneği yoktur; 'coktan_secmeli' kullanın.")
            git = s.get("yonlendir") or {}
            if git:
                if tur not in ("coktan_secmeli", "acilir") or not isinstance(git, dict):
                    raise ValueError(f"{yer}: 'yonlendir' yalnızca coktan_secmeli ve acilir türünde, {{seçenek: bölüm başlığı}} biçiminde olur.")
                if set(git) - set(sec):
                    raise ValueError(f"{yer}: yonlendir içindeki seçenek listede yok: {', '.join(set(git) - set(sec))}")
                if y["dogru"]:
                    raise ValueError(f"{yer}: Google Forms aynı soruda hem doğru yanıt hem bölüme yönlendirme kabul etmez.")
                y["yonlendir"] = {str(k): str(v).strip() for k, v in git.items()}
        elif tur == "kisa":
            y["dogru"] = [str(x).strip() for x in liste(s.get("dogru"))]
            y["bicim"] = str(s.get("bicim") or "")
        elif tur == "olcek":
            y |= {"alt": int(s.get("alt", 1)), "ust": int(s.get("ust", 5)), "alt_etiket": str(s.get("alt_etiket") or ""), "ust_etiket": str(s.get("ust_etiket") or "")}
            if y["alt"] not in (0, 1) or not 2 <= y["ust"] <= 10:
                raise ValueError(f"{yer}: ölçek 0 veya 1'den başlar, en çok 10'a kadar gider.")
        elif tur == "yildiz":
            y["ust"] = int(s.get("ust", 5))
            if not 3 <= y["ust"] <= 10:
                raise ValueError(f"{yer}: yıldız sayısı 3-10 arası olmalı.")
        elif tur in ("izgara", "onay_izgara"):
            y |= {"satirlar": [str(x) for x in liste(s.get("satirlar"))], "sutunlar": [str(x) for x in liste(s.get("sutunlar"))]}
            if not y["satirlar"] or not y["sutunlar"]:
                raise ValueError(f"{yer}: ızgarada 'satirlar' ve 'sutunlar' gerekir.")
        out.append(y)
    if not out:
        raise ValueError("Soru listesi boş.")
    bolum = {s["soru"] for s in out if s["tur"] == "bolum"}
    for n, s in enumerate(out, 1):
        for h in s.get("yonlendir", {}).values():
            if h not in bolum | {"gonder"}:
                raise ValueError(f"{n}. soru: '{h}' adlı bölüm yok. Bölüm başlığını aynen yazın ya da 'gonder' deyin.")
    return out


def gercek(sorular: list[dict]) -> list[dict]:
    return [s for s in sorular if s["tur"] not in ("bolum", "aciklama")]


def gomulu(veri) -> str:
    """HTML içindeki <script> veya .gs dosyasına güvenle gömülecek JSON."""
    return (json.dumps(veri, ensure_ascii=False, indent=1).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))


def dosya_adi(baslik: str) -> str:
    return re.sub(r"\s+", "-", re.sub(r"[^\w\s-]", "", baslik).strip())[:50] or "dosya"
