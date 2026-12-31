"""Metni sesli okur ve dosyaya kaydeder

Kullanım: python kodlar/04-ses/ses_oku.py [metin]
  metin: varsayılan Merhaba, ben Python ile konuşuyorum.
Kurulum: pip install edge-tts
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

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


metin = A(1, "Merhaba, ben Python ile konuşuyorum."); metin = open(metin, encoding="utf-8").read() if os.path.exists(metin) else metin
seslendir(metin, "cikti/okuma.wav", erkek=A(2, "kadin") == "erkek")
