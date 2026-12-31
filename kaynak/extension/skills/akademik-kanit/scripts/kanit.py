"""Çok sayıda yayından kanıt toplama: çıkarım tablosu, görüş dağılımı, eleme, atıf bağlamı, eksik yayın önerisi."""
from __future__ import annotations

import sys
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import denetim as D
import ortak as O
from ortak import K, V

SUTUNLAR = ["Amaç", "Yöntem", "Örneklem", "Temel bulgu", "Sınırlılık"]


def _kunye(k: dict) -> str:
    y = [K.ad_bol(x)[0] for x in k["yazarlar"]]
    return (f"{y[0]}{' vd.' if len(y) > 2 else ' ve ' + y[1] if len(y) == 2 else ''}, " if y else "") + str(k["yil"] or "t.y.")


def _isle(liste, istek, soru: str):
    """Her yayının metnini bulur, modele sorar. (kimlik, kayıt, düzey, metin, yanıt) döndürür."""
    say = [0]

    def tek(x):
        a, k, f = x
        metin, duzey = O.kanit_metni(a, k, f)
        y = None
        if len(metin.strip()) >= 80:
            metin = O.parcala(metin, O.ipucu(soru) if len(metin) > O.TAM_SINIR else "")
            y = O.sor_json(f"{istek}\n\nYayın: {k['baslik']} ({k['yil'] or 'yıl yok'}). Eldeki metin: {duzey}\n<metin>\n{metin}\n</metin>", ucuz=True)
        say[0] += 1
        print(f"{say[0]}/{len(liste)} {k['baslik'][:70]}", file=sys.stderr)
        return a, k, duzey, metin, y if isinstance(y, dict) else {}
    with ThreadPoolExecutor(3) as h:
        return list(h.map(tek, liste))


def _hucre(y, metin):
    """(değer, alıntı, sağlam mı). Alıntısı kaynakta geçmeyen değer işaretlenir."""
    y = y if isinstance(y, dict) else {"deger": y}
    d, q = str(y.get("deger") or "").strip(), str(y.get("alinti") or "").strip()
    if not d or K.sade(d) in ("belirtilmemis", "yok", "null", "none"):
        return "belirtilmemiş", "", True
    return d, q, O.alinti_var(q, metin)


def kanit_tablosu(kimlikler: list[str] | None = None, dosyalar: list[str] | None = None, sutunlar: list[str] | None = None) -> str:
    """Yayınlardan istenen bilgileri, kaynaktaki alıntısıyla birlikte tabloya çıkarır."""
    s = [str(x).strip() for x in (sutunlar or SUTUNLAR) if str(x).strip()][:10]
    alan = ", ".join(f'"{x}": {{"deger": "...", "alinti": "..."}}' for x in s)
    r = _isle(O.yayinlar(kimlikler, dosyalar), f"""Aşağıdaki yayından şu bilgileri çıkar: {'; '.join(s)}.
deger: Türkçe, en çok iki cümle. Metinde yoksa boş bırak, tahmin etme. alinti: değerin dayandığı cümle, metinden harfi harfine ve kendi dilinde.
{{{alan}}}""", " ".join(s))
    satir, govde, supheli, bos = [], [], 0, []
    for a, k, duzey, metin, y in r:
        if not y:
            bos.append(f"{a}: " + ("metnine ulaşılamadı" if not duzey else "model yanıtı okunamadı"))
        h = [_hucre(y.get(x), metin) if y else ("", "", True) for x in s]
        supheli += sum(not z for _, _, z in h)
        satir.append([a, _kunye(k), k["baslik"], k["doi"], duzey or "metin yok"] + [v for d, q, z in h for v in ((d if z else "DOĞRULANAMADI: " + d), q if z else "")])
        govde.append(f"<tr><td><b>{O.e(_kunye(k))}</b><br>{O.bag(k['url'], k['baslik'])}<br><small>{O.e(duzey or 'metin yok')}</small></td>" + "".join(
            f"<td>{O.e(d)}{'<br><span class=uyar>alıntıyla doğrulanamadı</span>' if not z else ''}{f'<blockquote><small>{O.e(q)}</small></blockquote>' if q and z else ''}</td>" for d, q, z in h) + "</tr>")
    c = O.csv_yaz("kanit-tablosu", ["Kimlik", "Künye", "Başlık", "DOI", "Dayanak"] + [v for x in s for v in (x, x + " (alıntı)")], satir)
    f = O.html_yaz("kanit-tablosu", "Kanıt tablosu", f"<p class=not>Her değerin altındaki alıntının kaynakta geçtiği denetlendi. Dayanağı öz olan satırlarda ayrıntı eksik olabilir.</p><div class=kay><table><tr><th>Yayın</th>{''.join(f'<th>{O.e(x)}</th>' for x in s)}</tr>{''.join(govde)}</table></div>")
    p = [f"{len(r)} yayın, {len(s)} sütun. Alıntısı kaynakta bulunamayan değer: {supheli}.", f"Tablo: {f}", f"Excel için: {c}"] + (["Çıkarılamayan: " + "; ".join(bos)] if bos else [])
    for (a, k, duzey, *_), st in zip(r, satir):
        p.append(f"\n[{a}] {_kunye(k)} ({duzey or 'metin yok'})\n" + "\n".join(f"  {x}: {st[5 + 2 * i]}" for i, x in enumerate(s)))
    return "\n".join(p)


GORUS = {"evet": "Evet", "hayır": "Hayır", "hayir": "Hayır", "karışık": "Karışık", "karisik": "Karışık"}


def gorus_dagilimi(soru: str, kimlikler: list[str] | None = None, dosyalar: list[str] | None = None) -> str:
    """Evet/hayır sorusuna yayınların verdiği yanıtları alıntılarıyla sayar."""
    r = _isle(O.yayinlar(kimlikler, dosyalar), f"""Soru: {soru}
Yayının kendi bulgusu bu soruya ne yanıt veriyor? Yalnızca bu çalışmanın sonucuna bak; başka çalışmalardan aktarılanı sayma.
yanit: "evet", "hayır", "karışık" (koşula göre değişiyor) veya "ilgisiz" (soruyu yanıtlamıyor ya da popülasyon veya konu farklı).
alinti: yanıtı gösteren cümle, metinden harfi harfine ve kendi dilinde. tasarim: çalışma türü (ör. meta-analiz, deneysel, kesitsel), metinde yoksa boş.
{{"yanit": "...", "alinti": "...", "tasarim": "...", "gerekce": "Türkçe tek cümle"}}""", soru)
    grup: dict = {"Evet": [], "Hayır": [], "Karışık": [], "Yanıtlamıyor": [], "Belirlenemedi": [], "Geri çekilmiş (sayılmadı)": []}
    denetlenmedi = 0
    for a, k, duzey, metin, y in r:
        g = GORUS.get(str(y.get("yanit", "")).strip().lower()) if y else None
        q = str(y.get("alinti") or "").strip()
        ad = "Belirlenemedi" if not y else "Yanıtlamıyor" if not g else g if O.alinti_var(q, metin) else "Belirlenemedi"
        if k["doi"]:
            d = D.denetle_doi(k["doi"])
            if d["durum"] == "GERİ ÇEKİLMİŞ":
                ad = "Geri çekilmiş (sayılmadı)"
            elif not d["geri_bakilan"]:
                denetlenmedi += 1
        else:
            denetlenmedi += 1
        grup[ad].append((a, k, duzey, q if ad in ("Evet", "Hayır", "Karışık") else "", y))
    n = sum(len(grup[x]) for x in ("Evet", "Hayır", "Karışık"))
    ozet = ", ".join(f"{x}: {len(l)}" for x, l in grup.items() if l)
    uyari = "Bu bir oy sayımıdır, meta-analiz değildir: örneklem büyüklüğü ve çalışma kalitesi tartılmaz, yalnızca verilen yayınları kapsar." + (" Beşten az yayın yanıt verdi; genelleme yapmayın." if n < 5 else "")
    if denetlenmedi:
        uyari += f" {denetlenmedi} yayının geri çekilme durumu denetlenemedi."
    govde, p = f"<p>{O.e(ozet)}</p><p class=not>{O.e(uyari)}</p>", [f"{soru}\n{ozet}\n{uyari}"]
    for x, l in grup.items():
        if l:
            govde += f"<h2>{x} ({len(l)})</h2>"
            p.append(f"\n{x}:")
        for a, k, duzey, q, y in l:
            ek = ", ".join(z for z in (str(y.get("tasarim") or ""), duzey or "metin yok") if z)
            govde += f"<div class=kart><b>{O.e(_kunye(k))}</b> {O.bag(k['url'], k['baslik'])}<small>{O.e(ek)}</small>{f'<blockquote>{O.e(q)}</blockquote>' if q else ''}{O.e(y.get('gerekce'))}</div>"
            p.append(f"- [{a}] {_kunye(k)}, {ek}" + (f": “{q}”" if q else ""))
    return "\n".join([p[0], f"Rapor: {O.html_yaz('gorus-dagilimi', soru, govde)}"] + p[1:])


def yayin_ele(dahil_olcutleri: list[str], haric_olcutleri: list[str] | None = None, kimlikler: list[str] | None = None) -> str:
    """Yayınları dahil etme ve hariç tutma ölçütlerine göre eler, akış sayılarını verir."""
    dahil = [dahil_olcutleri] if isinstance(dahil_olcutleri, str) else list(dahil_olcutleri)
    haric = [haric_olcutleri] if isinstance(haric_olcutleri, str) else list(haric_olcutleri or [])
    tum = O.yayinlar(kimlikler, sinir=100)
    gor, liste, yinelenen = set(), [], []
    for x in tum:
        iz = {x[1]["doi"] or x[0], K.sade(x[1]["baslik"]) or x[0]}
        (yinelenen if iz & gor else liste).append(x)
        gor |= iz
    olcut = [f"D{i}: {x}" for i, x in enumerate(dahil, 1)] + [f"H{i}: {x}" for i, x in enumerate(haric, 1)]
    r = _isle(liste, "Sistematik derleme için bu yayını ölçütlere göre değerlendir. D ile başlayanlar dahil etme, H ile başlayanlar hariç tutma ölçütüdür.\n" + "\n".join(olcut)
              + '\nHer ölçüt için sonuc: "karşılıyor", "karşılamıyor" veya metin yetmiyorsa "belirsiz". alinti: kararın dayandığı cümle, metinden harfi harfine; yoksa boş.\n{"D1": {"sonuc": "...", "alinti": "..."}, ...}', " ".join(dahil + haric))
    satir, say, neden = [], {"DAHİL": 0, "HARİÇ": 0, "KARARSIZ": 0}, {}
    for a, k, duzey, metin, y in r:
        karar, gerekce, q_ = "DAHİL", [], ""
        for o in olcut:
            no = o.split(":")[0]
            h = y.get(no) if isinstance(y.get(no), dict) else {}
            s, q = K.sade(h.get("sonuc")), str(h.get("alinti") or "")
            if s not in ("karsiliyor", "karsilamiyor"):
                karar = "KARARSIZ" if karar == "DAHİL" else karar
                gerekce.append(f"{no} belirsiz")
            elif (s == "karsilamiyor") == no.startswith("D"):       # eleyen durum: alıntı ister
                if O.alinti_var(q, metin):
                    if karar != "HARİÇ":
                        neden[o] = neden.get(o, 0) + 1
                        q_ = q
                    karar = "HARİÇ"
                    gerekce.append(o)
                else:
                    karar = "KARARSIZ" if karar == "DAHİL" else karar
                    gerekce.append(f"{no} eleme gerekçesi alıntıyla doğrulanamadı")
        if not y:
            gerekce = ["metne ulaşılamadı" if not duzey else "model yanıtı okunamadı"]
        say[karar] += 1
        satir.append([a, _kunye(k), k["baslik"], k["doi"], karar, "; ".join(gerekce), q_, duzey or "metin yok"])
    c = O.csv_yaz("yayin-eleme", ["Kimlik", "Künye", "Başlık", "DOI", "Karar", "Gerekçe", "Alıntı", "Dayanak"], satir)
    akis = [f"Verilen kayıt: {len(tum)}", f"Yinelenen: {len(yinelenen)}", f"Değerlendirilen: {len(liste)}", f"Hariç: {say['HARİÇ']}"] + [f"  {o}: {n}" for o, n in neden.items()] + [f"Kararsız, sizin bakmanız gereken: {say['KARARSIZ']}", f"Dahil: {say['DAHİL']}"]
    return "\n".join(akis) + f"\nListe: {c}\nBu bir ön elemedir; PRISMA için kararları bir araştırmacının onaylaması gerekir.\n\n" + "\n".join(f"{s[4]}: [{s[0]}] {s[2][:120]}" + (f" ({s[5]})" if s[5] else "") for s in satir)


def atif_baglami(kimlik: str, adet: int = 60) -> str:
    """Bir yayına atıf yapan cümleleri bulur; destekleyen, karşı çıkan ve yalnızca anan diye ayırır."""
    a, k = O.coz(kimlik)
    if not k["doi"]:
        raise ValueError("Atıf bağlamı için yayının DOI'si gerekir.")
    anahtar = V.ayar("SEMANTIC_SCHOLAR_KEY", "")
    try:
        y = V.indir(f"https://api.semanticscholar.org/graph/v1/paper/DOI:{urllib.parse.quote(k['doi'], safe='/')}/citations", {"fields": "contexts,title,year,externalIds,authors", "limit": 500},
                    {"x-api-key": anahtar} if anahtar else None)
    except V.SunucuHatasi as e:
        raise RuntimeError(f"Semantic Scholar yanıt vermedi: {e}. Ayarlardan ücretsiz anahtar girmek sınırı yükseltir.") from None
    l = [(m, V.temiz(c)) for x in y.get("data") or [] for m in [x.get("citingPaper") or {}] for c in (x.get("contexts") or [])[:2] if len(c) > 40][:max(5, min(150, int(adet)))]
    if not l:
        return f"[{a}] için atıf cümlesi bulunamadı. Semantic Scholar yalnızca tam metnine eriştiği yayınların cümlelerini verir."
    grup: dict = {"destekliyor": [], "karşı çıkıyor": [], "anıyor": [], "belirsiz": []}
    for i in range(0, len(l), 15):
        p = l[i:i + 15]
        z = O.sor_json(f"""Aşağıdaki cümlelerin her biri başka bir makaleden ve şu yayına atıf yapıyor: "{k['baslik']}" ({_kunye(k)}).
Cümle bu yayının bulgusunu destekliyor mu (kendi sonucu aynı yönde), karşı mı çıkıyor (farklı veya ters sonuç, eleştiri), yoksa yalnızca anıyor mu (arka plan, yöntem kullanımı)? Emin değilsen "anıyor".
<metin>
""" + "\n".join(f"{j}. {c}" for j, (_, c) in enumerate(p)) + '\n</metin>\n{"0": "destekliyor | karşı çıkıyor | anıyor", ...}', ucuz=True)
        for j, x in enumerate(p):
            s = str((z or {}).get(str(j), "")).strip().lower() if isinstance(z, dict) else ""
            grup[s if s in grup else "belirsiz"].append(x)
    satir = [[g, ", ".join(str(q.get("name", "")) for q in (m.get("authors") or [])[:3]), m.get("year"), m.get("title"), (m.get("externalIds") or {}).get("DOI", ""), c] for g, z in grup.items() for m, c in z]
    f = O.csv_yaz(f"atif-baglami-{O.dosya_adi(a)}", ["Sınıf", "Yazarlar", "Yıl", "Yayın", "DOI", "Atıf cümlesi"], satir)
    out = [f"[{a}] {k['baslik']}: {len(l)} atıf cümlesi. " + ", ".join(f"{g}: {len(z)}" for g, z in grup.items() if z), "Sınıflamayı model yaptı, cümleler Semantic Scholar'dan. Atıfların tümünü kapsamaz.", f"Liste: {f}"]
    for g in ("karşı çıkıyor", "destekliyor"):
        out += [f"\n{g}:"] + [f"- {m.get('title')} ({m.get('year')}): “{c[:300]}”" for m, c in grup[g][:12]] if grup[g] else []
    return "\n".join(out)


def eksik_yayin_oner(kimlikler: list[str] | None = None, adet: int = 15) -> str:
    """Kaynakçanızdaki yayınların ortak atıf yaptığı ama sizde bulunmayan yayınları önerir."""
    l = [(a, k) for a, k, _ in O.yayinlar(kimlikler) if k["doi"]]
    if len(l) < 2:
        raise ValueError("Öneri için DOI'si olan en az iki yayın gerekir.")
    var, say, listesiz = {k["doi"] for _, k in l} | {k.get("doi") for k in K.oku().values()}, {}, []

    def tek(x):
        try:
            return x[0], {O.doi_bul(r.get("DOI")) for r in D._cr_ham(x[1]["doi"]).get("reference") or [] if r.get("DOI")}
        except V.SunucuHatasi as e:
            print(f"{x[0]}: {e}", file=sys.stderr)
            return x[0], set()
    with ThreadPoolExecutor(4) as h:
        for a, d in h.map(tek, l):
            if not d:
                listesiz.append(a)
            for x in d - var:
                say.setdefault(x, []).append(a)
    sec = sorted((x for x in say.items() if len(x[1]) > 1), key=lambda x: -len(x[1]))[:max(1, min(40, int(adet)))]
    ek = f"\nCrossref'te kaynakçası bulunmayan yayınlar: {', '.join(listesiz)}" if listesiz else ""
    if not sec:
        return "Yayınlarınızın en az ikisinin birlikte atıf yaptığı, sizde olmayan bir yayın bulunamadı." + ek
    kay = {}
    for i in range(0, len(sec), 20):
        try:
            for m in V._cr("works", filter=",".join("doi:" + x for x, _ in sec[i:i + 20]), rows=40).get("items", []):
                kay[str(m["DOI"]).lower()] = (V.cr_kayit(m), D.geri_cekilme("", m)[0])
        except V.SunucuHatasi as e:
            print(e, file=sys.stderr)
    out = []
    for x, kim in sec:
        k, b = kay.get(x, (None, []))
        out.append(f"- {len(kim)} yayın: {K.apa(k) if k else 'https://doi.org/' + x + ' (künye alınamadı)'}" + (" | GERİ ÇEKİLMİŞ" if any(z["tur"] == "geri" for z in b) else ""))
    return f"{len(l)} yayının ortak kaynaklarından, sizde olmayanlar:\n" + "\n".join(out) + ek
