"""Elle düzenleme ekranını sunan küçük yerel sunucu.

Yalnızca bu bilgisayardan (127.0.0.1) ve tek kullanımlık adresle erişilir, yalnızca açılan
dosyayı yazar. Ekran kapanınca birkaç dakika içinde kendiliğinden durur.
"""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

EKRAN = Path(__file__).resolve().parent.parent / "duzenleyici"
BOSTA = 240             # arka plandaki sekmeler dakikada bir haber verebildiği için geniş tutulur
TUR = {".js": "text/javascript", ".css": "text/css"}


def baslat(yol: Path, ac: bool = True) -> str:
    """Sunucuyu ayrı süreçte başlatır, tarayıcıyı açar ve adresi döndürür."""
    import evren_sdk

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    anahtar = secrets.token_urlsafe(24)
    istek = {"yol": str(yol), "port": port, "anahtar": anahtar, "sys_path": sys.path,
             "baglam": {"calisma_klasoru": str(evren_sdk.calisma_klasoru()), "cikti_klasoru": str(evren_sdk.cikti_klasoru())}}
    ek = {"creationflags": 0x00000008 | 0x00000200} if os.name == "nt" else {"start_new_session": True}  # DETACHED_PROCESS | NEW_PROCESS_GROUP
    p = subprocess.Popen([sys.executable, "-I", "-B", "-X", "utf8", str(Path(__file__).resolve())], stdin=subprocess.PIPE,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, cwd=str(yol.parent), **ek)
    p.stdin.write(json.dumps(istek).encode("utf-8"))
    p.stdin.close()
    adres = f"http://127.0.0.1:{port}/{anahtar}/"
    acici = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for _ in range(60):
        try:
            acici.open(adres + "veri", timeout=2).read()
            break
        except OSError:
            if p.poll() is not None:
                raise RuntimeError("Düzenleme ekranı başlatılamadı.") from None
            time.sleep(0.2)
    else:
        p.kill()
        raise RuntimeError("Düzenleme ekranı yanıt vermedi.")
    p.returncode = 0            # süreç bilerek arkada kalır
    if ac:
        webbrowser.open(adres)
    return adres


def _surum(yol: Path) -> str:
    return hashlib.sha256(yol.read_bytes()).hexdigest()[:20]


def _sayfa(ad: str) -> str:
    import html
    return ('<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{html.escape(ad)}</title><link rel="stylesheet" href="duzenleyici.css"></head><body><div id="kok"></div><script src="duzenleyici.js"></script></body></html>')


def calistir(istek: dict) -> None:
    import evren_sdk

    evren_sdk._kur(istek["baglam"])
    import svg_aktar
    import svg_belge as bg
    import svg_temizle as tz

    yol, port, on = Path(istek["yol"]), istek["port"], f"/{istek['anahtar']}/"
    kilit, son = threading.Lock(), [time.monotonic()]

    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *_):
            pass

        def yanit(self, kod, govde, tur="application/json"):
            b = govde if isinstance(govde, bytes) else (json.dumps(govde, ensure_ascii=False) if tur == "application/json" else govde).encode("utf-8")
            self.send_response(kod)
            for k, v in {"Content-Type": tur + "; charset=utf-8", "Content-Length": str(len(b)), "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY",
                         "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src data:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"}.items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(b)

        def uygun(self):
            # Başka bir sitenin adres oyunuyla (DNS rebinding) buraya istek atması engellenir.
            if self.headers.get("Host") != f"127.0.0.1:{port}" or not secrets.compare_digest(self.path[: len(on)].encode(), on.encode()):
                self.yanit(404, {"hata": "Bulunamadı"})
                return ""
            son[0] = time.monotonic()
            return self.path[len(on):].split("?")[0] or "/"

        def do_GET(self):
            y = self.uygun()
            try:
                if y == "/":
                    self.yanit(200, _sayfa(yol.name), "text/html")
                elif y == "veri":
                    s = _surum(yol)
                    if self.path.endswith("?surum=" + s):
                        return self.yanit(200, {"ayni": True})
                    kok, rapor = bg.oku(yol)
                    bg.kimlikle(kok)
                    self.yanit(200, {"ad": yol.name, "yol": str(yol), "surum": s, "svg": tz.metne(kok), "uyari": tz.rapor_metni(rapor)})
                elif y in ("duzenleyici.js", "duzenleyici.css"):
                    self.yanit(200, (EKRAN / y).read_bytes(), TUR[Path(y).suffix])
                elif y:
                    self.yanit(404, {"hata": "Bulunamadı"})
            except (OSError, ValueError) as e:
                self.yanit(400, {"hata": str(e)})

        def do_POST(self):
            y = self.uygun()
            if not y:
                return
            n = int(self.headers.get("Content-Length") or 0)
            if self.headers.get("Origin") != f"http://127.0.0.1:{port}" or self.headers.get("Content-Type") != "application/json" or n > 2 * tz.EN_COK_BAYT:
                self.close_connection = True
                return self.yanit(403, {"hata": "İzin yok"})
            try:
                v = json.loads(self.rfile.read(n))
                with kilit:
                    if y == "kaydet":
                        if yol.exists() and not v.get("zorla") and v.get("surum") != _surum(yol):
                            return self.yanit(409, {"hata": "Dosya bu sırada başka yerden değişti."})
                        kok, _ = tz.temizle(v["svg"])
                        bg.yaz(yol, kok)
                        p = bg.png_yolu(kok, yol)
                        if p.exists():
                            svg_aktar.kaydet(kok, p, "png", 192)
                        return self.yanit(200, {"surum": _surum(yol)})
                    if y == "aktar":
                        kok, _ = tz.temizle(v["svg"])
                        b, dpi = v.get("bicim"), int(v.get("dpi") or 300)
                        if b not in svg_aktar.BICIMLER:
                            raise ValueError("Biçim desteklenmiyor.")
                        hedef = evren_sdk.cikti_yolu(yol.stem + (f"-{dpi}dpi" if b not in ("pdf", "svg") else ""), b)
                        s = svg_aktar.kaydet(kok, hedef, b, dpi, float(v.get("mm") or 0), v.get("arka") or "")
                        return self.yanit(200, {"yol": str(hedef), "aciklama": s})
                self.yanit(404, {"hata": "Bulunamadı"})
            except Exception as e:  # noqa: BLE001 - ekranda gösterilir
                self.yanit(400, {"hata": str(e)})

    sunucu = ThreadingHTTPServer(("127.0.0.1", port), H)
    sunucu.daemon_threads = True

    def bekci():
        while time.monotonic() - son[0] < BOSTA:
            time.sleep(5)
        sunucu.shutdown()
    threading.Thread(target=bekci, daemon=True).start()
    sunucu.serve_forever()


if __name__ == "__main__":
    _i = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    sys.path[:] = _i["sys_path"]
    calistir(_i)
