"""Metni sese çevirir. Önce bilgisayarın kurulu sesi (ücretsiz, yerel), yoksa Evren'in ses modeli. Çıktı MP3."""
from __future__ import annotations

import array
import asyncio
import io
import re
import sys
import wave

import evren_sdk
import evren_yerel as yerel
import ortak as o

_BIT = 64


def hazirla(t: str) -> str:
    """Okunduğunda anlamsız olan işaretleri çıkarır."""
    t = re.sub(r"```.*?```", " ", t, flags=re.S)
    t = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"https?://\S+", " ", t)
    t = re.sub(r"\s*\[\d+(?:\s*[-,–]\s*\d+)*\]", "", t)
    t = re.sub(r"^\s*(#+|[-*•▪]|>|\|)\s*", "", t, flags=re.M)
    t = re.sub(r"[*_`|]+", " ", t)
    return re.sub(r"[ \t]+", " ", re.sub(r"\s*\n\s*", "\n", t)).strip()


def _mp3(wav: bytes) -> tuple[bytes, float]:
    import lameenc

    with wave.open(io.BytesIO(wav)) as w:
        kanal, bit, hiz = w.getnchannels(), w.getsampwidth(), w.getframerate()
        veri = w.readframes(w.getnframes())
    if bit != 2:
        raise RuntimeError(f"Beklenmeyen ses biçimi ({bit * 8} bit).")
    if kanal > 1:                                     # tek kanala indir
        d = array.array("h", veri)
        if sys.byteorder == "big":
            d.byteswap()
        veri = array.array("h", (sum(d[i:i + kanal]) // kanal for i in range(0, len(d) - kanal + 1, kanal))).tobytes()
    k = lameenc.Encoder()
    k.set_bit_rate(_BIT)
    k.set_in_sample_rate(hiz)
    k.set_out_sample_rate(24000)                      # sabit hız: parçalar yeniden kodlanmadan art arda eklenebilir
    k.set_channels(1)
    k.set_quality(5)
    k.silence()
    return bytes(k.encode(veri) + k.flush()), len(veri) / 2 / hiz


def yerel_sesler() -> list[tuple[str, str]]:
    if sys.platform != "win32":
        return yerel.sesler()
    try:
        from winrt.windows.media.speechsynthesis import SpeechSynthesizer
        return [(v.display_name, v.language) for v in SpeechSynthesizer.all_voices]
    except (ImportError, OSError):
        return []


def _yerel_ses(metin: str, ad: str, hiz: float) -> bytes:
    if sys.platform != "win32":
        return yerel.seslendir(metin, ad, hiz)
    from winrt.windows.media.speechsynthesis import SpeechSynthesizer
    from winrt.windows.storage.streams import DataReader

    async def yap():
        s = SpeechSynthesizer()
        s.voice = next(v for v in SpeechSynthesizer.all_voices if v.display_name == ad)
        s.options.speaking_rate = min(6.0, max(0.5, hiz))
        akis = await s.synthesize_text_to_stream_async(metin)
        oku = DataReader(akis.get_input_stream_at(0))
        await oku.load_async(akis.size)
        b = bytearray(akis.size)
        oku.read_bytes(b)
        return bytes(b)
    return asyncio.run(yap())


def motor_sec(secim: str, dil: str, ses: str = "") -> tuple[str, str]:
    """(motor, ses adı). Yerel ses o dilde yoksa ve izin varsa Evren'e geçer."""
    if secim not in ("otomatik", "yerel", "evren"):
        raise ValueError("ses_motoru otomatik, yerel veya evren olmalı.")
    if secim != "evren":
        var = yerel_sesler()
        aday = [v for v in var if ses and o.katla(ses) in o.katla(v[0])] or [v for v in var if v[1].lower().startswith(dil or "tr")]
        if aday:
            return "yerel", aday[0][0]
        if secim == "yerel":
            raise RuntimeError(
                f"Bu bilgisayarda {o.DILLER.get(dil, dil)} ses kurulu değil. Ücretsiz: {yerel.SES_TARIF}. "
                "Kurulu sesler: " + (", ".join(f"{a} ({d})" for a, d in var) or "yok"))
    if hasattr(evren_sdk, "ses_oku"):
        return "evren", ses or "default"
    raise RuntimeError(f"{o.DILLER.get(dil, dil)} ses yok. Ücretsiz: {yerel.SES_TARIF} "
                       "veya Evren sesi için NogAi Studio'yu 1.2.0 veya üstüne güncelleyin.")


def _parcalar(metin: str) -> list[str]:
    return [p.strip() for p in o.parcala(hazirla(metin), 1200) if re.search(r"\w", p)]


def eksik_harf(metin: str, motor: str, ad: str, hiz: float) -> int:
    """Daha önce seslendirilmemiş, yani gerçekten gönderilecek karakter sayısı."""
    return sum(len(p) for p in _parcalar(metin) if o.al(o.anahtar("ses", 1, motor, ad, hiz, p)) is None)


def seslendir(metin: str, motor: str, ad: str, hiz: float = 1.0, ilerleme: str = "") -> tuple[bytes, float]:
    parcalar = _parcalar(metin)
    if not parcalar:
        raise ValueError("Seslendirilecek metin yok.")
    bitti = [0]

    def bir(p):
        a = o.anahtar("ses", 1, motor, ad, hiz, p)
        if (m := o.al(a)) is not None:
            o.say("onbellek")
            sure = o.al(a + "s") or 0
        else:
            if motor == "yerel":
                w = _yerel_ses(p, ad, hiz)
            else:
                o.say("istek")
                w = evren_sdk.ses_oku(p, ses=ad, bicim="wav", hiz=hiz, tohum=7)   # aynı tohum: ses parçadan parçaya değişmesin
            m, sure = _mp3(w)
            o.koy(a, m)
            o.koy(a + "s", sure)
        bitti[0] += 1
        if len(parcalar) > 3:
            print(f"{ilerleme or 'Seslendirme'}: {bitti[0]}/{len(parcalar)}")
        return m, sure

    r = o.paralel(bir, parcalar, 1 if motor == "yerel" else 3)
    return b"".join(m for m, _ in r), sum(s for _, s in r)
