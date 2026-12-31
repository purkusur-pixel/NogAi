"""Siteyi yalnızca bu bilgisayarda, kendi penceresinde çalıştırır. Pencere kapanınca durur."""
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path

KOK = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
BILGI = json.loads((KOK / "masaustu_bilgi.json").read_text(encoding="utf-8"))
WIN = os.name == "nt"
VERI = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local/share") / BILGI["ad"]


def tarayici():
    if WIN:
        for k in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
            for a in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
                y = os.path.join(os.environ.get(k, ""), a)
                if os.path.isfile(y):
                    return y
    return next((shutil.which(a) for a in ("google-chrome", "chromium", "microsoft-edge") if shutil.which(a)), None)


def uygulama():
    t = BILGI["teknoloji"]
    if t == "django":
        os.environ["DJANGO_SETTINGS_MODULE"] = "proje.settings"
        import django
        from django.core.management import call_command
        django.setup()
        call_command("migrate", interactive=False, verbosity=0)
        from proje.wsgi import application
        return application
    if t == "flask":
        from app import app
        return app
    from app.main import app
    return app


def sun(soket):
    if BILGI["teknoloji"] == "statik":
        from functools import partial
        from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
        port = soket.getsockname()[1]
        soket.close()
        ThreadingHTTPServer(("127.0.0.1", port), partial(SimpleHTTPRequestHandler, directory=str(KOK / "public"))).serve_forever()
    elif BILGI["teknoloji"] == "fastapi":
        import uvicorn
        s = uvicorn.Server(uvicorn.Config(uygulama(), log_config=None))
        s.install_signal_handlers = lambda: None
        s.run(sockets=[soket])
    else:
        import waitress
        waitress.serve(uygulama(), sockets=[soket])


def main():
    VERI.mkdir(parents=True, exist_ok=True)
    if sys.stdout is None:                      # pencereli programda konsol yoktur
        sys.stdout = sys.stderr = open(VERI / "uygulama.log", "w", encoding="utf-8", buffering=1)
    gizli = VERI / "gizli.txt"
    if not gizli.exists():
        gizli.write_text(secrets.token_urlsafe(48), encoding="utf-8")
    os.environ.update(GIZLI_ANAHTAR=gizli.read_text(encoding="utf-8"), VERI_KLASORU=str(VERI), IZINLI_ADRESLER="127.0.0.1", GELISTIRME="0")
    soket = socket.socket()
    soket.bind(("127.0.0.1", 0))
    soket.listen(64)
    adres = f"http://127.0.0.1:{soket.getsockname()[1]}"
    print(adres, flush=True)
    t = threading.Thread(target=sun, args=(soket,), daemon=True)
    t.start()
    if os.environ.get("PENCERESIZ") == "1":
        t.join()
        return
    y = tarayici()
    if y:
        subprocess.run([y, f"--app={adres}", f"--user-data-dir={VERI / 'pencere'}", "--no-first-run"])
    else:
        webbrowser.open(adres)
        t.join()


if __name__ == "__main__":
    main()
