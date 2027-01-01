---
name: nogai-kontrol
description: >-
  NogAi Studio masaüstü uygulamasını Antigravity içinden MCP araçlarıyla ve kodla
  tamamen kontrol eder: uygulama başlatma/yeniden yükleme/yamalama, sohbet ve ajan
  görevleri yürütme, onay/Turbo yönetimi, 55+ skill çalıştırma ve yeni Python skill'i
  ekleme, model/API/RAG ayarları, proje geçişi, sürüm paketleme ve canlı JS/VS Code API
  otomasyonu. Kullanıcı NogAi veya NogAi Studio ile ilgili bir işlem, otomasyon, test,
  skill çalıştırma veya güncelleme istediğinde kullan.
---

# NogAi Studio Tam Kontrol Kılavuzu (`nogai-kontrol`)

`nogai-kontrol` MCP sunucusu, bu bilgisayardaki **NogAi Studio** üzerinde hem **canlı** (127.0.0.1 üzerinde 256-bit Bearer korumalı köprü) hem de **çevrimdışı** (NogAi kapalıyken bile) %100 kontrol sağlar.

## 1. Hızlı Başlangıç Akışı

1. **Durumu Denetle**: Her zaman önce `nogai_durum(ayrinti=true)` çağır.
   - `bagli: true` ise NogAi Studio açık ve canlı köprü bağlıdır.
   - `bagli: false` ise NogAi Studio kapalıdır: `nogai_uygulama_yonet(eylem="baslat", klasor="...")` ile başlatabilir veya doğrudan `nogai_sohbet_gonder`, `nogai_arac_calistir` ya da `nogai_kod_calistir` çağırabilirsin (`otomatik_baslat=true` varsayılandır).
2. **Kaynak Kod Değişikliğini Kurulu NogAi'ye Anında Uygula**:
   - `kaynak/extension/` içinde değişiklik yaptıktan sonra `nogai_uygulama_yonet(eylem="kurulu_yamala")` çağır. SHA-256 farkı olan dosyalar kurulu NogAi Studio'ya atomik olarak yazılır ve açık pencere otomatik yenilenir.
3. **Sürüm Paketlerini Üret (`NogAiStudio-Fark-*.zip`, `uygulama.json`, `katalog.json`, `NogAi-Yukle.bat`)**:
   - `nogai_guncelleme(eylem="surum_paketle")` çağır.

## 2. Araç Haritası

| Araç | Ne Yapar |
| :--- | :--- |
| `nogai_durum` | Sürüm, PID, açık klasör, aktif sohbet, bekleyen onaylar, seçili sağlayıcı/model, Turbo, skill sayısı ve güncelleme durumu |
| `nogai_uygulama_yonet` | `baslat`, `yeniden_yukle`, `odakla`, `ajan_ekrani`, `ayarlar_ac`, `terminal_ac`, `dosya_ac`, `kurulu_yamala`, `kapat` |
| `nogai_guncelleme` | `denetle`, `uygula` (artımlı güncelleme), `skilleri_guncelle`, `skill_paket_kur`, `surum_paketle` |
| `nogai_sohbet_listele` | Tüm projelerdeki sohbetleri listeler ve metin/klasöre göre arar |
| `nogai_sohbet_oku` | Sohbetin mesajlarını, düşüncelerini, araç çağrılarını, planını ve onay kartlarını JSON veya Markdown olarak okur |
| `nogai_sohbet_gonder` | NogAi ajanına görev gönderir (`yeni_sohbet`, `ekler`, `turbo`, `kip`, `model`, `otomatik_onayla`, `bekle`) |
| `nogai_sohbet_yonet` | `yeni`, `ac`, `durdur`, `adlandir`, `sil`, `fark_oku`, `fark_geri_al`, `turbo_geri_al`, `taslak_yaz`, `debug_oku` |
| `nogai_onay_yonet` | Bekleyen onay kartlarını `listele`, kodla `yanitla` (`id` veya `"hepsi"`, `izin`, `hep`, `not`) veya `turbo` aç/kapat |
| `nogai_proje_yonet` | `listele`, `ac`, `hafiza_oku`/`hafiza_yaz` (`NOGAI.md`), `gereksinim`, `dosyalar`, `ekran_cagir` (Literatür, Veri Analizi, Makale) |
| `nogai_arac_calistir` | Tüm yerleşik ajan araçlarını ve 55+ skill'in araçlarını doğrudan çalıştırır (`arac="ara_listele"` tüm listeyi verir) |
| `nogai_skill_yonet` | `listele`, `oku`, `etkinlestir`, `kapat`, `hazirla`, `kutuphane_kur`, `ayar_yaz`, `olustur` (Python'dan yeni skill!), `ice_aktar`, `paketle`, `sil` |
| `nogai_ayar_ve_model` | Tüm sağlayıcıları, modelleri, çalışma/onay kiplerini, RAG ve görsel ayarlarını okur/değiştirir, bağlantıyı dener |
| `nogai_kod_calistir` | Canlı Extension Host içinde `js` kodu (`o`, `vscode`, `sohbet`, `ayarlar`, `skiller`, `rag`, `gorsel`), `vscode_komut`, `panel_yontem` veya `ekran_yontem` çalıştırır |
| `nogai_is_durumu` | Uzun süren ve `is_no` döndüren işlemlerin sonucunu alır |

## 3. Python ile Koddan Doğrudan Kontrol (`araclar/nogai_kontrol.py`)

Betik veya otomasyon içinden MCP dışında doğrudan Python ile de NogAi Studio'yu yönetebilirsin:

```python
from araclar.nogai_kontrol import NogAiClient

nogai = NogAiClient()
print(nogai.durum())
nogai.baslat()
yanit = nogai.sohbet_gonder("Bu klasördeki verileri analiz edip özetle", yeni_sohbet=True, turbo=True)
print(yanit["yanit"])
```
