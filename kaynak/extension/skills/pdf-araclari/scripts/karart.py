"""Karartma: seçilen yazıyı ve alanı dosyadan gerçekten siler.

Karartılan sayfa baştan kurulur: görüntüsü (alan boyandıktan sonra) ve alan dışında kalan
kelimelerden oluşan görünmez metin katmanı. Eski sayfa içeriği, notları ve kaynakları dosyadan atılır.
Öteki sayfalar olduğu gibi kalır.
"""
from __future__ import annotations

import io
import re
import unicodedata

import pikepdf

from ortak import (Sayfa, ara_mi, ad_sec, baytlar, cikti_yolu, form_buda, kisa, pdf_ac, pdfium, satirlar, sayfa_sec, yatay,
                   yaz, yazi_tipi, yer_imleri, yer_imi_yaz)

KALIPLAR = {
    "tc_kimlik": r"(?<!\d)[1-9]\d{10}(?!\d)",
    "iban": r"(?<![A-Z0-9])TR\s?\d{2}(?:\s?\d{4}){5}\s?\d{2}(?!\d)",
    "telefon": r"(?<!\d)(?:(?:\+|00)?90[\s.-]?|0[\s.-]?)?\(?[2-5]\d{2}\)?[\s.-]?\d{3}[\s.-]?\d{2}[\s.-]?\d{2}(?!\d)",
    "eposta": r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}",
    "kart_no": r"(?<!\d)\d{4}(?:[\s-]?\d{4}){3}(?!\d)",
}


def sade(m: str) -> str:
    """Büyük/küçük harf, i/ı ve birleşik işaret farkını kaldırır."""
    m = unicodedata.normalize("NFKC", str(m)).replace("İ", "i").replace("I", "i").replace("ı", "i").casefold()
    return "".join(c for c in m if not unicodedata.combining(c) and c not in "\u00ad\u200b\u200c\u200d")


def _dizi(harfler):
    """Harfleri düz metne çevirir: (boşluksuz metin, harf dizinleri, o harften önce ara var mı)"""
    metin, yer, ara_var = [], [], []
    bosluk, once = True, None
    for i, h in enumerate(harfler):
        if h.ch.isspace() or h.ch == "\u00a0":
            bosluk = True
            continue
        if once is not None:
            yeni = abs(h.taban - once.taban) > 0.6 * max(h.punto, once.punto)
            if yeni and metin and metin[-1] == "-" and h.ch.isalpha():
                metin.pop(), yer.pop(), ara_var.pop()     # satır sonu tiresi
                bosluk = False
            elif yeni or (ara_mi(once, h) if yatay(h) else abs(h.x0 - once.x1) > 0.17 * h.punto):
                bosluk = True
        for c in sade(h.ch):
            metin.append(c)
            yer.append(i)
            ara_var.append(bosluk)
            bosluk = False
        once = h
    return "".join(metin), yer, ara_var


def _kutular(hs) -> list[tuple]:
    """Eşleşen harfleri satır satır kutulara toplar."""
    out, once = [], None
    for h in hs:
        k = [h.x0, max(h.y0, h.taban - 1.02 * h.punto), h.x1, min(h.y1, h.taban + 0.3 * h.punto)] if yatay(h) else [h.x0, h.y0, h.x1, h.y1]
        if out and once is not None and abs(h.taban - once.taban) < 0.5 * h.punto and h.x0 - once.x1 < 2 * h.punto and h.x0 >= once.x0:
            o = out[-1]
            out[-1] = [min(o[0], k[0]), min(o[1], k[1]), max(o[2], k[2]), max(o[3], k[3])]
        else:
            out.append(k)
        once = h
    return [(a - 0.6, b - 0.6, c + 0.6, d + 0.6) for a, b, c, d in out]


def _eslesme(harfler, terim, kelime_ici=False):
    """[(harf listesi)] ve daha uzun kelimelerin içinde kaldığı için atlananların sayısı."""
    t = "".join(sade(terim).split())
    if not t:
        return [], 0
    m, yer, ara_var = _dizi(harfler)
    bulunan, atlanan, i = [], 0, m.find(t)
    while i >= 0:
        j = i + len(t)
        sol = ara_var[i] or not (m[i - 1].isalnum() and t[0].isalnum()) if i else True
        sag = j >= len(m) or ara_var[j] or not (m[j].isalnum() and t[-1].isalnum())
        if kelime_ici or (sol and sag):
            bulunan.append([harfler[k] for k in dict.fromkeys(yer[i:j])])
        else:
            atlanan += 1
        i = m.find(t, i + 1)
    return bulunan, atlanan


def ara(harfler, terim, kelime_ici=False) -> list[list[tuple]]:
    return [_kutular(hs) for hs in _eslesme(harfler, terim, kelime_ici)[0]]


def _kalip_ara(harfler, kalip):
    m, yer, ara_var = _dizi(harfler)
    metin, harita = [], []
    for c, y, a in zip(m, yer, ara_var):
        if a and metin:
            metin.append(" ")
            harita.append(None)
        metin.append(c)
        harita.append(y)
    # sade() her şeyi küçük harfe çevirdiği için kalıp harf duyarsız aranır.
    return [[harfler[k] for k in dict.fromkeys(x for x in harita[e.start():e.end()] if x is not None)]
            for e in re.finditer(KALIPLAR[kalip], "".join(metin), re.I)]


def _kelimeler(harfler):
    out = []
    for s in satirlar(harfler):
        k, once = [], None
        for h in s.hs:
            if h.ch.isspace() or (once and ara_mi(once, h)):
                if k:
                    out.append(k)
                k = []
            if not h.ch.isspace():
                k.append(h)
                once = h
        if k:
            out.append(k)
    return out


def _deger(h, k, pay):
    """Harf, kutunun içine `pay` oranından çok giriyor mu?"""
    en, boy = max(h.x1 - h.x0, 0.1), max(h.y1 - h.y0, 0.1)
    return min(h.x1, k[2]) - max(h.x0, k[0]) > 0.1 * en and min(h.y1, k[3]) - max(h.y0, k[1]) > pay * boy


def _sayfa_kur(sf: Sayfa, kutular, alanlar, dpi: int, renk) -> bytes:
    """Karartılmış sayfayı sıfırdan, tek sayfalık PDF olarak üretir."""
    from PIL import ImageDraw
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfbase.pdfmetrics import stringWidth
    from reportlab.pdfgen.canvas import Canvas

    im, o = sf.goruntu(dpi), dpi / 72
    ciz = ImageDraw.Draw(im)
    for k in kutular + alanlar:
        ciz.rectangle([int(k[0] * o) - 1, int(k[1] * o) - 1, int(k[2] * o) + 2, int(k[3] * o) + 2], fill=renk)
    kucuk = im.resize((max(1, im.width // 4), max(1, im.height // 4)))
    if all(abs(a - b) < 6 and abs(b - c) < 6 for _, (a, b, c) in kucuk.getcolors(kucuk.width * kucuk.height)):
        im = im.convert("L")
    jpg, png = io.BytesIO(), io.BytesIO()
    im.save(jpg, "JPEG", quality=88)
    im.save(png, "PNG")
    b, yt = io.BytesIO(), yazi_tipi()
    c = Canvas(b, pagesize=(sf.en, sf.boy), pageCompression=1)
    c.drawImage(ImageReader(png if png.tell() < jpg.tell() * 1.3 else jpg), 0, 0, sf.en, sf.boy)
    t = c.beginText()
    t.setTextRenderMode(3)
    for k in _kelimeler(sf.harfler()):
        if any(_deger(h, a, 0.1) for h in k for a in alanlar) or any(_deger(h, a, 0.35) for h in k for a in kutular):
            continue
        m = "".join(h.ch for h in k)
        g = stringWidth(m, yt, k[0].punto)
        if g <= 0:
            continue
        t.setFont(yt, k[0].punto)
        t.setHorizScale(max(10, min(400, 100 * (k[-1].x1 - k[0].x0) / g)))
        t.setTextOrigin(k[0].x0, sf.boy - k[0].taban)
        t.textOut(m + " ")
    c.drawText(t)
    c.showPage()
    c.save()
    return b.getvalue()


def _yazilar(o, gorulen, derin=0):
    if derin > 60:
        return
    if isinstance(o, pikepdf.String):
        yield str(o)
    elif isinstance(o, pikepdf.Array):
        for x in o:
            yield from _yazilar(x, gorulen, derin + 1)
    elif isinstance(o, (pikepdf.Dictionary, pikepdf.Stream)):
        if o.is_indirect:
            if o.objgen in gorulen:
                return
            gorulen.add(o.objgen)
        for k in o.keys():
            yield from _yazilar(o[k], gorulen, derin + 1)


def _duz_kopya(pdf):
    """Form değerleri ve notlar da görünüp aranabilsin diye sayfaya işlenmiş kopya."""
    k = pikepdf.open(io.BytesIO(baytlar(pdf)))
    try:
        if "/AcroForm" in k.Root and k.Root.AcroForm.get("/NeedAppearances"):
            k.generate_appearance_streams()
        k.flatten_annotations("screen")
    except Exception as e:  # noqa: BLE001
        print(f"(form ve notlar işlenemedi: {e})")
    return pdfium(k)


def pdf_karart(dosya: str, metinler: list = None, kaliplar: list = None, alanlar: list = None, tum_sayfa: str = "", sayfalar: str = "",
               kelime_ici: bool = False, onizle: bool = False, renk: str = "siyah", dpi: int = 200, dosya_adi: str = "", parola: str = "") -> str:
    """Yazıyı veya alanı PDF'ten kalıcı olarak siler."""
    metinler = [metinler] if isinstance(metinler, str) else [m for m in metinler or [] if str(m).strip()]
    kaliplar = [kaliplar] if isinstance(kaliplar, str) else list(kaliplar or [])
    for m in metinler:
        if not "".join(sade(m).split()):
            raise ValueError(f'"{m}" aranacak bir yazı değil.')
    if kotu := [k for k in kaliplar if k not in KALIPLAR]:
        raise ValueError(f"Bilinmeyen kalıp: {', '.join(kotu)}. Olanlar: {', '.join(KALIPLAR)}")
    if not (metinler or kaliplar or alanlar or tum_sayfa):
        raise ValueError("Karartılacak metin, kalıp, alan veya sayfa verin.")
    p = pdf_ac(dosya, parola)
    n, belge = len(p.pages), _duz_kopya(p)
    if len(belge) != n:
        raise RuntimeError("Belge okunamadı; pdf_onar aracını deneyin.")
    aranan, dpi = sayfa_sec(sayfalar, n), max(100, min(400, int(dpi)))
    boya = {"siyah": (0, 0, 0), "beyaz": (255, 255, 255), "gri": (128, 128, 128)}.get(renk, (0, 0, 0))

    ist = {}          # sayfa -> ([yazı kutuları], [alanlar])
    say = {**{m: [] for m in metinler}, **{k: [] for k in kaliplar}}
    kacan, metinsiz, gorselli, kelime_parcasi = {}, [], [], {}
    gizli = {"".join(sade(m).split()) for m in metinler}

    def al(i):
        return ist.setdefault(i, ([], []))

    for i in range(n) if (metinler or kaliplar) else []:
        sf = Sayfa(belge, i)
        hs = sf.harfler()
        sirali = [h for s in satirlar(hs) for h in s.hs]
        if i in aranan:
            if sum(not h.ch.isspace() for h in hs) < 3:
                metinsiz.append(i)
            elif _gorsel_orani(sf) > 0.08:
                gorselli.append(i)
        for m in metinler:
            bir, at1 = _eslesme(hs, m, kelime_ici)
            iki, _ = _eslesme(sirali, m, kelime_ici)     # çizim sırası karışık belgeler için
            gor, tum = set(), []
            for g in bir + iki:
                if any(id(h) not in gor for h in g):
                    gor.update(id(h) for h in g)
                    tum.append(g)
            if at1 and i in aranan:
                kelime_parcasi[m] = kelime_parcasi.get(m, 0) + at1
            if not tum:
                continue
            if i not in aranan:
                kacan.setdefault(m, []).append(i)
                continue
            say[m] += [i] * len(tum)
            for g in tum:
                al(i)[0].extend(_kutular(g))
        for k in kaliplar:
            gor = set()
            for g in _kalip_ara(hs, k) + _kalip_ara(sirali, k):
                if all(id(h) in gor for h in g):
                    continue
                gor.update(id(h) for h in g)
                if i not in aranan:
                    kacan.setdefault(k, []).append(i)
                    continue
                say[k].append(i)
                gizli.add("".join(sade(h.ch) for h in g))
                al(i)[0].extend(_kutular(g))
        sf.s.close()
    for a in alanlar or []:
        no = str(a.get("sayfa", "")).strip() or sayfalar
        x, y, g, b = (float(a.get(k, 0)) for k in ("x", "y", "genislik", "yukseklik"))
        if g <= 0 or b <= 0 or min(x, y) < 0 or x >= 100 or y >= 100:
            raise ValueError("Alan ölçüleri sayfanın yüzdesidir: x ve y sol üst köşe (0-100), genislik ve yukseklik 0'dan büyük.")
        for i in sayfa_sec(no, n):
            en, boy = belge[i].get_size()
            al(i)[1].append((en * x / 100, boy * y / 100, en * min(100, x + g) / 100, boy * min(100, y + b) / 100))
    for i in sayfa_sec(tum_sayfa, n) if str(tum_sayfa).strip() else []:
        en, boy = belge[i].get_size()
        al(i)[1].append((0, 0, en, boy))

    ozet = [f"- {'\"' + m + '\"' if m in metinler else m}: {len(v)} yer" + (f" (s. {kisa(v)})" if v else "") for m, v in say.items()]
    uyari = []
    if metinsiz:
        uyari.append(f"DİKKAT: s. {kisa(metinsiz)} taranmış veya boş. Buradaki yazı ARANAMADI ve karartılmadı. Alan vererek karartın.")
    if gorselli:
        uyari.append(f"DİKKAT: s. {kisa(gorselli)} görsel içeriyor. Görselin içindeki yazı aranamaz; gözle denetleyin.")
    for m, k in kelime_parcasi.items():
        uyari.append(f'"{m}" ayrıca {k} yerde daha uzun bir kelimenin içinde geçiyor ve karartılmadı (kelime_ici=true hepsini kapsar).')
    if not ist:
        return "Karartılacak bir şey bulunamadı; dosya oluşturulmadı.\n" + "\n".join(ozet + uyari)
    if onizle:
        return _onizle(belge, ist, dosya, dosya_adi) + "\n" + "\n".join(ozet + uyari)

    # Alanların altında kalan yazıyı, başka yerde kalıp kalmadığını denetlemek için topla
    parcalar, dik = [], []
    for sira, i in enumerate(sorted(ist)):
        sf = Sayfa(belge, i)
        kt, al_ = ist[i]
        for s in satirlar([h for h in sf.harfler() if any(_deger(h, a, 0.3) for a in al_)]):
            if len(t := "".join(sade(s.metin()).split())) >= 6:
                gizli.add(t)
        if any(not yatay(h) and not h.ch.isspace() for h in sf.harfler()):
            dik.append(i)
        parcalar.append((i, _sayfa_kur(sf, kt, al_, dpi, boya)))
        sf.s.close()
        if sira % 20 == 19:
            print(f"{sira + 1}/{len(ist)} sayfa karartıldı")

    imler = yer_imleri(p)
    nesneler = {i: p.pages[i].obj for i in ist}
    form_buda(p, list(nesneler.values()))
    ekler = list(p.attachments.keys())
    for i, veri in parcalar:
        s = nesneler[i]
        p.pages.extend(pikepdf.open(io.BytesIO(veri)).pages)
        y = p.pages[-1].obj
        for k in list(s.keys()):
            if k not in ("/Type", "/Parent"):
                del s[k]
        s.MediaBox, s.Contents, s.Resources = y.MediaBox, y.Contents, y.Resources
        del p.pages[-1]
    for k in ("/Metadata", "/StructTreeRoot", "/MarkInfo", "/Threads", "/PieceInfo", "/AF", "/OpenAction", "/AA", "/SpiderInfo"):
        if k in p.Root:
            del p.Root[k]
    if "/Names" in p.Root:
        for k in ("/EmbeddedFiles", "/JavaScript"):
            if k in p.Root.Names:
                del p.Root.Names[k]
    if "/Info" in p.trailer:
        del p.trailer["/Info"]
    if imler:
        temiz = lambda b: "".join(sade(b).split())
        yer_imi_yaz(p, [("[karartıldı]" if any(g in temiz(b) or (len(temiz(b)) >= 4 and temiz(b) in g) for g in gizli) else b, s, d)
                        for b, s, d in imler])
    veri = baytlar(p)
    kalan = _denetle(veri, sorted(ist), ist, gizli, n)
    hedef = cikti_yolu(ad_sec(dosya_adi, dosya, "karartilmis"), "pdf")
    yaz(hedef, veri)
    if kacan:
        uyari.append("DİKKAT: Seçilen sayfaların dışında da geçiyor ve orada duruyor: " + "; ".join(f"{m} (s. {kisa(v)})" for m, v in kacan.items()))
    if kalan:
        uyari.append(f"DİKKAT: Karartılan yazının aynısı şu yerlerde hâlâ var: {kalan}")
    if dik:
        uyari.append(f"s. {kisa(dik)} üzerindeki yan veya dik yazı görünür ama artık seçilemez.")
    if ekler:
        uyari.append(f"Gizli bilgi taşıyabileceği için {len(ekler)} ekli dosya çıkarıldı.")
    return "\n".join(x for x in (f"Karartıldı: {hedef}\nSayfalar: {kisa(ist)}\n" + "\n".join(ozet) +
            "\nDenetlendi: karartılan yerlerdeki yazı yeni dosyada yok. Bu sayfalar görüntü üstüne seçilebilir metinle yeniden kuruldu; "
            "sayfadaki bağlantı ve form alanları kalktı. Yazar, başlık gibi belge bilgileri de silindi.\n" + "\n".join(uyari) +
            "\nPaylaşmadan önce yeni dosyayı gözle denetleyin. Özgün dosyada bilgiler duruyor.").split("\n") if x)


def _gorsel_orani(sf) -> float:
    import pypdfium2.raw as r

    top = 0.0
    for o in sf.s.get_objects(filter=[r.FPDF_PAGEOBJ_IMAGE], max_depth=3):
        try:
            l, b, rr, t = o.get_bounds()
            top += abs((rr - l) * (t - b))
        except Exception:  # noqa: BLE001
            pass
    return top / max(1, sf.en * sf.boy)


def _onizle(belge, ist, dosya, dosya_adi):
    from PIL import Image, ImageDraw

    out = []
    for i in sorted(ist)[:10]:
        sf = Sayfa(belge, i)
        im = sf.goruntu(100).convert("RGBA")
        kat = Image.new("RGBA", im.size)
        c, o = ImageDraw.Draw(kat), 100 / 72
        for k in ist[i][0] + ist[i][1]:
            c.rectangle([v * o for v in k], fill=(220, 30, 30, 110), outline=(180, 0, 0, 255))
        y = cikti_yolu(f"{ad_sec(dosya_adi, dosya, 'karartma-onizleme')}-s{i + 1}", "png")
        Image.alpha_composite(im, kat).convert("RGB").save(y)
        out.append(str(y))
    return "ÖNİZLEME (PDF henüz karartılmadı). Kırmızı yerler silinecek:\n" + "\n".join(out)


def _denetle(veri: bytes, sayfalar, ist, gizli, n) -> str:
    """Yazılacak dosyayı yeniden açıp karartılan yerde metin kalmadığını sınar. Kaldıysa dosya yazılmaz."""
    p = pikepdf.open(io.BytesIO(veri))
    belge = _duz_kopya(p)
    if len(belge) != n:
        raise RuntimeError("Karartılan dosya doğrulanamadı; kayıt yapılmadı.")
    for i in sayfalar:
        for h in Sayfa(belge, i).harfler():
            orta = ((h.x0 + h.x1) / 2, h.taban - h.punto * 0.3)
            if not h.ch.isspace() and any(k[0] < orta[0] < k[2] and k[1] < orta[1] < k[3] for k in ist[i][0] + ist[i][1]):
                raise RuntimeError(f"{i + 1}. sayfada karartılan yerde metin kaldı; dosya yazılmadı.")
    uzun = [g for g in gizli if len(g) >= 3]
    yer = []
    for i in range(n):
        m = _dizi(Sayfa(belge, i).harfler())[0]
        if any(g in m for g in uzun):
            yer.append(i)
    out = [f"s. {kisa(yer)}"] if yer else []
    gor = set()
    if any(g in "".join(sade(y).split()) for o in [p.trailer] for y in _yazilar(o, gor) for g in uzun):
        out.append("form alanı, not, bağlantı veya yer imi")
    return "; ".join(out)
