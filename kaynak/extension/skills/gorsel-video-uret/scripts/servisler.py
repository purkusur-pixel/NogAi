"""Resmi API istemcileri. Her servis iki işlev sunar:

baslat(p, girdiler) -> {"veri": bytes} veya {"dis_no": str, ...}   (ücretli istek; asla yeniden denenmez)
yokla(kayit)        -> None (sürüyor) veya {"veri": bytes, "ucret": float | None}
Servislerin güvenlik ayarları hiçbir istekte gevşetilmez.
"""
from __future__ import annotations

import base64
import json
import socket
import urllib.error
import urllib.parse
import urllib.request
import uuid

from evren_sdk import ayar

ADRES = {
    "cloudflare": "https://api.cloudflare.com/client/v4",
    "openai": "https://api.openai.com/v1",
    "bfl": "https://api.bfl.ai/v1",
    "google": "https://generativelanguage.googleapis.com/v1beta",
    "runway": "https://api.dev.runwayml.com/v1",
}
KALITE = {"dusuk": "low", "orta": "medium", "yuksek": "high"}
RUNWAY_ORAN = {"16:9": "1280:720", "9:16": "720:1280", "4:3": "1104:832", "3:4": "832:1104", "1:1": "960:960", "21:9": "1584:672"}
OPENAI_BOY = {"1:1": "1024x1024", "3:2": "1536x1024", "2:3": "1024x1536"}
PIKSEL = {"1:1": (1024, 1024), "3:2": (1216, 832), "2:3": (832, 1216), "4:3": (1152, 896), "3:4": (896, 1152), "16:9": (1344, 768), "9:16": (768, 1344)}


def piksel(oran: str) -> tuple[int, int]:
    """Oranın piksel karşılığı; "1920x480" gibi doğrudan ölçü de olabilir."""
    if "x" in oran:
        en, boy = oran.split("x")
        return int(en), int(boy)
    return PIKSEL[oran]


class Reddedildi(RuntimeError):
    """İstek servise ulaşmadı veya servis kabul etmedi; üretim başlamadı."""


class Basarisiz(RuntimeError):
    """Servis işi başlattı ama sonuç vermedi."""


class Belirsiz(RuntimeError):
    """İstek gönderildi, yanıt alınamadı. Ücretlendirilmiş olabilir."""


class _Yonlendirme(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        yeni = super().redirect_request(req, fp, code, msg, headers, newurl)
        if yeni and urllib.parse.urlsplit(newurl).netloc != urllib.parse.urlsplit(req.full_url).netloc:
            for b in ("Authorization", "X-goog-api-key", "X-key"):   # anahtar başka sunucuya gitmez
                yeni.headers.pop(b, None)
        return yeni


_acici = urllib.request.build_opener(_Yonlendirme)


def _http(adres: str, basliklar: dict | None = None, govde: bytes | None = None, sure: int = 60) -> bytes:
    gonderim = govde is not None
    req = urllib.request.Request(adres, data=govde, headers=basliklar or {}, method="POST" if gonderim else "GET")
    try:
        with _acici.open(req, timeout=sure) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        metin = e.read()[:600].decode("utf-8", "replace")
        ipucu = {400: "Servis isteği kabul etmedi; içerik kuralı veya geçersiz ayar olabilir.", 401: "Anahtar geçersiz.",
                 402: "Hesapta bakiye yok.", 403: "Anahtarın bu işe izni yok veya hesap doğrulanmamış.",
                 404: "Model bu hesaba açık değil veya kaldırılmış.", 422: "Servis isteği kabul etmedi; içerik kuralı veya geçersiz ayar olabilir.",
                 429: "Kota doldu veya çok sık istek gönderildi."}.get(e.code, "")
        sinif = Belirsiz if gonderim and e.code >= 500 else Reddedildi
        raise sinif(f"{urllib.parse.urlsplit(adres).netloc} {e.code}. {ipucu} {metin}") from None
    except (urllib.error.URLError, OSError) as e:
        neden = getattr(e, "reason", e)
        ulasmadi = isinstance(neden, (socket.gaierror, ConnectionRefusedError))
        raise (Belirsiz if gonderim and not ulasmadi else Reddedildi)(
            f"{urllib.parse.urlsplit(adres).netloc}: bağlantı kurulamadı veya koptu ({neden}).") from None


def _json(*a, **k) -> dict:
    return json.loads(_http(*a, **k))


def _gonder(adres: str, basliklar: dict, veri: dict, sure: int = 120) -> dict:
    return _json(adres, {**basliklar, "Content-Type": "application/json"}, json.dumps(veri).encode(), sure)


def _form(alanlar: dict, dosyalar: list) -> tuple[bytes, str]:
    s = "evren" + uuid.uuid4().hex
    g = b"".join(f'--{s}\r\nContent-Disposition: form-data; name="{a}"\r\n\r\n{d}\r\n'.encode() for a, d in alanlar.items())
    for ad, (tur, veri) in dosyalar:
        g += (f'--{s}\r\nContent-Disposition: form-data; name="{ad}"; filename="girdi.{tur.split("/")[1]}"\r\n'
              f"Content-Type: {tur}\r\n\r\n").encode() + veri + b"\r\n"
    return g + f"--{s}--\r\n".encode(), f"multipart/form-data; boundary={s}"


def indir(adres: str) -> bytes:
    if not adres.startswith("https://"):
        raise Basarisiz("Servis güvenli olmayan bir indirme adresi verdi.")
    return _http(adres, sure=600)


def _b64(tur_veri) -> str:
    return base64.b64encode(tur_veri[1]).decode()


# --- Cloudflare ---------------------------------------------------------------

def cloudflare_baslat(p, girdiler):
    en, boy = piksel(p["oran"])
    alan = {"prompt": p["istek"], "width": en, "height": boy}
    if p["s"].get("adim"):
        alan["steps"] = p["s"]["adim"]
    govde, tur = _form(alan, [(f"input_image_{i}", g) for i, g in enumerate(girdiler)])
    y = json.loads(_http(f"{ADRES['cloudflare']}/accounts/{urllib.parse.quote(ayar('CF_ACCOUNT_ID').strip(), safe='')}/ai/run/{p['s']['model']}",
                         {"Authorization": "Bearer " + ayar("CF_API_TOKEN").strip(), "Content-Type": tur}, govde, 300))
    g = (y.get("result") or {}).get("image")
    if not g:
        raise Basarisiz("Cloudflare yanıtında görsel yok.")
    return {"veri": base64.b64decode(g)}


# --- OpenAI -------------------------------------------------------------------

def openai_baslat(p, girdiler):
    b = {"Authorization": "Bearer " + ayar("OPENAI_API_KEY").strip()}
    alan = {"model": p["s"]["model"], "prompt": p["istek"], "size": OPENAI_BOY[p["oran"]], "quality": KALITE[p["kalite"]], "output_format": "png"}
    if girdiler:
        govde, tur = _form(alan, [("image[]", g) for g in girdiler])
        y = _json(ADRES["openai"] + "/images/edits", {**b, "Content-Type": tur}, govde, 600)
    else:
        y = _gonder(ADRES["openai"] + "/images/generations", b, alan, 600)
    if not y.get("data"):
        raise Basarisiz("OpenAI yanıtında görsel yok.")
    u = y.get("usage") or {}
    gi = u.get("input_tokens_details") or {}
    ucret = (u["output_tokens"] * 30 + gi.get("image_tokens", 0) * 8 + gi.get("text_tokens", 0) * 5) / 1e6 if u.get("output_tokens") else None
    return {"veri": base64.b64decode(y["data"][0]["b64_json"]), "ucret": ucret}


# --- Black Forest Labs --------------------------------------------------------

def bfl_baslat(p, girdiler):
    veri = {"prompt": p["istek"], "aspect_ratio": p["oran"], "resolution": p["boy"].lower(), "output_format": "png"} if p["s"]["model"].endswith("klein") else {
        "prompt": p["istek"], "aspect_ratio": p["oran"], "resolution": p["boy"].lower(), "grounding": False}
    if girdiler:
        veri["images"] = [_b64(g) for g in girdiler]
    y = _gonder(f"{ADRES['bfl']}/{p['s']['model']}", {"x-key": ayar("BFL_API_KEY").strip()}, veri)
    return {"dis_no": y["id"], "yoklama": y.get("polling_url") or "", "ucret": y["cost"] / 100 if y.get("cost") is not None else None}


def bfl_yokla(k):
    a = k.get("yoklama") or ""
    u = urllib.parse.urlsplit(a)
    if u.scheme != "https" or not (u.hostname or "").endswith(".bfl.ai"):   # anahtar yalnızca BFL sunucusuna gider
        a = f"{ADRES['bfl']}/get_result?id=" + urllib.parse.quote(k["dis_no"])
    y = _json(a, {"x-key": ayar("BFL_API_KEY").strip()})
    d = y.get("status")
    if d == "Ready":
        return {"veri": indir(y["result"]["sample"]), "ucret": y["cost"] / 100 if y.get("cost") is not None else k.get("ucret")}
    if d in ("Request Moderated", "Content Moderated"):
        raise Basarisiz("FLUX içerik kuralları nedeniyle üretmedi.")
    if d in ("Error", "Task not found", "No Card Generated"):
        raise Basarisiz(f"FLUX işi tamamlamadı ({d}).")
    return None


# --- Google (Interactions API) ------------------------------------------------

def _google_baslik():
    return {"x-goog-api-key": ayar("GEMINI_API_KEY").strip()}


def _google_sonuc(y, tur):
    """Tamamlanmış etkileşimden veriyi çıkarır; sürüyorsa None."""
    d = y.get("status")
    if d in ("in_progress", "queued"):
        return None
    for adim in reversed(y.get("steps") or []):
        if adim.get("type") != "model_output":
            continue
        for ic in reversed(adim.get("content") or []):
            if ic.get("type") != tur:
                continue
            if ic.get("data"):
                return {"veri": base64.b64decode(ic["data"])}
            if ic.get("uri"):
                return _google_dosya(ic["uri"])
    raise Basarisiz(f"Google sonuç vermedi (durum: {d}). İçerik kuralı engellemiş olabilir. {str(y.get('error') or '')[:300]}")


def _google_dosya(uri):
    no = urllib.parse.urlsplit(uri).path.split("/files/")[-1].split(":")[0].strip("/")
    b = _google_baslik()
    d = _json(f"{ADRES['google']}/files/{urllib.parse.quote(no, safe='')}", b).get("state")
    if d == "FAILED":
        raise Basarisiz("Google videoyu hazırlayamadı.")
    if d != "ACTIVE":
        return None
    return {"veri": _http(f"{ADRES['google']}/files/{urllib.parse.quote(no, safe='')}:download?alt=media", b, sure=600)}


def google_baslat(p, girdiler):
    video = p["s"]["tur"] == "video"
    veri = {"model": p["s"]["model"], "store": video,
            "input": [{"type": "image", "mime_type": g[0], "data": _b64(g)} for g in girdiler] + [{"type": "text", "text": p["istek"]}]}
    if video:
        veri["response_format"] = {"type": "video", "resolution": p["boy"], "delivery": "uri"}
        if p.get("onceki"):
            veri["previous_interaction_id"] = p["onceki"]
            gorev = "edit"
        else:
            veri["response_format"] |= {"aspect_ratio": p["oran"], "duration": f"{p['sure']}s"}
            gorev = "image_to_video" if girdiler else "text_to_video"
        veri["generation_config"] = {"video_config": {"task": gorev}}
    else:
        veri["response_format"] = {"type": "image", "aspect_ratio": p["oran"], "image_size": p["boy"], "mime_type": "image/jpeg"}
    y = _gonder(ADRES["google"] + "/interactions", _google_baslik(), veri, 900)
    if video and y.get("id"):
        return {"dis_no": y["id"]}         # önce numara deftere yazılır, sonra indirilir
    s = _google_sonuc(y, p["s"]["tur"] == "video" and "video" or "image")
    if not s:
        raise Basarisiz("Google sonuç vermedi.")
    return s


def google_yokla(k):
    return _google_sonuc(_json(f"{ADRES['google']}/interactions/{urllib.parse.quote(k['dis_no'], safe='')}", _google_baslik(), sure=300), "video")


# --- Runway -------------------------------------------------------------------

def _runway_baslik():
    return {"Authorization": "Bearer " + ayar("RUNWAY_API_KEY").strip(), "X-Runway-Version": "2024-11-06"}


def runway_baslat(p, girdiler):
    veri = {"model": p["s"]["model"], "promptText": p["istek"], "ratio": RUNWAY_ORAN[p["oran"]], "duration": p["sure"]}
    if girdiler:
        veri["promptImage"] = f"data:{girdiler[0][0]};base64,{_b64(girdiler[0])}"
    y = _gonder(f"{ADRES['runway']}/{'image_to_video' if girdiler else 'text_to_video'}", _runway_baslik(), veri)
    return {"dis_no": y["id"]}


def runway_yokla(k):
    y = _json(f"{ADRES['runway']}/tasks/{urllib.parse.quote(k['dis_no'], safe='')}", _runway_baslik())
    d, kredi = y.get("status"), (y.get("cost") or {}).get("credits")
    if d == "SUCCEEDED":
        return {"veri": indir(y["output"][0]), "ucret": kredi / 100 if kredi is not None else None}
    if d in ("FAILED", "CANCELLED"):
        icerik = str(y.get("failureCode") or "").startswith("SAFETY")
        raise Basarisiz("Runway içerik kuralları nedeniyle üretmedi." if icerik else f"Runway işi tamamlamadı: {y.get('failure') or d}")
    return None


BASLAT = {"cloudflare": cloudflare_baslat, "openai": openai_baslat, "bfl": bfl_baslat, "google": google_baslat, "runway": runway_baslat}
YOKLA = {"bfl": bfl_yokla, "google": google_yokla, "runway": runway_yokla}


# --- Hugging Face (Inference Providers) ---------------------------------------
# Resmi huggingface_hub kütüphanesi kullanılır; sağlayıcıyı o seçilen modele göre yönlendirir.

HF_GOREV = {("gorsel", False): "text-to-image", ("gorsel", True): "image-to-image", ("video", False): "text-to-video", ("video", True): "image-to-video"}
HF_YASAK = ("not-for-all-audiences", "nsfw", "faceswap", "face-swap", "face_swap", "deepfake", "undress", "nudify")


def _hf_kitap():
    import os
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    import huggingface_hub
    return huggingface_hub


def _hf_anahtar() -> str:
    return str(ayar("HF_TOKEN", " ")).strip()


def _hf_uygunsuz(kimlik: str, etiketler) -> bool:
    return any(y in " ".join([kimlik, *(etiketler or [])]).lower() for y in HF_YASAK)


def hf_bak(model: str, gorev: str) -> dict:
    """Modelin bu görevi yapan canlı sağlayıcısını bulur. Ücretsizdir."""
    h = _hf_kitap()
    try:
        m = h.HfApi(token=_hf_anahtar() or False).model_info(model, expand=["inferenceProviderMapping", "tags"], timeout=30)
    except OSError as e:
        raise ValueError(f"Hugging Face'te bakılamadı ({str(e).splitlines()[0][:200]})") from None
    if _hf_uygunsuz(model, m.tags):
        raise ValueError("bu model yetişkin içeriği veya yüz değiştirme için işaretli, kullanılmaz")
    from huggingface_hub.inference._providers import PROVIDERS
    canli = [x for x in m.inference_provider_mapping or [] if x.status == "live" and x.task in PROVIDERS.get(x.provider, {})]
    x = next((x for x in canli if x.task == gorev), None)
    if not x:
        raise ValueError(f"{gorev} için çalışan sağlayıcısı yok" + (f" (yapabildikleri: {', '.join(sorted({x.task for x in canli}))})" if canli else "; bu model Hugging Face üzerinden çalıştırılamıyor"))
    return {"saglayici": x.provider, "lisans": next((t[8:] for t in m.tags or [] if t.startswith("license:")), "belirtilmemiş")}


def hf_listele(gorev: str, ara: str, adet: int) -> list:
    h = _hf_kitap()
    try:
        l = list(h.HfApi(token=_hf_anahtar() or False).list_models(pipeline_tag=gorev, inference_provider="all", search=ara or None, sort="likes",
                                                                 limit=adet * 2, expand=["likes", "tags"]))
    except OSError as e:
        raise RuntimeError(f"Hugging Face'e ulaşılamadı: {str(e).splitlines()[0][:200]}") from None
    return [{"model": m.id, "begeni": m.likes, "lisans": next((t[8:] for t in m.tags or [] if t.startswith("license:")), "belirtilmemiş")}
            for m in l if not _hf_uygunsuz(m.id, m.tags)][:adet]


def hf_baslat(p, girdiler):
    h = _hf_kitap()
    i = h.InferenceClient(provider=p["hf_saglayici"], api_key=_hf_anahtar(), timeout=900)
    model, video = p["hf_model"], p["s"]["tur"] == "video"
    try:
        if video:
            return {"veri": i.image_to_video(girdiler[0][1], prompt=p["istek"], model=model) if girdiler else i.text_to_video(p["istek"], model=model)}
        g = i.image_to_image(girdiler[0][1], prompt=p["istek"], model=model) if girdiler else i.text_to_image(p["istek"], model=model)
    except h.errors.HfHubHTTPError as e:
        kod = getattr(e.response, "status_code", 0)
        ipucu = {401: "Token geçersiz.", 402: "Hugging Face krediniz yok.", 403: "Token'da Inference Providers izni yok.", 429: "Çok sık istek."}.get(kod, "")
        raise (Belirsiz if kod >= 500 or not kod else Reddedildi)(f"Hugging Face {kod}. {ipucu} {str(e)[:400]}") from None
    except (OSError, h.errors.InferenceTimeoutError) as e:
        raise Belirsiz(f"Hugging Face yanıtı alınamadı: {str(e)[:300]}") from None
    import io
    b = io.BytesIO()
    g.save(b, "PNG")
    return {"veri": b.getvalue()}


BASLAT["hf"] = hf_baslat


# --- ChatGPT aboneliği (Codex programı) ----------------------------------------

def codex_baslat(p, girdiler):
    import codex
    return codex.baslat(p, girdiler)


BASLAT["codex"] = codex_baslat
