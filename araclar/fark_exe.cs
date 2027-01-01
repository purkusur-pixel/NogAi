using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Security.Cryptography;
using System.Threading;

// NogAi Studio artimli guncelleyici (1.19.x -> 1.20.0):
// Tum kurulumu silmeden yalnizca SHA-256 ozeti degisen veya yeni eklenen eklenti dosyalarini yazar.
class NogAiFarkGuncelle {
  static string Sha256(byte[] data) {
    using (var sha = SHA256.Create()) {
      var h = sha.ComputeHash(data);
      return BitConverter.ToString(h).Replace("-", "").ToLowerInvariant();
    }
  }

  static void BekleKapanis(string kok) {
    string hedef = kok.TrimEnd('\\') + "\\";
    for (int i = 0; i < 40; i++) {
      bool acik = false;
      foreach (var p in Process.GetProcessesByName("NogAi Studio")) {
        try {
          if (p.MainModule != null && p.MainModule.FileName.StartsWith(hedef, StringComparison.OrdinalIgnoreCase)) {
            acik = true;
            break;
          }
        } catch { }
      }
      if (!acik) return;
      Thread.Sleep(250);
    }
  }

  static int Main(string[] args) {
    try {
      string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
      string kok = Path.Combine(local, "Programs", "NogAi Studio");
      string ext = Path.Combine(kok, "resources", "app", "extensions", "evren-ajan");
      if (!Directory.Exists(ext)) {
        Console.Error.WriteLine("Kurulu NogAi Studio klasoru bulunamadi: " + ext);
        return 2;
      }

      BekleKapanis(kok);

      var asm = Assembly.GetExecutingAssembly();
      using (var stream = asm.GetManifestResourceStream("fark.zip")) {
        if (stream == null) return 3;
        using (var zip = new ZipArchive(stream, ZipArchiveMode.Read)) {
          string tamExt = Path.GetFullPath(ext).TrimEnd('\\') + "\\";
          foreach (var entry in zip.Entries) {
            if (string.IsNullOrEmpty(entry.Name)) continue;
            if (!entry.FullName.StartsWith("dosyalar/", StringComparison.Ordinal)) continue;
            string rel = entry.FullName.Substring("dosyalar/".Length).Replace('/', '\\');
            string hedef = Path.GetFullPath(Path.Combine(ext, rel));
            if (!hedef.StartsWith(tamExt, StringComparison.OrdinalIgnoreCase)) continue;

            byte[] yeni;
            using (var es = entry.Open())
            using (var ms = new MemoryStream()) {
              es.CopyTo(ms);
              yeni = ms.ToArray();
            }

            if (File.Exists(hedef)) {
              try {
                if (Sha256(File.ReadAllBytes(hedef)) == Sha256(yeni)) continue;
              } catch { }
            }
            Directory.CreateDirectory(Path.GetDirectoryName(hedef));
            File.WriteAllBytes(hedef, yeni);
          }
        }
      }

      string exe = Path.Combine(kok, "NogAi Studio.exe");
      if (File.Exists(exe)) {
        Process.Start(new ProcessStartInfo(exe) { UseShellExecute = true });
      }
      return 0;
    } catch (Exception ex) {
      Console.Error.WriteLine(ex.Message);
      return 1;
    }
  }
}
