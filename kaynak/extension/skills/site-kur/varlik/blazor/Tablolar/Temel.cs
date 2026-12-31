using System.ComponentModel.DataAnnotations;
using System.Globalization;
using System.Reflection;

namespace Site.Tablolar;

/// <summary>Bütün tabloların ortak yanı.</summary>
public abstract class Kayit
{
    public long Id { get; set; }
}

/// <summary>Yönetim panelinde ve adreslerde kullanılan adlar. Acik = true ise liste herkese görünür.</summary>
[AttributeUsage(AttributeTargets.Class)]
public sealed class VarlikAttribute(string yol, string ad, string cogul) : Attribute
{
    public string Yol => yol;
    public string Ad => ad;
    public string Cogul => cogul;
    public bool Acik { get; set; }
}

[AttributeUsage(AttributeTargets.Property)]
public sealed class SeceneklerAttribute(params string[] degerler) : Attribute
{
    public string[] Degerler => degerler;
}

public enum AlanTuru { Metin, UzunMetin, Sayi, Ondalik, EvetHayir, Tarih, Iliski }

/// <summary>Bir tablo alanının panelde nasıl gösterileceği; sınıfların özelliklerinden okunur.</summary>
public sealed class Alan
{
    static readonly NullabilityInfoContext Bos = new();

    public required PropertyInfo Ozellik { get; init; }
    public required string Etiket { get; init; }
    public required AlanTuru Tur { get; init; }
    public required bool Zorunlu { get; init; }
    public string[]? Secenekler { get; init; }
    public PropertyInfo? Iliski { get; init; }
    public string Ad => Ozellik.Name;

    public static Alan? Oku(PropertyInfo p)
    {
        if (p.GetCustomAttribute<DisplayAttribute>() is not { } gosterim) return null;
        var tip = Nullable.GetUnderlyingType(p.PropertyType) ?? p.PropertyType;
        var iliski = p.Name.EndsWith("Id") ? p.DeclaringType!.GetProperty(p.Name[..^2]) : null;
        bool bos;
        lock (Bos) bos = Bos.Create(p).WriteState == NullabilityState.Nullable;
        return new Alan
        {
            Ozellik = p,
            Etiket = gosterim.Name ?? p.Name,
            Iliski = iliski,
            Secenekler = p.GetCustomAttribute<SeceneklerAttribute>()?.Degerler,
            Zorunlu = !bos && tip != typeof(bool),
            Tur = iliski is not null ? AlanTuru.Iliski
                : tip == typeof(bool) ? AlanTuru.EvetHayir
                : tip == typeof(decimal) ? AlanTuru.Ondalik
                : tip == typeof(DateOnly) ? AlanTuru.Tarih
                : tip == typeof(long) || tip == typeof(int) ? AlanTuru.Sayi
                : p.GetCustomAttribute<DataTypeAttribute>()?.DataType == DataType.MultilineText ? AlanTuru.UzunMetin
                : AlanTuru.Metin,
        };
    }

    public string Goster(Kayit k) => (Iliski ?? Ozellik).GetValue(k) switch
    {
        null => "",
        bool b => b ? "Evet" : "Hayır",
        decimal d => d.ToString("0.00", CultureInfo.InvariantCulture).Replace('.', ','),
        DateOnly t => t.ToString("dd.MM.yyyy", CultureInfo.InvariantCulture),
        var x => x.ToString() ?? "",
    };

    /// <summary>Formdaki ve API'deki biçim.</summary>
    public string Ham(Kayit k) => Ozellik.GetValue(k) switch
    {
        null => "",
        bool b => b ? "1" : "",
        DateOnly t => t.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture),
        IFormattable f => f.ToString(Tur == AlanTuru.Ondalik ? "0.00" : null, CultureInfo.InvariantCulture),
        var x => x.ToString() ?? "",
    };

    /// <summary>Formdan gelen metni alana yazar; olmazsa hata metnini döndürür.</summary>
    public string? Yaz(Kayit k, string? ham)
    {
        ham = ham?.Trim() ?? "";
        if (Tur == AlanTuru.EvetHayir) { Ozellik.SetValue(k, ham == "1"); return null; }
        if (ham == "")
        {
            if (Zorunlu) return "Bu alan zorunlu.";
            Ozellik.SetValue(k, null);
            return null;
        }
        const string gecersiz = "Geçerli bir değer girin.";
        var ci = CultureInfo.InvariantCulture;
        switch (Tur)
        {
            case AlanTuru.Sayi or AlanTuru.Iliski:
                if (!long.TryParse(ham, NumberStyles.AllowLeadingSign, ci, out var n)) return gecersiz;
                if ((Nullable.GetUnderlyingType(Ozellik.PropertyType) ?? Ozellik.PropertyType) == typeof(int))
                {
                    if (n is < int.MinValue or > int.MaxValue) return gecersiz;
                    Ozellik.SetValue(k, (int)n);
                }
                else Ozellik.SetValue(k, n);
                return null;
            case AlanTuru.Ondalik:
                if (!decimal.TryParse(ham.Replace(',', '.'), NumberStyles.AllowLeadingSign | NumberStyles.AllowDecimalPoint, ci, out var d) || Math.Abs(d) >= 10_000_000_000m) return gecersiz;
                Ozellik.SetValue(k, decimal.Round(d, 2, MidpointRounding.AwayFromZero));
                return null;
            case AlanTuru.Tarih:
                if (!DateOnly.TryParseExact(ham, "yyyy-MM-dd", ci, DateTimeStyles.None, out var t)) return gecersiz;
                Ozellik.SetValue(k, t);
                return null;
            default:
                if (Secenekler is not null && !Secenekler.Contains(ham)) return gecersiz;
                if (Ozellik.GetCustomAttribute<MaxLengthAttribute>() is { } u && ham.Length > u.Length) return $"En çok {u.Length} karakter.";
                Ozellik.SetValue(k, ham);
                return null;
        }
    }
}

public sealed class Tablo
{
    public required Type Tip { get; init; }
    public required VarlikAttribute Bilgi { get; init; }
    public required Alan[] Alanlar { get; init; }

    public static readonly Tablo[] Hepsi =
        [.. typeof(Tablo).Assembly.GetTypes()
            .Where(t => t.IsSubclassOf(typeof(Kayit)) && t.GetCustomAttribute<VarlikAttribute>() is not null)
            .OrderBy(t => t.MetadataToken)
            .Select(t => new Tablo { Tip = t, Bilgi = t.GetCustomAttribute<VarlikAttribute>()!, Alanlar = [.. t.GetProperties().OrderBy(p => p.MetadataToken).Select(Alan.Oku).OfType<Alan>()] })];

    public static Tablo? Bul(string? yol, bool acik = false) => Hepsi.FirstOrDefault(t => t.Bilgi.Yol == yol && (!acik || t.Bilgi.Acik));
    public Kayit Yeni() => (Kayit)Activator.CreateInstance(Tip)!;
}
