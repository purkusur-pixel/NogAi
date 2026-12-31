"""Graphify'ı ayrı süreçte başlatır: kos.py <kütüphane klasörü> <graphify argümanları>."""
import sys

if __name__ == "__main__":
    sys.path.insert(0, sys.argv.pop(1))
    import graphify.__main__ as g
    # Graphify her açılışta başka yapay zekâ programlarına kurduğu dosyaları yeniler; bu skill onlara dokunmaz.
    g._refresh_stale_skills = g._refresh_v1_opencode_plugins = lambda *a, **k: None
    sys.exit(g.main())
