"""Onaylanmış Matplotlib kodunu ayrı süreçte çalıştırır ve açık şekilleri kaydeder."""
import json
import sys
import traceback

istek = json.loads(sys.stdin.buffer.read().decode("utf-8"))
sys.path[:0] = istek["yollar"]
cikis, sys.stdout = sys.stdout.buffer, sys.stderr
y = {"ok": True, "dosyalar": []}
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    kurulu = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams.update({"font.family": [f for f in ("Arial", "Liberation Sans", "DejaVu Sans") if f in kurulu], "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True, "legend.frameon": False, "svg.fonttype": "none", "pdf.fonttype": 42,
                         "savefig.dpi": 300, "savefig.bbox": "tight", "axes.prop_cycle": matplotlib.cycler(color=["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"])})
    plt.show = lambda *a, **k: None
    with open(istek["kod_yolu"], encoding="utf-8") as f:
        kod = f.read()
    exec(compile(kod, istek["kod_yolu"], "exec"), {"__name__": "__main__", "__file__": istek["kod_yolu"]})
    n = plt.get_fignums()
    for i, k in enumerate(n):
        yol = istek["kok"] + (f"-{i + 1}" if len(n) > 1 else "") + "." + istek["bicim"]
        plt.figure(k).savefig(yol)
        y["dosyalar"].append(yol)
except ModuleNotFoundError as e:
    y = {"ok": False, "hata": f"'{e.name}' kütüphanesi kurulu değil. numpy, scipy, sympy ve matplotlib kullanılabilir."}
except BaseException as e:  # noqa: BLE001
    satir = next((t.lineno for t in reversed(traceback.extract_tb(e.__traceback__)) if t.filename == istek["kod_yolu"]), None)
    y = {"ok": False, "hata": f"{type(e).__name__}: {e}" + (f" ({satir}. satır)" if satir else "")}
cikis.write(json.dumps(y, ensure_ascii=False).encode("utf-8"))
