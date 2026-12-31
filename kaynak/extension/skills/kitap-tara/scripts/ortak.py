"""Ortak parçalar: kalıcı önbellek, model çağrıları, dil ve metin yardımcıları."""
from __future__ import annotations

import hashlib
import inspect
import json
import os
import re
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import evren_sdk

DILLER = {"tr": "Türkçe", "en": "İngilizce", "de": "Almanca", "fr": "Fransızca", "es": "İspanyolca", "it": "İtalyanca",
          "ru": "Rusça", "ar": "Arapça", "fa": "Farsça", "zh": "Çince", "ja": "Japonca", "az": "Azerbaycanca", "nl": "Felemenkçe",
          "pt": "Portekizce"}
_ISARET = {
    "tr": "ve bir bu için ile olarak olan çok daha gibi değil ancak kadar sonra göre ise hem veya ya ne en da de",
    "en": "the of and to in is that for with as are was on by this which be from it not or an at",
    "de": "der die und das ist nicht von mit den ein eine zu auf für im dem sich des wird als auch",
    "fr": "le la les des et est une dans que pour qui sur par pas du au avec ce sont plus ne",
    "es": "el la los las de que y en un una por con para es se del al como más no su",
    "it": "il la di che e un una per con non sono del della nel gli le si come da più",
}
DURAK = {d: set(k.split()) for d, k in _ISARET.items()}


# ------------------------------------------------------------------ önbellek
def onbellek_klasoru() -> Path:
    kok = os.environ.get("KITAP_ONBELLEK") or os.path.join(
        os.environ.get("LOCALAPPDATA") or os.path.expanduser("~/.cache"), "EvrenStudio", "kitap-onbellek")
    p = Path(kok)
    p.mkdir(parents=True, exist_ok=True)
    return p


_yerel = threading.local()


def _vt() -> sqlite3.Connection:
    if not getattr(_yerel, "vt", None):
        vt = sqlite3.connect(onbellek_klasoru() / "kitap.db", timeout=60, isolation_level=None)
        vt.execute("CREATE TABLE IF NOT EXISTS onbellek(anahtar TEXT PRIMARY KEY, deger BLOB, zaman REAL) WITHOUT ROWID")
        _yerel.vt = vt
    return _yerel.vt


def anahtar(*parcalar) -> str:
    return hashlib.sha256(json.dumps(parcalar, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def al(a: str):
    s = _vt().execute("SELECT deger FROM onbellek WHERE anahtar=?", (a,)).fetchone()
    return s if s is None else (s[0] if isinstance(s[0], bytes) else json.loads(s[0]))


def koy(a: str, deger):
    _vt().execute("INSERT OR REPLACE INTO onbellek VALUES(?,?,?)",
                  (a, deger if isinstance(deger, bytes) else json.dumps(deger, ensure_ascii=False), time.time()))
    return deger


def onbellek_bilgi(temizle: bool = False) -> str:
    vt = _vt()
    if temizle:
        vt.execute("DELETE FROM onbellek WHERE anahtar NOT LIKE 'izin:%'")
        vt.execute("VACUUM")
    n = vt.execute("SELECT COUNT(*) FROM onbellek").fetchone()[0]
    b = (onbellek_klasoru() / "kitap.db").stat().st_size / 1e6
    return f"{n} kayıt, {b:.1f} MB ({onbellek_klasoru()})"


# ------------------------------------------------------------------ ücretli kullanım izni
def ucretli_izin(tur: str, onay: str = "") -> bool:
    """OCR ve ses için Evren kullanılabilir mi? tur: ocr veya ses. 'her_zaman' bu bilgisayarda saklanır."""
    if onay not in ("", "bir_kez", "her_zaman", "sor"):
        raise ValueError("ucretli_onay bir_kez, her_zaman veya sor olmalı.")
    a = "izin:" + tur
    if onay == "her_zaman":
        koy(a, True)
    elif onay == "sor":
        _vt().execute("DELETE FROM onbellek WHERE anahtar=?", (a,))
    # Ayarı "evren" yapan kullanıcı seçimini zaten yapmıştır.
    secili = evren_sdk.ayar({"ocr": "OCR", "ses": "SES_MOTORU"}[tur], "otomatik") == "evren"
    return onay in ("bir_kez", "her_zaman") or secili or bool(al(a))


# ------------------------------------------------------------------ model
_GOREV_VAR = "gorev" in inspect.signature(evren_sdk.llm).parameters
sayac = {"istek": 0, "onbellek": 0}
_kilit = threading.Lock()


def say(ad: str, n: int = 1):
    with _kilit:
        sayac[ad] += n


def sor(istek: str, sistem: str = "", guclu: bool = False, sicaklik: float = 0.1) -> str:
    """Varsayılan olarak ek işlere ayrılmış ucuz modele sorar."""
    say("istek")
    ek = {"gorev": "metin"} if _GOREV_VAR and not guclu else {}
    return re.sub(r"<think>.*?</think>", "", evren_sdk.llm(istek, sistem=sistem, sicaklik=sicaklik, **ek), flags=re.S).strip()


def json_coz(metin: str):
    m = re.search(r"[\[{].*[\]}]", metin, re.S)
    if not m:
        raise ValueError("Model beklenen biçimde yanıt vermedi.")
    return json.loads(m[0])


def paralel(fn, isler, n: int = 3):
    """Evren hesap başına az sayıda eşzamanlı istek kabul ettiği için 3 iş parçacığı."""
    with ThreadPoolExecutor(n) as h:
        return list(h.map(fn, isler))


# ------------------------------------------------------------------ metin
_KATLA = str.maketrans("ıİşŞğĞüÜöÖçÇâÂîÎûÛéèêëáàäãåíìïóòôõúùñß", "iissgguuooccaaiiuueeeeaaaaaiiioooouuns")


def katla(s: str) -> str:
    """Büyük/küçük harf ve Türkçe harf farkını kaldırır. Uzunluk korunur, konumlar kaymaz."""
    return "".join(c.lower() if len(c.lower()) == 1 else c for c in s.translate(_KATLA))


def dil_bul(metin: str) -> str:
    m = metin[:60000]
    for d, desen in (("ar", r"[\u0600-\u06ff]"), ("ru", r"[\u0400-\u04ff]"), ("ja", r"[\u3040-\u30ff]"), ("zh", r"[\u4e00-\u9fff]")):
        if len(re.findall(desen, m)) > max(8, len(m) * 0.25):
            return d
    k = re.findall(r"[^\W\d_]+", m.replace("İ", "i").lower())
    puan = {d: sum(x in s for x in k) for d, s in DURAK.items()}
    puan["tr"] += 2 * len(re.findall(r"[ışğİŞĞ]", m))
    en = max(puan, key=puan.get)
    return en if puan[en] else ""


def dil_kodu(ad: str) -> str:
    k = katla(str(ad or "").strip())
    if k in DILLER:
        return k
    for kod, d in DILLER.items():
        if k and katla(d).startswith(k):
            return kod
    return {"english": "en", "turkish": "tr", "german": "de", "french": "fr", "spanish": "es", "italian": "it",
            "russian": "ru", "arabic": "ar"}.get(k, "")


def cumleler(metin: str) -> list[str]:
    """Cümlelere böler; kısaltma ve sıra sayısında bölmez. Parçalar birleşince özgün metin çıkar."""
    out, bas = [], 0
    for m in re.finditer(r"[.!?…]+[\"'”’)\]]*\s+|\n+", metin):
        once = metin[bas:m.start()]
        if "\n" not in m[0]:
            son = re.search(r"(\S+)$", once)
            s = son[1] if son else ""
            if m[0].strip() == "." and (re.fullmatch(r"\W*(\d+|[A-ZÇĞİÖŞÜ]|[Dd]r|[Pp]rof|[Dd]oç|vb|vs|vd|bkz|örn|yy|[Mm]rs?|[Ss]t|[Ff]ig|[Ee]q|al|[Vv]ol|[Nn]o|pp?|cf|e\.g|i\.e|M\.[ÖS])", s)):
                continue
        out.append(metin[bas:m.end()])
        bas = m.end()
    if metin[bas:]:
        out.append(metin[bas:])
    return out


def parcala(metin: str, tavan: int) -> list[str]:
    """Cümle sınırında en çok `tavan` karakterlik parçalar."""
    out, y = [], ""
    for c in cumleler(metin):
        while len(c) > tavan:                       # noktasız çok uzun metin
            kes = c.rfind(" ", 1, tavan) + 1 or tavan
            if y:
                out.append(y)
                y = ""
            out.append(c[:kes])
            c = c[kes:]
        if y and len(y) + len(c) > tavan:
            out.append(y)
            y = ""
        y += c
    return out + [y] if y.strip() else out


def aralik(s: str, en_cok: int) -> list[int]:
    """'3, 5-7' -> [3,5,6,7]; boş veya 'hepsi' -> tümü."""
    s = str(s or "").strip().lower()
    if s in ("", "hepsi", "tümü", "all", "*"):
        return list(range(1, en_cok + 1))
    out = []
    for p in re.split(r"[,;\s]+", re.sub(r"\s*[-–]\s*", "-", s)):
        m = re.fullmatch(r"\[?(\d+)(?:-(\d+))?\]?", p)
        if not m:
            raise ValueError(f"Aralık anlaşılamadı: '{p}'. Örnek: 1,3,5-7")
        a, b = int(m[1]), int(m[2] or m[1])
        if a < 1 or b < a or a > en_cok:
            raise ValueError(f"'{p}' geçerli değil; 1-{en_cok} arasında olmalı.")
        out += range(a, min(b, en_cok) + 1)
    return list(dict.fromkeys(out))
