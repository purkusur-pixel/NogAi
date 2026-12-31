"""logo.svg dosyasından Windows, Linux ve Mac simgelerini, karoları ve editör filigranlarını üretir: simge_yaz.py <logo.svg> <çıktı klasörü>"""
import io, sys
from pathlib import Path
import resvg_py
from PIL import Image

logo, cikti = Path(sys.argv[1]).read_text(encoding="utf8"), Path(sys.argv[2])
cikti.mkdir(parents=True, exist_ok=True)

# Program simgesi: koyu, yuvarlak köşeli zemin üzerinde logo. Çok küçük boylarda zemin yer kaplar, yalnızca logo kalır.
ic_svg = logo[logo.index("<defs>"):logo.rindex("</svg>")]
kare = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect x="1.500" y="1.500" width="61" height="61" rx="14" fill="#14161B" stroke="#2A2E37"/><g transform="translate(9 8.500) scale(.72)">{ic_svg}</g></svg>'

def png(boy, svg=logo):
    return Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=svg, width=boy, height=boy)))).convert("RGBA")

boylar = [16, 20, 24, 32, 40, 48, 64, 128, 256]
resimler = [png(b, kare if b >= 32 else logo) for b in boylar]
resimler[-1].save(cikti / "evren.ico", sizes=[(b, b) for b in boylar], append_images=resimler[:-1])
png(512, kare).save(cikti / "evren.png")
# Mac simgesinde kenar boşluğu bırakılır; Dock'taki öteki simgelerle aynı boyda görünür.
m = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0)); r = png(824, kare); m.paste(r, (100, 100), r); m.save(cikti / "evren.icns")
for ad, boy, ic in (("code_150x150.png", 150, 72), ("code_70x70.png", 70, 40)):
    k = Image.new("RGBA", (boy, boy), (0, 0, 0, 0)); r = png(ic); k.paste(r, ((boy - ic) // 2, (boy - ic) // 2), r); k.save(cikti / ad)
(cikti / "logo.svg").write_text(logo, encoding="utf8")
for ad, renk, opak in (("dark", "#FFFFFF", ".07"), ("light", "#17181C", ".07"), ("hcDark", "#FFFFFF", ".5"), ("hcLight", "#000000", ".5")):
    s = logo.replace("url(#g)", renk).replace("#F2B45C", renk).replace("<path", f'<g opacity="{opak}"><path', 1).replace("</svg>", "</g></svg>").replace('viewBox="0 0 64 64"', 'width="40" height="40" viewBox="0 0 64 64"')
    (cikti / f"letterpress-{ad}.svg").write_text(s, encoding="utf8")
