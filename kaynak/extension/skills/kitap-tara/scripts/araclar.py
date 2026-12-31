"""Kitap tarama, çeviri ve sesli okuma araçları."""
from __future__ import annotations

import re
import time
from pathlib import Path

import evren_yerel as yerel
from evren_sdk import ayar, calisma_klasoru, cikti_yolu, girdi_yolu

import arama
import belge
import ceviri
import ciktilar
import ortak as o
import ses as sesli
import yaziokuma

ONAYSIZ = 250_000     # bu karakter sayısını geçen çeviri önce tahmin gösterir
SOR = ("Kullanıcıya bu miktarı söyleyip sorun: bir kez izin, her zaman izin veya vazgeç. İzin verirse aynı çağrıyı "
       "ucretli_onay=\"bir_kez\" ya da \"her_zaman\" ile yineleyin.")


def _hedef(ad: str) -> tuple[str, str]:
    ad = str(ad or ayar("HEDEF_DIL", "Türkçe")).strip()
    kod = o.dil_kodu(ad)
    return o.DILLER.get(kod, ad), kod


def _kirp(t: str, n: int) -> str:
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + " …"


def _ozet_satiri() -> str:
    return f"Kullanım: ücretli model isteği {o.sayac['istek']}, önbellekten {o.sayac['onbellek']}."


def _tek(yol: str) -> Path:
    p = girdi_yolu(yol)
    if p.suffix.lower() not in belge.UZANTILAR:
        raise ValueError(f"{p.suffix or 'Bu'} biçimi desteklenmiyor. Desteklenenler: {', '.join(sorted(belge.UZANTILAR))}")
    return p


def _ocr_notu(sayfa: int) -> str:
    return (f"ONAY GEREKLİ: {sayfa} taranmış sayfa okunmadı. Ücretsiz {yerel.OCR_ADI} kullanılamadı veya Evren istendi; Evren OCR ile okunursa en çok {sayfa} sayfa "
            f"ücretli gönderilir. {SOR}")


def _ses_onayi(motor: str, harf: int, onay: str) -> str:
    """Ücretli ses için onay yoksa kullanıcıya sorulacak metni döndürür."""
    if motor != "evren" or not harf or o.ucretli_izin("ses", onay):
        return ""
    return (f"SESLENDİRME BAŞLAMADI, ONAY GEREKLİ: Bu dilde ücretsiz yerel ses yok veya Evren istendi. Evren sesiyle yaklaşık {harf} karakter "
            f"({max(1, round(harf / 900))} dakika) ücretli gönderilir. {SOR} Ücretsiz seçenek: {yerel.SES_TARIF}.")


def _saat(sn: float) -> str:
    return f"{int(sn // 60)}:{int(sn % 60):02d}"


def kitap_tara(kaynaklar: list, konu: str, terimler: list = None, en_fazla: int = 15, ocr: str = "", ucretli_onay: str = "") -> str:
    """Kitaplarda konuyu arar, gerçek sayfa numarası ve birebir alıntıyla döndürür."""
    bas = time.time()
    if not str(konu).strip():
        raise ValueError("Aranacak konu boş.")
    yollar, uyari = belge.kaynaklari_bul(kaynaklar, girdi_yolu)
    if not yollar:
        raise FileNotFoundError("Okunabilir kitap bulunamadı. " + " ".join(uyari))
    kitaplar, izin = [], o.ucretli_izin("ocr", ucretli_onay)
    for i, y in enumerate(yollar, 1):
        print(f"[{i}/{len(yollar)}] {y.name} okunuyor")
        try:
            k = belge.oku(y, ocr or ayar("OCR", "otomatik"), bas + 2700, izin=izin)
        except Exception as e:  # noqa: BLE001 - bir kitap açılmazsa diğerleri taranır
            uyari.append(f"{y.name}: {e}")
            continue
        if any(k["ozet"] == x["ozet"] for x in kitaplar):
            uyari.append(f"{y.name}: başka bir dosyanın aynısı, bir kez tarandı.")
            continue
        kitaplar.append(k)
        if k["onay"]:
            uyari.append(f"{y.name}: {k['onay']} taranmış sayfa okunmadı, sonuçlar bu sayfaları kapsamıyor.")
        elif k["okunmayan"]:
            uyari.append(
                f"{y.name}: {len(k['okunmayan'])} taranmış sayfa OKUNMADI, sonuçlar bu sayfaları kapsamıyor. "
                "Aynı çağrıyı yineleyin, okunanlar saklandı. Yinelenirse kitap_durum ile OCR seçeneklerine bakın.")
    if not kitaplar:
        raise ValueError("Hiçbir kitap okunamadı. " + " ".join(uyari))
    par = arama.parcalar(kitaplar)
    ter = [str(t) for t in terimler or [] if str(t).strip()]
    if not ter:
        try:
            ter = arama.terim_uret(konu, sorted({k["dil"] for k in kitaplar if k["dil"]}))
        except Exception as e:  # noqa: BLE001
            uyari.append(f"Eş anlamlı ve çeviri terimleri üretilemedi, yalnızca konu sözcükleri arandı: {str(e)[:200]}")
    aday = arama.ara(par, kitaplar, konu, ter, 120)
    elendi = bool(aday) and arama.ele(konu, aday, kitaplar)
    if elendi:
        iyi = [p for p in aday if (p["ilgi"] or 0) >= 2]
        zayif = not iyi
        iyi = sorted(iyi or [p for p in aday if p["ilgi"] == 1][:5], key=lambda p: (-p["ilgi"], -p["yerel"]))
    else:
        zayif = False
        if aday:
            uyari.append("Model elemesi yapılamadı; sıralama yalnızca sözcük eşleşmesine göre.")
        iyi = [p for p in aday if p["yerel"] >= aday[0]["yerel"] * 0.35]
    toplam = len(iyi)
    # Her kitabın en iyisi listede kalır; kalan yerler puan sırasıyla dolar.
    en_fazla = max(1, min(int(en_fazla), 40))
    ilk = list({p["kitap"]: p for p in reversed(iyi)}.values())
    sec = sorted(ilk, key=iyi.index)[:en_fazla]
    sec += [p for p in iyi if p not in sec][:en_fazla - len(sec)]
    sira = {ki: i for i, ki in enumerate(dict.fromkeys(p["kitap"] for p in sorted(sec, key=iyi.index)))}
    sec.sort(key=lambda p: (sira[p["kitap"]], p["birim"]["no"]))
    kayit = [{"kitap": kitaplar[p["kitap"]]["ad"], "dosya": kitaplar[p["kitap"]]["dosya"], "birim": p["birim"]["no"], "konum": p["birim"]["konum"],
              "bolum": p["birim"]["baslik"], "ocr": p["birim"]["ocr"], "metin": p["metin"], "alinti": arama.pencere(p, 420), "ilgi": p.get("ilgi")} for p in sec]
    for h in kayit:
        assert h["alinti"] in h["metin"]
    kimlik = "t" + o.anahtar(konu, ter, sorted(k["ozet"] for k in kitaplar), en_fazla)[:6]
    if kayit:
        o.koy("tarama:" + kimlik, {"konu": konu, "bulgular": kayit})
        o.koy("tarama:son:" + str(calisma_klasoru()), kimlik)

    sat = [f"# {konu}", ""]
    if zayif and kayit:
        sat += ["Konuyu doğrudan anlatan bölüm bulunamadı. Aşağıdakiler yalnızca değinen yerler.", ""]
    onceki = None
    for i, h in enumerate(kayit, 1):
        if h["dosya"] != onceki:
            sat += [f"## {h['kitap']}", ""]
            onceki = h["dosya"]
        sat += [f"**[{i}] {h['konum']}**" + (f" · {h['bolum']}" if h["bolum"] else "") + (" · taranmış sayfa, yazı OCR ile okundu" if h["ocr"] else ""),
                "", "> " + h["alinti"].replace("\n", "\n> "), ""]
    bulunan = {h["dosya"] for h in kayit}
    yok = [k["ad"] for k in kitaplar if k["dosya"] not in bulunan]
    if yok:
        sat += ["## Bulgu çıkmayan kitaplar", ""] + [f"- {a}" for a in yok] + [""]
    if uyari:
        sat += ["## Dikkat", ""] + [f"- {u}" for u in uyari] + [""]
    if ter:
        sat += [f"Aranan terimler: {', '.join(ter)}", ""]
    rapor = cikti_yolu("Tarama - " + konu[:60], "md")
    rapor.write_text("\n".join(sat), encoding="utf-8")

    # Güçlü modele kısa alıntı gider; tam alıntılar rapor dosyasında.
    boy = max(110, min(300, 5200 // max(1, len(kayit))))
    out = [f"Tarama {kimlik}: {len(kitaplar)} kitap, {sum(1 for k in kitaplar for b in k['birimler'] if b['metin'])} sayfa/bölüm, "
           f"{len(par)} parça tarandı. {toplam} ilgili yer bulundu, {len(kayit)} tanesi listelendi."]
    if zayif and kayit:
        out.append("DİKKAT: Konuyu doğrudan anlatan yer yok, bunlar yalnızca değiniyor.")
    onceki = None
    for i, (h, p) in enumerate(zip(kayit, sec), 1):
        if h["dosya"] != onceki:
            out.append(f"\n{h['kitap']}")
            onceki = h["dosya"]
        out.append(f"[{i}] {h['konum']}" + (f" | {h['bolum'][:60]}" if h["bolum"] else "") + (" | OCR" if h["ocr"] else "")
                   + f": \"{_kirp(arama.pencere(p, boy).replace(chr(10), ' '), boy)}\"")
    if yok:
        out.append("\nBulgu çıkmayan kitaplar: " + _kirp(", ".join(yok), 600))
    out += ["UYARI: " + _kirp(u, 300) for u in uyari[:8]]
    if bekleyen := sum(k["onay"] for k in kitaplar):
        out.append(_ocr_notu(bekleyen))
    return "\n".join(out + [f"\nRapor: {rapor.name}", _ozet_satiri()])


def _tarama(kimlik: str) -> dict:
    kimlik = kimlik or o.al("tarama:son:" + str(calisma_klasoru())) or ""
    t = o.al("tarama:" + kimlik) if kimlik else None
    if not t:
        raise ValueError("Tarama bulunamadı. Önce kitap_tara çalıştırın.")
    return t


def _seslendir_bolumler(bolumler: list[dict], baslik: str, motor: str, ad: str, hiz: float) -> tuple[str, float]:
    """Her bölümü ayrı MP3 yapar ve dinleme sayfasını yazar."""
    sayfa = cikti_yolu(baslik, "html")
    klasor = sayfa.with_suffix("").with_name(sayfa.stem + "-ses")
    klasor.mkdir(exist_ok=True)
    toplam = 0.0
    for i, b in enumerate(bolumler, 1):
        veri, sure = sesli.seslendir(b["baslik"] + ".\n" + b["metin"], motor, ad, hiz, b["baslik"][:40])
        f = klasor / f"{i:02d}.mp3"
        f.write_bytes(veri)
        b["ses"] = f"{klasor.name}/{f.name}"
        toplam += sure
    ciktilar.dinleme_sayfasi(sayfa, baslik, bolumler)
    return sayfa.name, toplam


def kitap_cevir(secim: str = "hepsi", tarama: str = "", hedef_dil: str = "", genislik: str = "parca", kalite: str = "ucuz",
                terimce: str = "", seslendir: bool = False, ses_motoru: str = "", ses: str = "", hiz: float = 1.0, ucretli_onay: str = "") -> str:
    """Taramada seçilen yerleri çevirir, Word dosyası yazar, istenirse seslendirir."""
    t = _tarama(tarama)
    hedef, kod = _hedef(hedef_dil)
    if genislik not in ("parca", "sayfa", "komsu"):
        raise ValueError("genislik parca, sayfa veya komsu olmalı.")
    if seslendir:                       # ses yoksa çeviriye kredi harcamadan önce söyle
        motor, ad = sesli.motor_sec(ses_motoru or ayar("SES_MOTORU", "otomatik"), kod, ses or ayar("SES", " ").strip())
    bolumler, kitap, gorulen = [], {}, set()
    for n in o.aralik(secim, len(t["bulgular"])):
        h = t["bulgular"][n - 1]
        metin, konum = h["metin"], h["konum"]
        if genislik != "parca":
            if h["dosya"] not in kitap:
                kitap[h["dosya"]] = belge.oku(girdi_yolu(h["dosya"]), "yok")["birimler"]
            yan = 1 if genislik == "komsu" else 0
            b = [x for x in kitap[h["dosya"]] if abs(x["no"] - h["birim"]) <= yan and x["metin"] and (h["dosya"], x["no"]) not in gorulen]
            if not b:
                continue                # aynı sayfa başka bir bulguyla alındı
            gorulen |= {(h["dosya"], x["no"]) for x in b}
            metin, konum = "\n".join(x["metin"] for x in b), b[0]["konum"] + (f" – {b[-1]['konum']}" if len(b) > 1 else "")
        bolumler.append({"n": n, "baslik": f"{h['kitap']}, {konum}", "ozgun": metin})
    if seslendir and (soru := _ses_onayi(motor, sum(len(b["ozgun"]) for b in bolumler), ucretli_onay)):
        return "Henüz hiçbir şey çevrilmedi. " + soru + " Kullanıcı istemezse seslendir=false ile çağırın."
    par = [(b, p) for b in bolumler for p in b["ozgun"].split("\n") if p.strip()]
    yeni, uyari = ceviri.cevir([p for _, p in par], hedef, terimce, kalite == "guclu")
    for b in bolumler:
        b["metin"] = "\n".join(y for (x, _), y in zip(par, yeni) if x is b)
        if b["metin"] == b["ozgun"]:
            b.pop("ozgun")               # zaten hedef dilde
    ad_ = f"Çeviri - {t['konu'][:50]}"
    f = cikti_yolu(ad_, "docx")
    ciktilar.word(f, t["konu"], bolumler, f"Seçilen kitap bölümlerinin {hedef} çevirisi. Makine çevirisidir; alıntılamadan önce özgün metinle karşılaştırın.")
    out = [f"{len(bolumler)} bölüm {hedef} diline çevrildi. Word: {f.name}"]
    if seslendir:
        html, sure = _seslendir_bolumler(bolumler, ad_, motor, ad, hiz)
        out.append(f"Dinleme sayfası: {html} ({_saat(sure)}, {f'{yerel.SES_ADI}, ücretsiz' if motor == 'yerel' else 'Evren sesi'}: {ad})")
    boy = max(150, 4500 // max(1, len(bolumler)))
    out += [f"\n[{b['n']}] {b['baslik']}\n{_kirp(b['metin'], boy)}" for b in bolumler]
    return "\n".join(out + ["UYARI: " + u for u in uyari[:8]] + [_ozet_satiri()])


def metin_cevir(metin: str, hedef_dil: str = "", terimce: str = "", kalite: str = "ucuz") -> str:
    """Verilen metni çevirir."""
    hedef, _ = _hedef(hedef_dil)
    satir = metin.replace("\r", "").split("\n")
    yeni, uyari = ceviri.cevir([s for s in satir if s.strip()], hedef, terimce, kalite == "guclu")
    it = iter(yeni)
    son = "\n".join(next(it) if s.strip() else "" for s in satir)
    if len(son) > 6500:
        f = cikti_yolu("ceviri", "txt")
        f.write_text(son, encoding="utf-8")
        son = f"Tam çeviri: {f.name}\n\n{_kirp(son, 1500)}"
    return "\n".join([son] + ["UYARI: " + u for u in uyari[:8]])


def belge_cevir(dosya: str, hedef_dil: str = "", sayfalar: str = "", terimce: str = "", kalite: str = "ucuz", ocr: str = "", onay: bool = False, ucretli_onay: str = "") -> str:
    """Belgeyi baştan sona veya verilen sayfalarını çevirir."""
    yol = _tek(dosya)
    hedef, kod = _hedef(hedef_dil)
    if yol.suffix.lower() == ".docx" and not sayfalar:
        boy = sum(len(b["metin"]) for b in belge.oku(yol)["birimler"])
        k = None
    else:
        k = belge.oku(yol, ocr or ayar("OCR", "otomatik"), 0, set(o.aralik(sayfalar, 100000)) if sayfalar else None,
                       o.ucretli_izin("ocr", ucretli_onay))
        if k["onay"]:
            return "Çeviri BAŞLAMADI. " + _ocr_notu(k["onay"]) + " Kullanıcı istemezse ocr=\"yok\" ile yalnızca okunabilen sayfalar çevrilir."
        sec = set(o.aralik(sayfalar, len(k["birimler"])))
        birim = [b for b in k["birimler"] if b["no"] in sec and b["metin"]]
        boy = sum(len(b["metin"]) for b in birim)
    if not boy:
        raise ValueError("Çevrilecek metin bulunamadı." + (f" {len(k['okunmayan'])} taranmış sayfa okunamadı." if k and k["okunmayan"] else ""))
    if boy > ONAYSIZ and not onay:
        return (f"Çeviri BAŞLAMADI: {boy} karakter, yaklaşık {boy * 2 // 3} token (girdi ve çıktı). "
                "Kullanıcıya sorun; onaylarsa onay=true ile, yalnızca bir bölüm istenirse sayfalar ile yeniden çağırın.")
    ad = f"{yol.stem} - {hedef}"
    f = cikti_yolu(ad, "docx")
    if k is None:
        uyari = ceviri.docx_cevir(yol, f, hedef, terimce, kalite == "guclu")
        bilgi = "Word biçimi, tablolar, üst bilgi ve dipnotlar korunarak"
    else:
        par = [(i, p) for i, b in enumerate(birim) for p in b["metin"].split("\n") if p.strip()]
        yeni, uyari = ceviri.cevir([p for _, p in par], hedef, terimce, kalite == "guclu", yol.name)
        ciktilar.word(f, yol.stem, [{"baslik": b["konum"], "metin": "\n".join(y for (x, _), y in zip(par, yeni) if x == i)} for i, b in enumerate(birim)],
                      f"{hedef} makine çevirisi. Başlıklar özgün dosyadaki yeri gösterir.")
        bilgi = f"{len(birim)} {k['birim']} metin olarak (özgün sayfa düzeni ve görseller olmadan)"
        if ilgili := [n for n in k["okunmayan"] if n in sec]:
            uyari.insert(0, f"{len(ilgili)} taranmış sayfa okunamadı ve çevrilmedi.")
    return "\n".join([f"{bilgi} {hedef} diline çevrildi: {f.name}"] + ["UYARI: " + u for u in uyari[:8]] + [_ozet_satiri()])


def sayfa_oku(dosya: str, sayfalar: str, ocr: str = "", ucretli_onay: str = "") -> str:
    """Kitabın istenen sayfalarının gerçek metnini döndürür."""
    yol = _tek(dosya)
    k = belge.oku(yol, ocr or ayar("OCR", "otomatik"), 0, set(o.aralik(sayfalar, 100000)), o.ucretli_izin("ocr", ucretli_onay))
    if k["onay"]:
        return _ocr_notu(k["onay"])
    sec = o.aralik(sayfalar, len(k["birimler"]))
    out = [f"--- {b['konum']}" + (" (OCR)" if b["ocr"] else "") + f"\n{b['metin'] or '(metin yok)'}" for b in k["birimler"] if b["no"] in sec]
    return _kirp("\n".join(out), 8000)


def seslendir(metin: str = "", dosya: str = "", sayfalar: str = "", dil: str = "", ses_motoru: str = "", ses: str = "", hiz: float = 1.0,
              dosya_adi: str = "", ucretli_onay: str = "") -> str:
    """Metni veya belgeyi MP3 olarak seslendirir."""
    uyari = ""
    if dosya:
        yol = _tek(dosya)
        k = belge.oku(yol, ayar("OCR", "otomatik"), 0, set(o.aralik(sayfalar, 100000)) if sayfalar else None, o.ucretli_izin("ocr"))
        if k["onay"]:
            return ("Seslendirme BAŞLAMADI: " + str(k["onay"]) + " taranmış sayfanın yazısı henüz okunmadı. "
                    "Önce bu sayfalar için sayfa_oku çağırın; ücretli OCR onayı orada sorulur, okunan sayfalar saklanır.")
        sec = set(o.aralik(sayfalar, len(k["birimler"])))
        metin = "\n".join(b["metin"] for b in k["birimler"] if b["no"] in sec)
        if n := len(sec.intersection(k["okunmayan"])):
            uyari = f"UYARI: {n} taranmış sayfa okunamadı, seste yok."
        dosya_adi = dosya_adi or yol.stem
    if not metin.strip():
        raise ValueError("Seslendirilecek metin yok." + (" " + uyari if uyari else ""))
    kod = o.dil_kodu(dil) or o.dil_bul(metin) or "tr"
    motor, ad = sesli.motor_sec(ses_motoru or ayar("SES_MOTORU", "otomatik"), kod, ses or ayar("SES", " ").strip())
    if soru := _ses_onayi(motor, sesli.eksik_harf(metin, motor, ad, hiz), ucretli_onay):
        return soru
    veri, sure = sesli.seslendir(metin, motor, ad, hiz)
    f = cikti_yolu(dosya_adi or "sesli-okuma", "mp3")
    f.write_bytes(veri)
    return f"Seslendirildi: {f.name} ({_saat(sure)}, {f'{yerel.SES_ADI}, ücretsiz' if motor == 'yerel' else 'Evren sesi'}: {ad})\n{uyari}\n{_ozet_satiri()}".replace("\n\n", "\n")


def kitap_durum(onbellek_temizle: bool = False, izinleri_kaldir: bool = False) -> str:
    """Bu bilgisayarda hangi OCR ve ses seçeneklerinin çalıştığını gösterir."""
    import evren_sdk

    if izinleri_kaldir:
        o.ucretli_izin("ocr", "sor")
        o.ucretli_izin("ses", "sor")
    izin = lambda t: "her zaman izinli" if o.ucretli_izin(t) else "her seferinde sorulur"
    ocr, sesler = yaziokuma.yerel_diller(), sesli.yerel_sesler()
    var = lambda ad: "SDK'da var" if hasattr(evren_sdk, ad) else "yok (NogAi Studio 1.2.0 gerekir)"
    return "\n".join([
        "Yerel OCR dilleri (ücretsiz): " + (", ".join(ocr) or "yok"),
        "Yerel sesler (ücretsiz): " + (", ".join(f"{a} ({d})" for a, d in sesler) or "yok"),
        f"Evren OCR: {var('ocr')}. Evren sesi: {var('ses_oku')}. Evren sıralama: {var('sirala')}.",
        f"Ücretli kullanım: OCR {izin('ocr')}, ses {izin('ses')}.",
        "Önbellek" + (" temizlendi: " if onbellek_temizle else ": ") + o.onbellek_bilgi(onbellek_temizle)])
