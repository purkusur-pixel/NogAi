"""Sesle soru alıp sesle yanıtlar

Kullanım: python kodlar/15-dil-modeli/llm_sesli_asistan.py
Kurulum: pip install openai sounddevice soundfile faster-whisper edge-tts
Gerekir: mikrofon, LLM_KEY, model indirme
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

def sor(istem, model=None):
    """OpenAI uyumlu bir dil modeline sorar. LLM_KEY gerekli; LLM_URL ve LLM_MODEL isteğe bağlı."""
    from openai import OpenAI
    c = OpenAI(base_url=os.getenv("LLM_URL", "https://evren-llmapi.ssyz.org.tr/v1"), api_key=os.environ["LLM_KEY"])
    y = c.chat.completions.create(model=model or os.getenv("LLM_MODEL", "deepseek-v4.1-flash"), messages=[{"role": "user", "content": istem}])
    return y.choices[0].message.content


def seslendir(metin, dosya, erkek=False):
    """Metni sese çevirir: önce edge-tts (internet), olmazsa espeak-ng"""
    import subprocess
    try:
        import asyncio, edge_tts
        asyncio.run(edge_tts.Communicate(metin, "tr-TR-AhmetNeural" if erkek else "tr-TR-EmelNeural").save(dosya + ".mp3"))
        gecici = dosya + ".mp3"
    except Exception:
        gecici = dosya + ".tmp.wav"
        subprocess.run(["espeak-ng", "-v", "tr+m3" if erkek else "tr+f2", "-s", "150", "-w", gecici, metin], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", gecici, "-ar", "44100", "-ac", "2", dosya], check=True)
    os.remove(gecici)


import sounddevice as sd, soundfile as sf
from faster_whisper import WhisperModel
w = WhisperModel("small", compute_type="int8")
while input("Konuşmak için Enter, çıkmak için q: ") != "q":
    k = sd.rec(5 * 16000, 16000, 1); sd.wait(); sf.write("cikti/soru.wav", k, 16000); s = " ".join(p.text for p in w.transcribe("cikti/soru.wav", language="tr")[0]); y = sor("Kısa yanıtla: " + s); print("Sen:", s, "\nAsistan:", y); seslendir(y, "cikti/yanit.wav"); sd.play(*sf.read("cikti/yanit.wav")); sd.wait()
