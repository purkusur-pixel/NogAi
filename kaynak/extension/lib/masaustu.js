'use strict';
// NogAi skill'lerini Claude Desktop'a yerel araç (MCP) olarak açar.
// Claude Desktop kendi hesabıyla ve kendi penceresinde çalışır; NogAi Studio onu başlatmaz, girişini görmez.
// Claude Desktop'a kurulan küçük eklenti (.mcpb) istekleri buraya aktarır; dosya, komut ve gönderme onayı NogAi Studio penceresinde sorulur.
const fs = require('fs');
const path = require('path');
const zlib = require('zlib');
const { mcpSunucu } = require('./yerel');

/** Claude Desktop'a açılan araçlar. Listede olmayan araç, adı bilinse de çalışmaz. */
const ACIK = ['skill_oku', 'skill_betik', 'dosya_listele', 'dosya_oku', 'metin_ara', 'dosya_duzenle', 'dosya_yaz', 'komut_calistir', 'belge_koleksiyonlari', 'belge_ara', 'belge_ekle', 'depo_bilgi', 'depo_gonder', 'depo_indir', 'gorsel_uret_yerel'];
const OKUR = new Set(['skill_listesi', 'skill_oku', 'dosya_listele', 'dosya_oku', 'metin_ara', 'belge_koleksiyonlari', 'belge_ara', 'depo_bilgi', 'nogai_is_durumu']);
const nesne = (properties, required = []) => ({ type: 'object', properties, required });
const arac = (name, description, parameters) => ({ type: 'function', function: { name, description, parameters } });
const LISTE = arac('skill_listesi', "Kullanıcının NogAi Studio'da açık olan skill'lerini ve ne işe yaradıklarını listeler. NogAi işlerinde önce bunu çağır, sonra uygun skill'i skill_oku ile aç.", nesne({}));
const SKILL = arac('skill_araci', "Bir skill'in aracını çalıştırır. Araç adlarını ve girdilerini önce skill_oku verir.", nesne({ arac: { type: 'string', description: 'Araç adı' }, girdi: { type: 'object', description: 'Aracın girdisi' } }, ['arac', 'girdi']));
const DURUM = arac('nogai_is_durumu', 'Uzun süren veya kullanıcının onayını bekleyen işin sonucunu alır. Önceki çağrı is_no verdiyse aynı işi yeniden başlatma, bunu çağır.', nesne({ is_no: { type: 'string', description: 'Önceki yanıttaki iş numarası' } }, ['is_no']));
const YONERGE = "NogAi Studio kullanıcının bilgisayarındaki skill'leri çalıştırır: PDF, slayt, SVG, akademik tarama, veri analizi ve benzerleri. Önce skill_listesi, sonra skill_oku, ardından skill_araci kullan. Dosyalar NogAi Studio'da açık klasördedir. Dosya değiştirme, komut ve internete gönderme işleri NogAi Studio penceresinde kullanıcının onayını bekler; onay beklenirken bunu kullanıcıya söyle ve nogai_is_durumu ile sonucu al.";

const BEKLE = 45000, ONAY_BEKLE = 8000;       // Claude Desktop uzun süren çağrıyı keser; iş arkada sürer, sonucu sonra alınır

class Masaustu {
  /**
   * @param o.dosya      bağlantı adresinin ve belirtecin yazıldığı dosya
   * @param o.ajanYap    (kopru) => Ajan
   * @param o.sor        (istek, fark) => Promise<{izin, hep}>: NogAi Studio penceresinde onay
   * @param o.guvenli    () => açık klasöre güveniliyor mu
   * @param o.kullanim   skill'in kullandığı modelin harcaması
   */
  constructor(o) { Object.assign(this, { degisti() {}, kullanim() {} }, o); this.gunluk = []; this.isler = new Map(); this.sayac = 0; this.son = 0; this.sunucu = null; }

  get acik() { return !!this.sunucu; }

  async baslat() {
    if (this.sunucu || this.basliyor) return;
    this.basliyor = true;
    try {
      this.kes = new AbortController(); this.sira = Promise.resolve(); this.ajan = null;
      this.sunucu = await mcpSunucu(() => this.araclar(), (ad, a) => this.cagir(ad, a), { ad: 'nogai-studio', istek: () => { this.son = Date.now(); this.degisti(); } });
      fs.mkdirSync(path.dirname(this.dosya), { recursive: true });
      fs.rmSync(this.dosya, { force: true });
      fs.writeFileSync(this.dosya, JSON.stringify({ adres: this.sunucu.adres, belirtec: this.sunucu.belirtec }), { mode: 0o600 });
    } finally { this.basliyor = false; }
  }

  durdur() {
    if (!this.sunucu) return;
    this.kes.abort(); this.sunucu.kapat();
    // Başka bir pencere bağlantıyı devraldıysa onun dosyasına dokunulmaz.
    try { if (JSON.parse(fs.readFileSync(this.dosya, 'utf8')).belirtec === this.sunucu.belirtec) fs.rmSync(this.dosya); } catch { /* zaten yok */ }
    this.sunucu = null; this.isler.clear();
  }

  hazirla() {
    if (!this.ajan) {
      const kopru = { oge: (o) => this.yaz(o), plan() {}, kullanim: (...a) => this.kullanim(...a), eklentiVar: () => false, turbo: () => false,
        farkKaydet: (yol, once, sonra) => { this.fark = { yol, once, sonra }; return ''; },
        onay: async (oge, istek) => {
          const is = this.simdiki; is.onay = true; is.onayda?.();
          const kesildi = new Promise((r) => { const s = this.kes.signal; if (s.aborted) r({ izin: false }); s.addEventListener('abort', () => r({ izin: false }), { once: true }); });
          try { return await Promise.race([this.sor(istek, istek.fark ? this.fark : null), kesildi]); } finally { is.onay = false; }
        } };
      this.ajan = this.ajanYap(kopru);
      // Turbo bu yoldan hiç geçerli değildir; "düzenlemeleri sormadan uygula" ayarı da yalnızca NogAi sohbeti içindir.
      Object.assign(this.ajan, { yerel: true, hepSor: true, turbo: () => false, kip: () => 'hizli' });
    }
    this.hepsi = this.ajan.araclar();
    return this.ajan;
  }

  araclar() {
    this.hazirla();
    const l = [LISTE, ...this.hepsi.filter((x) => ACIK.includes(x.function.name)), SKILL, DURUM];
    return l.map((x) => ({ ...x, function: { ...x.function, annotations: OKUR.has(x.function.name) ? { readOnlyHint: true, openWorldHint: false } : { readOnlyHint: false, destructiveHint: true } } }));
  }

  yaz(o) {
    if (o.tip !== 'arac') return;
    const k = this.simdiki?.kayit; if (!k) return;
    Object.assign(k, { ad: o.skill || o.ad, ozet: String(o.ozet || '').slice(0, 120), durum: o.durum });
    this.degisti();
  }

  cagir(ad, a) {
    if (ad === 'nogai_is_durumu') {
      const is = this.isler.get(String(a.is_no || ''));
      if (!is) throw new Error('Bu numarada süren bir iş yok. Sonucu daha önce alınmış veya uygulama yeniden başlatılmış olabilir.');
      return this.bekle(is, BEKLE);
    }
    if (!this.guvenli()) throw new Error("NogAi Studio'da açık klasöre güven verilmemiş. Kullanıcı NogAi Studio'da klasöre güvenmeli.");
    const ajan = this.hazirla();
    if (ad === 'skill_listesi') return ajan.skiller.etkinler().map((x) => `- ${x.id}: ${x.aciklama}`).join('\n') || "Açık skill yok. Kullanıcı NogAi Studio > Ayarlar > Skill'ler sayfasından açabilir.";
    if (ad === 'skill_araci') {
      ad = String(a.arac || ''); a = a.girdi || {};
      if (!ajan.harita.has(ad)) throw new Error(`'${ad}' adında bir skill aracı yok. Araç adlarını skill_oku verir.`);
    } else if (!ACIK.includes(ad) || !this.hepsi.some((x) => x.function.name === ad)) throw new Error(`'${ad}' aracı Claude Desktop'a açık değil.`);
    const is = { no: String(++this.sayac), kayit: { zaman: Date.now(), ad, ozet: '', durum: 'sırada' } }, sinyal = this.kes.signal;
    this.gunluk.unshift(is.kayit); this.gunluk.length = Math.min(this.gunluk.length, 30);
    is.soz = this.sira.then(async () => {
      this.simdiki = is;
      if (Date.now() - (this.sonIs || 0) > 300000) ajan.son = [];         // aynı çağrıyı yineleme denetimi eski sohbetlere takılmasın
      try { return await ajan.aracKos(ad, a, sinyal); } finally { this.sonIs = Date.now(); this.simdiki = null; is.bitti = true; }
    });
    this.sira = is.soz.catch(() => {});                                  // işler ve onaylar sırayla
    this.isler.set(is.no, is);
    for (const [no, x] of this.isler) if (this.isler.size > 50 && x.bitti) this.isler.delete(no);
    return this.bekle(is, BEKLE, ONAY_BEKLE);
  }

  /** İş bitince sonucu, uzarsa iş numarasını döndürür. */
  async bekle(is, sure, onaySure) {
    let saat, saat2;
    const uzadi = Symbol('uzadı');
    const y = await Promise.race([is.soz, new Promise((r) => { saat = setTimeout(r, sure, uzadi); if (onaySure) is.onayda = () => { saat2 = setTimeout(r, onaySure, uzadi); }; })]).finally(() => { clearTimeout(saat); clearTimeout(saat2); is.onayda = null; });
    if (y !== uzadi) { this.isler.delete(is.no); return y; }
    return `İş henüz bitmedi (is_no: ${is.no}). ${is.onay ? 'NogAi Studio penceresinde kullanıcının onayı bekleniyor; bunu kullanıcıya söyle.' : 'NogAi Studio çalışmayı sürdürüyor.'} Sonucu almak için nogai_is_durumu aracını is_no "${is.no}" ile çağır. Aynı işi yeniden başlatma.`;
  }

  /** Claude Desktop'a kurulacak eklenti dosyası. İçinde anahtar veya belirteç yoktur, yalnızca bağlantı dosyasının yeri yazar. */
  paket(hedef, { kaynak, surum }) {
    const araclar = this.araclar().map(({ function: f }) => ({ name: f.name, description: f.description, inputSchema: f.parameters, annotations: f.annotations }));
    const manifest = {
      manifest_version: '0.3', name: 'nogai-studio', display_name: 'NogAi Studio', version: surum,
      description: "NogAi Studio skill'lerini Claude Desktop'ta kullanın.",
      long_description: "Bu bilgisayarda açık olan NogAi Studio'nun skill'lerini Claude'a araç olarak ekler. NogAi Studio açık olmalıdır. Dosya değiştirme, komut ve internete gönderme işleri NogAi Studio penceresinde onayınıza gelir.",
      author: { name: 'NogAi Studio' }, homepage: 'https://github.com/purkusur-pixel/NogAi', icon: 'icon.png', license: 'MIT',
      server: { type: 'node', entry_point: 'server/index.js', mcp_config: { command: 'node', args: ['${__dirname}/server/index.js'], env: { NOGAI_BAGLANTI: this.dosya } } },
      tools: araclar.map((x) => ({ name: x.name, description: x.description })), tools_generated: true,
      compatibility: { platforms: ['darwin', 'win32', 'linux'], runtimes: { node: '>=16.0.0' } },
    };
    fs.writeFileSync(hedef, zip([['manifest.json', JSON.stringify(manifest, null, 2)], ['icon.png', fs.readFileSync(path.join(kaynak, 'icon.png'))], ['server/index.js', fs.readFileSync(path.join(kaynak, 'index.js'))],
      ['server/araclar.json', JSON.stringify({ surum, yonerge: YONERGE, araclar })]]));
    return hedef;
  }
}

/** Sıkıştırmasız küçük zip. */
function zip(dosyalar) {
  const govde = [], dizin = []; let yer = 0;
  for (const [ad, icerik] of dosyalar) {
    const n = Buffer.from(ad), v = Buffer.from(icerik), ortak = Buffer.alloc(26);
    ortak.writeUInt16LE(20, 0); ortak.writeUInt16LE(0x800, 2); ortak.writeUInt16LE(0, 4); ortak.writeUInt16LE(0, 6); ortak.writeUInt16LE(0x21, 8);
    ortak.writeUInt32LE(zlib.crc32(v), 10); ortak.writeUInt32LE(v.length, 14); ortak.writeUInt32LE(v.length, 18); ortak.writeUInt16LE(n.length, 22);
    govde.push(Buffer.from('PK\x03\x04', 'latin1'), ortak, n, v);
    const son = Buffer.alloc(14); son.writeUInt32LE(yer, 10);
    dizin.push(Buffer.from('PK\x01\x02\x14\x00', 'latin1'), ortak, son, n);
    yer += 30 + n.length + v.length;
  }
  const d = Buffer.concat(dizin), s = Buffer.alloc(22);
  s.write('PK\x05\x06', 0, 'latin1'); s.writeUInt16LE(dosyalar.length, 8); s.writeUInt16LE(dosyalar.length, 10); s.writeUInt32LE(d.length, 12); s.writeUInt32LE(yer, 16);
  return Buffer.concat([...govde, d, s]);
}

/** Onay penceresi metni: değişen satırların başı; tamamı "Tamamını gör" ile açılır. */
function kisaFark({ once, sonra }, n = 24) {
  const a = (once || '').split('\n'), b = sonra.split('\n');
  let i = 0; while (i < a.length && i < b.length && a[i] === b[i]) i++;
  let j = 0; while (j < a.length - i && j < b.length - i && a[a.length - 1 - j] === b[b.length - 1 - j]) j++;
  const l = [...(once === null ? [] : a.slice(i, a.length - j).map((x) => `- ${x}`)), ...b.slice(i, b.length - j).map((x) => `+ ${x}`)];
  return l.slice(0, n).map((x) => x.slice(0, 160)).join('\n') + (l.length > n ? `\n… ${l.length - n} satır daha` : '');
}

module.exports = { Masaustu, kisaFark, zip };
