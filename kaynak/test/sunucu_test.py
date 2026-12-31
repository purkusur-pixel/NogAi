"""Veritabanı sunucusu bağlantısını dener. Ağsız bölüm her zaman çalışır.

Canlı bölüm için EVREN_SUNUCU ortam değişkenine bağlantı JSON'u verin (yalnızca okuyan bir hesapla):
{"tur":"mssql","sunucu":"127.0.0.1","veritabani":"Okul","kullanici":"okur","parola":"…"}
"""
import json, os, sys, tempfile
from pathlib import Path
K = Path(__file__).resolve().parent.parent / "extension"
sys.path[:0] = [str(K / "python"), str(K / "skills/veri-analizi/scripts")]
import evren_sdk
W = Path(tempfile.mkdtemp())
canli = json.loads(os.environ.get("EVREN_SUNUCU") or "null")
evren_sdk._kur({"calisma_klasoru": str(W), "cikti_klasoru": str(W / "c"), "ayarlar": {"VT_BAGLANTILAR": json.dumps({"Deneme": canli or {"tur": "mysql", "sunucu": "db", "veritabani": "x", "kullanici": "u", "parola": "GIZLI0"}})}})
import sunucu as S

def red(sql, tur="mssql"):
    try:
        S.denetim(sql, tur)
    except ValueError:
        return True
    raise AssertionError(f"geçmemeliydi ({tur}): {sql}")

ORTAK = ["delete from t", "select 1; drop table t", "select * into y from t", "with x as (select 1 a) insert into t select a from x", "select 1 -- x", "select 1 /*!50000 union select 2 */", "select 'a\\' ; drop table t", "exec sp_who", "update t set a=1", "select 'kapanmamış", ""]
for tur in S.TURLER:
    for q in ORTAK:
        red(q, tur)
for q, tur in (("select * from openrowset('a','b','c')", "mssql"), ("select 1 waitfor delay '0:0:9'", "mssql"), ("select load_file('/etc/passwd')", "mysql"), ("select 1 into outfile '/tmp/x'", "mysql"), ("select sleep(9)", "mysql"), ("select $$a$$", "postgres"), ("select E'a\\'b'", "postgres"), ("select pg_read_file('x')", "postgres"), ("select nextval('s')", "postgres"), ("select * from dblink('a','b')", "postgres")):
    red(q, tur)
for q, tur in (("select [Set], \"update\" from t where a = 'delete; -- x';", "mssql"), ("with a as (select 1 x) select x from a", "postgres"), ("select `into` from t where a = 'it''s'", "mysql")):
    assert S.denetim(q, tur)

(W / "Web").mkdir()
(W / "Web/appsettings.json").write_text('{\n // not\n "ConnectionStrings": {"Default": "Server=tcp:10.0.0.4,1444;Database=Stok;User Id=sa;Password=\\"p;q\\";TrustServerCertificate=True", "Yerel": "Data Source=yerel.db"}}', encoding="utf8")
(W / "web.config").write_text('<configuration><connectionStrings><add name="A" connectionString="Data Source=.\\SQLEXPRESS;Initial Catalog=Eski;Integrated Security=SSPI"/></connectionStrings></configuration>', encoding="utf8")
(W / ".env").write_text("DATABASE_URL=mysql://ali:g%40z@10.0.0.5:3307/web\nDB_CONNECTION=pgsql\nDB_HOST=pg.local\nDB_DATABASE=x\nDB_USERNAME=u\nDB_PASSWORD=GIZLI1\n", encoding="utf8")
b = {x["veritabani"]: x for x in S.projede_bul()}
assert set(b) == {"Stok", "Eski", "web", "x"}, b
assert (b["Stok"]["sunucu"], b["Stok"]["port"], b["Stok"]["parola"], b["Stok"]["guven"]) == ("10.0.0.4", "1444", "p;q", True)
assert b["Eski"]["windows"] and b["Eski"]["sunucu"] == ".\\SQLEXPRESS" and b["web"]["parola"] == "g@z" and b["x"]["tur"] == "postgres"
m = S.veri_sunuculari()
assert "sunucu:Deneme" in m and "Stok" in m and not any(g in m for g in ("GIZLI", "g@z", "p;q"))
assert "GIZLI1" not in str(S._hata(RuntimeError("Login failed, pwd GIZLI1"), b["x"]))
print("sunucu denetimi tamam")

if canli:
    import baglanti as B
    m = B.veri_tani(["sunucu:Deneme"], konu="Deneme")
    assert canli.get("parola", "\0") not in m
    print(m[:1500])
    r = S.Sunucu(canli)
    try:       # denetim atlansa bile sunucu tarafında yazma olmamalı
        t = next(iter(r.yapi()["tablolar"]))
        try:
            r.sor(f'delete from "{t[0]}"."{t[1]}"' if t[0] else f'delete from "{t[1]}"')
            print("UYARI: silme komutu hata vermedi; geri alındığı denetleniyor")
        except Exception as e:
            print("yazma reddedildi:", str(e)[:120])
        assert r.say(".".join(f'"{p}"' for p in t if p)) >= 1
    finally:
        r.kapat()
    print("canlı sunucu tamam")
