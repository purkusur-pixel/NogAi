"""SQL Server, MySQL/MariaDB ve PostgreSQL sunucularından salt okunur veri alma.

Bağlantı bilgileri uygulamanın güvenli kasasında durur (VT_BAGLANTILAR); parola modele, sohbete ve hata metnine yazılmaz.
"""
from __future__ import annotations

import datetime as dt
import decimal
import json
import os
import re
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote, urlsplit

from evren_sdk import ayar, calisma_klasoru

ON_EK = "sunucu:"
TURLER = {"mssql": "SQL Server", "mysql": "MySQL veya MariaDB", "postgres": "PostgreSQL"}
KAPI = {"mssql": 1433, "mysql": 3306, "postgres": 5432}
SURE = 240
PARCA = 2000
YOL = "Bağlantı, Veri analizi sayfasındaki 'Sunucuya bağlan' düğmesiyle eklenir; parolayı sohbete yazdırma."
LEHCE = {"mssql": "T-SQL: LIMIT yerine TOP (n) veya OFFSET … FETCH; tarih için DATEPART, FORMAT; WITH içinde ORDER BY yalnızca TOP ile.",
         "mysql": "MySQL: ANSI_QUOTES açık, çift tırnak ad içindir, metin tek tırnakla yazılır; LIMIT n.",
         "postgres": "PostgreSQL: büyük harfli adlar çift tırnak ister; ortanca için percentile_cont(0.5) within group (order by x); LIMIT n."}


def baglantilar() -> dict:
    try:
        d = json.loads(ayar("VT_BAGLANTILAR", "{}"))
        return d if isinstance(d, dict) else {}
    except ValueError:
        return {}


def sunucu_mu(kaynaklar) -> str:
    """Kaynak bir sunucuysa bağlantı adını döndürür."""
    k = [kaynaklar] if isinstance(kaynaklar, str) else list(kaynaklar or [])
    s = [x for x in k if str(x).lower().startswith(ON_EK)]
    if s and len(k) > 1:
        raise ValueError("Sunucu başka kaynakla birlikte incelenmez. Gereken veriyi veri_sorgula ile (kaydet) dosyaya alın, sonra dosyaları birlikte inceleyin.")
    return s[0][len(ON_EK):].strip() if s else ""


# ------------------------------------------------------------------ bağlanma
def _yerel(s: str) -> bool:
    h = re.split(r"[\\,:]", s.strip().lower())[0]
    return h in ("localhost", "127.0.0.1", ".", "(local)", "(localdb)", "::1", os.environ.get("COMPUTERNAME", ".").lower())


def _hata(e: Exception, k: dict) -> ValueError:
    m = re.sub(r"\s+", " ", str(e))
    if k.get("parola"):
        m = m.replace(k["parola"], "•••")
    yer = f"{k.get('sunucu')}{'/' + k['veritabani'] if k.get('veritabani') else ''}"
    for desen, t in ((r"certificate|SSL Provider", "Sunucunun güvenlik sertifikası doğrulanamadı. Sunucu kurumunuzun içindeyse ve güveniyorsanız 'Sertifikayı doğrulamadan bağlan' seçeneğini işaretleyin."),
                     (r"Login failed|Access denied for user|password authentication failed|no password supplied|cannot open database|4060|role .* does not exist", "Sunucu girişi kabul etmedi. Kullanıcı adını, parolayı ve veritabanı adını denetleyin."),
                     (r"Unknown database|database .* does not exist", "Bu adda veritabanı yok veya hesabın yetkisi yok."),
                     (r"Can't connect|refused|timed? ?out|unable to (connect|establish)|getaddrinfo|resolve|network|not found or not accessible|server is not found|0x2|Name or service", "Sunucuya ulaşılamadı. Adresi ve kapıyı (port), sunucunun çalıştığını ve ağdan erişime açık olduğunu denetleyin. SQL Server Express için adres genellikle BILGISAYAR\\SQLEXPRESS biçimindedir.")):
        if re.search(desen, m, re.I):
            return ValueError(f"{yer}: {t} ({m[:220]})")
    return ValueError(f"{yer}: {m[:400]}")


class Sunucu:
    def __init__(self, k: dict, bekle: int = 15):
        self.k, self.tur = k, k.get("tur")
        if self.tur not in TURLER:
            raise ValueError("Sunucu türü mssql, mysql veya postgres olmalı.")
        if not str(k.get("sunucu") or "").strip():
            raise ValueError("Sunucu adresini yazın.")
        try:
            self.b = getattr(self, "_" + self.tur)(k, bekle)
        except ImportError as e:
            raise ValueError(f"{TURLER[self.tur]} sürücüsü yüklenemedi: {e}") from None
        except Exception as e:
            raise _hata(e, k) from None

    @staticmethod
    def _mssql(k, bekle):
        try:
            import mssql_python
        except ModuleNotFoundError:
            raise ValueError("SQL Server sürücüsü kurulu değil. Araçlar > Veri analizi > Sunucuya bağlan bölümünde Bağlan düğmesine basın; onayınızla indirilir.") from None
        kacis = lambda x: "{" + str(x).replace("}", "}}") + "}"
        s = str(k["sunucu"]).strip()
        if k.get("port") and "," not in s and "\\" not in s:
            s += f",{int(k['port'])}"
        p = [f"SERVER={kacis(s)}", "Encrypt=" + ("no" if s.lower().startswith("(localdb)") else "yes"), f"TrustServerCertificate={'yes' if k.get('guven') or _yerel(s) else 'no'}"]
        if k.get("veritabani"):
            p.append(f"DATABASE={kacis(k['veritabani'])}")
        p += ["Trusted_Connection=yes"] if k.get("windows") else [f"UID={kacis(k.get('kullanici') or '')}", f"PWD={kacis(k.get('parola') or '')}"]
        b = mssql_python.connect(";".join(p), autocommit=False, timeout=bekle)
        b.timeout = SURE
        return b

    @staticmethod
    def _mysql(k, bekle):
        import pymysql
        import pymysql.cursors
        a = dict(host=str(k["sunucu"]).strip(), port=int(k.get("port") or 3306), user=k.get("kullanici") or "", password=k.get("parola") or "", database=k.get("veritabani") or None, connect_timeout=bekle, charset="utf8mb4", cursorclass=pymysql.cursors.SSCursor, autocommit=False)
        if _yerel(a["host"]):
            b = pymysql.connect(**a)
        else:
            import ssl
            c = ssl.create_default_context()
            if k.get("guven"):
                c.check_hostname, c.verify_mode = False, ssl.CERT_NONE
            b = pymysql.connect(**a, ssl=c)
        with b.cursor() as i:
            # NO_BACKSLASH_ESCAPES: metin sabitleri denetim() ile sunucuda aynı okunsun.
            i.execute("set session sql_mode = concat(@@sql_mode, ',ANSI_QUOTES,NO_BACKSLASH_ESCAPES')")
            i.execute("select version()")
            maria = "maria" in str(i.fetchall()[0][0]).lower()
            i.execute(f"set session max_statement_time = {SURE}" if maria else f"set session max_execution_time = {SURE * 1000}")
            i.execute("set session transaction read only")
        b.commit()
        return b

    @staticmethod
    def _postgres(k, bekle):
        import psycopg
        s = str(k["sunucu"]).strip()
        b = psycopg.connect(host=s, port=int(k.get("port") or 5432), user=k.get("kullanici") or None, password=k.get("parola") or None, dbname=k.get("veritabani") or "postgres", connect_timeout=bekle, sslmode="prefer" if k.get("guven") or _yerel(s) else "verify-full", sslrootcert=None if k.get("guven") or _yerel(s) else "system", options=f"-c statement_timeout={SURE * 1000}")
        b.read_only = True
        return b

    def sor(self, sql: str, tavan: int | None = None) -> tuple[list, list]:
        """Kod içindeki hazır sorgular ve denetim()'den geçmiş sorgular içindir. (sütunlar, satırlar)"""
        i = self.b.cursor(name="evren") if self.tur == "postgres" else self.b.cursor()
        try:
            i.execute(sql)
            ad = [x[0] for x in i.description or []]
            l = []
            while tavan is None or len(l) < tavan:      # parça parça: sürücülerin tek seferlik bellek sınırı var
                r = i.fetchmany(PARCA if tavan is None else min(PARCA, tavan - len(l)))
                if not r:
                    break
                l += [tuple(map(deger, x)) for x in r]
            return ad, l
        finally:
            try:
                i.close()
            finally:
                self.b.rollback()

    def kapat(self):
        try:
            self.b.close()
        except Exception:
            pass

    # -------------------------------------------------------------- yapı
    def veritabanlari(self) -> list[str]:
        q = {"mssql": "select name from sys.databases where database_id > 4 and state = 0 and has_dbaccess(name) = 1 order by name",
             "mysql": "select schema_name from information_schema.schemata where schema_name not in ('mysql','sys','information_schema','performance_schema') order by 1",
             "postgres": "select datname from pg_database where not datistemplate and datallowconn and has_database_privilege(datname, 'connect') order by 1"}[self.tur]
        return [r[0] for r in self.sor(q)[1]]

    def yazabilir(self) -> bool:
        try:
            if self.tur == "mysql":
                return any(re.search(r"\b(ALL PRIVILEGES|INSERT|UPDATE|DELETE|DROP)\b", str(r[0]).split(" ON ")[0]) for r in self.sor("show grants")[1])
            q = {"mssql": "select case when is_srvrolemember('sysadmin') = 1 or is_member('db_owner') = 1 or is_member('db_datawriter') = 1 or has_perms_by_name(db_name(), 'DATABASE', 'INSERT') = 1 then 1 else 0 end",
                 "postgres": "select case when (select rolsuper from pg_roles where rolname = current_user) or exists (select 1 from pg_class where relkind = 'r' and relnamespace not in (select oid from pg_namespace where nspname in ('pg_catalog','information_schema')) and has_table_privilege(oid, 'insert')) then 1 else 0 end"}[self.tur]
            return bool(self.sor(q)[1][0][0])
        except Exception:
            return False

    def yapi(self) -> dict:
        """{(şema, tablo): {satir, gorunum, sutunlar: [(ad, tür)], tekil: {sütun}}} ve dış anahtarlar [(tablo, [sütun], tablo, [sütun])]."""
        t, self.sema = {}, {"mssql": "dbo", "mysql": self.k.get("veritabani") or "", "postgres": "public"}[self.tur]
        if self.tur == "mssql":
            d = self.sor("select schema_name()")[1][0][0]
            self.sema = d or "dbo"
        haric = {"mssql": "s.name not in ('sys','INFORMATION_SCHEMA')"}
        q = {"mssql": f"select s.name, o.name, case o.type when 'V' then 1 else 0 end, (select sum(p.rows) from sys.partitions p where p.object_id = o.object_id and p.index_id in (0,1)) from sys.objects o join sys.schemas s on s.schema_id = o.schema_id where o.type in ('U','V') and o.is_ms_shipped = 0 and {haric['mssql']}",
             "mysql": "select table_schema, table_name, case table_type when 'VIEW' then 1 else 0 end, table_rows from information_schema.tables where table_schema = database()",
             "postgres": "select n.nspname, c.relname, case when c.relkind in ('v','m') then 1 else 0 end, c.reltuples::bigint from pg_class c join pg_namespace n on n.oid = c.relnamespace where c.relkind in ('r','p','v','m','f') and not c.relispartition and n.nspname not in ('pg_catalog','information_schema') and n.nspname not like 'pg_%' and has_table_privilege(c.oid, 'select')"}[self.tur]
        for s, a, g, n in self.sor(q)[1]:
            t[s, a] = {"satir": None if g or n is None or n < 0 else int(n), "gorunum": bool(g), "sutunlar": [], "tekil": set()}
        kos = " where table_schema = database()" if self.tur == "mysql" else ""
        for s, a, c, y, u in self.sor(f"select table_schema, table_name, column_name, data_type, character_maximum_length from information_schema.columns{kos} order by table_schema, table_name, ordinal_position")[1]:
            if (s, a) in t:
                t[s, a]["sutunlar"].append((c, str(y).lower(), u))
        q = {"mssql": "select s.name, o.name, min(c.name) from sys.indexes i join sys.index_columns k on k.object_id = i.object_id and k.index_id = i.index_id and k.is_included_column = 0 join sys.columns c on c.object_id = k.object_id and c.column_id = k.column_id join sys.objects o on o.object_id = i.object_id join sys.schemas s on s.schema_id = o.schema_id where i.is_unique = 1 and i.has_filter = 0 group by s.name, o.name, i.index_id having count(*) = 1",
             "mysql": "select table_schema, table_name, min(column_name) from information_schema.statistics where table_schema = database() and non_unique = 0 group by table_schema, table_name, index_name having count(*) = 1",
             "postgres": "select n.nspname, c.relname, a.attname from pg_index i join pg_class c on c.oid = i.indrelid join pg_namespace n on n.oid = c.relnamespace join pg_attribute a on a.attrelid = c.oid and a.attnum = i.indkey[0] where i.indisunique and i.indnkeyatts = 1 and i.indpred is null"}[self.tur]
        for s, a, c in self.sor(q)[1]:
            if (s, a) in t:
                t[s, a]["tekil"].add(c)
        q = {"mssql": "select f.object_id, s1.name, o1.name, c1.name, s2.name, o2.name, c2.name from sys.foreign_key_columns k join sys.foreign_keys f on f.object_id = k.constraint_object_id join sys.objects o1 on o1.object_id = k.parent_object_id join sys.schemas s1 on s1.schema_id = o1.schema_id join sys.columns c1 on c1.object_id = k.parent_object_id and c1.column_id = k.parent_column_id join sys.objects o2 on o2.object_id = k.referenced_object_id join sys.schemas s2 on s2.schema_id = o2.schema_id join sys.columns c2 on c2.object_id = k.referenced_object_id and c2.column_id = k.referenced_column_id order by f.object_id, k.constraint_column_id",
             "mysql": "select concat(table_name, '.', constraint_name), table_schema, table_name, column_name, referenced_table_schema, referenced_table_name, referenced_column_name from information_schema.key_column_usage where table_schema = database() and referenced_table_name is not null order by 1, ordinal_position",
             "postgres": "select k.oid::bigint, n1.nspname, c1.relname, a1.attname, n2.nspname, c2.relname, a2.attname from pg_constraint k cross join lateral unnest(k.conkey, k.confkey) with ordinality u(x, y, s) join pg_class c1 on c1.oid = k.conrelid join pg_namespace n1 on n1.oid = c1.relnamespace join pg_attribute a1 on a1.attrelid = c1.oid and a1.attnum = u.x join pg_class c2 on c2.oid = k.confrelid join pg_namespace n2 on n2.oid = c2.relnamespace join pg_attribute a2 on a2.attrelid = c2.oid and a2.attnum = u.y where k.contype = 'f' and k.conparentid = 0 order by k.oid, u.s"}[self.tur]
        fk = {}
        for i, s1, t1, c1, s2, t2, c2 in self.sor(q)[1]:
            x = fk.setdefault(i, ((s1, t1), [], (s2, t2), []))
            x[1].append(c1)
            x[3].append(c2)
        return {"tablolar": t, "fk": [x for x in fk.values() if x[0] in t and x[2] in t]}

    def say(self, ref: str) -> int:
        return int(self.sor(f"select count(*) from {ref}")[1][0][0])

    def ornek(self, ref: str, sutunlar: list, n: int) -> list:
        """İlk n satır; uzun metinler kısaltılır, ikili alanlar okunmaz."""
        l = []
        for c, y, u in sutunlar:
            q = '"' + c.replace('"', '""') + '"'
            if re.search(r"binary|blob|image|bytea|geometry|geography|timestamp$|rowversion|vector|hierarchyid", y) and not (y == "timestamp" and self.tur != "mssql"):
                l.append(f"null as {q}")
            elif re.search(r"text|xml|json|clob", y) or (u is not None and (u < 0 or u > 500)):
                l.append(f"{'substring' if self.tur == 'mssql' else 'left'}(cast({q} as {'nvarchar(max)' if self.tur == 'mssql' else 'char' if self.tur == 'mysql' else 'text'}), {'1, ' if self.tur == 'mssql' else ''}200) as {q}")
            elif y == "sql_variant":
                l.append(f"cast({q} as nvarchar(200)) as {q}")
            else:
                l.append(q)
        bas, son = (f"top ({n}) ", "") if self.tur == "mssql" else ("", f" limit {n}")
        return self.sor(f"select {bas}{', '.join(l)} from {ref}{son}")[1]

    def eslesen(self, ref: str, sutun: str, degerler: list) -> int:
        """Verilen değerlerden kaçı bu sütunda var? (değerler sabit olarak kaçışlanır)"""
        s = lambda x: str(x) if isinstance(x, int) else ("N" if self.tur == "mssql" else "") + "'" + str(x).replace("'", "''").replace("\x00", "") + "'"
        c = '"' + sutun.replace('"', '""') + '"'
        return int(self.sor(f"select count(distinct {c}) from {ref} where {c} in ({', '.join(map(s, degerler))})")[1][0][0])


def deger(x):
    if x is None or isinstance(x, (str, int, float)) and not isinstance(x, bool):
        return x
    if isinstance(x, bool):
        return int(x)
    if isinstance(x, decimal.Decimal):
        return int(x) if x == x.to_integral_value() and x.as_tuple().exponent >= 0 else float(x)
    if isinstance(x, dt.datetime):
        return x.isoformat(sep=" ", timespec="seconds")
    if isinstance(x, dt.date):
        return x.isoformat()
    if isinstance(x, (bytes, bytearray, memoryview)):
        return bytes(x)
    if isinstance(x, (dict, list)):
        return json.dumps(x, ensure_ascii=False, default=str)
    return str(x)


# ------------------------------------------------------------------ sorgu denetimi
YASAK = re.compile(r"\b(into|insert|update|delete|merge|drop|alter|create|truncate|grant|revoke|deny|exec|execute|call|do|handler|load|load_file|copy|set|declare|use|begin|commit|rollback|savepoint|lock|unlock|kill|shutdown|backup|restore|dbcc|waitfor|reconfigure|bulk|writetext|updatetext|openrowset|openquery|opendatasource|openxml|sleep|benchmark|get_lock|"
                   r"vacuum|analyze|refresh|listen|notify|nextval|setval|set_config|dblink\w*|lo_\w+|pg_(?:read|write|ls|stat_file|terminate|cancel|reload|rotate|sleep|advisory|logical|create|drop|switch|promote|start|stop|backup|wal|export)\w*|xp_\w+|sp_\w+|query_to_xml\w*|table_to_xml\w*|database_to_xml\w*|cursor_to_xml\w*|next\s+value\s+for)\b", re.I)


def denetim(sql: str, tur: str) -> str:
    """Yalnızca tek ve okuyan bir sorguya izin verir; sunucuda ayrıca salt okunur işlem veya geri alma vardır."""
    sql = sql.strip().rstrip(";").strip()
    if "\x00" in sql:
        raise ValueError("Sorguda geçersiz karakter var.")
    adlar = r"|\[(?:[^\]]|\]\])*\]" if tur == "mssql" else r"|`(?:[^`]|``)*`" if tur == "mysql" else ""
    if tur == "postgres" and (re.search(r"\$\w*\$", sql) or re.search(r"\b(e|u&)'", sql, re.I)):
        raise ValueError("Bu metin yazımı kullanılamaz; metinleri düz tek tırnakla yazın.")
    duz = re.sub(r"'(?:[^']|'')*'|\"(?:[^\"]|\"\")*\"" + adlar, " x ", sql)
    if re.search(r"--|/\*|#", duz):
        raise ValueError("Sunucu sorgusunda açıklama satırı (--, /* */, #) kullanılamaz.")
    if re.search(r"['\"`;]", duz) and not (tur == "mssql" and not re.search(r"['\";]", duz)):
        raise ValueError("Yalnızca tek bir sorgu çalışır; noktalı virgül veya kapanmamış tırnak var.")
    if not re.match(r"(select|with)\b", duz, re.I):
        raise ValueError("Yalnızca SELECT veya WITH ile başlayan sorgu çalışır; veri değiştirilmez.")
    y = YASAK.search(duz)
    if y:
        raise ValueError(f"'{y[0]}' okuma sorgusunda kullanılamaz; veri değiştirilmez. Bu bir sütun adıysa çift tırnağa alın.")
    return sql


# ------------------------------------------------------------------ projede yazılı bağlantılar
def _ado(ad: str, s: str, dosya: str) -> dict | None:
    d = {}
    for a, v in re.findall(r"\s*([^=;]+?)\s*=\s*(\"[^\"]*\"|'[^']*'|[^;]*)", s):
        d[re.sub(r"\s", "", a).lower()] = v.strip().strip("\"'")
    al = lambda *k: next((d[x] for x in k if d.get(x)), "")
    sun = al("server", "datasource", "host", "addr", "address", "networkaddress")
    if not sun or re.search(r"\.(db|sqlite3?|mdf)$", sun, re.I) or "attachdbfilename" in d:
        return None
    tur = "postgres" if "host" in d else "mysql" if re.search("mysql|maria", s + ad, re.I) or d.get("port") == "3306" or "sslmode" in d or "allowuservariables" in d else "mssql"
    sun, port = re.sub(r"^(tcp|np|lpc):", "", sun, flags=re.I), al("port")
    if tur == "mssql" and "," in sun:
        sun, port = sun.split(",", 1)
    return {"ad": ad, "tur": tur, "sunucu": sun.strip(), "port": port.strip(), "veritabani": al("database", "initialcatalog"), "kullanici": al("userid", "uid", "user", "username"), "parola": al("password", "pwd"),
            "windows": al("trusted_connection", "integratedsecurity").lower() in ("true", "yes", "sspi"), "guven": al("trustservercertificate").lower() in ("true", "yes"), "dosya": dosya}


def _adres(ad: str, s: str, dosya: str) -> dict | None:
    try:
        u = urlsplit(s)
        tur = {"mysql": "mysql", "mariadb": "mysql", "postgres": "postgres", "postgresql": "postgres", "mssql": "mssql", "sqlserver": "mssql"}.get(u.scheme.split("+")[0].lower())
        return tur and u.hostname and {"ad": ad, "tur": tur, "sunucu": u.hostname, "port": str(u.port or ""), "veritabani": unquote(u.path.strip("/")), "kullanici": unquote(u.username or ""), "parola": unquote(u.password or ""), "windows": False, "guven": False, "dosya": dosya}
    except ValueError:
        return None


def projede_bul() -> list[dict]:
    """appsettings.json, web.config ve .env dosyalarındaki bağlantılar (üç düzey)."""
    kok, out = calisma_klasoru().resolve(), []
    for d, alt, ad in os.walk(kok):
        p = Path(d)
        der = len(p.relative_to(kok).parts)
        alt[:] = [a for a in sorted(alt) if der < 3 and not re.match(r"^\.|^(node_modules|bin|obj|venv|__pycache__|dist|build|vendor|packages)$", a, re.I)]
        for a in sorted(ad):
            f, kisa = p / a, a.lower()
            if not (re.fullmatch(r"appsettings(\..+)?\.json|(web|app)\.config|\.env(\.\w+)?", kisa)) or "example" in kisa or f.stat().st_size > 1e6:
                continue
            g = str(f.relative_to(kok))
            on = p.name if p != kok else kok.name
            try:
                t = f.read_text(encoding="utf-8-sig", errors="replace")
                if kisa.endswith(".json"):
                    j = json.loads(re.sub(r"^\s*//.*$", "", t, flags=re.M))
                    out += [_ado(f"{on} {n}", v, g) for n, v in (j.get("ConnectionStrings") or {}).items() if isinstance(v, str)]
                elif kisa.endswith(".config"):
                    out += [_ado(f"{on} {x.get('name')}", x.get("connectionString") or "", g) for x in ET.fromstring(t).iter("add") if x.get("connectionString")]
                else:
                    e = {m[1]: m[2].strip().strip("\"'") for m in re.finditer(r"^\s*(?:export\s+)?(\w+)\s*=\s*(.*)$", t, re.M)}
                    out += [_adres(f"{on} {n}", v, g) for n, v in e.items() if re.match(r"\w+(\+\w+)?://", v)]
                    tur = {"mysql": "mysql", "mariadb": "mysql", "pgsql": "postgres", "postgres": "postgres", "sqlsrv": "mssql"}.get(e.get("DB_CONNECTION", "").lower())
                    if tur and e.get("DB_HOST"):
                        out.append({"ad": f"{on} {e.get('DB_DATABASE', '')}".strip(), "tur": tur, "sunucu": e["DB_HOST"], "port": e.get("DB_PORT", ""), "veritabani": e.get("DB_DATABASE", ""), "kullanici": e.get("DB_USERNAME", ""), "parola": e.get("DB_PASSWORD", ""), "windows": False, "guven": False, "dosya": g})
            except (OSError, ValueError, ET.ParseError):
                continue
    tek = {}
    for x in out:
        if x:
            tek.setdefault((x["tur"], x["sunucu"].lower(), x["veritabani"].lower(), x["kullanici"]), x)
    return list(tek.values())[:20]


def veri_sunuculari() -> str:
    """Kayıtlı veritabanı sunucularını ve projede yazılı bağlantıları listeler; parola göstermez."""
    k, b = baglantilar(), projede_bul()
    yaz = lambda x: f"{TURLER.get(x.get('tur'), '?')}, {x.get('sunucu')}, veritabanı {x.get('veritabani') or 'seçilmemiş'}"
    out = ["Kayıtlı bağlantılar:\n" + "\n".join(f"- {ON_EK}{a} ({yaz(x)})" for a, x in k.items()) + "\nKullanmak için kaynaklar alanına bu adı tek başına yaz." if k else "Kayıtlı sunucu bağlantısı yok. " + YOL]
    var = {(x.get("tur"), str(x.get("sunucu")).lower(), str(x.get("veritabani")).lower()) for x in k.values()}
    yeni = [x for x in b if (x["tur"], x["sunucu"].lower(), x["veritabani"].lower()) not in var]
    if yeni:
        out.append("Proje dosyalarında bulunan, henüz eklenmemiş bağlantılar (kullanıcı Veri analizi sayfasında tek tıkla ekleyebilir):\n" + "\n".join(f"- {x['ad']} ({yaz(x)}), {x['dosya']}" for x in yeni))
    return "\n\n".join(out)


def ekran_vt_bul() -> list[dict]:
    """Yalnızca uygulamanın kendisi çağırır; parola ekrana gönderilmeden ayıklanır."""
    return projede_bul()


def ekran_vt_dene(baglanti: dict) -> dict:
    s = Sunucu(baglanti)
    try:
        l = s.veritabanlari()
        if not baglanti.get("veritabani"):
            return {"veritabanlari": l, "tablo": None, "yazabilir": False}
        if s.tur == "mssql" and s.sor("select db_name()")[1][0][0].lower() != str(baglanti["veritabani"]).lower():
            raise ValueError("Bu veritabanı açılamadı.")
        return {"veritabanlari": l, "tablo": sum(not x["gorunum"] for x in s.yapi()["tablolar"].values()), "yazabilir": s.yazabilir()}
    finally:
        s.kapat()
