"""EVREN — Masaüstü kontrolü (PyAutoGUI).

Her eylem kullanıcı onayı ile çağrılır (ToolExecutor tarafından).
FAILSAFE açıktır: fare ekranın sol üst köşesine giderse işlem durur.
"""
from __future__ import annotations

from evren_sdk import cikti_yolu


def _pyautogui():
    import pyautogui

    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.15
    return pyautogui


def desktop_action(action: str, x: int = 0, y: int = 0, text: str = "",
                   clicks: int = 1) -> str:
    try:
        pg = _pyautogui()
    except Exception as exc:
        return (
            f"Masaüstü kontrolü için PyAutoGUI gerekli: pip install pyautogui ({exc})"
        )

    try:
        if action == "screenshot":
            out = cikti_yolu("masaustu", "png")
            pg.screenshot(str(out))
            w, h = pg.size()
            return f"Ekran görüntüsü kaydedildi: {out}\nEkran boyutu: {w}x{h}"

        if action == "size":
            w, h = pg.size()
            return f"Ekran boyutu: {w}x{h}"

        if action == "move":
            pg.moveTo(x, y, duration=0.25)
            return f"Fare taşındı: ({x}, {y})"

        if action == "click":
            pg.click(x=x, y=y, clicks=clicks, interval=0.12)
            return f"Tıklandı: ({x}, {y}) x{clicks}"

        if action == "double_click":
            pg.doubleClick(x=x, y=y)
            return f"Çift tıklandı: ({x}, {y})"

        if action == "type":
            pg.write(text, interval=0.02)
            return f"Yazıldı: {text[:200]}"

        if action == "hotkey":
            keys = [k.strip().lower() for k in text.split("+") if k.strip()]
            pg.hotkey(*keys)
            return f"Kısayol basıldı: {'+'.join(keys)}"

        if action == "scroll":
            pg.scroll(int(clicks if clicks else 3) * 100)
            return f"Kaydırıldı: {clicks}"

        if action == "active_window":
            try:
                import pygetwindow as gw
                wins = [t for t in gw.getAllTitles() if t.strip()]
                return "Açık pencereler:\n" + "\n".join(f"- {t}" for t in wins[:30])
            except Exception:
                return "pygetwindow kurulu değil: pip install pygetwindow"

        return f"Desteklenmeyen masaüstü eylemi: {action}"

    except Exception as exc:
        return f"Masaüstü kontrol hatası ({action}): {exc}"
