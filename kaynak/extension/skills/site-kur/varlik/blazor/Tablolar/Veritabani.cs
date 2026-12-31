using System.Data.Common;
using System.Linq.Expressions;
using Microsoft.Data.Sqlite;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Design;
using Microsoft.EntityFrameworkCore.Diagnostics;

namespace Site.Tablolar;

/// <summary>SQLite veritabanı. Yapı değişiklikleri Gecisler klasöründeki adımlarla, site açılırken uygulanır.</summary>
public class Veritabani(DbContextOptions<Veritabani> ayar) : DbContext(ayar)
{
    protected override void OnModelCreating(ModelBuilder m)
    {
        foreach (var t in Tablo.Hepsi) m.Entity(t.Tip).ToTable(t.Bilgi.Yol.Replace('-', '_'));
        // Başka kayıtların kullandığı kayıt silinemez.
        foreach (var f in m.Model.GetEntityTypes().SelectMany(t => t.GetForeignKeys())) f.DeleteBehavior = DeleteBehavior.Restrict;
        m.HasDbFunction(typeof(Veritabani).GetMethod(nameof(Sade))!).HasName("sade");
    }

    /// <summary>Aramada büyük küçük harf ve Türkçe harf farkını kaldırır.</summary>
    public static string? Sade(string? s) => s is null ? null : string.Concat(s.Select(h => char.ToLowerInvariant(h) switch
    {
        'ç' => 'c', 'ğ' => 'g', 'ı' or 'İ' or 'î' => 'i', 'ö' => 'o', 'ş' => 's', 'ü' or 'û' => 'u', 'â' => 'a', var x => x,
    }));

    public IQueryable<Kayit> Kayitlar(Tablo t)
    {
        var s = (IQueryable<Kayit>)typeof(DbContext).GetMethod(nameof(Set), Type.EmptyTypes)!.MakeGenericMethod(t.Tip).Invoke(this, null)!;
        return t.Alanlar.Where(a => a.Iliski is not null).Aggregate(s, (x, a) => x.Include(a.Iliski!.Name));
    }

    public IQueryable<Kayit> Ara(Tablo t, string? q)
    {
        var s = Kayitlar(t);
        q = Sade(q?.Trim());
        if (string.IsNullOrEmpty(q)) return s;
        Expression<Func<string>> aranan = () => q;
        var x = Expression.Parameter(typeof(Kayit), "x");
        Expression? kosul = null;
        foreach (var a in t.Alanlar.Where(a => a.Tur is AlanTuru.Metin or AlanTuru.UzunMetin))
        {
            var deger = Expression.Call(typeof(EF), nameof(EF.Property), [typeof(string)], x, Expression.Constant(a.Ad));
            var sade = Expression.Call(typeof(Veritabani), nameof(Sade), null, deger);
            var icerir = Expression.Call(sade, nameof(string.Contains), null, aranan.Body);
            kosul = kosul is null ? icerir : Expression.OrElse(kosul, icerir);
        }
        return s.Where(Expression.Lambda<Func<Kayit, bool>>(kosul ?? Expression.Constant(false), x));
    }

    public static void Ayarla(DbContextOptionsBuilder o, string dosya) =>
        o.UseSqlite(new SqliteConnectionStringBuilder { DataSource = dosya }.ToString()).AddInterceptors(new Islevler());

    /// <summary>Veritabanını son yapıya getirir; dolu veritabanının önce yedeğini alır.</summary>
    public static void Guncelle(Veritabani vt, string klasor)
    {
        if (vt.Database.GetPendingMigrations().Any() && vt.Database.GetAppliedMigrations().Any())
            vt.Database.ExecuteSql($"VACUUM INTO {Path.Combine(klasor, $"site-yedek-{DateTime.Now:yyyyMMdd-HHmmss}.db")}");
        vt.Database.Migrate();
    }

    sealed class Islevler : DbConnectionInterceptor
    {
        static void Ekle(DbConnection b) => ((SqliteConnection)b).CreateFunction<string?, string?>("sade", Sade, isDeterministic: true);
        public override void ConnectionOpened(DbConnection b, ConnectionEndEventData o) => Ekle(b);
        public override Task ConnectionOpenedAsync(DbConnection b, ConnectionEndEventData o, CancellationToken iptal = default)
        {
            Ekle(b);
            return Task.CompletedTask;
        }
    }
}

/// <summary>Yalnızca "dotnet ef" komutları kullanır; gerçek veritabanına dokunmaz.</summary>
public class TasarimFabrikasi : IDesignTimeDbContextFactory<Veritabani>
{
    public Veritabani CreateDbContext(string[] args)
    {
        var o = new DbContextOptionsBuilder<Veritabani>();
        Veritabani.Ayarla(o, ":memory:");
        return new Veritabani(o.Options);
    }
}
