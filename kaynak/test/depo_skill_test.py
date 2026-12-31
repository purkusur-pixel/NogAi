"""Açık kaynak depolardan uyarlanan skill'lerin internetsiz denemesi: python3 test/depo_skill_test.py   (python-docx ve openpyxl gerekir)

Araçlar uygulamadaki gibi evren_runner.py üzerinden çalışır. rea, hyperframes ve browser-use inmediği için burada yalnızca güvenlik denetimleri sınanır.
"""
import base64, hashlib, http.server, json, os, subprocess, sys, tempfile, threading
from pathlib import Path

E = Path(__file__).resolve().parent.parent / "extension"
W = Path(tempfile.mkdtemp(prefix="depo-skill-"))
ORTAM = {**os.environ, "EVREN_NODE_KLASORU": str(W / "node"), "HOME": str(W / "ev"), "LOCALAPPDATA": "", "PYTHONDONTWRITEBYTECODE": "1"}


def cagir(sk, ad, **args):
    m = json.loads((E / "skills" / sk / "skill.json").read_text("utf-8"))
    a = next(x for x in m["araclar"] if x["ad"] == ad)
    llm = {"base_url": "http://127.0.0.1:9/v1", "api_key": "a", "model": "m"} if "llm" in m["izinler"] else None
    r = subprocess.run([sys.executable, "-X", "utf8", E / "python/evren_runner.py"], env=ORTAM, capture_output=True, text=True, timeout=60,
                       input=json.dumps({"skill_klasoru": str(E / "skills" / sk), "arac": a, "args": args, "llm": llm, "baglam": {"calisma_klasoru": str(W), "cikti_klasoru": str(W / "ciktilar")}}))
    try:
        y = json.loads(r.stdout)
    except ValueError:
        raise AssertionError(r.stdout[-500:] + r.stderr[-1500:]) from None
    return y["ok"], str(y.get("sonuc") if y["ok"] else y.get("hata"))


def iyi(sk, ad, bekle, **a):
    ok, m = cagir(sk, ad, **a)
    assert ok and all(b in m for b in ([bekle] if isinstance(bekle, str) else bekle)), (sk, ad, a, m[:900])
    return m


def red(sk, ad, bekle, **a):
    ok, m = cagir(sk, ad, **a)
    assert not ok and bekle in m, (sk, ad, a, m[:900])


# çekiliş
(W / "k.csv").write_text("Ad;Eposta\nAyşe;a@x\nİlker;i@x\nayşe;b@x\n", "utf-8")
m = iyi("cekilis", "cekilis_yap", ["çekilişe giren: 2", "Yinelenen: 1"], kazanan=1, dosya="k.csv", sutun="ad", yedek=1)
assert "Ayşe" in m and "İlker" in m
red("cekilis", "cekilis_yap", "seçilemez", kazanan=3, liste=["a", "b"])
red("cekilis", "cekilis_yap", "Hangi sütun", kazanan=1, dosya="k.csv")

# dosya düzenleme: plan dokunmaz, uygulama üzerine yazmaz, geri alma ilk hâle döner
d = W / "dd"
for y, i in {"a.pdf": "1", "r.JPG": "2", "Belgeler/a.pdf": "3", "proje/.git/x": "4", "proje/x.py": "5", ".gizli": "6"}.items():
    (d / y).parent.mkdir(parents=True, exist_ok=True)
    (d / y).write_text(i)
resim = lambda: {p.relative_to(d).as_posix(): hashlib.md5(p.read_bytes()).hexdigest() for p in d.rglob("*") if p.is_file()}
once = resim()
m = iyi("dosya-duzenle", "dosya_plan", "2 dosya taşınacak", klasor="dd", kural="tur", alt_klasorler=True)
assert resim() == once
no = m.split("Plan ")[1].split(":")[0]
iyi("dosya-duzenle", "dosya_uygula", "2 dosya taşındı", plan=no)
s = resim()
assert s["Belgeler/a.pdf"] == once["Belgeler/a.pdf"] and s["Belgeler/a (2).pdf"] == once["a.pdf"] and s["proje/x.py"] == once["proje/x.py"] and ".gizli" in s
red("dosya-duzenle", "dosya_uygula", "zaten uygulanmış", plan=no)
iyi("dosya-duzenle", "dosya_geri_al", "2 dosya eski yerine döndü", plan=no)
assert resim() == once and not (d / "Görseller").exists()
for k, h, b in (("a.pdf", "../k.pdf", "Geçersiz ad"), ("a.pdf", "/tmp/k.pdf", "Hedef klasöre göre"), ("a.pdf", "a.exe", "Uzantı"), ("../k.csv", "k.csv", "klasörde yok")):
    red("dosya-duzenle", "dosya_plan", b, klasor="dd", tasimalar=[{"kaynak": k, "hedef": h}])
red("dosya-duzenle", "dosya_plan", "sistem veya ana", klasor="/etc", kural="tur")
red("dosya-duzenle", "dosya_uygula", "Plan numarası", plan="../../x")

# toplantı
(W / "t.txt").write_text("Ayşe: Merhaba, yani başlayalım mı?\nAli: Olur. Sanırım bütçe eksik.\nAyşe: Ne kadar?\n", "utf-8")
iyi("toplanti-analizi", "toplanti_olc", ["| Ayşe | %60 | 6 | 2 |", "| Ali | %40 |"], dosya="t.txt")
(W / "t.vtt").write_text("WEBVTT\n\n00:00:01.000 --> 00:00:04.000\n<v Ayşe Kaya>Başlayalım.\n\n00:00:05.000 --> 00:00:09.500\nAli: Tamam mı?\n", "utf-8")
iyi("toplanti-analizi", "toplanti_olc", ["Ayşe Kaya", "00:00:09"], dosya="t.vtt")

# sürüm notları
g = W / "gr"
g.mkdir()
git = lambda *a: subprocess.run(["git", "-c", "user.name=A", "-c", "user.email=a@b", *a], cwd=g, check=True, capture_output=True)
git("init", "-q")
for c in ("feat: ilk", "fix: düğme"):
    git("commit", "-q", "--allow-empty", "-m", c)
git("tag", "v1")
git("commit", "-q", "--allow-empty", "-m", "feat!: yeni kapı")
m = iyi("surum-notlari", "git_gecmisi", ["v1 → HEAD", "yeni kapı [UYUMU BOZUYOR]"], depo="gr")
assert "düğme" not in m
red("surum-notlari", "git_gecmisi", "geçersiz", depo="gr", bitis="--output=x")
red("surum-notlari", "git_gecmisi", "Git deposu değil", depo="dd")

# uzun görev
A = [{"is": "a", "olcut": "b var"}, {"is": "c", "olcut": "d"}]
iyi("uzun-gorev", "uzun_gorev_basla", ["0/2", "cok-buyuk-is"], hedef="Çok büyük iş", adimlar=A)
red("uzun-gorev", "uzun_gorev_guncelle", "Kanıt olmadan", adim=1, durum="bitti")
iyi("uzun-gorev", "uzun_gorev_guncelle", "1/2", adim=1, durum="bitti", kanit="12 satır var")
for i in range(3):
    m = iyi("uzun-gorev", "uzun_gorev_guncelle", "", adim=2, durum="takildi", ders="x olmadı")
assert "3 kez takıldı" in m
iyi("uzun-gorev", "uzun_gorev_yeniden_planla", ["✓ a", "12 satır var", "○ e"], neden="yol değişti", adimlar=[{"is": "e", "olcut": "f"}])
iyi("uzun-gorev", "uzun_gorev_durum", "x olmadı")
red("uzun-gorev", "uzun_gorev_basla", "olcut", hedef="x", adimlar=[{"is": "a"}])

# GitHub okuma: sahte sunucu; başka adrese yönlendirme izlenmez
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if "kacis" in self.path:
            self.send_response(302); self.send_header("Location", "http://ornek.gecersiz/"); self.end_headers(); return
        if "sinir" in self.path:
            self.send_response(403); self.send_header("X-RateLimit-Remaining", "0"); self.end_headers(); return
        depo = {"full_name": "a/b", "description": None, "stargazers_count": 7, "open_issues_count": 2, "language": None, "license": None, "created_at": None, "pushed_at": "2026-01-01T0", "html_url": "h"}
        y = ({"content": base64.b64encode("# Merhaba ğ".encode()).decode()} if self.path.endswith("/readme") else {"total_count": 1, "items": [depo]} if "/search/" in self.path else depo)
        b = json.dumps(y).encode(); self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
h = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=h.serve_forever, daemon=True).start()
sys.path[:0] = [str(E / "python"), str(E / "skills/topluluk-oku/scripts")]
import topluluk
topluluk.GH = f"http://127.0.0.1:{h.server_port}"
assert "a/b" in topluluk.github_ara("x") and "Merhaba ğ" in topluluk.github_depo("https://github.com/a/b.git")
for x, b in (("kacis/b", "302"), ("sinir/b", "sınırı doldu"), ("a/..", "sahibi/ad"), ("x", "sahibi/ad")):
    try:
        topluluk.github_depo(x)
        raise SystemExit(f"reddedilmedi: {x}")
    except (ValueError, RuntimeError) as e:
        assert b in str(e), (x, str(e))
h.shutdown()

# isteğe bağlı üç skill: indirme yokken açık ileti, yasak siteler ve sahne denetimi
red("uygulama-incele", "uygulama_incele", "henüz inmedi", yol="k.csv")
iyi("html-video", "html_video_basla", "1080x1920", klasor="v", boyut="dikey")
red("html-video", "html_video_basla", "zaten var", klasor="v")
red("html-video", "html_video_basla", "Çalışma klasörünün içinde", klasor="../v")
(W / "v/index.html").write_text((W / "v/index.html").read_text("utf-8").replace("<body>", "<body><img src='https://a.b/c.png'>"), "utf-8")
red("html-video", "html_video_denetle", "İnternetten dosya", klasor="v")
for a, b in ((dict(gorev="https://www.reddit.com/r/a oku"), "otomatik gezilemez"), (dict(gorev="x", siteler=["chatgpt.com"]), "otomatik kullanılamaz"), (dict(gorev="x", siteler=["a b"]), "anlaşılamadı"), (dict(gorev=" "), "işi yazın")):
    red("tarayici-ajani", "tarayici_ajani", b, **a)

import evren_node
for ad, bekle in (("node-v1/bin/node", "bin/node"), ("node-v1/../../x", None), ("/etc/x", None), ("node-v1/node_modules/npm/a.js", "node_modules/npm/a.js"), ("node-v1/include/x.h", None)):
    y = evren_node._ic_yol(ad)
    assert (str(y) if y else None) == bekle, ad
os.environ["OPENAI_API_KEY"] = "gizli"
assert "OPENAI_API_KEY" not in evren_node.ortam()
print("depo skill'leri tamam")
