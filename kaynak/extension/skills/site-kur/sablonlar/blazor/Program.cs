using System.Diagnostics;
using System.Security.Cryptography;
using Microsoft.AspNetCore.DataProtection;
using Microsoft.AspNetCore.HttpOverrides;

var masaustu = args.Contains("--masaustu");
if (masaustu) Masaustu.Hazirla();
else EnvYukle(Path.Combine(Directory.GetCurrentDirectory(), ".env"));

// Yayında dosyalar programın yanında, geliştirmede proje klasöründedir.
var kok = File.Exists(Path.Combine(AppContext.BaseDirectory, "wwwroot", "stil.css"))
    ? AppContext.BaseDirectory : Directory.GetCurrentDirectory();
var builder = WebApplication.CreateBuilder(new WebApplicationOptions { Args = args, ContentRootPath = kok });
builder.Configuration.AddJsonFile("site.json", optional: false, reloadOnChange: true);
builder.Configuration["AllowedHosts"] =
    (Environment.GetEnvironmentVariable("IZINLI_ADRESLER") ?? "localhost,127.0.0.1").Replace(',', ';');

var veri = Environment.GetEnvironmentVariable("VERI_KLASORU") is { Length: > 0 } v ? v : Path.Combine(kok, "veri");
Directory.CreateDirectory(veri);
builder.Services.AddDataProtection().SetApplicationName("site")
    .PersistKeysToFileSystem(new DirectoryInfo(Path.Combine(veri, "anahtarlar")));
builder.Services.AddRazorComponents().AddInteractiveServerComponents();
// Varsayılan olarak yalnızca aynı makinedeki web sunucusundan (Caddy, IIS) gelen iletme başlıklarına güvenilir.
builder.Services.Configure<ForwardedHeadersOptions>(o =>
    o.ForwardedHeaders = ForwardedHeaders.XForwardedFor | ForwardedHeaders.XForwardedProto);

builder.WebHost.UseStaticWebAssets();

var app = builder.Build();
app.UseForwardedHeaders();
if (!app.Environment.IsDevelopment()) app.UseExceptionHandler("/hata", createScopeForErrors: true);
app.UseStatusCodePagesWithReExecute("/hata", "?kod={0}", createScopeForStatusCodePages: true);
app.Use(async (baglam, sonraki) =>
{
    baglam.Response.Headers["X-Content-Type-Options"] = "nosniff";
    baglam.Response.Headers["Referrer-Policy"] = "strict-origin-when-cross-origin";
    if (!app.Environment.IsDevelopment()) baglam.Response.Headers["X-Frame-Options"] = "SAMEORIGIN";
    await sonraki();
});
app.UseAntiforgery();
app.MapStaticAssets();
app.MapRazorComponents<Site.Components.App>().AddInteractiveServerRenderMode();
app.MapGet("/saglik", () => Results.Json(new { durum = "iyi" }));

if (masaustu) await Masaustu.Calistir(app);
else app.Run();

static void EnvYukle(string dosya)
{
    if (!File.Exists(dosya)) return;
    foreach (var satir in File.ReadAllLines(dosya))
    {
        var i = satir.IndexOf('=');
        if (i < 1 || satir.TrimStart().StartsWith('#')) continue;
        var ad = satir[..i].Trim();
        if (Environment.GetEnvironmentVariable(ad) is null)
            Environment.SetEnvironmentVariable(ad, satir[(i + 1)..].Trim().Trim('"', '\''));
    }
}

/// <summary>--masaustu ile açıldığında site yalnızca bu bilgisayarda, kendi penceresinde çalışır.</summary>
static class Masaustu
{
    static string _veri = "";

    public static void Hazirla()
    {
        var ad = Path.GetFileNameWithoutExtension(Environment.ProcessPath) ?? "Site";
        _veri = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData, Environment.SpecialFolderOption.Create), ad);
        Directory.CreateDirectory(_veri);
        Environment.SetEnvironmentVariable("VERI_KLASORU", _veri);
        Environment.SetEnvironmentVariable("IZINLI_ADRESLER", "127.0.0.1");
        Environment.SetEnvironmentVariable("ASPNETCORE_URLS", "http://127.0.0.1:0");
        Environment.SetEnvironmentVariable("ASPNETCORE_ENVIRONMENT", "Production");
        var gizli = Path.Combine(_veri, "gizli.txt");
        if (!File.Exists(gizli)) File.WriteAllText(gizli, Convert.ToHexString(RandomNumberGenerator.GetBytes(32)));
        Environment.SetEnvironmentVariable("GIZLI_ANAHTAR", File.ReadAllText(gizli));
    }

    public static async Task Calistir(WebApplication app)
    {
        await app.StartAsync();
        var adres = app.Urls.First();
        var tarayici = Tarayici();
        if (tarayici is null)
        {
            Process.Start(new ProcessStartInfo(adres) { UseShellExecute = true });
            await app.WaitForShutdownAsync();
            return;
        }
        var bilgi = new ProcessStartInfo(tarayici);
        bilgi.ArgumentList.Add($"--app={adres}");
        bilgi.ArgumentList.Add($"--user-data-dir={Path.Combine(_veri, "pencere")}");
        bilgi.ArgumentList.Add("--no-first-run");
        using var pencere = Process.Start(bilgi)!;
        await pencere.WaitForExitAsync();
        await app.StopAsync();
    }

    static string? Tarayici()
    {
        string[] kokler = [
            Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),
            Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData)];
        string[] adlar = ["Microsoft/Edge/Application/msedge.exe", "Google/Chrome/Application/chrome.exe"];
        var linux = new[] { "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/microsoft-edge" };
        return kokler.Where(k => k != "").SelectMany(k => adlar.Select(a => Path.Combine(k, a))).Concat(linux).FirstOrDefault(File.Exists);
    }
}
