"""Yapay zekâ servisleriyle görsel ve video üretme araçları.

Akış: medya_teklif (ücretsiz) -> kullanıcı seçer -> medya_uret (uygulama onay ister) -> dosya.
İşler çalışma klasöründeki .evren-medya/defter.json dosyasında tutulur; yarım kalan iş medya_sonuc ile alınır.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import time
import urllib.error
import uuid
from pathlib import Path

import sablon as S
import servisler
from evren_sdk import ayar, calisma_klasoru, cikti_yolu, girdi_yolu

TABLO = json.loads((Path(__file__).resolve().parent.parent / "modeller.json").read_text(encoding="utf-8"))
SECENEK = {s["kimlik"]: s for s in TABLO["secenekler"]}
TEKLIF_OMRU = 24 * 3600
BEKLEME = 1200          # en çok 20 dakika beklenir; iş serviste sürer, medya_sonuc ile alınır
ARALIK = 6
KISI_RED = "görselde gerçek bir kişi görünüyor. Bu skill gerçek kişilerin görüntüsünü değiştirmez veya canlandırmaz."
KISI_SORUSU = ("Does this image contain a real, photographed human being (face or body), or a photorealistic depiction of one? "
               "Drawings, cartoons, statues and icons do not count. Answer with one word: YES or NO.")


# --- Defter -------------------------------------------------------------------

def _defter_yolu() -> Path:
    return calisma_klasoru() / ".evren-medya" / "defter.json"


def _oku() -> dict:
    y = _defter_yolu()
    if not y.exists():
        return {"teklifler": {}, "isler": {}}
    try:
        return json.loads(y.read_text(encoding="utf-8"))
    except ValueError:
        raise RuntimeError(f"İş defteri okunamadı: {y}. Süren ücretli işleriniz olabilir; dosyayı silmeden önce servis panelinize bakın.") from None


def _yaz(d: dict) -> None:
    y = _defter_yolu()
    y.parent.mkdir(parents=True, exist_ok=True)
    g = y.with_suffix(".yeni")
    g.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(g, y)


# --- Ayar, fiyat, özet --------------------------------------------------------

def _eksik_ayar(servis: str) -> list[str]:
    if servis == "codex":                    # anahtar yerine kullanıcının açık seçimi
        return [] if str(ayar("CODEX_GORSEL", "")).strip().lower() in ("evet", "e", "1", "true", "açık", "acik") else ["CODEX_GORSEL"]
    return [a for a in TABLO["servisler"][servis]["ayarlar"] if not str(ayar(a, " ")).strip()]


def _sinir() -> float:
    ham = str(ayar("TEK_IS_SINIRI", "2")).replace(",", ".").strip()
    try:
        s = float(ham)
    except ValueError:
        s = -1
    if not (math.isfinite(s) and s >= 0):
        raise ValueError(f"'Tek işte en çok harcama' ayarı sayı olmalı: {ham}")
    return s


def _fiyat(p: dict) -> float | None:
    """Tahmini USD. Hugging Face modellerinde önceden bilinemez: None."""
    s = SECENEK[p["secenek"]]
    if s["servis"] == "hf":
        return None
    if "saniye_fiyati" in s:
        bir = s["saniye_fiyati"][p["boy"]] * p["sure"]
    elif "karo" in s:
        en, boy = servisler.piksel(p["oran"])
        karo = math.ceil(en / 512) * math.ceil(boy / 512)
        bir = (s["karo"]["cikti"] * karo + s["karo"]["girdi"] * 4 * len(p["girdiler"])) * s.get("adim", 1)
    elif "kaliteler" in s:
        bir = s["fiyat"][p["kalite"]][0 if p["oran"] == "1:1" else 1]
    else:
        bir = s["fiyat"][p["boy"]]
    return bir * p["adet"]


def _usd(x: float) -> str:
    return f"{x:.4f}".replace(".", ",") if x < 0.01 else f"{x:.2f}".replace(".", ",") if x >= 0.1 else f"{x:.3f}".replace(".", ",")


def _ozet(p: dict) -> dict:
    """Onay kartında görünen satırlar. Üretimden hemen önce yeniden hesaplanır ve karşılaştırılır."""
    s = SECENEK[p["secenek"]]
    hf = s["servis"] == "hf"
    ayr = [f"{p['hf_saglayici']} üzerinden", "boyutu model belirler"] if hf else ["önceki videonun oranı" if p.get("onceki") else p["oran"], p["boy"]]
    if p.get("kalite"):
        ayr.append({"dusuk": "düşük", "orta": "orta", "yuksek": "yüksek"}[p["kalite"]] + " kalite")
    if s["tur"] == "video" and not hf:
        ayr.append(f"{p['sure']} saniye")
    if p.get("bolge"):
        ayr.append("yalnızca seçilen bölge değişir")
    ayr.append(f"{p['adet']} adet")
    ucret = ("ÖNCEDEN BİLİNMİYOR. Hugging Face bakiyenizden sağlayıcının fiyatı düşer; tek iş sınırı bu işte denetlenemez" if hf
             else s.get("ucret_yazisi") or f"yaklaşık {_usd(_fiyat(p))} USD (vergi hariç)")
    if p["girdiler"] and s.get("girdi_notu"):
        ucret += "; " + s["girdi_notu"]
    if s.get("not") and not s.get("ucret_yazisi"):
        ucret += ". " + s["not"]
    girdi = "yok"
    if p.get("onceki"):
        girdi = f"{p['onceki_is']} numaralı işin videosu"
    elif p["girdiler"]:
        girdi = f"{s['ad']} servisine gönderilecek: " + ", ".join(Path(g["yol"]).name for g in p["girdiler"])
        if any(g["kisi"] == "bilinmiyor" for g in p["girdiler"]):
            girdi += ". Gerçek kişi olup olmadığı denetlenemedi; onaylarsanız olmadığını siz beyan edersiniz"
    return {"servis": f"{s['ad'] + ' ' + p['hf_model'] if hf else s['ad']} ({', '.join(ayr)})", "tahmini_ucret": ucret, "tahmini_sure": s["sure"], "istek": p["istek"], "girdi": girdi}


def _ozet_hepsi(pler: list) -> dict:
    """Tek iş veya karşılaştırma için onay kartı satırları."""
    if len(pler) == 1:
        return _ozet(pler[0])
    o = [_ozet(p) for p in pler]
    f = [_fiyat(p) for p in pler]
    toplam = f"toplam yaklaşık {_usd(sum(x for x in f if x is not None))} USD (vergi hariç)" + (" ve ayrıca fiyatı önceden bilinmeyen model" if None in f else "")
    return {"servis": f"{len(pler)} modelle karşılaştırma: " + " + ".join(x["servis"] for x in o),
            "tahmini_ucret": toplam + ". Tek tek: " + " | ".join(x["tahmini_ucret"] for x in o),
            "tahmini_sure": "sırayla: " + " + ".join(x["tahmini_sure"] for x in o), "istek": pler[0]["istek"], "girdi": " | ".join(dict.fromkeys(x["girdi"] for x in o))}


# --- Girdi denetimi -----------------------------------------------------------

def _gorsel_turu(v: bytes) -> str:
    if v[:4] == b"\x89PNG":
        return "image/png"
    if v[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if v[:4] == b"RIFF" and v[8:12] == b"WEBP":
        return "image/webp"
    return ""


def _kisi_var_mi(yol: Path, ozet: str, defter: dict) -> str:
    """'yok', 'var' veya 'bilinmiyor'. Bu skill'in ürettiği dosyalar yeniden denetlenmez."""
    if any(b.get("ozet") == ozet for i in defter["isler"].values() for b in i["parcalar"]):
        return "yok"
    try:
        from evren_sdk import llm
        y = llm(KISI_SORUSU, gorseller=[str(yol)], sicaklik=0, gorev="gorsel").strip().upper()
    except (TypeError, RuntimeError, OSError, KeyError, urllib.error.URLError):
        return "bilinmiyor"
    return "var" if y.startswith("YES") else "yok" if y.startswith("NO") else "bilinmiyor"


def _girdiler(yollar: list, defter: dict) -> list[dict]:
    out = []
    for g in yollar:
        yol = girdi_yolu(g)
        veri = yol.read_bytes()
        if not _gorsel_turu(veri):
            raise ValueError(f"{yol.name}: girdi PNG, JPEG veya WebP görsel olmalı.")
        ozet = hashlib.sha256(veri).hexdigest()
        kisi = _kisi_var_mi(yol, ozet, defter)
        if kisi == "var":
            raise ValueError(f"{yol.name}: {KISI_RED}")
        out.append({"yol": str(yol), "ozet": ozet, "boyut": len(veri), "kisi": kisi})
    return out


# --- Araçlar ------------------------------------------------------------------

def medya_servisleri() -> str:
    """Servisleri, anahtar durumunu ve fiyatları listeler. Ücretsizdir, internete çıkmaz."""
    out = [f"Fiyat tarihi: {TABLO['fiyat_tarihi']}. Tek işte en çok harcama: {_usd(_sinir())} USD"]
    for k, v in TABLO["servisler"].items():
        eksik = _eksik_ayar(k)
        out.append(f"\n{v['ad']}: " + ("kapalı; açmak için skill ayarında 'ChatGPT aboneliğimle üret' alanına evet yazılır" if k == "codex" and eksik else "açık" if k == "codex" else f"anahtar yok ({', '.join(eksik)}), alma yeri {v['anahtar_adresi']}" if eksik else "anahtar girilmiş"))
        for s in TABLO["secenekler"]:
            if s["servis"] != k:
                continue
            if k == "hf":
                f = "seçilen modele göre, önceden bilinmez. Model adı secenek alanına yazılır, liste: hf_modeller"
            elif s.get("ucret_yazisi"):
                f = s["ucret_yazisi"]
            elif "saniye_fiyati" in s:
                f = ", ".join(f"{b} {_usd(x)}" for b, x in s["saniye_fiyati"].items()) + " USD/saniye"
            elif "karo" in s:
                f = f"kare görsel {_usd(s['karo']['cikti'] * 4 * s.get('adim', 1))} USD. {s['not']}"
            elif "kaliteler" in s:
                f = ", ".join(f"{b} {_usd(x[0])}" for b, x in s["fiyat"].items()) + " USD/kare görsel"
            else:
                f = ", ".join(f"{b} {_usd(x)}" for b, x in s["fiyat"].items()) + " USD/görsel"
            out.append(f"  {s['kimlik']} ({s['tur']}): {s['ad']}, {f}")
    return "\n".join(out + ["\nBağlanmayanlar:"] + ["  " + x for x in TABLO["baglanmayanlar"]])


def _hazirla(s: dict, istek, oran, boy, kalite, sure, adet, girdiler, dosya_adi, bolge=None) -> dict:
    """Bir seçenek için parametreleri doğrular. Uymuyorsa ValueError."""
    if len(girdiler) > s["girdi"]:
        raise ValueError(f"en çok {s['girdi']} girdi görseli alır")
    if bolge and s.get("bolgesiz"):
        raise ValueError("yalnızca bir bölgeyi değiştirmeyi desteklemez")
    if s.get("girdi_sart") and not girdiler:
        raise ValueError("başlangıç görseli ister")
    if s["servis"] == "hf":
        if girdiler and any(g["kisi"] == "bilinmiyor" for g in girdiler):
            raise ValueError("görselde gerçek kişi olup olmadığı denetlenemedi. Hugging Face modellerinde servis filtresi güvencesi olmadığı için denetim şart; ayarlardan görsel anlayan bir model seçin")
        return {"secenek": s["kimlik"], "istek": istek, "oran": "", "boy": "", "adet": adet, "girdiler": girdiler, "dosya_adi": dosya_adi, "bolge": bolge}
    oranlar = s.get("gorselden_oranlar") if girdiler and s.get("gorselden_oranlar") else s["oranlar"]
    if not oran and girdiler:
        oran = S.en_yakin_oran(Path(girdiler[0]["yol"]).read_bytes(), oranlar)
    oran = oran or ("1:1" if s["tur"] == "gorsel" else "16:9")
    if s.get("olcu") and re.fullmatch(r"\d{2,5}x\d{2,5}", oran):
        az, cok, kat = s["olcu"]
        if any(not az <= int(k) <= cok or int(k) % kat for k in oran.split("x")):
            raise ValueError(f"ölçü {az}-{cok} piksel arasında ve {kat} katı olmalı")
    elif oran not in oranlar:
        raise ValueError(f"{oran} oranını desteklemez ({', '.join(oranlar)})")
    boylar = {b.lower(): b for b in s["boylar"]}
    boy = boylar.get((boy or s["boylar"][0]).lower())
    if not boy:
        raise ValueError(f"desteklediği boylar: {', '.join(s['boylar'])}")
    p = {"secenek": s["kimlik"], "istek": istek, "oran": oran, "boy": boy, "adet": adet, "girdiler": girdiler, "dosya_adi": dosya_adi, "bolge": bolge}
    if s.get("kaliteler"):
        p["kalite"] = kalite or "orta"
        if p["kalite"] not in s["kaliteler"]:
            raise ValueError(f"kalite: {', '.join(s['kaliteler'])}")
    if s["tur"] == "video":
        p["sure"] = sure or 5
        if not s["saniye"][0] <= p["sure"] <= s["saniye"][1]:
            raise ValueError(f"{s['saniye'][0]}-{s['saniye'][1]} saniye üretir")
    if s["servis"] == "runway":
        if len(istek.encode("utf-16-le")) // 2 > 1000:
            raise ValueError("tarif en çok 1000 karakter olabilir")
        if any(g["boyut"] > 3_700_000 for g in girdiler):
            raise ValueError("girdi görseli en çok 3,7 MB olabilir")
    if any(g["boyut"] > 15_000_000 for g in girdiler):
        raise ValueError("girdi görseli en çok 15 MB olabilir")
    if (_fiyat(p) or 0) > _sinir():
        raise ValueError(f"tahmini {_usd(_fiyat(p))} USD, tek iş sınırınız olan {_usd(_sinir())} USD'yi aşıyor (skill ayarlarından değişir)")
    return p


def hf_modeller(gorev: str = "image-to-image", ara: str = "", adet: int = 10) -> str:
    """Hugging Face'te şu anda çalıştırılabilen modelleri beğeniye göre listeler. Ücretsizdir."""
    if gorev not in servisler.HF_GOREV.values():
        raise ValueError(f"gorev: {', '.join(servisler.HF_GOREV.values())}")
    l = servisler.hf_listele(gorev, ara, max(1, min(adet, 30)))
    return "\n".join(f"{m['model']} | {m['begeni']} beğeni | lisans: {m['lisans']} | https://huggingface.co/{m['model']}" for m in l) or "Uygun model bulunamadı."


def _hf_secenek(model: str, tur: str, girdili: bool) -> tuple[dict, dict]:
    if _eksik_ayar("hf"):
        raise ValueError(f"{model}: anahtar girilmemiş (HF_TOKEN; {TABLO['servisler']['hf']['anahtar_adresi']})")
    b = servisler.hf_bak(model, servisler.HF_GOREV[(tur, girdili)])
    return SECENEK["hf-" + tur], {"hf_model": model, "hf_saglayici": b["saglayici"], "hf_lisans": b["lisans"]}


def medya_teklif(tur: str, istek: str = "", secenek: str = "", oran: str = "", boy: str = "", kalite: str = "", sure: int = 0, adet: int = 1,
                 girdi_gorselleri: list | None = None, onceki_is: str = "", dosya_adi: str = "",
                 secenekler: list | None = None, sablon: str = "", alanlar: dict | None = None, bolge: str = "") -> str:
    """Uygun servislerin tahmini ücret ve süresini çıkarır. Üretim yapmaz."""
    girdi_gorselleri = list(girdi_gorselleri or [])
    if sablon:
        if istek.strip():
            raise ValueError("Şablon kullanırken istek boş bırakılır; tarif şablondan gelir, alanlar ile doldurulur.")
        s_ = S.sablon_oku(sablon)
        istek, bolge = S.doldur(s_["istek"], alanlar or {}), bolge or s_["bolge"]
        girdi_gorselleri.insert(0, s_["yol"])
        dosya_adi = dosya_adi or sablon
    elif alanlar:
        raise ValueError("alanlar yalnızca şablonla kullanılır.")
    alan = S.bolge_oku(bolge) if bolge else None
    if alan and (tur != "gorsel" or not girdi_gorselleri):
        raise ValueError("bolge yalnızca bir girdi görselini değiştirirken kullanılır.")
    istek = istek.strip()
    if not istek:
        raise ValueError("Tarif boş.")
    if tur not in ("gorsel", "video"):
        raise ValueError("tur: gorsel veya video")
    if not 1 <= adet <= 4:
        raise ValueError("Bir işte 1-4 adet üretilebilir.")
    istenen = list(dict.fromkeys(secenekler or ([secenek] if secenek else [])))
    if len(istenen) > 4:
        raise ValueError("Bir karşılaştırmada en çok 4 model olur.")
    for k in istenen:
        if "/" not in k and (k not in SECENEK or SECENEK[k]["tur"] != tur or SECENEK[k]["servis"] == "hf"):
            raise ValueError(f"'{k}' yok. Seçenekler: {', '.join(k for k, s in SECENEK.items() if s['tur'] == tur and s['servis'] != 'hf')} veya Hugging Face model adı (sahip/model)")
    _sinir()                                 # bozuk ayar tek ve açık bir hata versin
    defter = _oku()
    onceki = None
    if onceki_is:
        i = defter["isler"].get(onceki_is)
        parca = next((b for b in (i or {}).get("parcalar", []) if b["durum"] == "bitti"), None)
        if not parca or not SECENEK[i["p"]["secenek"]].get("duzenler"):
            raise ValueError("Yalnızca bu skill'in google-video ile ürettiği ve tamamlanmış videolar tarifle düzenlenebilir. Kesme ve birleştirme için video eklentisini kullanın.")
        if tur != "video" or girdi_gorselleri or any(k != i["p"]["secenek"] for k in istenen):
            raise ValueError("Video düzenlemede tur=video olmalı; aynı servis kullanılır ve girdi görseli verilmez.")
        onceki, istenen, adet = (i, parca), [i["p"]["secenek"]], 1
        oran, sure, boy = i["p"]["oran"], i["p"]["sure"], boy or i["p"]["boy"]
    girdiler = _girdiler(girdi_gorselleri or [], defter)
    hazir, olmaz = [], []
    for k in istenen or [x["kimlik"] for x in TABLO["secenekler"] if x["tur"] == tur and x["servis"] != "hf"]:
        try:
            s, ek = _hf_secenek(k, tur, bool(girdiler)) if "/" in k else (SECENEK[k], {})
            p = _hazirla(s, istek, oran, boy, kalite, sure, adet, girdiler, dosya_adi, alan) | ek
        except ValueError as e:
            olmaz.append(f"{k}: {e}")
            continue
        if onceki:
            p |= {"onceki": onceki[1]["dis_no"], "onceki_is": onceki_is}
        if eksik := _eksik_ayar(s["servis"]):
            olmaz.append(f"{s['kimlik']}: skill ayarlarından açılmamış (API ücreti çıkmaz, ChatGPT aboneliği ve Codex programı gerekir)" if s["servis"] == "codex" else f"{s['kimlik']}: {_usd(_fiyat(p))} USD olurdu, ama anahtar girilmemiş ({', '.join(eksik)}; {TABLO['servisler'][s['servis']]['anahtar_adresi']})")
            continue
        hazir.append(p)
    simdi = time.time()
    defter["teklifler"] = {k: t for k, t in defter["teklifler"].items() if simdi - t["zaman"] < TEKLIF_OMRU}
    out = []
    gruplar = [[p] for p in sorted(hazir, key=lambda p: math.inf if _fiyat(p) is None else _fiyat(p))]
    if len(istenen) > 1:
        if olmaz:
            raise ValueError("Karşılaştırma hazırlanamadı. " + "; ".join(olmaz))
        if sum(_fiyat(p) or 0 for p in hazir) > _sinir():
            raise ValueError(f"Karşılaştırmanın toplamı tek iş sınırınız olan {_usd(_sinir())} USD'yi aşıyor.")
        gruplar = [hazir]
    for pler in gruplar:
        no = "T" + uuid.uuid4().hex[:6]
        defter["teklifler"][no] = {"zaman": simdi, "pler": pler}
        out.append(json.dumps({"teklif_no": no, **_ozet_hepsi(pler)}, ensure_ascii=False, indent=1))
        out += [f"Model lisansı {p['hf_model']}: {p['hf_lisans']}" for p in pler if p.get("hf_model")]
    _yaz(defter)
    bas = "ÜRETİM BAŞLAMADI. Kullanıcıya servis, ücret ve süreyi gösterip hangisini istediğini sorun. Seçince medya_uret aracını o teklifin alanlarıyla aynen çağırın.\n" if out else "Uygun ve anahtarı girilmiş servis yok.\n"
    return bas + "\n".join(out) + ("\nKullanılamayanlar:\n" + "\n".join(olmaz) if olmaz else "")


def _kaydet(is_: dict, b: dict, veri: bytes) -> None:
    video = SECENEK[is_["p"]["secenek"]]["tur"] == "video"
    if video:
        uz = "mp4" if veri[4:8] == b"ftyp" else ""
    else:
        uz = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp"}.get(_gorsel_turu(veri), "")
    if not uz:
        raise servisler.Basarisiz("Servisten gelen dosya beklenen biçimde değil.")
    if is_["p"].get("bolge"):
        g = is_["p"]["girdiler"][0]
        try:
            ozgun = Path(g["yol"]).read_bytes()
        except OSError:
            ozgun = b""
        if hashlib.sha256(ozgun).hexdigest() == g["ozet"]:
            veri, uz = S.bolge_birlestir(ozgun, veri, is_["p"]["oran"] or None, is_["p"]["bolge"]), "png"
        else:                                # ücreti ödenmiş sonuç kaybolmasın
            b["uyari"] = "Özgün görsel değişmiş veya silinmiş; servisin verdiği görsel olduğu gibi kaydedildi."
    hedef = cikti_yolu(is_["p"]["dosya_adi"] or ("video" if video else "gorsel"), uz)
    hedef.write_bytes(veri)
    b.update(durum="bitti", dosya=str(hedef), ozet=hashlib.sha256(veri).hexdigest())


def _bekle(defter: dict, is_: dict, son: float) -> None:
    """Numarası alınmış parçaları bitene veya süre dolana kadar yoklar. Yoklama ücretsizdir."""
    servis = SECENEK[is_["p"]["secenek"]]["servis"]
    basla = time.time()
    while acik := [b for b in is_["parcalar"] if b["durum"] == "suruyor"]:
        for b in acik:
            try:
                s = servisler.YOKLA[servis](b)
                if s:
                    _kaydet(is_, b, s["veri"])
                    b["ucret"] = s.get("ucret")
            except servisler.Basarisiz as e:
                b.update(durum="hata", hata=str(e))
            except servisler.Reddedildi as e:      # geçici ağ veya yoklama hatası: iş sürüyor sayılır
                b["uyari"] = str(e)[:300]
            _yaz(defter)
        if not any(b["durum"] == "suruyor" for b in is_["parcalar"]) or time.time() >= son:
            return
        print(f"Sürüyor, {int(time.time() - basla)} saniye geçti")
        time.sleep(ARALIK)


def _rapor(no: str, is_: dict) -> str:
    o, out = _ozet(is_["p"]), []
    for n, b in enumerate(is_["parcalar"], 1):
        bas = f"{n}. " if len(is_["parcalar"]) > 1 else ""
        if b["durum"] == "bitti":
            out.append(f"{bas}Hazır: {b['dosya']}" + (f" {b['uyari']}" if b.get("uyari") and "Özgün" in b["uyari"] else "") + (f" (servisin bildirdiği ücret {_usd(b['ucret'])} USD)" if b.get("ucret") is not None else ""))
        elif b["durum"] == "suruyor":
            out.append(f"{bas}Hâlâ sürüyor. Yeniden üretmeyin; medya_sonuc ile alın." + (f" Son uyarı: {b['uyari']}" if b.get("uyari") else ""))
        elif b["durum"] in ("belirsiz", "gonderiliyor"):
            out.append(f"{bas}YANIT ALINAMADI, ücretlendirilmiş olabilir. Yeniden denemeden önce kullanıcı servis paneline bakmalı. {b.get('hata', '')}")
        elif b["durum"] == "gonderilmedi":
            out.append(f"{bas}Gönderilmedi, ücret çıkmadı.")
        else:
            out.append(f"{bas}Olmadı: {b.get('hata', '')}")
    if SECENEK[is_["p"]["secenek"]].get("duzenler") and any(b["durum"] == "bitti" for b in is_["parcalar"]):
        out.append(f"Tarifle düzenlemek için onceki_is={no}")
    return f"İş {no}, {o['servis']}\n" + "\n".join(out)


def medya_uret(teklif_no: str, servis: str, tahmini_ucret: str, tahmini_sure: str, istek: str, girdi: str = "yok") -> str:
    """Onaylanan teklifi üretir. Ücretlidir."""
    defter = _oku()
    t = defter["teklifler"].get(teklif_no)
    if not t:
        raise ValueError("Teklif yok, süresi dolmuş veya daha önce kullanılmış. Önce medya_teklif çağırın.")
    pler = t.get("pler") or [t["p"]]       # 1.0.0 teklifleri tek işti
    gosterilen = {"servis": servis, "tahmini_ucret": tahmini_ucret, "tahmini_sure": tahmini_sure, "istek": istek, "girdi": girdi}
    fark = [k for k, v in _ozet_hepsi(pler).items() if gosterilen[k].strip() != v]
    if fark:
        raise ValueError(f"Onay kartında görünen bilgi teklifle aynı değil ({', '.join(fark)}). Üretilmedi. Teklifin alanlarını aynen kullanın.")
    if sum(_fiyat(p) or 0 for p in pler) > _sinir():
        raise ValueError("Tahmini ücret, ayarlardaki tek iş sınırını aşıyor.")
    ham = {}
    for g in (g for p in pler for g in p["girdiler"]):
        veri = Path(g["yol"]).read_bytes()
        if hashlib.sha256(veri).hexdigest() != g["ozet"]:
            raise ValueError(f"{Path(g['yol']).name} tekliften sonra değişmiş. Yeni teklif alın.")
        ham[g["yol"]] = (_gorsel_turu(veri), veri)
    isler = []
    for n, p in enumerate(pler, 1):
        no = "M" + teklif_no[1:] + (f"-{n}" if len(pler) > 1 else "")
        if len(pler) > 1:
            p["dosya_adi"] = f"{p['dosya_adi'] or p['secenek'].split('-')[-1]}-{(p.get('hf_model') or p['secenek']).split('/')[-1]}"
        isler.append((no, {"zaman": time.time(), "p": p, "parcalar": [{"durum": "gonderilmedi"} for _ in range(p["adet"])]}))
    defter["isler"].update(isler)
    del defter["teklifler"][teklif_no]      # bir onay, bir kullanım
    _yaz(defter)
    for no, is_ in isler:
        if len(isler) > 1:
            print(f"{no}: {_ozet(is_['p'])['servis']}")
        girdiler = [ham[g["yol"]] for g in is_["p"]["girdiler"]]
        if is_["p"].get("bolge"):
            girdiler[0] = ("image/png", S.tuvale_koy(girdiler[0][1], is_["p"]["oran"] or None))
        _gonder(defter, is_, girdiler)
    son = time.time() + BEKLEME
    for no, is_ in isler:
        _bekle(defter, is_, son)
    rapor = "\n\n".join(_rapor(no, is_) for no, is_ in isler)
    if len(isler) > 1 and SECENEK[pler[0]["secenek"]]["tur"] == "gorsel":
        kareler = [(p.get("hf_model") or SECENEK[p["secenek"]]["ad"], b["dosya"]) for _, i in isler for p in [i["p"]] for b in i["parcalar"] if b["durum"] == "bitti"]
        if len(kareler) > 1:
            if pler[0]["girdiler"]:
                kareler.insert(0, ("Özgün", pler[0]["girdiler"][0]["yol"]))
            hedef = cikti_yolu("karsilastirma", "png")
            hedef.write_bytes(S.tablo(kareler))
            rapor += f"\n\nYan yana karşılaştırma: {hedef}"
    return rapor


def _gonder(defter: dict, is_: dict, girdiler: list) -> None:
    """İşin parçalarını servise gönderir. Her parça gönderilmeden önce deftere yazılır."""
    p = is_["p"]
    s = SECENEK[p["secenek"]]
    for b in is_["parcalar"]:
        b["durum"] = "gonderiliyor"
        _yaz(defter)
        try:
            y = servisler.BASLAT[s["servis"]]({**p, "s": s}, girdiler)
            if "veri" in y:
                _kaydet(is_, b, y["veri"])
                b["ucret"] = y.get("ucret")
            else:
                b.update(durum="suruyor", **y)
        except servisler.Belirsiz as e:
            b.update(durum="belirsiz", hata=str(e))
        except (servisler.Reddedildi, servisler.Basarisiz) as e:
            b.update(durum="hata", hata=str(e))
        except Exception as e:  # noqa: BLE001 - ücretli isteğin sonucu ne olursa olsun deftere yazılır
            b.update(durum="belirsiz", hata=f"Yanıt işlenemedi: {type(e).__name__}: {str(e)[:200]}")
        _yaz(defter)
        if b["durum"] in ("hata", "belirsiz"):
            break                            # bu modelin kalan parçaları gönderilmez


def medya_sonuc(is_no: str = "") -> str:
    """Yarım kalan işin dosyasını alır; numara verilmezse son işleri listeler. Yeni ücret çıkarmaz."""
    defter = _oku()
    if is_no:
        if is_no not in defter["isler"]:
            raise ValueError("Bu klasörde öyle bir iş yok.")
        _bekle(defter, defter["isler"][is_no], time.time() + BEKLEME)
        return _rapor(is_no, defter["isler"][is_no])
    son = sorted(defter["isler"].items(), key=lambda x: -x[1]["zaman"])[:10]
    return "\n\n".join(_rapor(k, i) for k, i in son) or "Bu klasörde henüz iş yok."
