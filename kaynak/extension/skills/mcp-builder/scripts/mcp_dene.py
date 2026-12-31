"""Yazılan MCP sunucusunu stdio üzerinden açıp araçlarını dener. Ek kütüphane gerektirmez."""
from __future__ import annotations

import json
import os
import queue
import subprocess
import sys
import threading
import time

from evren_sdk import calisma_klasoru, girdi_yolu


class _Sunucu:
    def __init__(self, dosya, python):
        self.p = subprocess.Popen([python, "-X", "utf8", str(dosya)], cwd=str(calisma_klasoru()), stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", errors="replace",
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.q, self.hata, self.no = queue.Queue(), [], 0
        self.okuyan = threading.Thread(target=self._oku, daemon=True)
        self.gunluk = threading.Thread(target=lambda: self.hata.extend(self.p.stderr), daemon=True)
        self.okuyan.start()
        self.gunluk.start()

    def _oku(self):
        for s in self.p.stdout:
            self.q.put(s)
        self.q.put(None)

    def yolla(self, m):
        try:
            self.p.stdin.write(json.dumps({"jsonrpc": "2.0", **m}, ensure_ascii=False) + "\n")
            self.p.stdin.flush()
        except OSError:
            pass  # süreç kapandıysa nedenini sor() bildirir

    def sor(self, yontem, param=None, sure=30):
        self.no += 1
        self.yolla({"id": self.no, "method": yontem, "params": param or {}})
        son = time.monotonic() + sure
        while True:
            try:
                s = self.q.get(timeout=max(0.01, son - time.monotonic()))
            except queue.Empty:
                raise RuntimeError(f"'{yontem}' {sure} saniyede yanıt vermedi.{self.kuyruk()}") from None
            if s is None:
                self.gunluk.join(2)
                raise RuntimeError(f"Sunucu kapandı.{self.kuyruk()}")
            try:
                y = json.loads(s)
            except ValueError:
                raise RuntimeError(f"Sunucu stdout'a protokol dışı metin yazdı: {s.strip()[:200]!r}. print yerine stderr kullanın.") from None
            if y.get("id") == self.no and "method" not in y:
                if "error" in y:
                    raise RuntimeError(f"{yontem}: {y['error'].get('message')}")
                return y.get("result", {})

    def kuyruk(self):
        return ("\n[stderr]\n" + "".join(self.hata)[-1500:]) if self.hata else ""

    def kapat(self):
        try:
            self.p.stdin.close()
            self.p.wait(3)
        except (OSError, subprocess.TimeoutExpired):
            self.p.kill()


def _python() -> str:
    for y in (".venv/Scripts/python.exe", "venv/Scripts/python.exe", ".venv/bin/python", "venv/bin/python"):
        p = calisma_klasoru() / y
        if p.exists():
            return str(p)
    return sys.executable


def mcp_dene(dosya: str, arac: str = "", girdi: dict | None = None) -> str:
    """Sunucuyu açar, araçlarını listeleyip denetler; arac verilirse o aracı girdi ile çağırır."""
    yol = girdi_yolu(dosya)
    if yol.suffix != ".py":
        raise ValueError("Bu araç .py sunucularını dener. TypeScript için: npx @modelcontextprotocol/inspector")
    s = _Sunucu(yol, _python())
    try:
        b = s.sor("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "evren-mcp-dene", "version": "1.0"}})
        s.yolla({"method": "notifications/initialized"})
        araclar, imlec = [], None
        while True:
            r = s.sor("tools/list", {"cursor": imlec} if imlec else {})
            araclar += r.get("tools", [])
            imlec = r.get("nextCursor")
            if not imlec or len(araclar) > 500:
                break
        out = [f"Sunucu açıldı: {b.get('serverInfo', {}).get('name')} | protokol {b.get('protocolVersion')} | {len(araclar)} araç"]
        for a in araclar:
            sema = a.get("inputSchema", {})
            pr, zor, not_ = sema.get("properties", {}), sema.get("required", []), []
            if len(a.get("description") or "") < 20:
                not_.append("açıklama yok veya çok kısa")
            bos = [k for k, v in pr.items() if not v.get("description")]
            if bos:
                not_.append("açıklamasız parametre: " + ", ".join(bos))
            if "readOnlyHint" not in (a.get("annotations") or {}):
                not_.append("readOnlyHint belirtilmemiş")
            out.append(f"- {a['name']}({', '.join(k + ('' if k in zor else '?') for k in pr)})" + (f"\n  düzelt: {'; '.join(not_)}" if not_ else ""))
        if arac:
            r = s.sor("tools/call", {"name": arac, "arguments": girdi or {}}, 120)
            metin = "\n".join(c.get("text", f"[{c.get('type')}]") for c in r.get("content", []))
            out.append(f"{arac} {'HATA döndürdü' if r.get('isError') else 'sonucu'} ({len(metin)} karakter):\n{metin[:4000]}")
        return "\n".join(out)
    finally:
        s.kapat()
