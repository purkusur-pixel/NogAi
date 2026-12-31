---
name: python-araclari
description: "556 hazır Python aracı. Podcast (belgeden iki kişilik sohbet), anlatım videosu, sesli okuma, altyazı, video ve ses kesme, resim ve fotoğraf düzenleme, nesne seçme, PSD, ekran görüntülü kılavuz, yazı okuma, simülasyon, animasyon, STL, 3B ve Blender, web, veri, eğitim ve ofis işlerinde sıfırdan kod yazmadan önce aç."
---

# Python araçları

Önce hazır aracı ara, varsa çalıştır. Uygunu yoksa en yakınının kodunu `arac_bilgi` ile okuyup uyarla. Çizim, grafik ve animasyonda varsayılan yol Python'dur; uzun SVG yazma.

## NotebookLM benzeri işler

| İstek | Yap |
|---|---|
| Belgeden iki kişilik podcast | `podcast_hazirla` (`kaynak`: pdf, docx, pptx, txt, md). Görüntülü olsun denirse `video: true` |
| Metni önce görmek istiyor | `yalniz_metin: true` → kullanıcı düzeltsin → `diyalog` ile yeniden çağır |
| Belgeden slaytlı, seslendirilmiş ders videosu | `anlatim_videosu`. Önce taslak için `yalniz_taslak: true`, sonra `taslak` ile |
| Belgeyi veya metni sesli okut, sesli kitap yap | `sesli_oku` (`ses`: kadin, erkek) |

Belgenin metni seçili modele, seslendirme Evren ses modeline gider. Diyalog biçimi her satırda `Ayşe: …` ve `Mehmet: …`; taslak biçimi `# Başlık`, `## Slayt`, `- madde`. Kaynakta olmayan sayı veya alıntıyı diyaloğa ekleme. Uzun belgede 5 dakikadan fazlasını kullanıcı isterse yap; süre ve kredi artar. Kendi metniyle, sahne sahne tasarlanmış tanıtım videosu isterse `video-studyo` skill'i daha uygundur.

## Diğer her iş

1. `arac_ara` ile kısa anahtar sözcük ver: "altyazı ekle", "arka plan sil", "stl vazo". Boş çağrı kategorileri gösterir.
2. `arac_calistir` ile çalıştır: `parametreler` ada göre verilir, `{"video": "ders.mp4", "bas": 5}`. "birden çok değer" yazan parametreler `ek` listesine girer. Dosya yolları çalışma klasörüne göredir.
3. Sonuç bir "UYARI: örnek dosyası kullanıldı" derse kullanıcının dosyasını vermemişsindir; düzeltip yeniden çalıştır.
4. "Eksik" derse `arac_kur`. "onaylanmalı" derse aynı değerlerle `arac_calistir_onayli`.
5. Zincirde bir aracın bıraktığı dosyayı sonrakine `cikti/ad.uzanti` olarak verebilirsin.

Çıktıyı kullanıcıya sunmadan önce aç ve bak; hata vermemesi doğru olduğu anlamına gelmez. "denenmedi" yazan aracı önce küçük bir örnekle sına. Parola ve anahtarı sohbette isteme, ayarlardan okunur.

## Önce başka skill

Şu skill'ler açıksa kendi işlerinde onlar daha iyidir:

| İş | Skill |
|---|---|
| Akış şeması, PRISMA, zihin haritası, koddan şema | `svg-cizici` (`sema_ciz`, `kod_semasi`) |
| Veri analizi, istatistik testi, yayın grafiği | `veri-analizi`; matematik grafiği `matematik-grafik` |
| Slayt dosyası | `slayt-olustur` |
| PDF birleştirme, bölme, doldurma | `pdf-araclari` |
| Görselden yazı okuma | `yardimci-modeller` (`yazi_oku`) |
| Taslaktan tasarlanmış video | `video-studyo` |
| Afiş, üretken desen | `canvas-design` |
| Yerel siteyi tarayıcıda deneme | `webapp-testing` |
| Kodda güvenlik açığı arama | `security-and-hardening` |

## Nesne seçme ve katman

- `secim`: `"x,y"` nokta, `"x,y;x2,y2"` birden çok nokta, `"!x,y"` hariç tut, `"x1,y1,x2,y2"` kutu veya maske PNG'si. Önce `sec_nesne` çalıştır, `secim_goster.png` görüntüsüne bak; doğruysa diğer `sec_` araçlarına `cikti/maske.png` ver.
- Photoshop'a hazırlık: `sec_psd` → `psd_liste` (`cikti/katmanli.psd`) → `psd_katman`, `ek`: `["tasi:Nesne 1=40,0", "opaklik:Nesne 1=80"]`
- `psd_efekt` yazı ve efekt katmanlarını düz resme çevirir; özgün PSD'yi sakla. Büyük nesne silinince iz kalabilir.

## Kılavuz ve ekran

`kilavuz_kaydet` tıkladıkça ekran görüntüsü alır (onay ister; kullanıcı işlemi kendi yapar) → `cikti/adimlar.json` içindeki açıklamaları yaz → `kilavuz_resimle` → `kilavuz_pdf`, `kilavuz_word` veya `kilavuz_html` (`cikti/adimlar_isaretli.json`). Tek görüntü için `ekran_goruntusu` → `ekran_isaretle`, `ek`: `["ok:400,300,250,200", "no:40,137,1", "yazi:420,310,Buraya tıklayın", "bulanik:445,135,680,175"]`.

## 3B

STL ölçüleri milimetredir; baskıdan önce `stl_kontrol`. Fotoğraftan baskı: `stl_litofan`, `stl_logo`, `stl_nesne_kurabiye`, `bl_foto_3b`. `bl_` araçları büyük bir Blender paketi (bpy) indirir; kurmadan önce kullanıcıya söyle.

## Sınırlar

Kendi penceresini açan beş araç ve klavyeden sürekli yanıt bekleyenler sohbetten çalışmaz; araç nedenini söyler. Dinleyen veya kaydeden araçlar (kısayol, ekran kaydı, kamera) verilen `sure` saniyesi dolunca durdurulur, o yüzden `sure` ver.
