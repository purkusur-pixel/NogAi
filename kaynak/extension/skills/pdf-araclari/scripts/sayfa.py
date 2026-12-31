"""Sayfa işlemleri: bilgi, birleştirme, bölme, çıkarma, silme, sıralama, döndürme, kırpma, küçültme, parola, onarma."""
from __future__ import annotations

import io
import re
from pathlib import Path

import pikepdf

from ortak import (MM, ad_sec, araliklar, baytlar, boyut, girdi_yolu, kaydet, kisa, parola_sec, pdf_ac, pdfium, sayfa_birak,
                   sayfa_sec, yaz, yeni_klasor, yer_imi_yaz, yer_imleri, cikti_yolu)


def _imza_var(pdf) -> bool:
    return "/AcroForm" in pdf.Root and any(
        isinstance(o, pikepdf.Dictionary) and o.get("/Type") == "/Sig" and "/ByteRange" in o for o in pdf.objects)


def _notlar(pdf) -> str:
    n = []
    if pdf.is_encrypted:
        n.append("Çıktı parolasızdır; gerekiyorsa pdf_sifrele ile yeniden koruyun.")
    if _imza_var(pdf):
        n.append("Belgedeki elektronik imza yeni kopyada geçerliliğini yitirir; özgün dosyayı saklayın.")
    return ("\n" + "\n".join(n)) if n else ""


def pdf_bilgi(dosya: str, parola: str = "") -> str:
    """PDF'in sayfa sayısını, boyutunu, metin durumunu, form, yer imi ve koruma bilgisini verir."""
    pdf = pdf_ac(dosya, parola, "oku")
    d, n = pdfium(pdf), len(pdf.pages)
    olculer, metinsiz = {}, []
    for i in range(n):
        s = d[i]
        en, boy = s.get_size()
        olculer.setdefault(f"{en / MM:.0f}×{boy / MM:.0f} mm", []).append(i)
        tp = s.get_textpage()
        if len(tp.get_text_range(0, min(tp.count_chars(), 400)).strip()) < 3:
            metinsiz.append(i)
        tp.close()
        s.close()
    out = [f"{girdi_yolu(dosya).name}: {n} sayfa, {boyut(girdi_yolu(dosya).stat().st_size)}",
           "Sayfa boyutu: " + "; ".join(f"{k}" + (f" (s. {kisa(v)})" if len(olculer) > 1 else "") for k, v in list(olculer.items())[:8])]
    if metinsiz:
        out.append(f"Metin katmanı olmayan sayfalar (taranmış veya boş): {kisa(metinsiz)}")
    if pdf.is_encrypted:
        kapali = [a for a, v in zip(pdf.allow._fields, pdf.allow) if not v]
        out.append("Şifreli" + (f"; kısıtlı izinler: {', '.join(kapali)}" if kapali else ""))
    if "/AcroForm" in pdf.Root:
        out.append("Form alanları var" + ("; elektronik imzalı" if _imza_var(pdf) else ""))
    if len(pdf.attachments):
        out.append("Ekli dosyalar: " + ", ".join(list(pdf.attachments.keys())[:10]))
    if im := yer_imleri(pdf):
        out.append("Yer imleri:\n" + "\n".join(f"{'  ' * dz}- {b} (s. {s + 1 if s >= 0 else '?'})" for b, s, dz in im[:40]))
    return "\n".join(out)


def pdf_sayfa_birlestir(kaynaklar: list, dosya_adi: str = "birlesik", parola: str = "") -> str:
    """PDF'leri veya onların seçilen sayfalarını sırayla birleştirir."""
    if not kaynaklar:
        raise ValueError("Birleştirilecek dosya verilmedi.")
    yeni, imler, ozet, notlar = pikepdf.new(), [], [], set()
    for k in kaynaklar:
        k = {"dosya": k} if isinstance(k, str) else k
        p = pdf_ac(k["dosya"], k.get("parola") or parola)
        notlar.add(_notlar(p).strip())
        n = len(p.pages)
        secim = [i for g in araliklar(k["sayfalar"], n) for i in g] if k.get("sayfalar") else list(range(n))
        secim = list(dict.fromkeys(secim))
        im = yer_imleri(p)
        sayfa_birak(p, secim)
        bas = len(yeni.pages)
        yeni.pages.extend(p.pages)
        if p.acroform.exists:
            for i, eski in enumerate(p.pages):
                yeni.acroform.fix_copied_annotations(yeni.pages[bas + i], eski, p.acroform)
        yer = {e: bas + j for j, e in enumerate(secim)}
        ad = Path(str(k["dosya"])).stem
        imler += [(ad, bas, 0)] + [(b, yer.get(s, -1), dz + 1) for b, s, dz in im]
        ozet.append(f"{Path(str(k['dosya'])).name}: s. {', '.join(str(i + 1) for i in secim) if secim != sorted(secim) else kisa(secim)}")
    yer_imi_yaz(yeni, imler)
    hedef = kaydet(yeni, dosya_adi or "birlesik")
    return "\n".join([f"Birleştirildi: {hedef} ({len(yeni.pages)} sayfa)", *ozet, *sorted(x for x in notlar if x)])


def pdf_bol(dosya: str, yontem: str = "her_sayfa", sayfalar: str = "", adet: int = 1, parola: str = "") -> str:
    """PDF'i ayrı dosyalara böler."""
    p = pdf_ac(dosya, parola)
    n, kok = len(p.pages), Path(str(dosya)).stem
    if sayfalar:
        yontem = "aralik"
    if yontem == "aralik":
        gruplar = [(kisa(g).replace(" ", ""), g) for g in araliklar(sayfalar, n)]
        if not gruplar:
            raise ValueError("Sayfa aralığı verin. Örnek: 1-3, 4-6, 7-")
    elif yontem == "yer_imi":
        bas = {}
        for b, s, dz in yer_imleri(p):
            if dz == 0 and s >= 0:
                bas.setdefault(s, b)
        if not bas:
            raise ValueError("Belgede sayfaya bağlı üst düzey yer imi yok. Sayfa aralığıyla bölün.")
        ilk = sorted(bas)
        if ilk[0] > 0:
            bas[0] = "Giriş"
            ilk = [0] + ilk
        gruplar = [(bas[a][:60], list(range(a, b))) for a, b in zip(ilk, ilk[1:] + [n])]
    else:
        k = max(1, int(adet)) if yontem == "her_n" else 1
        gruplar = [(kisa(range(a, min(a + k, n))), list(range(a, min(a + k, n)))) for a in range(0, n, k)]
    if len(gruplar) > 1000:
        raise ValueError(f"{len(gruplar)} dosya çıkacak. Daha büyük parçalara bölün.")
    veri, klasor, h = baytlar(p), yeni_klasor(f"{kok}-parcalar"), len(str(len(gruplar)))
    for i, (ad, g) in enumerate(gruplar, 1):
        q = pikepdf.open(io.BytesIO(veri))
        sayfa_birak(q, g)
        ad = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", ad).strip(" .")
        yaz(klasor / f"{i:0{h}d}-{'s' if yontem != 'yer_imi' else ''}{ad}.pdf", baytlar(q))
        if i % 25 == 0:
            print(f"{i}/{len(gruplar)} parça yazıldı")
    liste = "\n".join(f"{i}. s. {kisa(g)}" + (f": {ad}" if yontem == "yer_imi" else "") for i, (ad, g) in enumerate(gruplar[:30], 1))
    return f"{len(gruplar)} dosya oluşturuldu: {klasor}\n{liste}{_notlar(p)}"


def pdf_sayfa_duzenle(dosya: str, islem: str, sayfalar: str = "", derece: int = 90, ust: float = 0, alt: float = 0,
                      sol: float = 0, sag: float = 0, dosya_adi: str = "", parola: str = "") -> str:
    """Sayfa çıkarır, siler, sıralar, döndürür veya kırpar."""
    p = pdf_ac(dosya, parola)
    n = len(p.pages)
    if islem in ("cikar", "sil", "sirala") and not str(sayfalar).strip():
        raise ValueError("Sayfaları yazın. Örnek: 1-3, 5, 8-")
    ek = ""
    if islem == "cikar":
        kalan = list(dict.fromkeys(i for g in araliklar(sayfalar, n) for i in g))
        sayfa_birak(p, kalan)
        ek = f"Yeni dosyada {len(kalan)} sayfa var: " + ", ".join(str(i + 1) for i in kalan[:60])
    elif islem == "sil":
        giden = set(sayfa_sec(sayfalar, n))
        kalan = [i for i in range(n) if i not in giden]
        if not kalan:
            raise ValueError("Bütün sayfalar silinemez.")
        sayfa_birak(p, kalan)
        ek = f"Silinen: {kisa(giden)}. Kalan {len(kalan)} sayfa. Silinen sayfaların içeriği dosyada kalmaz."
    elif islem == "sirala":
        sira = list(dict.fromkeys(i for g in araliklar(sayfalar, n) for i in g))
        eksik = [i for i in range(n) if i not in set(sira)]
        sayfa_birak(p, sira + eksik)
        ek = "Yeni sıra: " + ", ".join(str(i + 1) for i in (sira + eksik)[:80])
        if eksik:
            ek += f"\nListede olmayan {kisa(eksik)} sona eklendi."
    elif islem == "dondur":
        if int(derece) % 90:
            raise ValueError("Derece 90, 180, 270 veya -90 olmalı.")
        secim = sayfa_sec(sayfalar, n)
        for i in secim:
            p.pages[i].rotate(int(derece) % 360, relative=True)
        ek = f"{kisa(secim)} saat yönünde {int(derece) % 360}° döndürüldü."
    elif islem == "kirp":
        if not any((ust, alt, sol, sag)) or min(ust, alt, sol, sag) < 0:
            raise ValueError("En az bir kenardan kaç mm kesileceğini yazın.")
        secim = sayfa_sec(sayfalar, n)
        for i in secim:
            s = p.pages[i]
            x0, y0, x1, y1 = (float(v) for v in s.cropbox)
            # Kenarlar görünen sayfaya göredir; döndürülmüş sayfada kutunun başka kenarına denk gelir.
            k = [sol, alt, sag, ust]
            t = (int(s.rotation or 0) // 90) % 4
            k = [k[(j - t) % 4] for j in range(4)]
            yeni = [min(x0, x1) + k[0] * MM, min(y0, y1) + k[1] * MM, max(x0, x1) - k[2] * MM, max(y0, y1) - k[3] * MM]
            if yeni[2] - yeni[0] < 20 or yeni[3] - yeni[1] < 20:
                raise ValueError(f"{i + 1}. sayfada geriye sayfa kalmıyor; daha az kırpın.")
            s.cropbox = yeni
        ek = f"{kisa(secim)} kırpıldı. Kesilen kenar gizlenir ama dosyadan silinmez; gizli bilgi için pdf_karart kullanın."
    else:
        raise ValueError("islem: cikar, sil, sirala, dondur veya kirp olmalı.")
    hedef = kaydet(p, ad_sec(dosya_adi, dosya, {"cikar": "secilen", "sil": "eksiltilmis", "sirala": "sirali", "dondur": "donmus", "kirp": "kirpilmis"}[islem]))
    return f"Kaydedildi: {hedef}\n{ek}{_notlar(p)}"


# ---------- küçültme ----------

def _gorsel_kucult(o, en_cok: int, kalite: int) -> int:
    """Tek bir görseli yeniden örnekler; kazanılan baytı döndürür. Emin olunmayan türlere dokunmaz."""
    from PIL import Image
    from pikepdf import Name, PdfImage

    eski = len(o.read_raw_bytes())
    if eski < 12_000 or o.get("/ImageMask") or "/Decode" in o or "/Mask" in o or int(o.get("/BitsPerComponent", 8)) != 8:
        return 0
    if "/SMaskInData" in o or ("/SMask" in o and "/Matte" in o.SMask):
        return 0
    filtre = o.get("/Filter")
    filtre = [str(x) for x in filtre] if isinstance(filtre, pikepdf.Array) else [str(filtre)]
    if any(f in ("/JPXDecode", "/JBIG2Decode", "/CCITTFaxDecode") for f in filtre):
        return 0
    im = PdfImage(o).as_pil_image()
    if im.mode not in ("RGB", "L", "P"):
        return 0
    if im.mode == "P":
        im = im.convert("RGB")
    oran = min(1.0, en_cok / max(im.size))
    if oran == 1.0 and "/DCTDecode" not in filtre and len(im.getcolors(256) or []) > 0:
        return 0        # az renkli çizim: JPEG bozar, kazandırmaz
    if oran < 1:
        im = im.resize((max(1, round(im.width * oran)), max(1, round(im.height * oran))), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=kalite, optimize=True, progressive=True)
    if b.tell() > eski * 0.9:
        return 0
    o.write(b.getvalue(), filter=Name.DCTDecode)
    o.Width, o.Height, o.BitsPerComponent = im.width, im.height, 8
    o.ColorSpace = Name.DeviceGray if im.mode == "L" else Name.DeviceRGB
    return eski - b.tell()


def pdf_kucult(dosya: str, duzey: str = "dengeli", dosya_adi: str = "", parola: str = "") -> str:
    """Dosyayı görselleri küçülterek ve yapıyı sıkıştırarak küçültür; metin seçilebilir kalır."""
    dpi, kalite = {"hafif": (220, 85), "dengeli": (150, 75), "guclu": (100, 60)}.get(duzey, (150, 75))
    p = pdf_ac(dosya, parola)
    once = girdi_yolu(dosya).stat().st_size
    uzun = max((max(float(s.mediabox[2]) - float(s.mediabox[0]), float(s.mediabox[3]) - float(s.mediabox[1])) for s in p.pages), default=842)
    en_cok, kazanc, say, atla = round(min(uzun, 1700) / 72 * dpi), 0, 0, 0
    for o in list(p.objects):
        if isinstance(o, pikepdf.Stream) and o.get("/Subtype") == "/Image" and "/Width" in o:
            try:
                k = _gorsel_kucult(o, en_cok, kalite)
                kazanc += k
                say += k > 0
            except Exception:  # noqa: BLE001 - okunamayan görsel olduğu gibi kalır
                atla += 1
    p.remove_unreferenced_resources()
    veri = baytlar(p, compress_streams=True, recompress_flate=True)
    d, asil = pdfium(pikepdf.open(io.BytesIO(veri))), len(p.pages)
    if len(d) != asil:
        raise RuntimeError("Küçültülen dosya doğrulanamadı; kayıt yapılmadı.")
    if len(veri) > once * 0.97:
        return (f"Dosya zaten sıkı ({boyut(once)}); bu yöntemle anlamlı küçülmüyor, yeni dosya oluşturulmadı."
                + ("" if duzey == "guclu" else " duzey=guclu denenebilir."))
    hedef = cikti_yolu(ad_sec(dosya_adi, dosya, "kucuk"), "pdf")
    yaz(hedef, veri)
    return (f"Kaydedildi: {hedef}\n{boyut(once)} → {boyut(len(veri))} (%{100 - 100 * len(veri) / once:.0f} küçüldü). "
            f"{say} görsel yeniden sıkıştırıldı. Metin seçilebilir kaldı.{_notlar(p)}")


# ---------- parola ----------

def pdf_sifrele(dosya: str, yeni_parola: str = "", sahip_parolasi: str = "", yazdirma: bool = True, kopyalama: bool = True,
                degistirme: bool = True, dosya_adi: str = "", parola: str = "") -> str:
    """PDF'e açılış parolası koyar (AES-256); metin seçilebilir kalır."""
    p = pdf_ac(dosya, parola)
    yeni_parola = parola_sec(yeni_parola)
    if not yeni_parola:
        raise ValueError("Parola yok. Kullanıcı parolayı yazsın veya skill ayarındaki PDF parolası alanına girsin.")
    kisitli = not (yazdirma and kopyalama and degistirme)
    if kisitli and (not sahip_parolasi or sahip_parolasi == yeni_parola):
        raise ValueError("Yazdırma, kopyalama veya değiştirme kısıtı için açılış parolasından farklı bir sahip_parolasi gerekiyor.")
    izin = pikepdf.Permissions(print_lowres=yazdirma, print_highres=yazdirma, extract=kopyalama, accessibility=True,
                               modify_annotation=degistirme, modify_assembly=degistirme, modify_form=degistirme, modify_other=degistirme)
    hedef = cikti_yolu(ad_sec(dosya_adi, dosya, "korumali"), "pdf")
    veri = baytlar(p, encryption=pikepdf.Encryption(user=yeni_parola, owner=sahip_parolasi or yeni_parola, R=6, allow=izin))
    try:
        pikepdf.open(io.BytesIO(veri))
        raise RuntimeError("Koruma doğrulanamadı; dosya yazılmadı.")
    except pikepdf.PasswordError:
        pikepdf.open(io.BytesIO(veri), password=yeni_parola)
    yaz(hedef, veri)
    return (f"Parola kondu (AES-256): {hedef}\nParolayı unutursanız dosya açılamaz. Özgün parolasız dosya yerinde duruyor."
            + ("\nParola 8 karakterden kısa, kolay kırılabilir." if len(yeni_parola) < 8 else "")
            + ("\nİzin kısıtları parolayı bilen kişiyi teknik olarak durdurmaz; bazı programlar uymaz." if kisitli else ""))


def pdf_parola_kaldir(dosya: str, parola: str = "", dosya_adi: str = "") -> str:
    """Kullanıcının verdiği parolayla açıp parolasız kopya kaydeder."""
    p = pdf_ac(dosya, parola)
    if not p.is_encrypted:
        return "Bu dosyada parola veya kısıtlama yok; yeni dosya oluşturulmadı."
    if not parola_sec(parola):
        raise ValueError("Parolayı kullanıcıdan isteyin. Parola tahmin edilmez.")
    return f"Parolasız kopya: {kaydet(p, ad_sec(dosya_adi, dosya, 'parolasiz'))}"


def pdf_onar(dosya: str, dosya_adi: str = "", parola: str = "") -> str:
    """Bozuk veya hatalı kaydedilmiş PDF'i yeniden yazar."""
    yol = girdi_yolu(dosya)
    veri, parola, not_ = yol.read_bytes(), parola_sec(parola), ""
    try:
        p = pikepdf.open(io.BytesIO(veri), password=parola, attempt_recovery=True)
        n = len(p.pages)
    except pikepdf.PasswordError:
        raise ValueError("Dosya parolalı veya parola yanlış.") from None
    except Exception:  # noqa: BLE001 - ikinci yol
        import pypdfium2
        try:
            d = pypdfium2.PdfDocument(veri, password=parola or None)
            b = io.BytesIO()
            d.save(b)
            p = pikepdf.open(io.BytesIO(b.getvalue()))
            n = len(p.pages)
            not_ = "\nİkinci yöntemle kurtarıldı."
        except Exception:  # noqa: BLE001
            raise ValueError("Dosya kurtarılamadı: içinde okunabilir sayfa yapısı yok.") from None
    if p.is_encrypted and not p.owner_password_matched and not all(p.allow):
        raise ValueError("Belge sahibi tarafından kısıtlanmış; sahip parolası gerekiyor.")
    if not n:
        raise ValueError("Dosya kurtarılamadı: hiç sayfa bulunamadı.")
    uyari = len(p.get_warnings())
    d, bozuk = pdfium(p), []
    for i in range(n):
        try:
            d[i].render(scale=0.2)
        except Exception:  # noqa: BLE001
            bozuk.append(i)
    hedef = kaydet(p, ad_sec(dosya_adi, dosya, "onarilmis"))
    return (f"Yeniden yazıldı: {hedef}\n{n} sayfa, {uyari} yapı hatası bulundu.{not_}"
            + (f"\nŞu sayfalar açılamıyor: {kisa(bozuk)}" if bozuk else "\nBütün sayfalar açılıyor. Eksik sayfa olup olmadığını özgün belgeyle karşılaştırın."))
