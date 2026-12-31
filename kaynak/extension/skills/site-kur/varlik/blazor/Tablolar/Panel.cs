using System.Security.Claims;
using System.Security.Cryptography;
using System.Text;
using Microsoft.AspNetCore.Antiforgery;
using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.Authentication.Cookies;
using Microsoft.EntityFrameworkCore;

namespace Site.Tablolar;

/// <summary>Yönetici girişi, veritabanı bağlantısı ve herkese açık listelerin JSON adresleri.</summary>
public static class Panel
{
    public const int SayfaBoyu = 25;
    static string _parola = "";

    public static void PanelEkle(this IServiceCollection s, string veri)
    {
        _parola = ParolaOku(veri);
        s.AddDbContextFactory<Veritabani>(o => Veritabani.Ayarla(o, Path.Combine(veri, "site.db")));
        s.AddAuthorization();
        s.AddAuthentication(CookieAuthenticationDefaults.AuthenticationScheme).AddCookie(o =>
        {
            o.LoginPath = "/giris";
            o.ReturnUrlParameter = "sonra";
            o.Cookie.Name = "oturum";
            o.Cookie.SameSite = SameSiteMode.Lax;
            o.Cookie.SecurePolicy = Environment.GetEnvironmentVariable("HTTPS_ZORUNLU") == "1" ? CookieSecurePolicy.Always : CookieSecurePolicy.SameAsRequest;
            // Parola değişince açık oturumlar kapanır.
            o.Events.OnValidatePrincipal = b =>
            {
                if (b.Principal?.FindFirstValue("iz") != Iz()) b.RejectPrincipal();
                return Task.CompletedTask;
            };
        });
    }

    public static void PanelBagla(this WebApplication app, string veri)
    {
        using (var vt = app.Services.GetRequiredService<IDbContextFactory<Veritabani>>().CreateDbContext())
            Veritabani.Guncelle(vt, veri);
        app.UseAuthentication();
        app.UseAuthorization();
        app.MapPost("/cikis", async (HttpContext b, IAntiforgery koruma) =>
        {
            if (!await koruma.IsRequestValidAsync(b)) return Results.BadRequest();
            await b.SignOutAsync();
            return Results.Redirect("/");
        });
        app.MapGet("/api/{yol}", async (string yol, string? q, int? sayfa, Veritabani vt) =>
        {
            if (Tablo.Bul(yol, acik: true) is not { } t) return Results.NotFound();
            var (kayitlar, no, adet) = await vt.Dilim(t, q, sayfa ?? 1);
            return Results.Json(new { kayitlar = kayitlar.Select(k => Json(t, k)), sayfa = no, sayfa_sayisi = adet });
        });
        app.MapGet("/api/{yol}/{no:long}", async (string yol, long no, Veritabani vt) =>
            Tablo.Bul(yol, acik: true) is { } t && await vt.Kayitlar(t).FirstOrDefaultAsync(k => k.Id == no) is { } k ? Results.Json(Json(t, k)) : Results.NotFound());
    }

    public static async Task<(List<Kayit> Kayitlar, int Sayfa, int SayfaSayisi)> Dilim(this Veritabani vt, Tablo t, string? q, int sayfa)
    {
        var s = vt.Ara(t, q);
        var adet = Math.Max(1, (int)Math.Ceiling(await s.CountAsync() / (double)SayfaBoyu));
        sayfa = Math.Clamp(sayfa, 1, adet);
        return (await s.AsNoTracking().OrderByDescending(k => k.Id).Skip((sayfa - 1) * SayfaBoyu).Take(SayfaBoyu).ToListAsync(), sayfa, adet);
    }

    static Dictionary<string, object?> Json(Tablo t, Kayit k)
    {
        var s = new Dictionary<string, object?> { ["id"] = k.Id };
        foreach (var a in t.Alanlar)
            s[char.ToLowerInvariant(a.Ad[0]) + a.Ad[1..]] = a.Tur == AlanTuru.Ondalik && a.Ozellik.GetValue(k) is not null ? a.Ham(k) : a.Ozellik.GetValue(k);
        return s;
    }

    static string Iz() => Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes("oturum:" + _parola)));

    public static bool ParolaDogru(string? ad, string? parola) => ad?.Trim() == "yonetici" && CryptographicOperations.FixedTimeEquals(
        SHA256.HashData(Encoding.UTF8.GetBytes(parola ?? "")), SHA256.HashData(Encoding.UTF8.GetBytes(_parola)));

    public static ClaimsPrincipal Yonetici() => new(new ClaimsIdentity(
        [new(ClaimTypes.Name, "yonetici"), new("iz", Iz())], CookieAuthenticationDefaults.AuthenticationScheme));

    /// <summary>YONETICI_PAROLA tanımlıysa o, değilse veri klasöründeki dosya. Dosya yoksa rastgele parolayla oluşur.</summary>
    static string ParolaOku(string veri)
    {
        if (Environment.GetEnvironmentVariable("YONETICI_PAROLA") is { Length: > 0 } p) return p;
        var dosya = Path.Combine(veri, "yonetici-parolasi.txt");
        if (!File.Exists(dosya) || File.ReadAllText(dosya).Trim() == "")
        {
            File.WriteAllText(dosya, "");
            if (!OperatingSystem.IsWindows()) File.SetUnixFileMode(dosya, UnixFileMode.UserRead | UnixFileMode.UserWrite);
            File.WriteAllText(dosya, RandomNumberGenerator.GetString("abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789", 16) + "\n");
        }
        return File.ReadAllText(dosya).Trim();
    }
}
