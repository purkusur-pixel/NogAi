"""Akış şeması ve araştırma modeli: Mermaid yazımının alt kümesini okur, katmanlı yerleşim yapar.

Yerleşim iki soyut eksende hesaplanır: b (katman boyunca) ve k (katmanlar arası). Yön en sonda uygulanır.
"""
from __future__ import annotations

import html
import math
import re

from svg_tuval import Tuval, sade

# ---------------------------------------------------------------- çözümleyici
SEKIL = [("((", "))", "elips"), ("([", "])", "hap"), ("[[", "]]", "altyordam"), ("[(", ")]", "silindir"), ("{{", "}}", "altigen"),
         ("[/", "/]", "veri"), ("[\\", "\\]", "veri"), ("{", "}", "karar"), ("[", "]", "kutu"), ("(", ")", "yuvarlak"), (">", "]", "kutu")]
KIM = re.compile(r"\w+(?:-\w+)*")
OK_YALIN = re.compile(r"\s*(<?)(~~~|-{2,}[>]|--[ox](?=\s)|-{3,}|={2,}>|={3,}|-\.+->|-\.+-|->|→)\s*(?:\|\s*(.*?)\s*\|)?\s*")
OK_YAZILI = re.compile(r"\s*(<?)(--|==|-\.)\s*(.+?)\s*(-{2,}>|-{3,}|={2,}>|={3,}|\.+->|\.+-)\s*")
MODERATOR = re.compile(r"moderat[öo]r\s*:?\s*(.+?)\s*(?:-\.->|-->|->)\s*(\w+)\s*(?:-->|->|-|>)\s*(\w+)\s*(?::\s*(.*))?$", re.I)
EN_COK = 200


def metin_ac(t: str) -> str:
    t = t.strip()
    if len(t) > 1 and t[0] == t[-1] == '"':
        t = t[1:-1]
    t = re.sub(r"<br\s*/?>|\\n", "\n", t)
    return re.sub(r"(?<!\S)\*\*(\S.*?\S|\S)\*\*(?!\S)", r"\1", html.unescape(re.sub(r"#(\w+);", r"&\1;", t))).strip()


def kod_ayir(t: str) -> tuple[str, str]:
    """`Açıklama | kod` yazımını ikiye böler. Kodda ** ve çevresindeki boşluk olduğu gibi kalır."""
    t = t.strip()
    if len(t) > 1 and t[0] == t[-1] == '"':
        t = t[1:-1]
    m = re.match(r"(.*?)(?:^|\s)\|\s(.*)$", t, re.S)
    if not m or not m[2].strip():
        return metin_ac(t), ""
    kod = re.sub(r"<br\s*/?>|\\n", "\n", m[2])
    return metin_ac(m[1]), html.unescape(re.sub(r"#(\w+);", r"&\1;", kod)).strip("\n").rstrip()


def _kapanis(t: str, j: int, son: str) -> int:
    """Kutuyu kapatan işaretin yeri. Kod parçasındaki `liste[0]` gibi eşli parantezler atlanır."""
    ilk = e = t.find(son, j)
    if e < 0 or not re.search(r"(^|\s)\|\s", t[j:e]):
        return ilk
    while e >= 0:
        if all(t.count(a, j, e) == t.count(b, j, e) for a, b in ("[]", "()", "{}")):
            return e
        e = t.find(son, e + 1)
    return ilk


def coz(tanim: str) -> dict:
    g = {"yon": "", "dugum": {}, "bag": [], "grup": {}, "mod": []}
    yigin: list[str] = []

    def hata(no, m):
        raise ValueError(f"{no}. satır anlaşılmadı: {m}. Örnek: A[Başla] --> B{{Uygun mu?}} --> |Evet| C[Devam]")

    def dugum(t, i, no):
        m = KIM.match(t, i)
        if not m:
            hata(no, f"'{t[i:i + 30]}' yerinde düğüm adı bekleniyordu")
        ad, i = m[0], m.end()
        d = g["dugum"].setdefault(ad, {"ad": ad, "metin": ad, "sekil": "kutu", "sinif": "", "grup": None, "kod": ""})
        for bas, son, s in SEKIL:
            if t.startswith(bas, i):
                j = i + len(bas)
                if t[j:].lstrip().startswith('"'):
                    q = t.index('"', j) + 1
                    e = t.find('"', q)
                    e = t.find(son, e) if e > 0 else -1
                else:
                    e = _kapanis(t, j, son)
                if e < 0:
                    continue
                metin, d["kod"] = kod_ayir(t[j:e])
                d["metin"], d["sekil"], i = metin or ("" if d["kod"] else ad), s, e + len(son)
                break
        m = re.compile(r":::([\wçğıöşüÇĞİÖŞÜ]+)").match(t, i)
        if m:
            d["sinif"], i = m[1], m.end()
        if yigin and d["grup"] is None:
            d["grup"] = yigin[0]
        return ad, i

    def liste(t, i, no):
        out = []
        while True:
            ad, i = dugum(t, i, no)
            out.append(ad)
            m = re.compile(r"\s*&\s*").match(t, i)
            if not m:
                return out, i
            i = m.end()

    satirlar = []
    for no, ham in enumerate(str(tanim).replace("\r", "").split("\n"), 1):
        parca, tirnak = "", False
        for c in ham:                               # ; satır ayırır, köşeli parantez ve tırnak içindeyken ayırmaz
            tirnak ^= c == '"'
            if c == ";" and not tirnak and all(parca.count(a) <= parca.count(b) for a, b in ("[]", "()", "{}")):
                satirlar.append((no, parca)); parca = ""
            else:
                parca += c
        satirlar.append((no, parca))
    for no, t in satirlar:
        t = re.sub(r"%%.*", "", t).strip()
        if not t or t.startswith("```") or re.match(r"(classDef|style|linkStyle|click|accTitle|accDescr)\b", t):
            continue
        m = re.match(r"(?:graph|flowchart)\b\s*(TB|TD|BT|LR|RL)?\s*$", t, re.I)
        if m:
            g["yon"] = (m[1] or "TD").upper().replace("TB", "TD")
            continue
        if re.match(r"direction\s", t):
            continue
        m = re.match(r"(?:subgraph|grup)\s+(.+)$", t)
        if m:
            k = re.match(r"([\w-]+)\s*\[(.+)\]$", m[1])
            ad, bas = (k[1], k[2]) if k else (m[1], m[1])
            yigin.append(ad)
            if len(yigin) == 1:
                g["grup"][ad] = {"ad": ad, "metin": metin_ac(bas)}
            continue
        if re.fullmatch(r"end|son", t, re.I):
            if yigin:
                yigin.pop()
            continue
        m = re.match(r"class\s+([\w,\s-]+?)\s+(\w+)$", t)
        if m:
            for ad in re.split(r"[,\s]+", m[1]):
                if ad in g["dugum"]:
                    g["dugum"][ad]["sinif"] = m[2]
            continue
        m = MODERATOR.match(t)
        if m:
            z, i = dugum(m[1], 0, no)
            g["mod"].append({"z": z, "a": m[2], "b": m[3], "metin": metin_ac(m[4] or "")})
            continue
        sol, i = liste(t, 0, no)
        while i < len(t) and t[i:].strip():
            m, orta = OK_YALIN.match(t, i), ""
            if m:
                cift, ok, orta = m[1], m[2], m[3] or ""
            else:
                m = OK_YAZILI.match(t, i)
                if not m:
                    hata(no, f"'{t[i:i + 30]}' yerinde ok bekleniyordu")
                cift, ok, orta = m[1], m[2] + m[4], m[3]
            sag, i = liste(t, m.end(), no)
            tur = "gizli" if "~" in ok else "nokta" if "." in ok else "kalin" if "=" in ok else "duz"
            for a in sol:
                for b in sag:
                    g["bag"].append({"a": a, "b": b, "metin": metin_ac(orta), "tur": "kesik" if tur == "nokta" else tur, "son": ok[-1] in ">→" or bool(cift), "bas": bool(cift)})
            sol = sag
    if not g["dugum"]:
        raise ValueError("Tanımda hiç düğüm yok. Örnek: A[Başla] --> B[Bitir]")
    if len(g["dugum"]) > EN_COK or len(g["bag"]) > 3 * EN_COK:
        raise ValueError(f"Şema çok büyük: en çok {EN_COK} düğüm. Bölümlere ayırın.")
    for m in g["mod"]:
        for u in (m["a"], m["b"]):
            if u not in g["dugum"]:
                raise ValueError(f"Moderatör satırındaki '{u}' tanımlı değil.")
        if not any({m["a"], m["b"]} == {b["a"], b["b"]} for b in g["bag"]):
            raise ValueError(f"Moderatör için önce {m['a']} --> {m['b']} yolu yazılmalı.")
    return g


# ---------------------------------------------------------------- geometri
def sinir(d, hx, hy):
    """Merkezden (hx, hy) noktasına giden doğrunun şekil kenarını kestiği nokta."""
    dx, dy, a, b = hx - d["x"], hy - d["y"], d["w"] / 2, d["h"] / 2
    if not dx and not dy:
        return d["x"], d["y"]
    if d["sekil"] == "karar":
        t = 1 / (abs(dx) / a + abs(dy) / b)
    elif d["sekil"] == "elips":
        t = 1 / math.hypot(dx / a, dy / b)
    else:
        t = min(a / abs(dx) if dx else math.inf, b / abs(dy) if dy else math.inf)
    return d["x"] + dx * t, d["y"] + dy * t


def kesisir(p, q, r):
    """Doğru parçası r=(x1,y1,x2,y2) dikdörtgenine değiyor mu (Liang-Barsky)?"""
    t0, t1, dx, dy = 0.0, 1.0, q[0] - p[0], q[1] - p[1]
    for u, v in ((-dx, p[0] - r[0]), (dx, r[2] - p[0]), (-dy, p[1] - r[1]), (dy, r[3] - p[1])):
        if u == 0:
            if v < 0:
                return False
        else:
            t = v / u
            if u < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 > t1:
                return False
    return True


def kutu_r(d, pay=0):
    return d["x"] - d["w"] / 2 - pay, d["y"] - d["h"] / 2 - pay, d["x"] + d["w"] / 2 + pay, d["y"] + d["h"] / 2 + pay


def basit_yol(a, b, dik=True):
    """Yerleşimden bağımsız yol: elle taşınan kutular için. duzenleyici.js ile aynı kural."""
    if not dik:
        return [sinir(a, b["x"], b["y"]), sinir(b, a["x"], a["y"])]
    dx, dy = b["x"] - a["x"], b["y"] - a["y"]
    bx, by = abs(dx) - (a["w"] + b["w"]) / 2, abs(dy) - (a["h"] + b["h"]) / 2
    if by >= bx:
        i = 1 if dy >= 0 else -1
        p, q = (a["x"], a["y"] + i * a["h"] / 2), (b["x"], b["y"] - i * b["h"] / 2)
        o = (p[1] + q[1]) / 2
        return sade([p, (p[0], o), (q[0], o), q])
    i = 1 if dx >= 0 else -1
    p, q = (a["x"] + i * a["w"] / 2, a["y"]), (b["x"] - i * b["w"] / 2, b["y"])
    o = (p[0] + q[0]) / 2
    return sade([p, (o, p[1]), (o, q[1]), q])


def etiket_yeri(yol, w, h, dugumler, etiketler, digerleri):
    """Etiket için en az çakışan yeri seçer."""
    en = None
    n = len(yol) - 1
    for i in range(n):
        p, q = yol[i], yol[i + 1]
        boy = math.dist(p, q)
        if boy < 4:
            continue
        gerek = (w if abs(q[0] - p[0]) > abs(q[1] - p[1]) else h) + 14
        for t in (0.5, 0.4, 0.6, 0.3, 0.7, 0.2, 0.8):
            x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            r = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
            c = abs(t - 0.5) * 6 + i * 2 + (40 if boy < gerek else 0)
            c += sum(400 for z in dugumler if r[0] < z[2] and r[2] > z[0] and r[1] < z[3] and r[3] > z[1])
            c += sum(600 for z in etiketler if r[0] < z[2] and r[2] > z[0] and r[1] < z[3] and r[3] > z[1])
            c += sum(50 for a, b in digerleri if kesisir(a, b, r))
            if en is None or c < en[0]:
                en = (c, x, y)
    return en[1:] if en else yol[0]


# ---------------------------------------------------------------- yerleşim
class _Oge:
    __slots__ = ("ad", "nb", "nk", "b", "k", "r", "grup", "bant", "komsu", "sahte", "sira")

    def __init__(self, ad, nb, nk, r, grup=None, sahte=False):
        self.ad, self.nb, self.nk, self.r, self.grup, self.sahte = ad, nb, nk, r, grup, sahte
        self.b = self.k = 0.0
        self.bant, self.sira, self.komsu = 0, 0, {-1: [], 1: []}


def _geri_baglar(adlar, bag):
    cikis: dict = {a: [] for a in adlar}
    for i, b in enumerate(bag):
        cikis[b["a"]].append(i)
    giren = {b["b"] for b in bag if b["a"] != b["b"]}
    durum, geri = {}, set()
    for bas in [a for a in adlar if a not in giren] + list(adlar):
        if bas in durum:
            continue
        durum[bas], yigin = 1, [(bas, iter(cikis[bas]))]
        while yigin:
            u, it = yigin[-1]
            for i in it:
                v = bag[i]["b"]
                if durum.get(v) == 1:
                    geri.add(i)
                elif v not in durum:
                    durum[v] = 1
                    yigin.append((v, iter(cikis[v])))
                    break
            else:
                durum[u] = 2
                yigin.pop()
    return geri


def _katmanla(adlar, bag, sik):
    giris, cikis = {a: [] for a in adlar}, {a: [] for a in adlar}
    for b in bag:
        giris[b["b"]].append(b["a"])
        cikis[b["a"]].append(b["b"])
    r, kalan = {}, {a: len(giris[a]) for a in adlar}
    sira = [a for a in adlar if not kalan[a]]
    for a in sira:
        r[a] = max((r[x] + 1 for x in giris[a]), default=0)
        for y in cikis[a]:
            kalan[y] -= 1
            if not kalan[y]:
                sira.append(y)
    if sik:
        for a in reversed(sira):                    # başlangıç düğümleri ilk kullanıldıkları yere yaklaşır
            if not giris[a] and cikis[a]:
                r[a] = min(r[y] for y in cikis[a]) - 1
    alt = min(r.values())
    return {a: v - alt for a, v in r.items()}


def _yerlestir(ogeler, katman, gruplar, ara, gpay, zincirle=True):
    """b koordinatları: sıra korunur, gruplar bölünmez, bağlı öğeler hizalanmaya çalışılır.

    Bire bir bağlı öğeler tek değişken sayılır ve aynı hizada kalır; bu, sıra kısıtıyla
    çelişirse yerleşim zincirsiz yinelenir.
    """
    kisit: dict = {}
    bas_: dict = {}
    for o in sorted(ogeler, key=lambda o: o.r):
        k = o.komsu[-1]
        bas_[o] = bas_[k[0]] if zincirle and len(k) == 1 and len(k[0].komsu[1]) == 1 else o
    kim = lambda o: id(bas_[o])
    if len({(kim(o), o.r) for o in ogeler}) < len(ogeler):
        return _yerlestir(ogeler, katman, gruplar, ara, gpay, False)

    def ekle(a, b, d):
        kisit.setdefault(b, []).append((a, d))

    for g in gruplar.values():
        for o in g["uye"]:
            ekle(("s", g["ad"]), kim(o), gpay[0] + o.nb / 2)
            ekle(kim(o), ("t", g["ad"]), gpay[1] + o.nb / 2)
    for r, l in enumerate(katman):
        for a, b in zip(l, l[1:]):
            ekle(kim(a), kim(b), (a.nb + b.nb) / 2 + (ara * 0.6 if a.sahte or b.sahte else ara))
        for g in gruplar.values():
            if g["r"][0] <= r <= g["r"][1]:
                for o in l:
                    if o.grup != g["ad"]:
                        if o.bant < g["bant"]:
                            ekle(kim(o), ("s", g["ad"]), o.nb / 2 + 14)
                        else:
                            ekle(("t", g["ad"]), kim(o), o.nb / 2 + 14)
    gl = list(gruplar.values())
    for i, a in enumerate(gl):
        for b in gl[i + 1:]:
            if a["r"][0] <= b["r"][1] and b["r"][0] <= a["r"][1]:
                x, y = (a, b) if a["bant"] < b["bant"] else (b, a)
                ekle(("t", x["ad"]), ("s", y["ad"]), 24)
    # topolojik sıra
    hepsi = [kim(o) for o in ogeler] + [(u, g["ad"]) for g in gl for u in "st"]
    hepsi = list(dict.fromkeys(hepsi))
    gor, sirali, dongu = {}, [], False

    def gez(bas):
        nonlocal dongu
        yigin = [(bas, iter(kisit.get(bas, [])))]
        gor[bas] = 1
        while yigin:
            v, it = yigin[-1]
            for a, _ in it:
                if gor.get(a) == 1:
                    dongu = True
                if a not in gor:
                    gor[a] = 1
                    yigin.append((a, iter(kisit.get(a, []))))
                    break
            else:
                gor[v] = 2
                sirali.append(v)
                yigin.pop()
    for v in hepsi:
        if v not in gor:
            gez(v)
    if dongu and zincirle:
        return _yerlestir(ogeler, katman, gruplar, ara, gpay, False)
    ileri: dict = {}
    for b, l in kisit.items():
        for a, d in l:
            ileri.setdefault(a, []).append((b, d))

    def izdusum(istek):
        f, g = {}, {}
        for v in sirali:
            f[v] = max([f[a] + d for a, d in kisit.get(v, [])] + [istek.get(v, -math.inf)])
        for v in reversed(sirali):
            g[v] = min([g[b] - d for b, d in ileri.get(v, [])] + [istek.get(v, math.inf)])
        return {v: (f[v] + g[v]) / 2 for v in istek}

    for l in katman:
        t = -sum(o.nb + ara for o in l) / 2
        for o in l:
            o.b = t + o.nb / 2
            t += o.nb + ara
    for tur in range(40):
        yonler = [(-1,), (1,), (-1, 1)][tur % 3] if tur < 30 else (-1, 1)
        top: dict = {}
        for o in ogeler:
            a = top.setdefault(kim(o), [0.0, 0.0, o.b])
            for y in yonler:
                for k in o.komsu[y]:
                    if kim(k) != kim(o):
                        q = 8 if o.sahte and k.sahte else 2 if o.sahte or k.sahte else 1
                        a[0] += k.b * q
                        a[1] += q
        x = izdusum({v: p / w if w else b for v, (p, w, b) in top.items()})
        for o in ogeler:
            o.b = x[kim(o)]


def ciz(tanim: str, t: Tuval, yon="", duz=False, model=False, sabit=None, en=0, ok=True, sik=True) -> dict:
    g = coz(tanim) if isinstance(tanim, str) else tanim
    yon = (yon or g["yon"] or ("LR" if model else "TD")).upper().replace("TB", "TD")
    if yon not in ("TD", "LR", "BT", "RL"):
        raise ValueError("yon TD, LR, BT veya RL olmalı.")
    dikey, D, uyari = yon in ("TD", "BT"), g["dugum"], []
    modlar = {m["z"] for m in g["mod"]}
    for d in D.values():
        d["l"], w, h = t.olc(d["metin"], {"karar": 130, "elips": 130}.get(d["sekil"], en or (240 if d.get("kod") else 190)))
        if d.get("kod"):
            d["kl"], kw, kh = t.olc_kod(d["kod"], d["sekil"])
            w, h = max(w, kw), h + kh + (6 if d["l"] else 0)
        d["w"], d["h"] = _kutu_boyu(d["sekil"], w, h)
    adlar = [a for a in D if a not in modlar]
    bag = [b for b in g["bag"] if b["a"] in adlar and b["b"] in adlar]
    dis = [b for b in g["bag"] if b not in bag]
    kendi = [b for b in bag if b["a"] == b["b"]]
    kor = [b for b in bag if model and b["bas"] and b["a"] != b["b"]]
    bag = [b for b in bag if b["a"] != b["b"] and b not in kor]
    gi = _geri_baglar(adlar, bag)
    geri, bag = [b for i, b in enumerate(bag) if i in gi], [b for i, b in enumerate(bag) if i not in gi]
    r = _katmanla(adlar, bag, sik and not model)

    boyb, boyk = (("w", "h") if dikey else ("h", "w"))
    O = {a: _Oge(a, D[a][boyb], D[a][boyk], r[a], D[a]["grup"]) for a in adlar}
    ogeler = list(O.values())
    for b in bag + geri + kor:
        b["l"], w, h = t.olc(b["metin"], 150, t.boy * 0.88) if b["metin"] else ([], 0, 0)
        b["ew"], b["eh"] = w + 8, h + 2
    for b in bag:
        z = [O[b["a"]]]
        for q in range(r[b["a"]] + 1, r[b["b"]]):
            z.append(_Oge("", 80 if duz else 10, 0, q, D[b["a"]]["grup"] if D[b["a"]]["grup"] == D[b["b"]]["grup"] else None, True))
        ogeler += z[1:]
        z.append(O[b["b"]])
        b["zincir"] = z
        for u, v in zip(z, z[1:]):
            u.komsu[1].append(v)
            v.komsu[-1].append(u)
    n = max(r.values()) + 1
    katman = [[o for o in ogeler if o.r == i] for i in range(n)]

    # gruplar ve bantları
    G = {}
    for ad, gr in g["grup"].items():
        uye = [o for o in ogeler if o.grup == ad]
        if uye:
            G[ad] = {**gr, "uye": uye, "r": (min(o.r for o in uye), max(o.r for o in uye)), "bant": 0}
    for ad, gr in G.items():
        dolu = {h["bant"] for h in G.values() if h["bant"] and h["r"][0] <= gr["r"][1] and gr["r"][0] <= h["r"][1]}
        gr["bant"] = next(k for k in range(1, 999, 2) if k not in dolu)

    _sirala(katman, G)
    gb = (14, 14) if dikey else (14 + t.boy * 1.5 + 6, 14)       # başlık yatay yönde üstte yer ister
    ara = 40 if model else 34 if dikey else 26
    _yerlestir(ogeler, katman, G, ara, gb)
    for gr in G.values():
        gr["b"] = (min(o.b - o.nb / 2 for o in gr["uye"]) - gb[0], max(o.b + o.nb / 2 for o in gr["uye"]) + gb[1])

    # yan kapılar: baklavadan sağa ve sola çıkan yollar
    kapi: dict = {}
    if not duz:
        for a in adlar:
            c = [b for b in bag if b["a"] == a]
            o = O[a]
            if D[a]["sekil"] == "karar" and len(c) > 1:
                for y in (1, -1):
                    ad_ = sorted((b for b in c if (b["zincir"][1].b - o.b) * y > o.nb / 2 + 14), key=lambda b: -abs(b["zincir"][1].b - o.b))
                    if ad_:
                        h = ad_[0]["zincir"][1].b
                        if not any(z is not o and (z.b - o.b) * y > 0 and (z.b - h) * y - z.nb / 2 < 10 for z in katman[o.r]):
                            kapi[(a, y)] = ad_[0]
                            ad_[0]["yan"] = y
    # geri dönen yollar dıştan dolaşır
    serit = {1: 0, -1: 0}

    def acik(a, y):
        o = O[a]
        return (a, y) not in kapi and not any(z is not o and not z.sahte and (z.b - o.b) * y > 0 for z in katman[o.r])
    ek_alt, ek_ust = [0] * (n + 1), [0] * (n + 1)
    for b in geri:
        y = min((1, -1), key=lambda y: (2 - acik(b["a"], y) - acik(b["b"], y), serit[y], -y))
        b["yon"], b["cik"], b["gir"] = y, acik(b["a"], y), acik(b["b"], y)
        ra, rb = min(r[b["a"]], r[b["b"]]), max(r[b["a"]], r[b["b"]])
        k = [o.b + y * o.nb / 2 for q in range(ra, rb + 1) for o in katman[q]] + [gr["b"][y > 0] for gr in G.values() if gr["r"][0] <= rb and gr["r"][1] >= ra]
        serit[y] += 1
        b["serit"] = (max(k) if y > 0 else min(k)) + y * (20 + 14 * (serit[y] - 1))
        if not b["cik"]:
            ek_alt[r[b["a"]]] = 12
        if not b["gir"]:
            ek_ust[r[b["b"]]] = 14

    # katman aralıkları, yatay izler
    kal = [max((o.nk for o in l), default=0) for l in katman]
    k0 = kal[0] / 2
    merkez, iz_k = [k0], []
    for q in range(n - 1):
        izler: dict = {}
        etk = 0
        for b in bag:
            z = b["zincir"]
            i = q - z[0].r
            if not 0 <= i < len(z) - 1:
                continue
            u, v = z[i], z[i + 1]
            if i == 0 and b["l"]:
                etk = max(etk, b["eh"] if dikey else b["ew"])
            if duz or (i == 0 and b.get("yan")):
                continue
            if abs(u.b - v.b) > 0.8:
                izler.setdefault(id(u), {"u": u.b, "v": [], "k": id(u)})["v"].append(v.b)
        no = _izle(list(izler.values()))
        for b in bag:
            z, i = b["zincir"], q - b["zincir"][0].r
            if 0 <= i < len(z) - 1:
                b.setdefault("iz", {})[i] = no.get(id(z[i]))
        alt = max([16 for gr in G.values() if gr["r"][1] == q] + [0]) + ek_alt[q]
        ust = max([(16 + t.boy * 1.4) if dikey else 14 for gr in G.values() if gr["r"][0] == q + 1] + [0]) + ek_ust[q + 1]
        sayi = max(no.values(), default=-1) + 1
        bas = merkez[q] + kal[q] / 2 + alt + 16
        iz_k.append(bas)
        govde = (16 + (etk + 26 if etk else 30)) if duz else 16 + max(0, sayi - 1) * 9 + (etk + 10 if etk else 0) + 20
        if model:
            govde = max(govde, 90, etk * 2 + 70 if g["mod"] else 0)
        merkez.append(merkez[q] + kal[q] / 2 + alt + max(govde, 40 if not duz else 50) + ust + kal[q + 1] / 2)
    for o in ogeler:
        o.k = merkez[o.r]

    ce = {"TD": lambda b, k: (b, k), "LR": lambda b, k: (k, b), "BT": lambda b, k: (b, -k), "RL": lambda b, k: (-k, b)}[yon]
    for a in adlar:
        D[a]["x"], D[a]["y"] = ce(O[a].b, O[a].k)
    if g["mod"]:
        ust = min(d["y"] - d["h"] / 2 for a, d in D.items() if a in adlar)
        dolu: list = []
        for m in g["mod"]:
            d, a, b = D[m["z"]], D[m["a"]], D[m["b"]]
            if "x" not in d:
                x = (a["x"] + b["x"]) / 2
                while any(abs(x - p) < (d["w"] + w) / 2 + 20 for p, w in dolu):
                    x += 24
                dolu.append((x, d["w"]))
                d["x"], d["y"] = x, ust - 46 - d["h"] / 2
    tasinan = set()
    for a, p in (sabit or {}).items():
        if a in D and math.dist(p, (D[a]["x"], D[a]["y"])) > 0.5:
            D[a]["x"], D[a]["y"] = p
            tasinan.add(a)

    # ---- çizim
    for gr in G.values():
        uy = [D[o.ad] for o in gr["uye"] if not o.sahte]
        if tasinan & {o.ad for o in gr["uye"]}:
            x1, y1 = min(u["x"] - u["w"] / 2 for u in uy) - 14, min(u["y"] - u["h"] / 2 for u in uy) - 14 - t.boy * 1.5
            x2, y2 = max(u["x"] + u["w"] / 2 for u in uy) + 14, max(u["y"] + u["h"] / 2 for u in uy) + 14
        else:
            k1, k2 = merkez[gr["r"][0]] - max(o.nk for o in gr["uye"] if o.r == gr["r"][0]) / 2, merkez[gr["r"][1]] + max(o.nk for o in gr["uye"] if o.r == gr["r"][1]) / 2
            p, q = ce(gr["b"][0], k1), ce(gr["b"][1], k2)
            (x1, x2), (y1, y2) = sorted((p[0], q[0])), sorted((p[1], q[1]))
            if dikey:
                y1, y2 = y1 - 12 - t.boy * 1.5, y2 + 12
            else:
                x1, x2 = x1 - 14, x2 + 14
        l, w, h = t.olc(gr["metin"], max(60, x2 - x1 - 16), t.boy * 0.92, True)
        x2 = max(x2, x1 + w + 20)
        gr["r4"] = (x1, y1, x2, y2)
        e = t.o("g", t.alt, id="g-" + re.sub(r"[^\w-]", "_", gr["ad"]), data_evren="grup")
        t.sekil(e, "kutu", (x1 + x2) / 2, (y1 + y2) / 2, x2 - x1, y2 - y1, (*t.st["grup"], ""), 1, "4 3")
        t.yaz(e, x1 + 10, y1 + 6 + h / 2, l, t.boy * 0.92, "start", True)

    yollar = []
    kisa_yol = "duz" if duz else "dik"
    for b in bag:
        A, B = D[b["a"]], D[b["b"]]
        if {b["a"], b["b"]} & tasinan:
            yol = basit_yol(A, B, not duz)
        elif duz:
            engel = [kutu_r(D[a], 5) for a in D if a not in (b["a"], b["b"])]
            ara_n = [ce(o.b, o.k) for o in b["zincir"][1:-1]]
            p, q = sinir(A, B["x"], B["y"]), sinir(B, A["x"], A["y"])
            if any(kesisir(p, q, e) for e in engel):
                yol = sade([sinir(A, *ara_n[0]), *ara_n, sinir(B, *ara_n[-1])]) if ara_n else [p, q]
            else:
                yol = [p, q]
        else:
            yol = sade([ce(*p) for p in _dik_yol(b, O, iz_k)])
        yollar.append((b, yol))
    for b in geri:
        A, B = D[b["a"]], D[b["b"]]
        if {b["a"], b["b"]} & tasinan:
            yollar.append((b, basit_yol(A, B, not duz)))
            continue
        u, v, y, s_ = O[b["a"]], O[b["b"]], b["yon"], b["serit"]
        p = []
        if b["cik"]:
            p += [(u.b + y * u.nb / 2, u.k), (s_, u.k)]
        else:
            f = u.b + y * u.nb / 4
            k = u.k + kal[u.r] / 2 + 10
            p += [(f, u.k + _kenar(D[b["a"]]["sekil"], u, u.nb / 4)), (f, k), (s_, k)]
        if b["gir"]:
            p += [(s_, v.k), (v.b + y * v.nb / 2, v.k)]
        else:
            f = v.b + y * v.nb / 4
            k = v.k - kal[v.r] / 2 - 16
            p += [(s_, k), (f, k), (f, v.k - _kenar(D[b["b"]]["sekil"], v, v.nb / 4))]
        yollar.append((b, sade([ce(*q) for q in p])))
    for b in dis:
        if b["a"] != b["b"]:
            b["l"], w, h = t.olc(b["metin"], 150, t.boy * 0.88) if b["metin"] else ([], 0, 0)
            b["ew"], b["eh"] = w + 8, h + 2
            yollar.append((b, basit_yol(D[b["a"]], D[b["b"]], not duz)))
    kut = [kutu_r(d, 2) for d in D.values()]
    for gr in G.values():
        kut.append((gr["r4"][0], gr["r4"][1], gr["r4"][0] + t.olc(gr["metin"], 400, t.boy * 0.92, True)[1] + 14, gr["r4"][1] + t.boy * 1.6))
    for m in g["mod"]:                              # moderatör oku yolun ortasına değer, etiketler oradan kaçar
        a, b, z = D[m["a"]], D[m["b"]], D[m["z"]]
        yol = next((y for c, y in yollar if {c["a"], c["b"]} == {m["a"], m["b"]}), None) or [(a["x"], a["y"]), (b["x"], b["y"])]
        p, q = max(zip(yol, yol[1:]), key=lambda s_: math.dist(*s_))
        u = min(max((z["x"] - p[0]) / (q[0] - p[0]), 0.35), 0.65) if abs(q[0] - p[0]) > 1 else 0.5
        m["vurus"] = p, q, (p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u)
        kut.append((m["vurus"][2][0] - 8, m["vurus"][2][1] - 14, m["vurus"][2][0] + 8, m["vurus"][2][1] + 6))
    etk: list = []
    for i, (b, yol) in enumerate(yollar):
        if b["tur"] == "gizli":
            continue
        e = None
        if b["l"]:
            digr = [(p, q) for j, (c, y) in enumerate(yollar) if j != i and c["tur"] != "gizli" for p, q in zip(y, y[1:])]
            x, y = etiket_yeri(yol, b["ew"], b["eh"], kut, etk, digr)
            etk.append((x - b["ew"] / 2, y - b["eh"] / 2, x + b["ew"] / 2, y + b["eh"] / 2))
            e = (b["l"], x, y, b["ew"], b["eh"])
        t.bag(yol, b["a"], b["b"], b["tur"], b["bas"], b["son"] and ok, e, yol_turu=kisa_yol)
    for b in kendi:
        d = D[b["a"]]
        x, y, w, h = d["x"] + d["w"] / 2, d["y"], 22, min(18, d["h"] / 3)
        t.bag([sinir(d, x, y - h), (x + w, y - h), (x + w, y + h), sinir(d, x, y + h)] if d["sekil"] != "kutu" else [(x, y - h), (x + w, y - h), (x + w, y + h), (x, y + h)], b["a"], b["a"], b["tur"], False, True)
        if b["metin"]:
            l, _, _ = t.olc(b["metin"], 110, t.boy * 0.88)
            t.yaz(t.orta[-1], x + w + 6, y, l, t.boy * 0.88, "start")
    for b in kor:
        a, c = D[b["a"]], D[b["b"]]
        ayni = r[b["a"]] == r[b["b"]] and not {b["a"], b["b"]} & tasinan
        if not ayni:
            p = [sinir(a, c["x"], c["y"]), sinir(c, a["x"], a["y"])]
            egri, m = None, ((p[0][0] + p[1][0]) / 2, (p[0][1] + p[1][1]) / 2)
        else:                                       # aynı katmandaki değişkenler arasında eğri ilişki oku
            y = -1 if r[b["a"]] * 2 < n else 1
            sira = [o.ad for o in katman[r[b["a"]]] if not o.sahte]
            uz = abs(sira.index(b["a"]) - sira.index(b["b"]))
            pay = 26 + 26 * uz
            u, v = sorted((O[b["a"]], O[b["b"]]), key=lambda o: o.b)
            k1, k2 = u.k + y * u.nk / 2, v.k + y * v.nk / 2
            uc = max(k1, k2) + pay if y > 0 else min(k1, k2) - pay
            p0, p1 = (u.b + u.nb * 0.12 * min(uz, 2), k1), (v.b - v.nb * 0.12 * min(uz, 2), k2)
            c0, c1 = (p0[0], uc), (p1[0], uc)
            q = [ce(*z) for z in (p0, c0, c1, p1)]
            egri = f"M{q[0][0]:.1f} {q[0][1]:.1f} C{q[1][0]:.1f} {q[1][1]:.1f} {q[2][0]:.1f} {q[2][1]:.1f} {q[3][0]:.1f} {q[3][1]:.1f}"
            p, m = q, ce((p0[0] + p1[0]) / 2, uc - (uc - (k1 + k2) / 2) * 0.25)
        t.bag(p, b["a"], b["b"], b["tur"], True, True, (b["l"], *m, b["ew"], b["eh"]) if b["l"] else None, egri, "egri" if egri else "duz")
    for m in g["mod"]:
        z = D[m["z"]]
        p, q, h = m["vurus"]
        l, w, hh = t.olc(m["metin"], 150, t.boy * 0.88) if m["metin"] else ([], 0, 0)
        yol = [sinir(z, *h), h]
        e = None
        if l:
            x, y = etiket_yeri(yol, w + 8, hh + 2, kut, etk, [(p, q)])
            e = (l, x, y, w + 8, hh + 2)
            etk.append((x - w / 2, y - hh / 2, x + w / 2, y + hh / 2))
        t.bag(yol, m["z"], "", "duz", False, True, e, yol_turu="serbest")
    for d in D.values():
        t.dugum(d["ad"], d["x"], d["y"], d["w"], d["h"], d["l"], d["sekil"], d["sinif"], kod=d.get("kl"))
    if tasinan:
        uyari.append(f"{len(tasinan)} kutunun elle verilen yeri korundu.")
    return {"dugum": len(D), "bag": len(g["bag"]) + len(g["mod"]), "uyari": uyari}


def _kutu_boyu(sekil, w, h):
    if sekil == "karar":
        H = max(2.1 * h + 8, 56)
        return max(84, w / (1 - h / H) + 14), H
    if sekil == "elips":
        return max(70, w * 1.32 + 18), max(44, h * 1.32 + 14)
    w, h = max(64, w + 26), max(36, h + 18)
    return {"altigen": (w + 22, h), "veri": (w + 22, h), "silindir": (w, h + 14), "altyordam": (w + 14, h), "hap": (w + 8, h)}.get(sekil, (w, h))


def _kenar(sekil, o, uzak):
    if sekil == "karar":
        return o.nk / 2 * (1 - 2 * uzak / o.nb)
    if sekil == "elips":
        return o.nk / 2 * math.sqrt(max(0, 1 - (2 * uzak / o.nb) ** 2))
    return o.nk / 2


def _dik_yol(b, O, iz_k):
    z = b["zincir"]
    p = [(z[0].b, z[0].k + z[0].nk / 2)]
    for i, (u, v) in enumerate(zip(z, z[1:])):
        if i == 0 and b.get("yan"):
            p = [(u.b + b["yan"] * u.nb / 2, u.k), (v.b, u.k)]
        elif b["iz"].get(i) is not None:
            k = iz_k[u.r] + b["iz"][i] * 9
            p += [(u.b, k), (v.b, k)]
        elif abs(u.b - v.b) > 0.01:
            p += [(u.b, iz_k[u.r]), (v.b, iz_k[u.r])] if v.sahte else []
        p.append((v.b, v.k - v.nk / 2))
    if len(p) == 2 and abs(p[0][0] - p[1][0]) < 1:
        p[1] = (p[0][0], p[1][1])
    return p


def _izle(izler):
    """Yatay parçaları çakışmayacak sıralara dağıtır."""
    for i in izler:
        i["s"] = (min([i["u"], *i["v"]]) - 6, max([i["u"], *i["v"]]) + 6)
    once: dict = {i["k"]: set() for i in izler}
    for p in izler:
        for q in izler:
            if p is not q and any(abs(p["u"] - v) < 5 for v in q["v"]):
                once[q["k"]].add(p["k"])           # p, q'dan önce (üstte) olmalı
    no: dict = {}
    kalan = sorted(izler, key=lambda i: i["s"][1] - i["s"][0])
    satir: list = []
    while kalan:
        i = next((i for i in kalan if not (once[i["k"]] - set(no))), kalan[0])
        kalan.remove(i)
        s_ = max([no[k] + 1 for k in once[i["k"]] if k in no] + [0])
        while s_ < len(satir) and any(a < i["s"][1] and c > i["s"][0] for a, c in satir[s_]):
            s_ += 1
        while len(satir) <= s_:
            satir.append([])
        satir[s_].append(i["s"])
        no[i["k"]] = s_
    return no


def _kesisim(katman):
    t = 0
    for a in katman[:-1]:
        c = sorted((u.sira, v.sira) for u in a for v in u.komsu[1])
        t += sum(1 for i, (p, q) in enumerate(c) for (x, y) in c[i + 1:] if x > p and y < q)
    return t


def _sirala(katman, G):
    def numarala():
        for l in katman:
            for i, o in enumerate(l):
                o.sira = i

    def bantla(l, r, anahtar):
        etkin = sorted((g for g in G.values() if g["r"][0] <= r <= g["r"][1]), key=lambda g: g["bant"])
        if etkin:
            ort = {g["ad"]: sum(u.sira / max(1, len(katman[u.r])) for u in g["uye"]) / len(g["uye"]) for g in etkin}
            for o in l:
                if o.grup in ort:
                    o.bant = G[o.grup]["bant"]
                else:
                    k = o.komsu[-1] + o.komsu[1]
                    y = sum(u.sira / max(1, len(katman[u.r])) for u in k) / len(k) if k else 1
                    o.bant = 0
                    for g in etkin:
                        if ort[g["ad"]] <= y:
                            o.bant = g["bant"] + 1
        l.sort(key=lambda o: (o.bant if etkin else 0, anahtar(o)))

    numarala()
    for r, l in enumerate(katman):
        bantla(l, r, lambda o: o.sira)
    numarala()
    en = (_kesisim(katman), [[*l] for l in katman], {id(o): o.bant for l in katman for o in l})
    for tur in range(16):
        y = -1 if tur % 2 == 0 else 1
        for r in range(len(katman)) if y < 0 else reversed(range(len(katman))):
            def orta(o):
                k = o.komsu[y]
                return sum(u.sira + 0.0 for u in k) / len(k) if k else o.sira
            bantla(katman[r], r, orta)
            for i, o in enumerate(katman[r]):
                o.sira = i
        c = _kesisim(katman)
        if c < en[0]:
            en = (c, [[*l] for l in katman], {id(o): o.bant for l in katman for o in l})
        if not c:
            break
    for i, l in enumerate(en[1]):
        katman[i][:] = l
        for o in l:
            o.bant = en[2][id(o)]
    numarala()
