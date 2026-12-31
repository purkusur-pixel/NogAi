"""ChatGPT aboneliğiyle görsel: kullanıcının kurduğu resmi Codex programını belgelenmiş seçenekleriyle çalıştırır.

Giriş Codex'in kendi ekranında yapılır; bu dosya giriş belgesini okumaz. Üretilen görsel Codex'in kendi klasöründen alınır.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path

from servisler import Basarisiz, Belirsiz, Reddedildi

SURE = 900
KAPALI = ("shell_tool", "unified_exec", "view_image", "apps", "multi_agent", "goals")
GIZLE = {"creationflags": 0x08000000} if os.name == "nt" else {"start_new_session": True}
ORAN = {"1:1": "square 1:1", "3:2": "landscape 3:2", "2:3": "portrait 2:3"}


def bul() -> str:
    yer = os.environ.get("PATH", "") + (os.pathsep + os.path.join(os.environ["APPDATA"], "npm") if os.environ.get("APPDATA") else "")
    for ad in ("codex.exe", "codex.cmd") if os.name == "nt" else ("codex",):
        if y := shutil.which(ad, path=yer):
            return y
    raise Reddedildi("Codex programı bulunamadı. learn.chatgpt.com/docs/codex/cli adresinden kurup 'codex login' ile ChatGPT hesabınıza girin.")


def denetle() -> str:
    """Program kurulu ve ChatGPT hesabıyla açık mı? API anahtarıyla açıksa ücret çıkacağı için reddeder."""
    yol = bul()
    try:
        r = subprocess.run([yol, "login", "status"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, stdin=subprocess.DEVNULL, **GIZLE)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise Reddedildi(f"Codex çalıştırılamadı: {e}") from None
    m = r.stdout + r.stderr
    if r.returncode:
        raise Reddedildi("Codex'te oturum açık değil. Terminalde 'codex login' yazıp ChatGPT hesabınızla girin.")
    if not re.search("ChatGPT", m):
        raise Reddedildi("Codex ChatGPT aboneliğiyle değil, API anahtarıyla açık; kullanım ayrıca ücretlendirilir. API için openai-hizli seçeneğini kullanın veya 'codex login' ile ChatGPT hesabınıza girin.")
    return yol


def _kapat(s: subprocess.Popen) -> None:
    if s.poll() is not None:
        return
    if os.name == "nt":                      # codex.cmd altındaki asıl program da kapansın
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(s.pid)], capture_output=True, **GIZLE)
    else:
        import signal
        try:
            os.killpg(s.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def baslat(p, girdiler):
    yol = denetle()
    ev = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    istek = (f"Use the built-in image generation tool exactly once to {'edit the attached image' if girdiler else 'create one image'}. "
             f"Aspect ratio: {ORAN[p['oran']]}. Do not generate variants and do not use any other tool. If the tool refuses, do not retry; reply with the reason. "
             f"When the image is ready reply only with: done\n\nImage description:\n{p['istek']}")
    with tempfile.TemporaryDirectory(prefix="evren-codex-", ignore_cleanup_errors=True) as k:
        komut = [yol, "exec", "--json", "--skip-git-repo-check", "--ignore-user-config", "--sandbox", "read-only", "-c", "approval_policy=never"]
        for f in KAPALI:
            komut += ["-c", f"features.{f}=false"]
        for i, (tur, veri) in enumerate(girdiler):
            g = Path(k, f"girdi{i + 1}.{tur.split('/')[1]}")
            g.write_bytes(veri)
            komut.append(f"--image={g}")
        with open(Path(k, "hata.txt"), "w+b") as hata:
            try:
                s = subprocess.Popen([*komut, "-"], cwd=k, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=hata, **GIZLE)
            except OSError as e:
                raise Reddedildi(f"Codex çalıştırılamadı: {e}") from None
            doldu = threading.Event()
            saat = threading.Timer(SURE, lambda: (doldu.set(), _kapat(s)))
            saat.start()
            no, sayi, son = "", 0, ""
            try:
                try:
                    s.stdin.write(istek.encode())
                    s.stdin.close()
                except OSError:
                    pass                     # program hemen kapandıysa nedeni aşağıda okunur
                for satir in s.stdout:
                    try:
                        j = json.loads(satir)
                    except ValueError:
                        continue
                    o = j.get("item") or {}
                    if j.get("type") == "thread.started":
                        no = str(j.get("thread_id") or "")
                    if o.get("type") == "agent_message":
                        son = str(o.get("text") or "")
                    if j.get("type") in ("error", "turn.failed"):
                        son = str(j.get("message") or (j.get("error") or {}).get("message") or "")
                    if o.get("tool") == "image_generation" and j.get("type") == "item.completed":
                        sayi += 1
                        if _dosyalar(ev, no):
                            break            # bir onay bir görsel: ikinci üretime izin verilmez
                s.stdout.close()
            finally:
                saat.cancel()
                _kapat(s)
                s.wait()
            hata.seek(0)
            iz = hata.read()[-300:].decode("utf-8", "replace").strip()
    if l := _dosyalar(ev, no):
        return {"veri": l[0].read_bytes()}
    if doldu.is_set():
        raise Belirsiz(f"Codex {SURE // 60} dakikada bitirmedi; durduruldu. Kullanım sınırınızdan düşmüş olabilir.")
    raise Basarisiz(f"Codex görsel vermedi. {(son or iz)[:400]}" + ("" if sayi else " Programınız eskiyse güncelleyin."))


def _dosyalar(ev: Path, no: str) -> list[Path]:
    """Yalnızca bu oturumun ürettiği görseller, eskiden yeniye."""
    k = ev / "generated_images" / no
    if not re.fullmatch(r"[\w-]{8,80}", no) or not k.is_dir():
        return []
    return sorted((x for x in k.iterdir() if x.suffix.lower() in (".png", ".webp", ".jpg", ".jpeg") and x.stat().st_size), key=lambda x: x.stat().st_mtime)
