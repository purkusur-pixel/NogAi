"""Çizgi film tarifinde kullanılabilen adlar. Blender dışında da okunur; Blender tarafındaki sözlüklerle aynı kalmalıdır."""
TARZ = ("cizgi", "koyu", "parsomen", "masal")
BICIM = ("dikey", "kare", "yatay")
DUYGU = ("notr", "mutlu", "uzgun", "kizgin", "saskin", "korkmus", "dusunceli", "uykulu")
HAREKET = ("konus", "yuru", "kos", "zipla", "el_salla", "sasir", "sevin", "uzul", "agla", "dusun", "isaret", "goster", "uzat", "kork", "kiz", "bas_salla", "hayir", "ye",
           "alkisla", "uyu", "egil", "don", "dus", "yaz", "dans", "cik", "uc", "kanat")
KAMERA = ("yavas", "sabit", "yaklas", "uzaklas", "yakin", "saga", "sola", "yukari", "asagi", "sarsinti")
HAVA = ("yaprak", "kar", "yagmur")
ZAMAN = ("gunduz", "aksam", "gece")
TUR_2B = ("insan", "kedi", "kopek", "tilki", "ayi", "tavsan", "koyun", "inek", "esek", "porsuk", "fare", "aslan", "domuz", "kurt",
          "muhabbet", "karga", "serce", "tavuk", "baykus", "papagan", "guvercin", "civciv")
TUR_3B = ("porsuk", "tilki", "ayi", "tavsan", "kurt", "sincap", "kedi", "kopek", "fare", "kirpi", "aslan", "kuzu",
          "karga", "serce", "baykus", "guvercin", "kartal", "papagan", "tavuk", "bulbul")
MEKAN_2B = ("koy", "bahce", "kir", "orman", "sokak", "oda", "mutfak", "dukkan_ici", "sinif", "gece_oda", "calisma_odasi", "koyu", "bos_koyu", "masa_ustu", "duvar", "parsomen", "bos", "duz")
MEKAN_3B = ("orman", "orman_kar", "orman_sonbahar", "yuva", "inler", "cayir")
ESYA_2B = ("agac", "cam", "bulut", "gunes", "ay", "yildiz", "ot", "cali", "cicek", "tas", "yaprak", "mantar", "dal", "tunek", "ates", "ev", "pencere", "dukkan", "firin", "doner", "cit",
           "kuyu", "masa", "tezgah", "sandalye", "laptop", "defter", "kitap", "mektup", "zarf", "tabela", "levha", "tahta", "lamba", "ampul", "fikir", "kart", "terazi", "denge", "kup",
           "kutu", "kalp", "unlem", "soru", "yazi", "parsomen", "rulo", "tuy_kalem", "saat", "para", "cay", "ekmek", "durum", "el", "inek_yan", "koyun_yan", "kopek_yan", "at_yan", "ciz")
ESYA_3B = ("tas", "mucevher", "yuva", "kutuk", "mantar", "fener", "peynir", "elma", "cam", "cicek", "altin")
SAPKA = ("yok", "kasket", "postaci", "asci", "basortusu", "hasir", "takke", "bere", "tac", "kavuk")
SAC = ("kisa", "uzun", "topuz", "kivircik", "orgu", "kel")
KIYAFET = ("gomlek", "tisort", "kazak", "hirka", "elbise", "ceket", "cubbe", "ciplak")
YAS = ("bebek", "cocuk", "yetiskin", "yasli")

RENKLER = ("ust_renk", "alt_renk", "ayakkabi_renk", "ic_renk", "onluk_renk", "canta_renk", "sapka_renk", "sac_renk", "ten", "goz_renk")
KISI = {"ad", "tur", "boyut", "cinsiyet", "yas", "kilo", "yuz", "burun", "sac", "sapka", "kiyafet", "alt", "biyik", "sakal", "gozluk", "onluk", "canta", *RENKLER}
ROL = KISI | {"x", "y", "derinlik", "yukseklik", "boyut", "bakis", "duygu", "elde", "el", "katman", "hareketler"}
OLAY = {"ne", "saniye", "sure", "x", "bakis", "duygu", "guc"}
NESNE = {"tur", "ad", "x", "y", "derinlik", "yukseklik", "boyut", "saniye", "bitis", "giris", "hareket", "git", "katman", "renk", "metin", "simge", "parcalar", "en", "punto", "meyve", "karli",
         "isik", "cicek", "hilal", "yuz", "cati", "kapi", "acik", "ayaksiz", "yazi_renk", "tabela_renk", "icinde", "renkler"}
SAHNE = {"mekan", "tarz", "zaman", "hava", "kamera", "sure", "renk", "tabela", "kapi_x", "vurgu", "altyazi_yeri", "karakterler", "nesneler", "metin"}
SOZ = {"kim", "soz", "saniye", "ses", "ses_dosyasi"}
