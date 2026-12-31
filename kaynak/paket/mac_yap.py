"""Mac paketi: mac_yap.py <derle.py çıktısı> <rcodesign> <çıktı.dmg> [<çıktı.zip>]

.dmg Linux'ta xorriso, fsck.hfsplus (hfsprogs) ve libdmg-hfsplus'ın dmg aracıyla yapılır. dmg PATH'te değilse yolu DMG_ARACI değişkenine yazılır.

rcodesign (apple-codesign) Linux'ta çalışır ve yalnızca ad-hoc imza atar: Apple Silicon imzasız programı hiç açmaz.
Apple hesabıyla imzalama ve onaylatma (notarization) yapılmaz; bu yüzden ilk açılışta Gatekeeper uyarır.
"""
import os, shutil, stat, struct, subprocess, sys, tempfile, zipfile
from pathlib import Path
from derle import AD

kaynak, rc, ciktilar = Path(sys.argv[1]), sys.argv[2], [Path(x) for x in sys.argv[3:]]
assert ciktilar and all(c.suffix in (".dmg", ".zip") for c in ciktilar), "Çıktı .dmg veya .zip olmalı"
app = kaynak / f"{AD}.app"
for p in ("python", "rag"):
    d = app / "Contents/Resources" / p / "lib/python3.13"
    # İmzalı paketin içine sonradan yazılamaz; .pyc dosyaları önceden konur. Derleyen Python'un da 3.13 olması gerekir.
    if d.exists(): assert sys.version_info[:2] == (3, 13); subprocess.run([sys.executable, "-I", "-m", "compileall", "-q", "-j", "0", "--invalidation-mode", "unchecked-hash", "-s", str(d), "-p", "python3.13", str(d)], stdout=subprocess.DEVNULL)


def imzalar(f):
    """Mach-O dosyasındaki her mimarinin CodeDirectory konumlarını verir; imzasız mimari için boş liste. Mach-O değilse None."""
    with f.open("rb") as d: b = d.read(4)
    if b not in (b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe"): return None
    d = f.read_bytes(); kok = [0]
    if b[0] == 0xCA:
        n = struct.unpack(">I", d[4:8])[0]
        if n > 10: return None                       # Java .class dosyası aynı sayıyla başlar
        kok = [struct.unpack(">I", d[16 + 20 * i:20 + 20 * i])[0] for i in range(n)]
    out = []
    for o in kok:
        q, l = o + 32, []
        for _ in range(struct.unpack("<I", d[o + 16:o + 20])[0]):
            c, z = struct.unpack("<II", d[q:q + 8])
            if c == 0x1D:                             # LC_CODE_SIGNATURE
                s = o + struct.unpack("<I", d[q + 8:q + 12])[0]
                for i in range(struct.unpack(">I", d[s + 8:s + 12])[0]):
                    y = s + struct.unpack(">I", d[s + 16 + 8 * i:s + 20 + 8 * i])[0]
                    if d[y:y + 4] == b"\xfa\xde\x0c\x02": l.append((y + 12, struct.unpack(">I", d[y + 12:y + 16])[0]))
            q += z
        out.append(l)
    return out


RUNTIME, ADHOC = 0x10000, 0x2
machO = [(f, i) for f in app.rglob("*") if f.is_file() and not f.is_symlink() and (i := imzalar(f)) is not None]
for f, mimari in machO:
    # rcodesign eski bayrakları korur. Ad-hoc imzayla "hardened runtime" birlikte olursa macOS çerçeveleri yüklemez ve uygulama açılmaz.
    if any(b & RUNTIME for l in mimari for _, b in l):
        with f.open("r+b") as d:
            for l in mimari:
                for y, b in l: d.seek(y); d.write(struct.pack(">I", b & ~RUNTIME))
    # rcodesign Resources içindeki kitaplıkları imzalamaz; imzasız olanı Apple Silicon yüklemez.
    if not all(mimari): subprocess.run([rc, "sign", str(f)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
subprocess.run([rc, "sign", str(app)], check=True, stdout=subprocess.DEVNULL)
kotu = [str(f) for f, _ in machO for l in imzalar(f) if not l or any(b & RUNTIME or not b & ADHOC for _, b in l) and "Contents/Resources/" not in str(f)]
assert not kotu, kotu[:5]


def hfs_ayir(iso, img):
    """xorriso'nun karma görüntüsünden HFS+ bölümünü ayırır ve boş blok sayımındaki eksiği düzeltir."""
    with iso.open("rb") as d, img.open("wb") as o:
        for i in range(1, 16):
            d.seek(512 * i); b = d.read(512)
            if b[:2] == b"PM" and b[48:80].rstrip(b"\0") == b"Apple_HFS": break
        else: raise SystemExit("HFS+ bölümü bulunamadı")
        bas, kalan = (x * 512 for x in struct.unpack(">II", b[8:16])); boy = kalan; d.seek(bas)
        while kalan: p = d.read(min(kalan, 1 << 24)); assert p; o.write(p); kalan -= len(p)
    # xorriso kullanılmayan bir bloğu dolu sayar. fsck bunu düzeltir ama yedek başlığı eski bırakır; ikisi eşitlenir, birim "düzgün ayrıldı" (0x100) olur.
    subprocess.run(["fsck.hfsplus", "-f", "-y", str(img)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with img.open("r+b") as d:
        d.truncate(boy)                                # fsck dosyayı 32 KB'nin katına uzatır
        d.seek(1024); b = bytearray(d.read(512)); assert b[:2] == b"H+"; b[4:8] = struct.pack(">I", 0x8100)
        for y in (1024, boy - 1024): d.seek(y); d.write(b)
    r = subprocess.run(["fsck.hfsplus", "-f", "-n", str(img)], capture_output=True, text=True)
    assert r.returncode == 0 and "appears to be OK" in r.stdout + r.stderr, r.stdout + r.stderr


def dmg_yap(cikti):
    # HFS+ büyük küçük harf ayırmaz; yalnızca harfi farklı iki dosya birbirini ezerdi.
    for kok, dizin, dosya in os.walk(app): assert len({x.lower() for x in dizin + dosya}) == len(dizin + dosya), kok
    with tempfile.TemporaryDirectory(dir=cikti.parent) as t:
        t = Path(t); (t / "bag").symlink_to("/Applications")
        # Aynı diskteki kopya yerine doğrudan eşleme: <görüntüdeki yol>=<kaynak>
        subprocess.run(["xorriso", "-as", "mkisofs", "-quiet", "-hfsplus", "-R", "-D", "-V", AD, "-uid", "0", "-gid", "0", "-graft-points", "-o", str(t / "a.iso"),
                        f"/{AD}.app={app}", f"/Applications={t / 'bag'}"], check=True)
        hfs_ayir(t / "a.iso", t / "a.hfs"); (t / "a.iso").unlink()
        subprocess.run([os.environ.get("DMG_ARACI") or shutil.which("dmg") or "dmg", "-c", "zlib", "-l", "9", "build", str(t / "a.hfs"), str(t / "a.dmg")], check=True, stdout=subprocess.DEVNULL)
        with (t / "a.dmg").open("rb") as d: d.seek(-512, 2); assert d.read(4) == b"koly", "dmg tamamlanmadı"
        os.replace(t / "a.dmg", cikti)


def zip_yap(cikti):
    cikti.unlink(missing_ok=True)
    with zipfile.ZipFile(cikti, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for kok, dizin, dosya in os.walk(app):
            for ad in sorted(dizin + dosya):
                f = Path(kok) / ad; n = f.relative_to(kaynak).as_posix(); s = f.lstat()
                if f.is_symlink():
                    b = zipfile.ZipInfo(n); b.create_system = 3; b.external_attr = (stat.S_IFLNK | 0o755) << 16; z.writestr(b, os.readlink(f))
                elif f.is_file(): z.write(f, n)
                elif not any(f.iterdir()): z.write(f, n + "/")


for c in ciktilar: (dmg_yap if c.suffix == ".dmg" else zip_yap)(c); print("Hazır:", c)
