"""PowerPoint'i seslendirilmiş videoya çevirir

Kullanım: python kodlar/18-sunum/anlatim_slayttan.py [dosya]
  dosya: varsayılan ornek/sunum.pptx
Kurulum: pip install python-pptx pypdfium2 edge-tts
Gerekir: LibreOffice
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


def sure_bul(dosya):
    """Ses/video süresi (saniye)"""
    import subprocess
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", dosya]))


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


import pypdfium2, subprocess
from pptx import Presentation
dosya = A(1, "ornek/sunum.pptx"); subprocess.run(["soffice", "--headless", f"-env:UserInstallation=file:///tmp/lo{os.getpid()}", "--convert-to", "pdf", "--outdir", "cikti/_v", dosya], check=True, capture_output=True); S = pypdfium2.PdfDocument("cikti/_v/" + os.path.basename(dosya).rsplit(".", 1)[0] + ".pdf"); V = []
for i, s in enumerate(Presentation(dosya).slides):
    k = f"cikti/sv{i}"; S[i].render(scale=2).to_pil().save(k + ".png"); n = s.notes_slide.notes_text_frame.text if s.has_notes_slide else ""; seslendir(n or ". ".join(x.text_frame.text for x in s.shapes if x.has_text_frame) or "Sıradaki slayt.", k + ".wav")
    ff("-loop", "1", "-i", k + ".png", "-i", k + ".wav", "-vf", "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:-1:-1,format=yuv420p", "-af", "apad", "-t", sure_bul(k + ".wav") + .8, "-r", "25", k + ".mp4"); V.append(f"file 'sv{i}.mp4'\n")
open("cikti/sv.txt", "w").write("".join(V)); ff("-f", "concat", "-safe", "0", "-i", "cikti/sv.txt", "-c", "copy", "cikti/slayt_video.mp4")
