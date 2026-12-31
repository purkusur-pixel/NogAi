"""Bir aracı ayrı süreçte çalıştırır: kos.py <kod dosyası> [değerler]

Araç kodlarına dokunmadan onları NogAi Studio'ya bağlar:
- ffmpeg, ffprobe, tesseract, soffice, dot programlarını PATH'te olmasa da bulur
- "edge_tts" yerine Evren'in ses modelini (yoksa Windows sesini) koyar; metin başka servise gitmez
- dil modeli kullanımını token sayacına yazar
"""
import json
import os
import runpy
import shutil
import subprocess
import sys
import types
from pathlib import Path

BURASI = Path(__file__).resolve().parent
B = json.loads(os.environ.pop("EVREN_ARAC", "") or "{}")
WIN = os.name == "nt"
YERLER = {
    "tesseract": [r"%ProgramFiles%\Tesseract-OCR\tesseract.exe", r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe"],
    "soffice": [r"%ProgramFiles%\LibreOffice\program\soffice.exe", r"%ProgramFiles(x86)%\LibreOffice\program\soffice.exe"],
    "dot": [r"%ProgramFiles%\Graphviz\bin\dot.exe"],
}


def bul(ad):
    y = shutil.which(ad)
    if not y and not WIN:
        y = next((p for p in [f"/opt/homebrew/bin/{ad}", f"/usr/local/bin/{ad}", *(["/Applications/LibreOffice.app/Contents/MacOS/soffice"] if ad == "soffice" else [])] if os.path.exists(p)), None)
    if not y and WIN:
        y = next((p for p in map(os.path.expandvars, YERLER.get(ad, [])) if os.path.exists(p)), None)
    return y


def ffmpeg():
    y = bul("ffmpeg")
    if not y:
        try:
            import imageio_ffmpeg
            y = imageio_ffmpeg.get_ffmpeg_exe()
        except (ImportError, RuntimeError):
            pass
    return y


def programlari_bagla():
    """subprocess ile çağrılan programların yerini bulur; Windows'ta siyah pencere açtırmaz."""
    asil = subprocess.Popen

    class Popen(asil):
        def __init__(self, args, *a, **k):
            if isinstance(args, (list, tuple)) and args and not k.get("shell"):
                args = [str(x) for x in args]
                ad = args[0]
                if ad == "ffmpeg":
                    args[0] = ffmpeg() or ad
                elif ad == "ffprobe" and not bul(ad) and ffmpeg():
                    args[:1] = [sys.executable, "-X", "utf8", str(BURASI / "ffprobe.py")]
                    k["env"] = {**(k.get("env") or os.environ), "EVREN_FFMPEG": ffmpeg()}
                elif ad in YERLER:
                    args[0] = bul(ad) or ad
                    if ad == "tesseract":           # çok çekirdekte iş parçacıkları birbirini bekletip yavaşlatıyor
                        k["env"] = {**(k.get("env") or os.environ), "OMP_THREAD_LIMIT": "1"}
                    if ad == "soffice" and WIN:     # araçlardaki /tmp yolu Windows'ta yoktur
                        import tempfile
                        args = [f"-env:UserInstallation={Path(tempfile.gettempdir(), 'evren-lo').as_uri()}" if x.startswith("-env:UserInstallation=") else x for x in args]
            if WIN:
                k["creationflags"] = k.get("creationflags", 0) | subprocess.CREATE_NO_WINDOW
            super().__init__(args, *a, **k)

    subprocess.Popen = Popen


TARIF = {False: "Türkçe konuşan bir kadın sunucu. Sıcak, doğal ve anlaşılır.", True: "Türkçe konuşan bir erkek sunucu. Sakin, doğal ve anlaşılır."}


def _yerel_ses(metin, erkek):
    """Linux ve Mac'te kurulu Türkçe ses. Cinsiyet ayrımı yoktur; ikinci konuşmacı perdeyle ayrılır."""
    import evren_yerel
    tr = [ad for ad, dil in evren_yerel.sesler() if dil.lower().startswith("tr")]
    if not tr:
        raise RuntimeError("Türkçe ses kurulu değil")
    return evren_yerel.seslendir(metin, tr[0]), not erkek


def _windows_ses(metin, erkek):
    """Windows'ta kurulu Türkçe ses. (wav baytları, istenen cinsiyet mi)"""
    import asyncio

    from winrt.windows.media.speechsynthesis import SpeechSynthesizer, VoiceGender
    from winrt.windows.storage.streams import DataReader

    tr = [v for v in SpeechSynthesizer.all_voices if v.language.lower().startswith("tr")]
    if not tr:
        raise RuntimeError("Türkçe Windows sesi kurulu değil")
    istenen = VoiceGender.MALE if erkek else VoiceGender.FEMALE
    ses = next((v for v in tr if v.gender == istenen), tr[0])

    async def yap():
        s = SpeechSynthesizer()
        s.voice = ses
        akis = await s.synthesize_text_to_stream_async(metin)
        oku = DataReader(akis.get_input_stream_at(0))
        await oku.load_async(akis.size)
        b = bytearray(akis.size)
        oku.read_bytes(b)
        return bytes(b)
    return asyncio.run(yap()), ses.gender == istenen


def _parcala(metin, tavan=1200):
    import re
    out = [""]
    for c in re.split(r"(?<=[.!?…])\s+|\n+", metin):
        while len(c) > tavan:
            i = c.rfind(" ", 0, tavan)
            i = i if i > 0 else tavan
            out += [c[:i], ""]
            c = c[i:].strip()
        if len(out[-1]) + len(c) > tavan:
            out.append("")
        out[-1] = f"{out[-1]} {c}".strip()
    return [x for x in out if x]


def seslendir(metin, hedef, erkek):
    """Metni hedef dosyaya (mp3) yazar."""
    import tempfile
    parcalar, perde = [], False
    for p in _parcala(metin):
        if B.get("konusma"):
            import evren_sdk
            parcalar.append(evren_sdk.ses_oku(p, bicim="wav", tarif=TARIF[erkek], tohum=11 if erkek else 7))
        else:
            try:
                w, uygun = (_windows_ses if WIN else _yerel_ses)(p, erkek)
            except (ImportError, OSError, RuntimeError) as e:
                import evren_yerel
                raise SystemExit("Seslendirme için ses yok. Ayarlar > Model ve API > Ek işler bölümünden Evren anahtarınızı girin "
                                 f"veya {evren_yerel.SES_TARIF}. ({e})")
            perde = perde or not uygun
            parcalar.append(w)
    print(f"Seslendirildi: {metin[:50]}", file=sys.stderr)
    with tempfile.TemporaryDirectory() as g:
        for i, w in enumerate(parcalar):
            Path(g, f"{i}.wav").write_bytes(w)
        Path(g, "l.txt").write_text("".join(f"file '{i}.wav'\n" for i in range(len(parcalar))))
        # Tek ses varsa ikinci konuşmacı perdesi değiştirilerek ayırt edilir.
        ek = ["-af", f"aresample=44100,asetrate=44100*{0.88 if erkek else 1.14},aresample=44100,atempo={1 / (0.88 if erkek else 1.14):.4f}"] if perde else []
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(Path(g, "l.txt")), *ek, "-ar", "44100", "-q:a", "2", str(hedef)], check=True)


def sesi_bagla():
    m = types.ModuleType("edge_tts")

    class Communicate:
        def __init__(self, metin, ses="", **_):
            self.metin, self.erkek = metin, "Ahmet" in ses

        async def save(self, hedef):
            seslendir(self.metin, hedef, self.erkek)

    m.Communicate = Communicate
    sys.modules["edge_tts"] = m


def sayaci_bagla(dosya):
    from openai.resources.chat.completions import Completions
    asil = Completions.create

    def create(self, *a, **k):
        y = asil(self, *a, **k)
        u = getattr(y, "usage", None)
        with open(dosya, "a", encoding="utf-8") as f:
            f.write(json.dumps({"model": k.get("model", ""), "girdi": getattr(u, "prompt_tokens", 0) or 0, "cikti": getattr(u, "completion_tokens", 0) or 0}) + "\n")
        return y
    Completions.create = create


def tarayiciyi_bagla():
    """Playwright ayrı bir tarayıcı indirmesin diye bilgisayardaki Edge veya Chrome'u açar."""
    from playwright.sync_api import BrowserType, Error
    asil = BrowserType.launch

    def launch(self, **k):
        for kanal in ("msedge", "chrome"):
            try:
                return asil(self, **{**k, "channel": kanal})
            except Error:
                pass
        return asil(self, **k)
    BrowserType.launch = launch


if __name__ == "__main__":
    programlari_bagla()
    if "sync_playwright" in Path(sys.argv[1]).read_text(encoding="utf-8"):
        tarayiciyi_bagla()
    if B.get("sdk"):
        sys.path.append(B["sdk"])
        import evren_sdk
        evren_sdk._kur({"gorevler": {"konusma": B.get("konusma")}, "calisma_klasoru": os.getcwd()})
    sesi_bagla()
    if B.get("sayac"):
        sayaci_bagla(B["sayac"])
    sys.argv = sys.argv[1:]
    sys.path[0] = str(Path(sys.argv[0]).parent)
    runpy.run_path(sys.argv[0], run_name="__main__")
