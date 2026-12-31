"""Şema türleri. Her tür kısa bir metin tanımından çizilir; konumları kod hesaplar."""
from __future__ import annotations

import math
import re

import svg_graf
from svg_tuval import SIRA, Tuval

TURLER = {
    "akis": "akış şeması (Mermaid flowchart)", "model": "araştırma modeli, aracılık ve moderasyon", "prisma": "PRISMA 2020 akış şeması",
    "agac": "hiyerarşi veya organizasyon ağacı", "zihin": "zihin haritası", "zaman": "zaman çizelgesi", "gantt": "iş-zaman çizelgesi",
    "dongu": "döngü", "venn": "2 veya 3 kümeli Venn", "matris": "SWOT gibi 2 sütunlu matris", "katman": "katmanlı yapı", "piramit": "piramit", "sira": "sıra diyagramı (Mermaid sequenceDiagram)",
}


def _satirlar(tanim, en_az=1):
    l = [x.rstrip() for x in str(tanim).replace("\r", "").replace("\t", "    ").split("\n") if x.strip() and not x.strip().startswith(("%%", "```"))]
    if len(l) < en_az:
        raise ValueError(f"Tanımda en az {en_az} satır olmalı.")
    return l


def _ikili(x):
    """'Başlık: açıklama' satırını böler. Tırnak ve madde imleri atılır."""
    x = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s+", "", x).strip()
    a, _, b = x.partition(":")
    return a.strip().strip('"'), b.strip().strip('"')


def _renk(t, i):
    return "" if t.stil == "akademik" else SIRA[i % len(SIRA)]


# ---------------------------------------------------------------- ağaç ve zihin haritası
def _girinti(tanim):
    dugum, yigin = [], []
    for x in _satirlar(tanim):
        g = len(x) - len(x.lstrip(" "))
        while yigin and yigin[-1][0] >= g:
            yigin.pop()
        m = re.search(r":::(\w+)\s*$", x)
        ad = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s+", "", x[: m.start()] if m else x).strip()
        d = {"ad": f"n{len(dugum) + 1}", "metin": svg_graf.metin_ac(ad), "sinif": m[1] if m else "", "ust": yigin[-1][1] if yigin else None, "cocuk": []}
        if d["ust"]:
            d["ust"]["cocuk"].append(d)
        d["kat"] = len(yigin)
        dugum.append(d)
        yigin.append((g, d))
    if len(dugum) > svg_graf.EN_COK:
        raise ValueError(f"En çok {svg_graf.EN_COK} öğe çizilebilir.")
    return dugum


def agac(t: Tuval, tanim, yon="", sabit=None):
    d = _girinti(tanim)
    g = {"yon": yon or "TD", "grup": {}, "mod": [], "dugum": {}, "bag": []}
    for x in d:
        g["dugum"][x["ad"]] = {"ad": x["ad"], "metin": x["metin"], "sekil": "kutu", "grup": None,
                               "sinif": x["sinif"] or ("" if t.stil == "akademik" and x["kat"] else "vurgu" if not x["kat"] else SIRA[(x["kat"] - 1) % len(SIRA)])}
        if x["ust"]:
            g["bag"].append({"a": x["ust"]["ad"], "b": x["ad"], "metin": "", "tur": "duz", "son": False, "bas": False})
    return svg_graf.ciz(g, t, yon, sabit=sabit, en=150, ok=False, sik=False)


def zihin(t: Tuval, tanim, yon="", sabit=None):
    d = _girinti(tanim)
    kok = d[0]
    if any(x["ust"] is None for x in d[1:]):
        raise ValueError("Zihin haritasında ilk satır merkez olmalı, diğerleri altında girintili yazılmalı.")
    for x in d:
        x["l"], w, h = t.olc(x["metin"], 170 if x["kat"] else 150, t.boy * (1.12 if not x["kat"] else 1), not x["kat"])
        x["w"], x["h"] = (w + 30, h + 22) if x["kat"] < 2 else (w + 12, h + 8)

    def yuk(x):
        x["yuk"] = max(x["h"] + 12, sum(yuk(c) for c in x["cocuk"]))
        return x["yuk"]
    yuk(kok)
    sol, sag, a, b = [], [], 0.0, 0.0
    for c in kok["cocuk"]:
        if b <= a:
            sag.append(c); b += c["yuk"]
        else:
            sol.append(c); a += c["yuk"]
    kok["x"] = kok["y"] = 0.0

    def diz(l, ust, y):
        q = ust["y"] - sum(c["yuk"] for c in l) / 2
        for c in l:
            c["x"] = ust["x"] + y * (ust["w"] / 2 + 46 + c["w"] / 2)
            c["y"] = q + c["yuk"] / 2
            q += c["yuk"]
            c["taraf"] = y
            diz(c["cocuk"], c, y)
    diz(sag, kok, 1)
    diz(sol, kok, -1)
    dal = {c["ad"]: i for i, c in enumerate(kok["cocuk"])}
    for x in d[1:]:
        u = x["ust"]
        y = x["taraf"]
        p, q = (u["x"] + y * u["w"] / 2, u["y"]), (x["x"] - y * x["w"] / 2, x["y"])
        o = (p[0] + q[0]) / 2
        t.bag([p, (o, p[1]), (o, q[1]), q], u["ad"], x["ad"], son=False, egri=f"M{p[0]:.1f} {p[1]:.1f} C{o:.1f} {p[1]:.1f} {o:.1f} {q[1]:.1f} {q[0]:.1f} {q[1]:.1f}", yol_turu="egri")
    for x in d:
        k = x
        while k["kat"] > 1:
            k = k["ust"]
        s = x["sinif"] or ("vurgu" if not x["kat"] else _renk(t, dal[k["ad"]]))
        t.dugum(x["ad"], x["x"], x["y"], x["w"], x["h"], x["l"], "hap" if not x["kat"] else "kutu", s, boy=t.boy * (1.12 if not x["kat"] else 1), kalin=not x["kat"])
    return {"dugum": len(d)}


# ---------------------------------------------------------------- PRISMA 2020
_PR = {
    "tr": dict(bolum=("Tanımlama", "Tarama", "Dahil edilen"), belirlenen="Belirlenen kayıtlar:", veritabani="Veritabanları", kayit_sistemi="Kayıt sistemleri", cikarilan="Taramadan önce çıkarılan kayıtlar:",
               yinelenen="Yinelenen kayıtlar", otomasyon="Otomasyon aracıyla elenen", diger_cikarilan="Diğer nedenlerle çıkarılan", taranan="Taranan kayıtlar", tarama_dislanan="Dışlanan kayıtlar",
               aranan="Tam metni aranan yayınlar", erisilemeyen="Tam metnine ulaşılamayan yayınlar", degerlendirilen="Uygunluğu değerlendirilen yayınlar", dislanan="Dışlanan yayınlar:", dahil_calisma="Derlemeye dahil edilen çalışmalar", dahil_yayin="Dahil edilen çalışmaların yayınları",
               baslik="Veritabanları ve kayıt sistemleriyle çalışmaların belirlenmesi"),
    "en": dict(bolum=("Identification", "Screening", "Included"), belirlenen="Records identified from:", veritabani="Databases", kayit_sistemi="Registers", cikarilan="Records removed before screening:",
               yinelenen="Duplicate records removed", otomasyon="Records marked as ineligible by automation tools", diger_cikarilan="Records removed for other reasons", taranan="Records screened", tarama_dislanan="Records excluded",
               aranan="Reports sought for retrieval", erisilemeyen="Reports not retrieved", degerlendirilen="Reports assessed for eligibility", dislanan="Reports excluded:", dahil_calisma="Studies included in review", dahil_yayin="Reports of included studies",
               baslik="Identification of studies via databases and registers"),
}
_ESAD = {"veritabanlari": "veritabani", "kayit": "veritabani", "duplikat": "yinelenen", "tekrar": "yinelenen", "taramada_dislanan": "tarama_dislanan", "tam_metin_aranan": "aranan", "tam_metin_degerlendirilen": "degerlendirilen",
         "ulasilamayan": "erisilemeyen", "tam_metin_dislanan": "dislanan", "dahil": "dahil_calisma", "dahil_edilen": "dahil_calisma", "dahil_rapor": "dahil_yayin", "dil": "dil"}


def _sade_ad(x):
    x = x.strip().lower().replace("i̇", "i").translate(str.maketrans("çğıöşüâ", "cgiosua"))
    x = re.sub(r"\W+", "_", x).strip("_")
    return _ESAD.get(x, x)


def prisma(t: Tuval, tanim, yon="", sabit=None):
    v, neden, dil, uyari, kaynaklar = {}, [], "tr", [], []
    for x in _satirlar(tanim):
        a, b = _ikili(x)
        ad = _sade_ad(a)
        if ad == "dil":
            dil = "en" if b.lower().startswith("en") or b.lower().startswith("i") else "tr"
        elif ad == "dislanan" and not re.fullmatch(r"[\d.\s]+", b):
            for p in re.split(r"[;\n]", b):
                m = re.match(r"\s*(.+?)\s*(?:=|:|\()\s*(?:n\s*=\s*)?([\d.]+)\s*\)?\s*$", p)
                if m:
                    neden.append((m[1], int(m[2].replace(".", ""))))
                elif p.strip():
                    raise ValueError(f"Dışlama nedeni '{p.strip()}' anlaşılmadı. Örnek: dislanan: Dil uygun değil = 12; Tam metin yok = 5")
        elif ad in _PR["tr"] and ad not in ("bolum", "belirlenen", "cikarilan", "baslik"):
            if ad == "veritabani" and re.search(r"[A-Za-z].*=", b):
                for m in re.finditer(r"([^=;,]+?)\s*=\s*(\d+)", b):
                    kaynaklar.append((m[1].strip(), int(m[2])))
                v[ad] = sum(n for _, n in kaynaklar)
                continue
            m = re.search(r"\d[\d.]*", b)
            if not m:
                raise ValueError(f"'{a}' için sayı yok.")
            v[ad] = int(m[0].replace(".", ""))
        else:
            raise ValueError(f"PRISMA alanı bilinmiyor: '{a}'. Alanlar: " + ", ".join(k for k in _PR["tr"] if k not in ("bolum", "belirlenen", "cikarilan", "baslik")) + ", dil")
    if neden:
        v["dislanan"] = sum(n for _, n in neden)
    S = _PR[dil]
    bin_ = (lambda n: f"{n:,}".replace(",", ".")) if dil == "tr" else (lambda n: f"{n:,}")
    n = lambda k: f"(n = {bin_(v[k])})" if k in v else "(n = ?)"
    top = (v["veritabani"] + v.get("kayit_sistemi", 0)) if "veritabani" in v else None

    def denk(sol, sag, ne):
        if None not in (sol, sag) and sol != sag:
            uyari.append(f"Sayılar tutmuyor: {ne} {sol} olmalı, {sag} yazılmış.")
    cik = sum(v.get(k, 0) for k in ("yinelenen", "otomasyon", "diger_cikarilan"))
    denk(top - cik if top is not None else None, v.get("taranan"), "taranan kayıt")
    if {"taranan", "tarama_dislanan"} <= set(v):
        denk(v["taranan"] - v["tarama_dislanan"], v.get("aranan"), "tam metni aranan yayın")
    if {"aranan", "erisilemeyen"} <= set(v):
        denk(v["aranan"] - v["erisilemeyen"], v.get("degerlendirilen"), "değerlendirilen yayın")
    if {"degerlendirilen", "dislanan"} <= set(v):
        denk(v["degerlendirilen"] - v["dislanan"], v.get("dahil_yayin", v.get("dahil_calisma")), "dahil edilen")
    eksik = [S[k] for k in ("veritabani", "yinelenen", "taranan", "tarama_dislanan", "aranan", "erisilemeyen", "degerlendirilen", "dahil_calisma") if k not in v]
    if eksik:
        uyari.append("Sayısı verilmeyenler '?' yazıldı: " + ", ".join(eksik))
    sol = [[S["belirlenen"], f"{S['veritabani']} {n('veritabani')}"] + [f"   {a} (n = {bin_(c)})" for a, c in kaynaklar] + ([f"{S['kayit_sistemi']} {n('kayit_sistemi')}"] if "kayit_sistemi" in v else []),
           [f"{S['taranan']} {n('taranan')}"], [f"{S['aranan']} {n('aranan')}"], [f"{S['degerlendirilen']} {n('degerlendirilen')}"],
           [f"{S['dahil_calisma']} {n('dahil_calisma')}"] + ([f"{S['dahil_yayin']} {n('dahil_yayin')}"] if "dahil_yayin" in v else [])]
    sag = [[S["cikarilan"]] + [f"{S[k]} {n(k)}" for k in ("yinelenen", "otomasyon", "diger_cikarilan") if k in v or k == "yinelenen"],
           [f"{S['tarama_dislanan']} {n('tarama_dislanan')}"], [f"{S['erisilemeyen']} {n('erisilemeyen')}"],
           [S["dislanan"] if neden else f"{S['dislanan'].rstrip(':')} {n('dislanan')}"] + [f"{a} (n = {bin_(c)})" for a, c in neden], None]
    en, ic, bosluk = 250, 226, 56
    y, satir = 0.0, []

    def sar(l):
        return [q for m in l for q in (["\u00a0\u00a0\u00a0" + z for z in t.olc(m.strip(), ic - 14)[0]] if m.startswith("   ") else t.olc(m, ic)[0])] if l else []
    for a, b in zip(sol, sag):
        la, lb = sar(a), sar(b)
        h = max(len(la), len(lb), 2) * t.boy * 1.3 + 20
        satir.append((la, lb, y + h / 2, h, max(40, len(la) * t.boy * 1.3 + 20), max(40, len(lb) * t.boy * 1.3 + 20)))
        y += h + 30
    x1, x2 = en / 2, en + bosluk + en / 2
    for i, (la, lb, yy, h, ha, hb) in enumerate(satir):
        t.dugum(f"s{i + 1}", x1, yy, en, ha, la, "kutu", "", "start")
        if lb:
            t.dugum(f"d{i + 1}", x2, yy, en, hb, lb, "kutu", "", "start")
            t.bag([(x1 + en / 2, yy), (x2 - en / 2, yy)], f"s{i + 1}", f"d{i + 1}")
        if i:
            t.bag([(x1, satir[i - 1][2] + satir[i - 1][4] / 2), (x1, yy - ha / 2)], f"s{i}", f"s{i + 1}")
    for ad, (i, j), s in zip(S["bolum"], ((0, 0), (1, 3), (4, 4)), ("mavi", "mavi", "mavi")):
        a, b = satir[i][2] - satir[i][3] / 2, satir[j][2] + satir[j][3] / 2
        w = t.olc(ad, 400, t.boy, True)[1] + 16
        a, b = (a, b) if b - a >= w else ((a + b - w) / 2, (a + b + w) / 2)
        g = t.o("g", t.ust, id=f"bolum-{i}", data_evren="yazi")
        r = t.renk(s if t.stil != "akademik" else "vurgu")
        t.sekil(g, "kutu", -36, (a + b) / 2, 28, b - a, r)
        k = list(t.k)
        e = t.yaz(g, -36, (a + b) / 2, [ad], kalin=True, renk=r[2])
        t.k = k
        e.set("transform", f"rotate(-90 -36 {(a + b) / 2:g})")
    l, w, h = t.olc(S["baslik"], 2 * en + bosluk - 24, t.boy, True)
    g = t.o("g", t.ust, id="ust-baslik", data_evren="yazi")
    r = t.renk("vurgu" if t.stil == "akademik" else "sari")
    t.sekil(g, "kutu", en + bosluk / 2, -36, 2 * en + bosluk, h + 14, r)
    t.yaz(g, en + bosluk / 2, -36, l, kalin=True, renk=r[2])
    return {"dugum": 9, "uyari": uyari}


# ---------------------------------------------------------------- zaman
def zaman(t: Tuval, tanim, yon="", sabit=None):
    l = [_ikili(x) for x in _satirlar(tanim, 2)]
    if yon not in ("TD", "LR"):
        yon = "LR" if len(l) <= 7 else "TD"
    c = t.st["cizgi"]
    if yon == "LR":
        en = 160
        adim = max(en / 2 + 22, 104)
        t.o("path", t.alt, d=f"M{-60} 0 L{(len(l) - 1) * adim + 60:g} 0", stroke=c, fill="none", stroke_width=2, id="eksen", data_evren="cizgi")
        t.yay(-60, -4, (len(l) - 1) * adim + 60, 4)
        t.uc(t.o("g", t.alt, id="eksen-uc", data_evren="cizgi"), (0, 0), ((len(l) - 1) * adim + 66, 0))
        for i, (a, b) in enumerate(l):
            x, y = i * adim, -1 if i % 2 == 0 else 1
            r = t.renk(_renk(t, i))
            satir, _, _ = t.olc(b, en - 22, t.boy * 0.93)
            bas, _, _ = t.olc(a, en - 22, t.boy * 0.93, True)
            h = (len(satir) + len(bas)) * t.boy * 0.93 * 1.3 + 16
            t.o("path", t.orta, d=f"M{x:g} 0 L{x:g} {y * 26}", stroke=r[1], fill="none", stroke_width=1.2, id=f"sap-{i + 1}", data_evren="cizgi")
            t.dugum(f"o{i + 1}", x, y * (26 + h / 2), en, h, bas + satir, "kutu", _renk(t, i), boy=t.boy * 0.93, kalin_ilk=len(bas))
            t.o("circle", t.ust, cx=x, cy=0, r=6, fill=t.st["zemin"], stroke=r[1], stroke_width=2.4, id=f"nokta-{i + 1}", data_evren="cizgi")
    else:
        sol = max(t.olc(a, 130, t.boy, True)[1] for a, _ in l)
        y = 0.0
        merkez = []
        for i, (a, b) in enumerate(l):
            la, _, ha = t.olc(a, 130, t.boy, True)
            lb, w, hb = t.olc(b, 380)
            h = max(ha, hb) + 18
            g = t.o("g", t.ust, id=f"o{i + 1}", data_evren="yazi")
            t.yaz(g, -20, y + h / 2, la, hiza="end", kalin=True)
            t.yaz(g, 24, y + h / 2, lb, hiza="start")
            merkez.append(y + h / 2)
            y += h + 8
        t.o("path", t.alt, d=f"M0 {merkez[0] - 14:g} L0 {merkez[-1] + 14:g}", stroke=c, fill="none", stroke_width=2, id="eksen", data_evren="cizgi")
        t.yay(-8, merkez[0] - 14, 8, merkez[-1] + 14)
        for i, m in enumerate(merkez):
            t.o("circle", t.ust, cx=0, cy=m, r=6, fill=t.st["zemin"], stroke=t.renk(_renk(t, i))[1], stroke_width=2.4, id=f"nokta-{i + 1}", data_evren="cizgi")
    return {"dugum": len(l)}


def gantt(t: Tuval, tanim, yon="", sabit=None):
    isler, birim, grup, en_son = [], "Ay", None, 0
    for x in _satirlar(tanim):
        a, b = _ikili(x)
        if _sade_ad(a) == "birim":
            birim = b
            continue
        if not b:
            grup = a.strip("[]# ")
            isler.append((grup, None))
            continue
        ar = []
        for p in re.split(r"[,;]", b):
            m = re.fullmatch(r"\s*(\d+)\s*(?:[-–—]\s*(\d+))?\s*", p)
            if not m or not 1 <= int(m[1]) <= int(m[2] or m[1]) <= 120:
                raise ValueError(f"'{a}' için süre anlaşılmadı: '{p.strip()}'. Örnek: Veri toplama: 3-6")
            ar.append((int(m[1]), int(m[2] or m[1])))
        en_son = max(en_son, max(q for _, q in ar))
        isler.append((a, ar))
    if not en_son:
        raise ValueError("En az bir iş ve süresi olmalı. Örnek: Veri toplama: 3-6")
    w1 = min(280, max(t.olc(a, 260, None, q is None)[1] for a, q in isler) + 24)
    s_, c, cz = max(26, min(44, 660 / en_son)), t.st["grup"][1], t.st["cizgi"]
    g0 = t.o("g", t.alt, id="izgara", data_evren="izgara")
    satir, y = [], 0.0
    for a, q in isler:
        l, _, h = t.olc(a, w1 - 20, None, q is None)
        h = max(28, h + 10)
        satir.append((a, q, l, y, h))
        y += h
    ust = -46
    r = t.renk("vurgu")
    t.sekil(g0, "kutu", (w1 + s_ * en_son) / 2, ust / 2, w1 + s_ * en_son, -ust, r)
    for i in range(en_son + 1):
        x = w1 + i * s_
        t.o("path", g0, d=f"M{x:g} {-23 if 0 < i < en_son else ust} L{x:g} {y:g}", stroke=c, fill="none", stroke_width=0.6)
        if i < en_son:
            t.yaz(g0, x + s_ / 2, -11.5, [str(i + 1)], t.boy * 0.86, renk=r[2])
    t.yaz(g0, w1 + s_ * en_son / 2, -34, [birim], t.boy * 0.9, kalin=True, renk=r[2])
    t.yaz(g0, 10, ust / 2, ["İş" if birim != "Month" else "Task"], hiza="start", kalin=True, renk=r[2])
    no = -1
    for i, (a, q, l, yy, h) in enumerate(satir):
        t.o("path", g0, d=f"M0 {yy + h:g} L{w1 + s_ * en_son:g} {yy + h:g}", stroke=c, fill="none", stroke_width=0.6)
        g = t.o("g", t.ust, id=f"is-{i + 1}", data_evren="yazi")
        t.yaz(g, 10, yy + h / 2, l, hiza="start", kalin=q is None)
        if q is None:
            no += 1
            continue
        rr = t.renk("koyu" if t.stil == "akademik" else SIRA[max(no, 0) % len(SIRA)] if no >= 0 else "vurgu")
        for j, (p, z) in enumerate(q):
            b = t.o("g", t.ust, id=f"cubuk-{i + 1}-{j + 1}", data_evren="cizgi")
            t.sekil(b, "kutu", w1 + s_ * (p - 1 + z) / 2, yy + h / 2, s_ * (z - p + 1) - 5, 14, (rr[1] if t.stil != "akademik" else rr[0], rr[1], ""))
    t.o("rect", g0, x=0, y=ust, width=w1 + s_ * en_son, height=y - ust, fill="none", stroke=cz, stroke_width=1)
    t.yay(0, ust, w1 + s_ * en_son, y)
    return {"dugum": len(isler)}


# ---------------------------------------------------------------- kavramsal şekiller
def dongu(t: Tuval, tanim, yon="", sabit=None):
    l = _satirlar(tanim, 2)
    orta = [_ikili(x)[1] for x in l if _sade_ad(_ikili(x)[0]) == "merkez"]
    l = [_ikili(x) for x in l if _sade_ad(_ikili(x)[0]) != "merkez"]
    k = []
    for a, b in l:
        la, wa, ha = t.olc(a, 150, None, bool(b))
        lb, wb, hb = t.olc(b, 150) if b else ([], 0, 0)
        k.append((la, lb, max(wa, wb) + 26, ha + hb + 18))
    n = len(k)
    w, h = max(x[2] for x in k), max(x[3] for x in k)
    R = max(105, (math.hypot(w, h) + 34) / (2 * math.sin(math.pi / n)) if n > 2 else w * 0.9)
    m, mw, _ = t.olc(orta[0], 130, t.boy * 1.1, True) if orta else ([], 0, 0)
    if m:
        R = max(R, w / 2 + mw / 2 + 18)
    ry = R * (0.82 if w > 1.6 * h and n > 3 else 1)
    konum = m
    p = [(R * math.sin(2 * math.pi * i / n), -ry * math.cos(2 * math.pi * i / n)) for i in range(n)]

    def ic(x, y, m):
        return abs(x - m[0]) < w / 2 + 7 and abs(y - m[1]) < h / 2 + 7
    for i in range(n):
        ac = [2 * math.pi * (i + j / 200) / n for j in range(201)]
        yay = [(R * math.sin(a), -ry * math.cos(a)) for a in ac]
        yay = [q for q in yay if not ic(*q, p[i]) and not ic(*q, p[(i + 1) % n])]
        if len(yay) < 6:
            continue
        ucu = yay[-1]
        govde = [q for q in yay if math.dist(q, ucu) > 7]
        d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in govde[:: max(1, len(govde) // 24)] + [govde[-1]])
        t.bag([govde[0], govde[-1], ucu], f"n{i + 1}", f"n{(i + 1) % n + 1}", egri=d, yol_turu="serbest", kalem=t.st["kalem"] * 1.3)
    for i, (la, lb, _, _) in enumerate(k):
        t.dugum(f"n{i + 1}", *p[i], w, h, la + lb, "yuvarlak", _renk(t, i), kalin_ilk=len(la) if lb else 0)
    if orta:
        t.yaz(t.o("g", t.ust, id="merkez", data_evren="yazi"), 0, 0, konum, t.boy * 1.1, kalin=True)
    return {"dugum": n}


def venn(t: Tuval, tanim, yon="", sabit=None):
    v = {}
    for x in _satirlar(tanim, 2):
        a, b = _ikili(x)
        ad = "".join(sorted(re.sub(r"[^ABC]", "", a.upper())))
        if not ad:
            raise ValueError("Venn satırları A, B, C, AB, AC, BC veya ABC ile başlamalı. Örnek: AB: ortak yön")
        v[ad] = b
    uc = "C" in v
    if "A" not in v or "B" not in v:
        raise ValueError("Venn için en az A ve B gerekli.")
    R = 130 if not uc else 135
    m = {"A": (-80, 0), "B": (80, 0)} if not uc else {"A": (-82, -50), "B": (82, -50), "C": (0, 90)}
    r = ["mavi", "turuncu", "yesil"]
    for i, (a, (x, y)) in enumerate(m.items()):
        d, c, _ = t.renk(r[i] if t.stil != "akademik" else "vurgu")
        t.o("circle", t.alt, cx=x, cy=y, r=R, fill=d, fill_opacity=0.4 if t.stil != "akademik" else 0.3, stroke=c, stroke_width=t.st["kalem"], id="kume-" + a, data_evren="cizgi")
        t.yay(x - R, y - R, x + R, y + R)
    yer = {"A": (-140, 0, 100), "B": (140, 0, 100), "AB": (0, 0, 84)} if not uc else {"A": (-138, -84, 110), "B": (138, -84, 110), "C": (0, 160, 130), "AB": (0, -98, 80), "AC": (-78, 38, 66), "BC": (78, 38, 66), "ABC": (0, -2, 74)}
    dis = {}
    for a, b in v.items():
        if a not in yer:
            raise ValueError(f"'{a}' için kümeler tanımlı değil.")
        x, y, w = yer[a]
        bas, _, met = b.partition("|")
        if len(a) == 1:
            bl, _, bh = t.olc(bas.strip(), 200, None, True)
            by = -R - 14 - bh / 2 if not uc else (y - R + 34 - 14 - bh / 2 if a != "C" else 90 + R + 14 + bh / 2)
            t.yaz(t.o("g", t.ust, id="ad-" + a, data_evren="yazi"), x if a != "C" else 0, by, bl, kalin=True)
            b = met
        b = b.strip()
        if b:
            l, _, h = t.olc(re.sub(r"\s*;\s*", "\n", b), w, t.boy * 0.88)
            t.yaz(t.o("g", t.ust, id="bolge-" + a, data_evren="yazi"), x, y, l, t.boy * 0.88)
    return {"dugum": len(v)}


def matris(t: Tuval, tanim, yon="", sabit=None):
    l = [_ikili(x) for x in _satirlar(tanim, 2)]
    en, k = 270, []
    for a, b in l:
        m = [q.strip() for q in b.split(";") if q.strip()]
        la, _, _ = t.olc(a, en - 28, t.boy * 1.05, True)
        lb = [z for q in m for i, w in enumerate(t.olc(q, en - 42, t.boy * 0.95)[0]) for z in [("• " if i == 0 else "\u00a0\u00a0\u00a0") + w]]
        k.append((la, lb))
    y = 0.0
    for i in range(0, len(k), 2):
        h = max(len(a) * t.boy * 1.4 + len(b) * t.boy * 1.24 for a, b in k[i:i + 2]) + 36
        for j, (a, b) in enumerate(k[i:i + 2]):
            x = j * (en + 10)
            r = t.renk(["yesil", "turuncu", "mavi", "kirmizi"][(i + j) % 4] if t.stil != "akademik" else "")
            g = t.dugum(f"h{i + j + 1}", x + en / 2, y + h / 2, en, h, [], "kutu", ["yesil", "turuncu", "mavi", "kirmizi"][(i + j) % 4] if t.stil != "akademik" else "")
            ha = len(a) * t.boy * 1.05 * 1.3
            t.yaz(g, x + 14, y + 12 + ha / 2, a, t.boy * 1.05, "start", True, r[2])
            if b:
                hb = len(b) * t.boy * 0.95 * 1.3
                t.yaz(g, x + 14, y + 20 + ha + hb / 2, b, t.boy * 0.95, "start", renk=r[2])
        y += h + 10
    return {"dugum": len(k)}


def katman(t: Tuval, tanim, yon="", sabit=None):
    y, en = 0.0, 560
    l = [_ikili(x) for x in _satirlar(tanim)]
    for i, (a, b) in enumerate(l):
        par = [q.strip() for q in b.split(";") if q.strip()]
        la, _, ha = t.olc(a, 130, None, True)
        r = _renk(t, i)
        kutu = []
        if par:
            w = (en - 160 - 12 * (len(par) - 1) - 14) / len(par)
            kutu = [t.olc(q, max(50, w - 16), t.boy * 0.93) for q in par]
        h = max([ha + 24] + [q[2] + 34 for q in kutu])
        g = t.dugum(f"k{i + 1}", en / 2, y + h / 2, en, h, [], "kutu", r)
        t.yaz(g, 16, y + h / 2, la, hiza="start", kalin=True, renk=t.renk(r)[2])
        for j, (lq, _, _) in enumerate(kutu):
            t.dugum(f"k{i + 1}-{j + 1}", 160 + j * (w + 12) + w / 2, y + h / 2, w, h - 16, lq, "kutu", "beyaz", boy=t.boy * 0.93)
        y += h + 10
    return {"dugum": len(l)}


def piramit(t: Tuval, tanim, yon="", sabit=None):
    l = [_ikili(x) for x in _satirlar(tanim, 2)]
    n, h, en = len(l), 62, 78 * len(l) + 60
    H = h * n
    for i, (a, b) in enumerate(l):
        y1, y2 = i * h + 2, (i + 1) * h - 2
        w1, w2 = en * y1 / H if i else 0, en * y2 / H
        r = t.renk(_renk(t, i) if t.stil != "akademik" else ("vurgu" if i % 2 else ""))
        g = t.o("g", t.ust, id=f"p{i + 1}", data_evren="dugum", data_ad=f"p{i + 1}", data_kutu=f"{-w2 / 2:g} {y1:g} {w2:g} {y2 - y1:g}", data_sekil="serbest")
        t.o("polygon", g, points=f"{-w1 / 2:g},{y1:g} {w1 / 2:g},{y1:g} {w2 / 2:g},{y2:g} {-w2 / 2:g},{y2:g}", fill=r[0], stroke=r[1], stroke_width=t.st["kalem"], data_rol="sekil")
        t.yay(-w2 / 2, y1, w2 / 2, y2)
        la, wa, ha = t.olc(a, 400, None, True)
        sig = wa + 14 < en * ((y1 + y2) / 2 - ha / 2) / H
        if sig:
            t.yaz(g, 0, (y1 + y2) / 2, la, kalin=True, renk=r[2])
        m = b if sig else (f"{a}: {b}" if b else a)
        if m:
            x = en * (y1 + y2) / 2 / H / 2
            lb, _, _ = t.olc(m, 260, t.boy * 0.93)
            e = t.o("g", t.ust, id=f"pa{i + 1}", data_evren="yazi")
            t.o("path", e, d=f"M{x + 4:g} {(y1 + y2) / 2:g} L{en / 2 + 16:g} {(y1 + y2) / 2:g}", stroke=t.st["grup"][1], fill="none", stroke_width=1)
            t.yaz(e, en / 2 + 24, (y1 + y2) / 2, lb, t.boy * 0.93, "start")
    return {"dugum": n}


def sira(t: Tuval, tanim, yon="", sabit=None):
    kisi, olay = {}, []
    for no, x in enumerate(_satirlar(tanim), 1):
        x = x.strip()
        if re.match(r"(sequenceDiagram|autonumber|activate|deactivate|loop|end|alt|else|opt|par|and|rect)\b", x):
            continue
        m = re.match(r"(?:participant|actor)\s+(\S+)(?:\s+as\s+(.+))?$", x)
        if m:
            kisi[m[1]] = svg_graf.metin_ac(m[2] or m[1])
            continue
        m = re.match(r"note\s+(?:over|right of|left of)\s+([^:]+):\s*(.+)$", x, re.I)
        if m:
            olay.append(("not", [q.strip() for q in m[1].split(",")], m[2]))
            continue
        m = re.match(r"(.+?)\s*(-->>|->>|-->|->|--x|-x)\s*[+-]?(.+?)\s*:\s*(.*)$", x)
        if not m:
            raise ValueError(f"{no}. satır anlaşılmadı: '{x}'. Örnek: A->>B: istek")
        for q in (m[1], m[3]):
            kisi.setdefault(q, q)
        olay.append((("kesik" if m[2].startswith("--") else "duz"), (m[1], m[3]), svg_graf.metin_ac(m[4])))
    ad = list(kisi)
    k = {a: t.olc(kisi[a], 140, None, True) for a in ad}
    ara = [170.0] * max(1, len(ad))
    for tur, kim, m in olay:
        if tur != "not":
            i, j = sorted((ad.index(kim[0]), ad.index(kim[1])))
            w = min(t.olc(m, 210, t.boy * 0.92)[1] + 30, 250)
            if j - i == 1 or i == j:
                ara[i] = max(ara[i], w)
    X, x = {}, 0.0
    for i, a in enumerate(ad):
        X[a] = x
        x += ara[i]
    h0 = max(q[2] for q in k.values()) + 20
    y = h0 + 14
    for tur, kim, m in olay:
        if tur == "not":
            p = [X[q] for q in kim if q in X] or [0]
            l, w, h = t.olc(m, 200, t.boy * 0.9)
            w = max(w + 20, max(p) - min(p) + 60)
            t.dugum(f"not{len(t.ust)}", (max(p) + min(p)) / 2, y + h / 2 + 8, w, h + 12, l, "kutu", "sari" if t.stil != "akademik" else "vurgu", boy=t.boy * 0.9)
            y += h + 28
            continue
        a, b = X[kim[0]], X[kim[1]]
        l, w, h = t.olc(m, max(210, abs(b - a) - 20), t.boy * 0.92)
        y += h + 6
        if a == b:
            t.bag([(a, y - 8), (a + 28, y - 8), (a + 28, y + 8), (a, y + 8)], tur=tur, yol_turu="serbest")
            t.yaz(t.orta[-1], a + 36, y, l, t.boy * 0.92, "start")
            y += 24
        else:
            t.bag([(a, y), (b, y)], tur=tur, yol_turu="serbest")
            t.yaz(t.orta[-1], (a + b) / 2, y - 5 - h / 2, l, t.boy * 0.92)
            y += 14
    for i, a in enumerate(ad):
        t.o("path", t.alt, d=f"M{X[a]:g} {h0:g} L{X[a]:g} {y + 10:g}", stroke=t.st["grup"][1], fill="none", stroke_width=1, stroke_dasharray="4 4", id=f"cizgi-{i + 1}", data_evren="cizgi")
        t.yay(X[a], 0, X[a], y + 10)
        t.dugum(f"kisi{i + 1}", X[a], h0 / 2, max(90, k[a][1] + 24), h0, k[a][0], "kutu", _renk(t, i), kalin=True)
    return {"dugum": len(ad), "bag": len(olay)}


def ciz(tur, tanim, stil="akademik", yon="", baslik="", yazi="sans", boy=14, sabit=None):
    """(kök öğe, sonuç bilgisi) döndürür."""
    if tur not in TURLER:
        raise ValueError(f"'{tur}' bilinmiyor. Türler: " + ", ".join(TURLER))
    if not 8 <= float(boy) <= 40:
        raise ValueError("Yazı boyu 8 ile 40 arasında olmalı.")
    t = Tuval(stil, yazi, boy)
    if tur == "akis":
        s = svg_graf.ciz(tanim, t, yon, sabit=sabit)
    elif tur == "model":
        s = svg_graf.ciz(tanim, t, yon, duz=True, model=True, sabit=sabit)
    else:
        s = globals()[tur](t, tanim, (yon or "").upper(), sabit)
    if sabit and tur not in ("akis", "model", "agac"):
        s.setdefault("uyari", []).append("Bu şema türünde elle taşınan kutular yeniden çizimde eski yerine döner.")
    t.baslik(baslik)
    return t.bitir({"tur": tur, "tanim": str(tanim), "stil": stil, "yon": yon or "", "baslik": baslik or "", "yazi": yazi, "boy": boy}, baslik), s
