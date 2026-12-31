"""Ücretsiz araç rehberi ile GeoGebra, Desmos, Colab ve Excalidraw dosyaları."""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

from evren_sdk import cikti_yolu
from ortak import dosya_adi, gomulu, liste

KOK = Path(__file__).resolve().parent.parent
_SADE = str.maketrans("ığüşöçâîû", "igusocaiu")


def _sade(t: str) -> str:
    return t.replace("İ", "i").replace("I", "ı").lower().translate(_SADE)


def egitim_araci_bul(ihtiyac: str = "", yalniz_ucretsiz: bool = False) -> str:
    kat = json.loads((KOK / "katalog.json").read_text(encoding="utf-8"))
    ar, soz = kat["araclar"], [w for w in re.findall(r"\w+", _sade(ihtiyac)) if len(w) > 2 and w not in ("icin", "arac", "araci", "araclar", "ucretsiz", "bana", "bir", "olan", "ders")]
    if yalniz_ucretsiz:
        ar = [a for a in ar if a["ucret"] == "tam"]
    if soz:
        def puan(a):
            ad, m = _sade(a["ad"]), _sade(" ".join([a["ne"], a["tur"], a["es"]]))
            # Türkçe ekler için ilk 5 harf yeter ("matematikte" > "matem").
            return sum(4 * (w[:5] in ad) + any(k.startswith(w[:5]) for k in re.findall(r"\w+", m)) for w in soz)
        ar = [a for p, a in sorted(((puan(a), a) for a in ar), key=lambda x: -x[0]) if p][:8]
        if not ar:
            return "Eşleşen araç yok. Boş çağırıp bütün listeyi gör. Katalogda olmayan aracı genel bilgiyle öneriyorsan bunu söyle."
        out = []
        for a in ar:
            out.append(f"## {a['ad']} ({'tamamen ücretsiz' if a['ucret'] == 'tam' else 'ücretsiz planı sınırlı'})\n{a['ne']}\nAdres: {a['adres']}"
                       + (f"\nSınır: {a['sinir']}" if a.get("sinir") else "") + (f"\nEvren ne üretir: {a['uret']}" if a.get("uret") else "") + (f"\nNereye yüklenir: {a['yol']}" if a.get("yol") else "")
                       + (f"\nDenetlendi: {kat['tarih']}, {a['kaynak']}" if a.get("kaynak") else "\nÜcret bilgisi denetlenmedi, genel bilgidir."))
        return "\n\n".join(out)
    tur: dict = {}
    for a in ar:
        tur.setdefault(a["tur"], []).append(f"- {'✅' if a['ucret'] == 'tam' else '🟡'} {a['ad']}: {a['ne']}" + (" (denetlendi)" if a.get("kaynak") else ""))
    return (f"✅ tamamen ücretsiz, 🟡 ücretsiz planı sınırlı. '(denetlendi)' yazanlara {kat['tarih']} günü bakıldı, ötekiler genel bilgidir.\n\n" + "\n\n".join(f"### {t}\n" + "\n".join(x) for t, x in tur.items()))


def _geogebra(b, ic, ad):
    k = [str(x).strip() for x in liste(ic.get("komutlar")) if str(x).strip()]
    if not k:
        raise ValueError("geogebra için icerik.komutlar gerekir, ör. [\"a = Slider(-5, 5, 0.1)\", \"f(x) = a x^2\"].")
    app = ic.get("uygulama") or "classic"
    if app not in ("graphing", "geometry", "3d", "classic", "suite"):
        raise ValueError("uygulama: graphing, geometry, 3d, classic veya suite olmalı.")
    t = cikti_yolu(ad + "-geogebra-komutlar", "txt")
    t.write_text("\n".join(k) + "\n", encoding="utf-8")
    y = cikti_yolu(ad + "-geogebra", "html")
    y.write_text((KOK / "sablon/geogebra.html").read_text(encoding="utf-8").replace("__BASLIK__", html.escape(b)).replace("__VERI__", gomulu({"baslik": b, "ad": ad, "app": app, "komutlar": k, "aciklama": str(ic.get("aciklama") or "")})), encoding="utf-8")
    return f"Etkileşimli sayfa: {y}\nKomut listesi: {t}\nSayfa GeoGebra'yı internetten yükler. '.ggb indir' düğmesi dosyayı verir; geogebra.org'da menü > Aç ile veya masaüstü programında açılır. Çalışmayan nesne komutları sayfanın altında yazar (SetColor gibi ayar komutları sonuç bildirmez); kullanıcıya sayfayı açıp bakmasını söyle."


def _desmos(b, ic, ad):
    k = [str(x).strip() for x in liste(ic.get("ifadeler")) if str(x).strip()]
    if not k:
        raise ValueError("desmos için icerik.ifadeler gerekir (LaTeX), ör. [\"y=a x^{2}\", \"a=1\"].")
    y = cikti_yolu(ad + "-desmos", "txt")
    y.write_text("\n".join(k) + "\n", encoding="utf-8")
    return f"Desmos ifadeleri: {y}\ndesmos.com/calculator sayfasında boş ifade satırına tıklayıp hepsini yapıştırın; her satır ayrı ifade olur. Harf tanımları (a=1) kaydırıcı olur."


def _colab(b, ic, ad):
    h = []
    for i, c in enumerate(liste(ic.get("hucreler"))):
        kod = isinstance(c, dict) and "kod" in c
        m = str(c["kod"] if kod else c.get("metin", "") if isinstance(c, dict) else c)
        h.append({"cell_type": "code" if kod else "markdown", "id": f"h{i}", "metadata": {}, "source": m.splitlines(keepends=True), **({"execution_count": None, "outputs": []} if kod else {})})
    if not h:
        raise ValueError("colab için icerik.hucreler gerekir, ör. [{\"metin\": \"## Giriş\"}, {\"kod\": \"print(1)\"}].")
    for i, c in enumerate(h, 1):
        k = "".join(c["source"])
        if c["cell_type"] == "code" and not re.search(r"^\s*[!%]", k, re.M):
            try:
                compile(k, f"{i}. hücre", "exec")
            except SyntaxError as e:
                raise ValueError(f"{i}. hücrede yazım hatası, satır {e.lineno}: {e.msg}") from None
    h.insert(0, {"cell_type": "markdown", "id": "baslik", "metadata": {}, "source": [f"# {b}"]})
    y = cikti_yolu(ad + "-colab", "ipynb")
    y.write_text(json.dumps({"cells": h, "metadata": {"kernelspec": {"display_name": "Python 3", "name": "python3"}, "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}, ensure_ascii=False, indent=1), encoding="utf-8")
    return f"Not defteri: {y}\ncolab.research.google.com'da Dosya > Not defteri yükle. Hücreler burada çalıştırılmadı, yalnızca yazımı denetlendi."


def _excalidraw(b, ic, ad):
    """Kutuları bağlantılara göre katmanlara dizer; oklar kutulara bağlıdır, kutu taşınınca izler."""
    ku = [x if isinstance(x, dict) else {"id": str(x), "metin": str(x)} for x in liste(ic.get("kutular"))]
    if not ku:
        raise ValueError("excalidraw için icerik.kutular gerekir: [{\"id\": \"a\", \"metin\": \"Başla\"}], isteğe bağlı oklar: [[\"a\", \"b\", \"etiket\"]].")
    ids = [str(k.get("id")) for k in ku]
    if len(set(ids)) != len(ids):
        raise ValueError("Kutu id'leri birbirinden farklı olmalı.")
    ok = [[str(z) for z in o] for o in liste(ic.get("oklar"))]
    if kotu := [o for o in ok if len(o) < 2 or o[0] not in ids or o[1] not in ids]:
        raise ValueError(f"Okun ucu tanımsız: {kotu}")
    kat = dict.fromkeys(ids, 0)
    git, renk_d, geri = {i: [o[1] for o in ok if o[0] == i] for i in ids}, dict.fromkeys(ids, 0), set()

    def gez(i):                                     # döngüyü kapatan oklar yerleşimi bozmasın
        renk_d[i] = 1
        for c in git[i]:
            if renk_d[c] == 1:
                geri.add((i, c))
            elif not renk_d[c]:
                gez(c)
        renk_d[i] = 2
    for i in ids:
        if not renk_d[i]:
            gez(i)
    for _ in ids:
        for a, c, *_e in ok:
            if (a, c) not in geri:
                kat[c] = max(kat[c], kat[a] + 1)
    seviye = {v: i for i, v in enumerate(sorted(set(kat.values())))}
    renk, el, yer, sira = ["#d0ebff", "#d3f9d8", "#fff3bf", "#ffe3e3", "#e5dbff"], [], {}, {}
    sar = lambda t: "\n".join(_sar(t, 20))
    G, ARA_X, ARA_Y = 220, 60, 90
    yuk = {i: max(70, 25 * len(_sar(str(k.get("metin") or i), 20)) + 30) for i, k in zip(ids, ku)}
    tepe, ys = 0, {}
    for s in sorted(set(seviye.values())):
        ys[s] = tepe
        tepe += max(yuk[i] for i in ids if seviye[kat[i]] == s) + ARA_Y
    ortak = lambda i, tur, x, y, w, h, **k: {"id": i, "type": tur, "x": x, "y": y, "width": w, "height": h, "angle": 0, "strokeColor": "#1e1e1e", "backgroundColor": "transparent", "fillStyle": "solid", "strokeWidth": 2, "strokeStyle": "solid", "roughness": 1,
                                              "opacity": 100, "groupIds": [], "frameId": None, "roundness": None, "seed": len(el) + 1, "version": 1, "versionNonce": len(el) + 1, "isDeleted": False, "boundElements": [], "updated": 1, "link": None, "locked": False, **k}
    yazi = lambda i, t, x, y, w, h, kap, b=20: ortak(i, "text", x, y, w, h, text=t, originalText=t, fontSize=b, fontFamily=5, textAlign="center", verticalAlign="middle", containerId=kap, lineHeight=1.25, autoResize=True)
    genis = {s: sum(seviye[kat[i]] == s for i in ids) for s in ys}
    for i, k in zip(ids, ku):
        s = seviye[kat[i]]
        n = sira[s] = sira.get(s, -1) + 1
        x, y, h = (n - (genis[s] - 1) / 2) * (G + ARA_X) - G / 2, ys[s], yuk[i]
        yer[i] = (x, y, h, s)
        t = sar(str(k.get("metin") or i))
        kutu = ortak("k_" + i, "rectangle", x, y, G, h, roundness={"type": 3}, backgroundColor=renk[s % 5])
        kutu["boundElements"] = [{"type": "text", "id": "t_" + i}] + [{"type": "arrow", "id": f"o{n}"} for n, o in enumerate(ok) if i in o[:2]]
        th = 25 * (t.count("\n") + 1)
        el += [kutu, yazi("t_" + i, t, x + 5, y + (h - th) / 2, G - 10, th, "k_" + i)]
    sag_uc = max(y[0] for y in yer.values()) + G + 50
    for n, (a, c, *e) in enumerate(ok):
        (ax, ay, ah, as_), (bx, by, bh, bs) = yer[a], yer[c]
        if as_ == bs:
            sag = bx >= ax
            p, q = (ax + (G + 6 if sag else -6), ay + ah / 2), (bx + (-6 if sag else G + 6), by + bh / 2)
        elif bs > as_:
            p, q = (ax + G / 2, ay + ah + 6), (bx + G / 2, by - 6)
        else:                                       # geri dönen ok kutuların sağından
            p, q = (ax + G + 6, ay + ah / 2), (bx + G + 6, by + bh / 2)
        nok = [[0, 0], [q[0] - p[0], q[1] - p[1]]] if bs >= as_ else [[0, 0], [sag_uc - p[0], (q[1] - p[1]) / 2], [q[0] - p[0], q[1] - p[1]]]
        xs, yy = [m[0] for m in nok], [m[1] for m in nok]
        okk = ortak(f"o{n}", "arrow", *p, max(xs) - min(xs), max(yy) - min(yy), points=nok, lastCommittedPoint=None, startArrowhead=None, endArrowhead="arrow", roundness={"type": 2},
                    startBinding={"elementId": "k_" + a, "focus": 0, "gap": 6}, endBinding={"elementId": "k_" + c, "focus": 0, "gap": 6})
        el.append(okk)
        if e and e[0]:
            okk["boundElements"] = [{"type": "text", "id": f"e{n}"}]
            w = 10 * len(e[0])
            el.append(yazi(f"e{n}", e[0], p[0] + (nok[1][0] if len(nok) == 3 else nok[-1][0] / 2) - w / 2, p[1] + nok[-1][1] / 2 - 10, w, 20, f"o{n}", 16))
    y = cikti_yolu(ad, "excalidraw")
    y.write_text(json.dumps({"type": "excalidraw", "version": 2, "source": "NogAi Studio", "elements": el, "appState": {"gridSize": None, "viewBackgroundColor": "#ffffff"}, "files": {}}, ensure_ascii=False), encoding="utf-8")
    return f"Çizim: {y}\nexcalidraw.com'da sol üst menü > Aç ile veya dosyayı sayfaya sürükleyerek açın."


def _sar(t: str, n: int) -> list[str]:
    out = [""]
    for w in t.split():
        if out[-1] and len(out[-1]) + 1 + len(w) > n:
            out.append("")
        out[-1] = (out[-1] + " " + w).strip()
    return out


URET = {"geogebra": _geogebra, "desmos": _desmos, "colab": _colab, "excalidraw": _excalidraw}


def arac_dosyasi(arac: str, baslik: str, icerik: dict) -> str:
    if arac not in URET:
        raise ValueError(f"'{arac}' için üretici yok. Seçenekler: {', '.join(URET)}. Soru içeren dosyalar için soru_dosyalari kullan.")
    if isinstance(icerik, str):
        icerik = json.loads(icerik)
    return URET[arac](baslik.strip(), icerik, dosya_adi(baslik))
