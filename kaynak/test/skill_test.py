import json,subprocess,sys,shutil
from pathlib import Path
K=Path(__file__).parent.parent/"extension"; PY="/tmp/skvenv/bin/python"; W=Path("/tmp/is"); shutil.rmtree(W,ignore_errors=True); W.mkdir()
LLM={"base_url":"http://127.0.0.1:8099/v1","api_key":"test-anahtar","model":"sahte-model"}
def cagir(sk,ad,args,**b):
    m=json.loads((K/"skills"/sk/"skill.json").read_text())
    a=next(x for x in m["araclar"] if x["ad"]==ad)
    r=subprocess.run([PY,"-I","-X","utf8",K/"python/evren_runner.py"],input=json.dumps({"skill_klasoru":str(K/"skills"/sk),"arac":a,"args":args,"llm":LLM if "llm" in m["izinler"] else None,"baglam":{"calisma_klasoru":str(W),"cikti_klasoru":str(W/"ciktilar"),**b}}),capture_output=True,text=True)
    try: y=json.loads(r.stdout)
    except ValueError: y={"ok":False,"hata":r.stderr[-1500:]}
    print(("✓" if y["ok"] else "✗"),sk,ad,(y.get("sonuc") or y.get("hata"))[:300].replace("\n"," / "),[Path(d).name for d in y.get("dosyalar",[])]); return y
svg="<svg viewBox='0 0 640 300'><rect width='640' height='300' fill='#eef3ff'/><g font-family='sans-serif' font-size='22' text-anchor='middle'><rect x='40' y='110' width='150' height='80' rx='10' fill='#2563eb'/><text x='115' y='157' fill='#fff'>Belge</text><path d='M195 150h50' stroke='#334' stroke-width='3'/><rect x='250' y='110' width='150' height='80' rx='10' fill='#0f2a4a'/><text x='325' y='157' fill='#fff'>İşleme</text><path d='M405 150h50' stroke='#334' stroke-width='3'/><rect x='460' y='110' width='150' height='80' rx='10' fill='#16875a'/><text x='535' y='157' fill='#fff'>Yanıt</text></g></svg>"
md="""## Giriş
Bu belge **Türkçe** harfleri dener: ğüşıöç ĞÜŞİÖÇ. `kod` ve *vurgu* ile [bağlantı](https://example.com?a=1&b=2) var.

- Birinci madde
  - İç madde, biraz uzun bir metinle devam ediyor ve satır sonuna kadar ulaşıp aşağı kayıyor olmalı
- İkinci madde

1. İlk adım
2. İkinci adım

| Koleksiyon | Belge | Not |
|---|---|---|
| Mevzuat | 12 | Kanun ve yönetmelik metinleri burada durur |
| Ders notu | 40 | Haftalık |

![Belgeden yanıta giden yol](sema.svg)

```python
def topla(a, b):
    return a + b
```
> Alıntı satırı.
### Sonuç
Bitti < 5 & 6.
"""
cagir("svg-cizici","cizim_kaydet",{"svg":svg,"dosya_adi":"sema"})
cagir("svg-cizici","sema_ciz",{"tur":"akis","tanim":"A([Başla]) --> B{Uygun mu?}\nB -->|Evet| C[Devam]"})
cagir("kitap-tara","kitap_durum",{})
cagir("teknik-cizim","freecad_durumu",{})
cagir("gorsel-video-uret","medya_servisleri",{})
cagir("tarayici-tarama","tarayici_izinleri",{})
cagir("pdf-olustur","pdf_olustur",{"baslik":"Evren Deneme Raporu","icerik":md,"alt_baslik":"Skill sınaması","yazar":"Evren"})
cagir("pdf-olustur","pdf_metin_oku",{"dosya":"Evren Deneme Raporu.pdf"})
cagir("pdf-araclari","pdf_bilgi",{"dosya":"Evren Deneme Raporu.pdf"})
cagir("pdf-araclari","pdf_sayfa_birlestir",{"kaynaklar":["Evren Deneme Raporu.pdf"]*2})
cagir("site-kur","site_ortam",{})
o=lambda b,m,d="":{"baslik":b,"metin":m,"deger":d}
sl=[{"duzen":"kpi","baslik":"Üç gösterge birlikte iyileşti","ogeler":[o("Tasarruf","Bakım maliyeti düştü ve plansız duruşlar azaldı.","%32"),o("Süre","Kurulum üç ayda bitti.","12 ay"),o("Hata","Soğuk zincirde sapma kalmadı.","0")],"not":"En büyük kazanç plansız duruşların azalmasından geliyor."},
{"duzen":"zaman_cizelgesi","baslik":"Kurulum dört aşamada tamamlanır","ogeler":[{"baslik":"Keşif","deger":"1. ay","maddeler":["Saha: ölçüm","Risk listesi"]},o("Pilot","Tek hat üzerinde deneme yapılır.","2-4. ay"),o("Yayılım","Bütün hatlara geçilir.","5-9. ay"),o("Devir","Ekip eğitilir.","12. ay")]},
{"duzen":"grafik","baslik":"Gelirin üçte biri medyadan geliyor","grafik":{"tur":"halka","baslik":"Gelir dağılımı","etiketler":["Medya","Bilet","Sponsor","Ürün"],"degerler":[36,28,22,14],"birim":"%"},"maddeler":["Medya hakları en büyük kalem","Bilet geliri ikinci sırada"]},
{"duzen":"grafik","baslik":"Sıcaklık eşiğin altında kaldı","grafik":{"tur":"cizgi","etiketler":["Oca","Şub","Mar","Nis"],"seriler":[{"ad":"Depo","degerler":[4,5,4.5,6]},{"ad":"Eşik","degerler":[8,8,8,8]}]}},
{"duzen":"tablo","baslik":"Akıllı fabrika her ölçütte önde","tablo":{"basliklar":["Ölçüt","Geleneksel","Akıllı"],"satirlar":[["İzleme","Elle, günde iki kez","Anlık"],["Bakım","Arızadan sonra","Kestirimci"],["Kayıt","Kâğıt","Otomatik"]]}},
{"duzen":"karsilastirma","baslik":"İki yol arasında hız farkı var","ogeler":[{"baslik":"Bulut","maddeler":["Kurulum: bir gün","Maliyet: aylık"]},{"baslik":"Yerel","maddeler":["Kurulum: iki hafta","Maliyet: tek sefer"]}]},
{"duzen":"alinti","baslik":"Yaklaşımın özü","metin":"Ölçemediğin şeyi iyileştiremezsin.","kaynak":"Yaygın mühendislik sözü"},
{"duzen":"maddeler","baslik":"Belge üç adımda yanıta dönüşür","maddeler":["Yükleme: dosya koleksiyona eklenir","İşleme: metin bölümlere ayrılır","Yanıt: kaynakla birlikte gelir"],"gorsel":"sema.svg"},
{"duzen":"kartlar","baslik":"Beş alan birlikte çalışır","ogeler":[o(f"Alan {k}","Kısa bir açıklama cümlesi burada durur.") for k in range(1,6)]},
{"duzen":"kapanis","baslik":"Bu hafta üç karar gerekiyor","ogeler":[o("Pilot hattı seç","Üretim müdürü cuma gününe kadar bildirir."),o("Bütçeyi onayla","İlk faz için ayrılır."),o("Ekibi ata","İki teknisyen yeterli.")]}]
cagir("slayt-olustur","slayt_olustur",{"baslik":"İlaç Üretiminde Akıllı Fabrika","alt_baslik":"Soğuk zincir ve kestirimci bakım","etiket":"Örnek sunu","konular":["Riskler","Mimari","Takvim","Kararlar"],"slaytlar":sl,"dosya_adi":"sunu"})
import random
random.seed(1);(W/"veri.csv").write_bytes(("grup;puan;yaş\n"+"\n".join(f"{'AB'[i%2]};{str(round(random.gauss(50+5*(i%2),4),1)).replace('.',',')};{20+i%9}" for i in range(40))).encode("cp1254"))
cagir("veri-analizi","istatistik",{"dosya":"veri.csv","analiz":"t_testi","degiskenler":["puan"],"grup":"grup"})
(W/"kişiler.csv").write_text("Kişi No;ad\n"+"\n".join(f"{i:04d};K{i}" for i in range(1,31)),encoding="utf8")
(W/"ölçümler.csv").write_text("kisi_no,puan\n"+"\n".join(f"{i%31+1},{i}" for i in range(90)),encoding="utf8")   # 31 numaralı kişi listede yok
VK={"kaynaklar":["kişiler.csv","ölçümler.csv"]}
y=cagir("veri-analizi","veri_tani",{**VK,"konu":"Deneme ölçümleri"}); assert "olcumler.kisi_no > kisiler.Kişi No" in y["sonuc"] and "Deneme ölçümleri" in y["sonuc"]
y=cagir("veri-analizi","veri_sorgula",{**VK,"sql":'select count(*) n, sum(o.puan) t from olcumler o join kisiler k on o."kisi_no__anahtar"=k."Kişi No__anahtar"'}); assert f"| {sum(1 for i in range(90) if i%31<30)} | {sum(i for i in range(90) if i%31<30)} |" in y["sonuc"] and "INNER JOIN" in y["sonuc"]
y=cagir("veri-analizi","veri_birlestir",VK); assert "90 satır" in y["sonuc"]
assert not cagir("veri-analizi","veri_sorgula",{**VK,"sql":"with x as (select 1) delete from olcumler"})["ok"]   # ✗ beklenir

cagir("matematik-grafik","hesapla",{"islem":"coz","ifade":"x^2 - 5x + 6 = 0","adimlar":True})
cagir("matematik-grafik","hesapla",{"islem":"coz","ifade":"__import__('os').system('id')"})   # ✗ beklenir
cagir("matematik-grafik","birim_cevir",{"deger":90,"kaynak":"km/h","hedef":"m/s"})
cagir("matematik-grafik","grafik_olustur",{"tur":"fonksiyon","ifadeler":["sin(x)","x^2/10"]})
cagir("matematik-grafik","grafik_olustur",{"tur":"yuzey","ifadeler":["sin(x)*cos(y)"]})
cagir("matematik-grafik","ag_ciz",{"kenarlar":["A -> B: evet","B -> C"]})
cagir("matematik-grafik","kod_adimla",{"kod":"t=0\nfor i in range(3):\n    t+=i\nprint(t)","dil":"python"})
cagir("haber-tara","haber_kaynaklari",{"islem":"listele"})
cagir("haber-tara","dunyada_ne_oldu",{"bolgeler":["avrupa"]})   # ağ kapalıysa ✗ beklenir
cagir("sosyal-ara","sosyal_durum",{})
cagir("sosyal-ara","x_ara",{"konu":"deprem"})
cagir("algorithmic-art","desen_uret",{"tur":"akis","genislik":600,"yukseklik":400})
cagir("canvas-design","afis_ciz",{"ogeler":[{"tur":"metin","metin":"Karadeniz Göç Çalıştayı","x":8,"y":10,"boy":6,"genislik":80}],"boyut":"a5"})
cagir("theme-factory","tema_olustur",{"ana_renk":"#0a4d8c","ad":"Kurum"})
cagir("security-and-hardening","guvenlik_tara",{"klasor":"."})
cagir("web-design-guidelines","arayuz_denetle",{"klasor":"."})
cagir("python-araclari","arac_ara",{"is_tanimi":"videodan ses ayır"})
cagir("python-araclari","arac_calistir",{"ad":"web_qr_uret"})
cagir("python-araclari","arac_calistir",{"ad":"web_eposta"})
cagir("python-araclari","podcast_hazirla",{"kaynak":"rapor.md","dakika":1})
cagir("svg-cizici","sema_ciz",{"tur":"akis","tanim":"A([Başla]) --> B{Uygun mu?}\nB -->|Evet| C[Devam | x = 1]"})
cagir("gemini-sor","gemini_sor",{"istek":" "})   # ✗ beklenir: istek boş
