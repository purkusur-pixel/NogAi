"""Aynı olayın haberlerini yerelde, model kullanmadan birleştirir."""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict

KUCUK = str.maketrans({"İ": "i", "I": "ı"})
DURAK = set("""ve ile için bir bu da de mi ne en çok daha son dakika haber haberi haberleri göre olan oldu olarak sonra kadar gibi ama yeni açıkladı açıklama
the a an of to in on for and or as at by with from after over new says said is are was were be has have had its it that this his her their will who what how why more than about into out up amid
في من على إلى عن مع أن بعد قبل هذا هذه التي الذي ما لا كما بين خلال
le la les des du de et en un une pour sur dans au aux par der die das und im in den dem mit für von zu auf el los las del y con por""".split())
ELE = re.compile(r"\b(burç|burcu|günlük burç|maç sonucu|canlı izle|ilk 11|muhtemel 11|iddaa|çekiliş|loto|on numara|şans topu|namaz vakit|kaç para|çeyrek altın|crossword|quiz|horoscope|recipe|podcast|live score|fantasy|newsletter|photos? of the)", re.I)


def tr_kucuk(s: str) -> str:
    return s.translate(KUCUK).lower().replace("i̇", "i")


def sozcukler(metin: str, turkce: bool = False) -> list[str]:
    s = tr_kucuk(metin) if turkce else metin.lower()
    s = re.sub(r"[’'`]\w{0,4}\b", " ", s)                          # Ankara'da -> ankara
    out = []
    for w in re.findall(r"[^\W_]+", s):
        if re.search(r"[\u3040-\u30ff\u3400-\u9fff]", w):
            out += [w[i:i + 2] for i in range(len(w) - 1)] or [w]
            continue
        if w in DURAK or len(w) < 2 or (w.isdigit() and len(w) < 3):
            continue
        if re.match(r"[\u0600-\u06ff]", w):
            w = re.sub(r"^(وال|بال|لل|ال)(?=\w{3})", "", w)
        out.append(w[:6])                                          # ek alan dillerde kaba gövde
    return out


def grupla(haberler: list[dict], esik: float = 0.34) -> list[list[dict]]:
    """TF-IDF kosinüs benzerliğiyle kümeler. Her haberde 'dil' alanı 'tr' ise Türkçe küçültme uygulanır."""
    if not haberler:
        return []
    torba = []
    for h in haberler:
        t = h.get("dil") == "tr"
        c = Counter()
        for w in sozcukler(h["baslik"], t):
            c[w] += 2
        for w in sozcukler(h.get("ozet", "")[:200], t):
            c[w] += 0.7
        torba.append(c)
    df = Counter(w for c in torba for w in c)
    n = len(torba)
    vek = []
    for c in torba:
        v = {w: (1 + math.log(1 + f)) * math.log(1 + n / df[w]) for w, f in c.items()}
        b = math.sqrt(sum(x * x for x in v.values())) or 1
        vek.append({w: x / b for w, x in v.items()})
    # Merkezli kümeleme: her haber en yakın kümenin merkezine bakar; zincirleme birleşme olmaz.
    dizin: dict[str, dict[int, float]] = defaultdict(dict)
    toplam: list[dict] = []
    boy: list[float] = []
    kume: list[list[int]] = []
    for i, v in enumerate(vek):
        puan: dict[int, float] = defaultdict(float)
        for w, x in v.items():
            if df[w] > max(40, n * 0.12):
                continue
            for k, y in dizin[w].items():
                puan[k] += x * y
        en = max(puan, key=lambda k: puan[k] / boy[k], default=None)
        ortak = len([w for w in vek[i] if en is not None and w in toplam[en]])
        if en is not None and puan[en] / boy[en] >= esik and ortak >= 2:
            kume[en].append(i)
            k = en
        else:
            k = len(kume)
            kume.append([i])
            toplam.append({})
            boy.append(1.0)
        for w, x in v.items():
            toplam[k][w] = dizin[w][k] = toplam[k].get(w, 0) + x
        boy[k] = math.sqrt(sum(x * x for x in toplam[k].values())) or 1
    return [[haberler[i] for i in k] for k in kume]
