"""EVREN skill SDK'sı: bir skill'in NogAi Studio ile konuştuğu küçük arayüz.

Skill kodunda kullanım:

    from evren_sdk import ayar, cikti_yolu, girdi_yolu, llm

    def ozet_cikar(dosya: str) -> str:
        metin = girdi_yolu(dosya).read_text(encoding="utf-8")
        return llm(f"Şunu özetle:\\n{metin}")

Bu modül yalnızca standart kütüphaneyi kullanır. NogAi Studio dışında
çalıştırıldığında ayarları ortam değişkenlerinden okur.
"""
from __future__ import annotations

import base64
import json
import mimetypes
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

_baglam: dict = {}


def _kur(baglam: dict) -> None:
    _baglam.clear()
    _baglam.update(baglam or {})


def ayar(ad: str, varsayilan=None):
    """Kullanıcının skill ayarlarına girdiği değeri döndürür."""
    deger = (_baglam.get("ayarlar") or {}).get(ad)
    if deger in (None, ""):
        deger = os.environ.get(ad)
    if deger in (None, ""):
        if varsayilan is None:
            raise RuntimeError(
                f"'{ad}' ayarı boş. NogAi Ayarları > Skill'ler bölümünden bu skill'in ayarına girin."
            )
        return varsayilan
    return deger


def turbo() -> bool:
    """Kullanıcı Turbo modunu açtıysa True. Salt okunur; skill Turbo'yu açamaz.

    True iken proje klasöründeki geri alınabilir işler için ayrıca onay istemeyin.
    Ücretli servis, dışarıya gönderme, yayımlama, proje dışında değişiklik ve geri
    alınamayan silme için Turbo açıkken de onay isteyin.
    """
    return _baglam.get("turbo") is True


# Koşulları web sayfasının otomatik kullanılmasına izin vermeyen yapay zekâ siteleri. Resmi yolları API veya komuttur.
_YZ_SITELERI = ("chatgpt.com", "chat.openai.com", "sora.com", "gemini.google.com", "aistudio.google.com", "notebooklm.google.com", "notebook.google.com", "labs.google",
                "claude.ai", "chat.deepseek.com", "copilot.microsoft.com", "m365.cloud.microsoft", "grok.com", "perplexity.ai", "midjourney.com",
                "chat.mistral.ai", "meta.ai", "poe.com", "chat.qwen.ai", "kimi.com")


def yz_sitesi(adres: str) -> str:
    """Adres bir yapay zekâ sohbet veya üretim sitesiyse site adını, değilse boş yazı döndürür."""
    from urllib.parse import urlsplit
    try:
        h = (urlsplit(adres).hostname or "").lower().rstrip(".")
    except ValueError:
        return ""
    return next((s for s in _YZ_SITELERI if h == s or h.endswith("." + s)), "")


def yz_reddet(adres: str) -> None:
    """Yapay zekâ sitesiyse açıklamalı hata verir."""
    if s := yz_sitesi(adres):
        raise ValueError(f"{s} otomatik kullanılamaz: servisin koşulları web sayfasının programla kullanılmasına izin vermiyor, hesap kısıtlanabilir. "
                         "Resmi yol API anahtarı veya servisin komut satırı programıdır (Ayarlar > Model ve API).")


def calisma_klasoru() -> Path:
    return Path(_baglam.get("calisma_klasoru") or os.getcwd())


def cikti_klasoru() -> Path:
    p = Path(_baglam.get("cikti_klasoru") or (calisma_klasoru() / "ciktilar"))
    p.mkdir(parents=True, exist_ok=True)
    return p


def girdi_yolu(yol: str) -> Path:
    """Göreli yolu önce çalışma, sonra çıktı klasöründe arar."""
    p = Path(str(yol)).expanduser()
    if not p.is_absolute():
        for kok in (calisma_klasoru(), cikti_klasoru()):
            if (kok / p).exists():
                p = kok / p
                break
        else:
            p = calisma_klasoru() / p
    if not p.exists():
        raise FileNotFoundError(f"Dosya bulunamadı: {yol}")
    return p.resolve()


def docx_metni(yol) -> str:
    """Word belgesinin tüm metni. python-docx'in paragraph.text değeri içerik denetimlerindeki
    (atıf, kaynakça, içindekiler) yazıyı atlar; burada onlar da okunur. Tablo satırları ' | ' ile ayrılır."""
    import zipfile
    from xml.etree import ElementTree as E
    w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with zipfile.ZipFile(str(yol)) as z:
        govde = E.fromstring(z.read("word/document.xml")).find(w + "body")
    atla = {w + "del", w + "moveFrom", w + "instrText", "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"}

    def yazi(e):
        if e.tag in atla:
            return ""
        if e.tag == w + "t":
            return e.text or ""
        if e.tag == w + "tab":
            return "\t"
        if e.tag in (w + "br", w + "cr"):
            return "\n"
        return "" if e.tag in (w + "pPr", w + "rPr") else "".join(map(yazi, e))

    def bloklar(e):
        for c in e:
            if c.tag == w + "p":
                yield yazi(c)
            elif c.tag == w + "tbl":
                for r in c.iter(w + "tr"):
                    yield " | ".join(" ".join(x for x in bloklar(h) if x) for h in r.iter(w + "tc"))
            elif c.tag not in atla:
                yield from bloklar(c)
    return "\n".join(bloklar(govde))


def cikti_yolu(ad: str, uzanti: str = "") -> Path:
    """Çıktı klasörü içinde güvenli bir yol döndürür; klasör dışına çıkmaz.

    Aynı adda dosya varsa üzerine yazmaz, sonuna sayı ekler.
    """
    parca = Path(str(ad or "cikti")).name
    parca = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", parca).strip(" .") or "cikti"
    if uzanti:
        uzanti = "." + uzanti.lstrip(".")
        if not parca.lower().endswith(uzanti.lower()):
            parca += uzanti
    hedef = cikti_klasoru() / parca
    sayac = 2
    while hedef.exists():
        hedef = cikti_klasoru() / f"{Path(parca).stem}-{sayac}{Path(parca).suffix}"
        sayac += 1
    return hedef


_kullanim: list[dict] = []


def _baglanti(gorev: str) -> dict:
    """Göreve ayrılmış model bağlantısı: metin, gorsel, ocr, ses, konusma, siralama. '' ise skill'in ana modeli."""
    k = (_baglam.get("gorevler") or {}).get(gorev) if gorev else _baglam.get("llm")
    if k and k.get("model"):
        return k
    if not gorev and not _baglam.get("gorevler"):
        raise RuntimeError("Bu skill'in modele erişimi yok. skill.json içindeki 'izinler' listesine 'llm' ekleyin.")
    ad = {"ocr": "yazı okuma (OCR)", "ses": "ses tanıma", "gorsel": "görsel anlama", "konusma": "seslendirme", "siralama": "sıralama"}.get(gorev, "metin")
    raise RuntimeError(f"Bu iş için {ad} modeli yok. Ayarlar > Model ve API > Ek işler bölümünden Evren anahtarınızı girin veya model seçin.")


def _gonder(k: dict, yol: str, govde: bytes, tur: str, zaman_asimi: int, ham_bayt: bool = False):
    basliklar = {"Content-Type": tur}
    if k.get("api_key"):
        basliklar["Authorization"] = "Bearer " + k["api_key"]
    for deneme in range(4):
        req = urllib.request.Request(k["base_url"].rstrip("/") + yol, data=govde, headers=basliklar, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=zaman_asimi) as r:
                veri = r.read()
                if ham_bayt and "json" not in (r.headers.get("Content-Type") or ""):
                    _kullanim.append({"ad": k.get("ad", ""), "model": k["model"], "girdi": 0, "cikti": 0})
                    return veri
                ham = veri.decode("utf-8")
                veri = json.loads(ham) if "json" in (r.headers.get("Content-Type") or "json") else {"text": ham}
            break
        except urllib.error.HTTPError as e:
            metin = e.read()[:400].decode("utf-8", "replace")
            if e.code in (429, 502, 503) and deneme < 3:   # yoğunluk: kısa bekleyip yeniden dene
                bekle = e.headers.get("Retry-After") or ""
                time.sleep(min(60, int(bekle) if bekle.isdigit() else 3 * 2 ** deneme))
                continue
            raise RuntimeError(f"{k['model']} {e.code} döndürdü: {metin}") from None
        except urllib.error.URLError as e:
            raise RuntimeError(f"{k['base_url']} adresine ulaşılamadı: {e.reason}") from None
    u = veri.get("usage") or {} if isinstance(veri, dict) else {}
    _kullanim.append({"ad": k.get("ad", ""), "model": k["model"], "girdi": u.get("prompt_tokens") or 0, "cikti": u.get("completion_tokens") or 0})
    return veri


def _gorsel_adresi(g) -> str:
    if isinstance(g, (bytes, bytearray)):
        tur, veri = ("image/jpeg" if bytes(g[:2]) == b"\xff\xd8" else "image/png"), bytes(g)
    else:
        yol = girdi_yolu(g)
        tur, veri = mimetypes.guess_type(yol.name)[0] or "image/png", yol.read_bytes()
    return f"data:{tur};base64,{base64.b64encode(veri).decode()}"


def llm(istek: str, sistem: str = "", gorseller: list | None = None,
        sicaklik: float = 0.4, zaman_asimi: int = 300, gorev: str = "") -> str:
    """Modele tek bir istek gönderir ve metin yanıtı döndürür.

    gorev boşsa kullanıcının seçtiği model; "metin" ise özet, çeviri gibi ek işler
    için ayrılan ucuz model; "gorsel" ise görsel anlayan model kullanılır.
    """
    k = _baglanti(gorev)
    icerik: object = istek
    if gorseller:
        icerik = [{"type": "text", "text": istek}] + [
            {"type": "image_url", "image_url": {"url": _gorsel_adresi(g)}} for g in gorseller]
    sistem = "\n\n".join(x for x in (sistem, k.get("yonerge")) if x)
    mesajlar = ([{"role": "system", "content": sistem}] if sistem else []) + [
        {"role": "user", "content": icerik}]
    veri = _gonder(k, "/chat/completions", json.dumps(
        {"model": k["model"], "messages": mesajlar, "temperature": sicaklik}).encode("utf-8"), "application/json", zaman_asimi)
    return veri["choices"][0]["message"].get("content") or ""


def ocr(gorsel, yonerge: str = "", zaman_asimi: int = 300) -> str:
    """Bir sayfa görselindeki (dosya yolu veya bytes) yazıyı okur."""
    k = _baglanti("ocr")
    if k.get("sohbetle"):   # sağlayıcının OCR modeli yok: görsel anlayan model okur
        return llm(yonerge or "Görseldeki yazıyı olduğu gibi yaz. Tabloları Markdown tablosu yap. Yorum ekleme; okuyamadığın yere [okunamadı] yaz.",
                   gorseller=[gorsel], sicaklik=0, zaman_asimi=zaman_asimi, gorev="ocr")
    if "//api.mistral.ai/" in k["base_url"] + "/":
        y = _gonder(k, "/ocr", json.dumps({"model": k["model"], "document": {"type": "image_url", "image_url": _gorsel_adresi(gorsel)}}).encode("utf-8"), "application/json", zaman_asimi)
        return "\n\n".join(str(s.get("markdown") or "") for s in y.get("pages") or [])
    govde = {"model": k["model"], "image": _gorsel_adresi(gorsel)}
    if yonerge:
        govde["prompt"] = yonerge
    return str(_gonder(k, "/ocr", json.dumps(govde).encode("utf-8"), "application/json", zaman_asimi).get("text") or "")


def _srt(bolumler: list) -> str:
    def an(s):
        ms = round(float(s or 0) * 1000)
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    return "\n".join(f"{i}\n{an(b.get('start'))} --> {an(b.get('end'))}\n{str(b.get('text') or '').strip()}\n" for i, b in enumerate(bolumler, 1))


def ses_yaz(dosya, dil: str = "tr", bicim: str = "text", zaman_asimi: int = 1800):
    """Ses dosyasını yazıya çevirir. bicim: text, srt, verbose_json, diarized_json."""
    k = _baglanti("ses")
    yol = girdi_yolu(dosya)
    sinir = "evren" + os.urandom(12).hex()
    mistral, groq = ("//" + h + "/" in k["base_url"] + "/" for h in ("api.mistral.ai", "api.groq.com"))
    if bicim == "diarized_json" and groq:
        raise RuntimeError("Groq konuşmacıları ayırmaz. Ek işlerde Evren veya Mistral seçin.")
    sunucu = "json" if bicim == "text" else "verbose_json" if bicim == "srt" and groq else bicim
    alanlar = {"model": k["model"], "response_format": sunucu, **({"language": dil} if dil else {})}
    if mistral:   # Mistral'de zaman damgası ile dil birlikte verilemez
        alanlar = {"model": k["model"], **({"language": dil} if dil and bicim == "text" else {}),
                   **({"timestamp_granularities": "segment"} if bicim != "text" else {}), **({"diarize": "true"} if bicim == "diarized_json" else {})}
    govde = b"".join(f'--{sinir}\r\nContent-Disposition: form-data; name="{a}"\r\n\r\n{d}\r\n'.encode() for a, d in alanlar.items())
    tur = mimetypes.guess_type(yol.name)[0] or "audio/wav"
    govde += f'--{sinir}\r\nContent-Disposition: form-data; name="file"; filename="ses{yol.suffix}"\r\nContent-Type: {tur}\r\n\r\n'.encode() + yol.read_bytes() + f"\r\n--{sinir}--\r\n".encode()
    veri = _gonder(k, "/audio/transcriptions", govde, f"multipart/form-data; boundary={sinir}", zaman_asimi)
    if mistral and bicim == "diarized_json":
        for s in veri.get("segments") or []:
            s["speaker"] = s.get("speaker") or s.get("speaker_id")
    if bicim == "srt" and (mistral or groq):
        return _srt(veri.get("segments") or [])
    return veri if bicim.endswith("json") else str(veri.get("text") or "")


def ses_oku(metin: str, ses: str = "default", bicim: str = "wav", hiz: float = 1.0,
            tarif: str = "", tohum: int | None = None, zaman_asimi: int = 600) -> bytes:
    """Metni seslendirir, ses dosyasının baytlarını döndürür. bicim: mp3, wav, flac, opus, pcm."""
    k = _baglanti("konusma")
    govde = {"model": k["model"], "input": metin, "voice": ses, "response_format": bicim, "speed": hiz,
             **({"instructions": tarif} if tarif else {}), **({"seed": tohum} if tohum is not None else {})}
    veri = _gonder(k, "/audio/speech", json.dumps(govde).encode("utf-8"), "application/json", zaman_asimi, True)
    if not isinstance(veri, bytes) or not veri:
        raise RuntimeError(f"{k['model']} ses döndürmedi: {str(veri)[:300]}")
    return veri


def sirala(sorgu: str, belgeler: list[str], en_iyi: int | None = None, zaman_asimi: int = 120) -> list[tuple[int, float]]:
    """Belgeleri sorguya uygunluğa göre sıralar: [(belge sırası, puan)], en uygun başta."""
    k = _baglanti("siralama")
    veri = _gonder(k, "/rerank", json.dumps({"model": k["model"], "query": sorgu, "documents": belgeler,
                                              "top_n": en_iyi or len(belgeler)}).encode("utf-8"), "application/json", zaman_asimi)
    l = [(int(x["index"]), float(x.get("relevance_score", x.get("score", 0)))) for x in veri.get("results") or veri.get("data") or []]
    return sorted(l, key=lambda x: -x[1])[:en_iyi or None]


def model_gorsel_okur_mu() -> bool:
    return bool((_baglam.get("llm") or {}).get("gorsel"))


def svg_png(kaynak, genislik: int | None = None) -> bytes:
    """SVG metnini veya dosyasını PNG'ye çevirir (dış kaynaklara erişmeden)."""
    import resvg_py

    metin = kaynak if isinstance(kaynak, str) and "<svg" in kaynak else Path(kaynak).read_text(encoding="utf-8")
    # languages/font_size gibi seçenekler varsayılanda kalır; sistem yazı tipleri kullanılır.
    return bytes(resvg_py.svg_to_bytes(svg_string=metin, dpi=96, width=genislik, sans_serif_family="Arial"
                                       if os.name == "nt" or sys.platform == "darwin" else "DejaVu Sans"))
