# NogAi Studio paketleri

NogAi Studio'nun skill paketleri ve uygulama sürümleri.

## Paket kurmak

Uygulamada **Ayarlar > Skill'ler > GitHub'daki skill'ler** listesini açın ve bu deponun adını (`kullanici/depo`) yazın. Paketler kapalı kurulur; inceleyip kendiniz açarsınız.

## Paket göndermek

1. Uygulamada skill sayfasındaki **Paketle ve paylaş** ile `.evrenskill` dosyasını üretin.
2. **Paket listesi > Paketimi gönder** ile açılan sayfaya dosyayı bırakın ve **Propose changes** deyin. GitHub hesabı gerekir, web sayfasından en çok 25 MB yüklenir.
3. Paket kendiliğinden denetlenir. Depo sahibi inceleyip onaylayınca listede görünür.

## Depo sahibi için

**Kurulum (bir kez)**

1. GitHub'da herkese açık bir depo oluşturun ve bu klasördeki dosyaları `main` dalına yükleyin (`.github` klasörü dahil).
2. **Settings > Actions > General > Workflow permissions** bölümünde **Read and write permissions** seçin.
3. `main` dalını korursanız katalog işinin yazabilmesi için `github-actions` uygulamasına izin verin.

**Paket onaylamak:** gelen birleştirme isteğinde "Paketleri denetle" yeşil olmalı. Bu denetim biçime ve açık anahtarlara bakar, kodun güvenli olduğunu göstermez. Paketi indirip NogAi Studio'da kapalı olarak kurun, kodunu okuyun, sonra birleştirin. `katalog.json` kendiliğinden güncellenir.

**Uygulama sürümü yayımlamak:** **Releases > Draft a new release** ile `v1.2.0` gibi bir etiket açın, kurulum dosyalarını ekleyin ve yayımlayın. Kullanıcılara **Güncelleme al** düğmesi görünür, herkese kendi işletim sisteminin dosyası iner. Dosya adları değişmemeli: `NogAiStudio-Kurulum-1.2.0.exe` (Windows), `NogAiStudio-1.2.0-linux-x64.deb`, `NogAiStudio-1.2.0-mac-arm64.dmg`, `NogAiStudio-1.2.0-mac-x64.dmg`.

**Paket kaldırmak:** dosyayı `paketler/` klasöründen silin. Kurmuş olanlarda kalır.
