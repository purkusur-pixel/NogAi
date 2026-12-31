'use strict';
// 256-bit Sıfır-Sızıntılı (Zero-Knowledge) P2P Telefon Senkronizasyonu (Node.js tarafı, sıfır harici bağımlılık).
// - 32 baytlık anahtar yalnızca VS Code SecretStorage'da ('evren.telefon.anahtar') saklanır.
// - Dış wss:// tanıştırma trafiği ve tüm AES-256-GCM / ECDH P-256 şifrelemesi Node.js'de yürür; Webview CSP delinmez.
// - WebRTC veri kanalı açılınca tanıştırma WebSocket'i kapatılır (bagliSoket: 0).
// - İsteğe bağlı CGNAT 256-bit şifreli köprü yedeği: sunucu şifreli baytları asla çözemez.
const crypto = require('crypto');
const fs = require('fs');
const http = require('http');
const https = require('https');
const os = require('os');
const path = require('path');
const { spawn } = require('child_process');
const { EventEmitter } = require('events');
const p2p = require('./p2psifre');
const { qrDataUri } = require('./qr');

const GIZLI_ANAHTAR = 'evren.telefon.anahtar';
const VARSAYILAN_SUNUCU = 'https://nogai.com.tr';
const PARCA_BOYUT = 48 * 1024; // WebRTC DataChannel güvenli parça boyutu (~48 KB -> ~60 MB sohbet kapasitesi)
const EN_COK_PARCA = 1400;

/** Sıfır bağımlılıklı RFC 6455 WebSocket istemcisi (ws/wss). */
class BasitWS extends EventEmitter {
  constructor(url) {
    super();
    this.url = new URL(url);
    this.acik = false;
    this.kapandi = false;
    this.tampon = Buffer.alloc(0);
    this._baglan();
  }

  _baglan() {
    const guvenli = this.url.protocol === 'wss:' || this.url.protocol === 'https:';
    const mod = guvenli ? https : http;
    const key = crypto.randomBytes(16).toString('base64');
    const port = this.url.port || (guvenli ? 443 : 80);
    const req = mod.request({
      hostname: this.url.hostname,
      port,
      path: (this.url.pathname || '/') + (this.url.search || ''),
      method: 'GET',
      headers: {
        Connection: 'Upgrade',
        Upgrade: 'websocket',
        'Sec-WebSocket-Key': key,
        'Sec-WebSocket-Version': '13',
        'User-Agent': 'NogAiStudio/1.20.0',
      },
    });
    this.req = req;
    req.on('upgrade', (res, socket, head) => {
      const beklenen = crypto.createHash('sha1').update(key + '258EAFA5-E914-47DA-95CA-C5AB0DC85B11').digest('base64');
      if (res.headers['sec-websocket-accept'] !== beklenen) {
        socket.destroy();
        return this.emit('error', new Error('WebSocket el sıkışması doğrulanamadı.'));
      }
      this.socket = socket;
      this.acik = true;
      if (head?.length) this.tampon = Buffer.concat([this.tampon, head]);
      socket.on('data', (chunk) => this._veri(chunk));
      socket.on('close', () => {
        if (!this.kapandi) { this.kapandi = true; this.acik = false; this.emit('close'); }
      });
      socket.on('error', (e) => this.emit('error', e));
      this.emit('open');
      if (this.tampon.length) this._coz();
    });
    req.on('response', (res) => {
      this.emit('error', new Error(`WebSocket yükseltilemedi (HTTP ${res.statusCode}).`));
      res.resume();
    });
    req.on('error', (e) => this.emit('error', e));
    req.end();
  }

  _veri(chunk) {
    this.tampon = Buffer.concat([this.tampon, chunk]);
    this._coz();
  }

  _coz() {
    while (this.tampon.length >= 2) {
      const b0 = this.tampon[0], b1 = this.tampon[1];
      const opcode = b0 & 0x0f;
      const masked = (b1 & 0x80) !== 0;
      let len = b1 & 0x7f, off = 2;
      if (len === 126) {
        if (this.tampon.length < 4) return;
        len = this.tampon.readUInt16BE(2); off = 4;
      } else if (len === 127) {
        if (this.tampon.length < 10) return;
        len = Number(this.tampon.readBigUInt64BE(2)); off = 10;
      }
      const maskLen = masked ? 4 : 0;
      if (this.tampon.length < off + maskLen + len) return;
      let payload = Buffer.from(this.tampon.subarray(off + maskLen, off + maskLen + len));
      if (masked) {
        const mask = this.tampon.subarray(off, off + 4);
        for (let i = 0; i < payload.length; i++) payload[i] ^= mask[i & 3];
      }
      this.tampon = this.tampon.subarray(off + maskLen + len);
      if (opcode === 0x8) { this.close(); return; }
      if (opcode === 0x9) { this._cerceve(0xA, payload); continue; }
      if (opcode === 0x1 || opcode === 0x2) this.emit('message', payload.toString('utf8'));
    }
  }

  _cerceve(opcode, veri) {
    if (!this.socket || !this.acik) return;
    const payload = Buffer.isBuffer(veri) ? veri : Buffer.from(String(veri), 'utf8');
    const len = payload.length;
    const mask = crypto.randomBytes(4);
    let header;
    if (len < 126) {
      header = Buffer.alloc(6);
      header[0] = 0x80 | opcode; header[1] = 0x80 | len;
      mask.copy(header, 2);
    } else if (len < 65536) {
      header = Buffer.alloc(8);
      header[0] = 0x80 | opcode; header[1] = 0x80 | 126;
      header.writeUInt16BE(len, 2); mask.copy(header, 4);
    } else {
      header = Buffer.alloc(14);
      header[0] = 0x80 | opcode; header[1] = 0x80 | 127;
      header.writeBigUInt64BE(BigInt(len), 2); mask.copy(header, 10);
    }
    const masked = Buffer.allocUnsafe(len);
    for (let i = 0; i < len; i++) masked[i] = payload[i] ^ mask[i & 3];
    this.socket.write(Buffer.concat([header, masked]));
  }

  send(metin) { this._cerceve(0x1, metin); }

  close() {
    if (this.kapandi) return;
    this.kapandi = true;
    try { if (this.acik) this._cerceve(0x8, Buffer.alloc(0)); } catch { /* yoksay */ }
    this.acik = false;
    try { this.socket?.destroy(); } catch { /* yoksay */ }
    try { this.req?.destroy(); } catch { /* yoksay */ }
    this.emit('close');
  }
}

class TelefonSenkron {
  constructor(o) {
    this.o = o;
    this.anahtar = null; // Buffer(32) veya null
    this.ws = null;
    this.oturum = null; // OturumSifre
    this.bagli = false;
    this.kip = ''; // '' | 'p2p' | 'kopru'
    this.cihaz = '';
    this.sonGorulme = 0;
    this.parcalar = new Map();
    this.odaZaman = null;
    this.yenidenZaman = null;
    this.etkinKok = '';
    this.kabuk = null;
    this.sonTaslak = '';
  }

  get ayar() {
    return { sunucu: VARSAYILAN_SUNUCU, kopru: false, acik: true, ...(this.o.ayarlar.v.telefon || {}) };
  }

  ayarYaz(ek) {
    this.o.ayarlar.kaydet({ telefon: { ...this.ayar, ...ek } });
  }

  /** Başlangıçta kasadaki anahtarı okur; eşli telefon varsa arka planda tanıştırma odasına bağlanır. */
  async baslat() {
    const k = await this.o.ayarlar.kasa.get(GIZLI_ANAHTAR);
    if (!k) { this.anahtar = null; this._durumYay(); return; }
    try {
      this.anahtar = p2p.anahtarCoz(k);
    } catch {
      this.anahtar = null;
      return;
    }
    this._durumYay();
    if (this.ayar.acik !== false) this.baglan();
  }

  /** Yeni 256-bit anahtar üretir, kasaya yazar ve QR eşleştirme bilgilerini döndürür. */
  async yeniEslesme() {
    this.durdurBaglanti();
    this.anahtar = p2p.yeniAnahtar();
    await this.o.ayarlar.kasa.store(GIZLI_ANAHTAR, p2p.anahtarMetin(this.anahtar));
    this.ayarYaz({ acik: true });
    this.baglan();
    this._durumYay();
    return this.durumBilgisi();
  }

  /** Mevcut .key metnini içe aktarır. */
  async anahtarYukle(metin) {
    this.durdurBaglanti();
    this.anahtar = p2p.anahtarCoz(metin);
    await this.o.ayarlar.kasa.store(GIZLI_ANAHTAR, p2p.anahtarMetin(this.anahtar));
    this.ayarYaz({ acik: true });
    this.baglan();
    this._durumYay();
    return this.durumBilgisi();
  }

  /**
   * Eşleşmeyi kalıcı olarak koparır (kendi eşliği değilse veya iptal edilmek isteniyorsa).
   * - Aktif P2P/WS bağlantısını anında keser,
   * - SecretStorage'daki 256-bit anahtarı siler,
   * - Eski telefon bir daha asla bağlanamaz.
   */
  async kopar() {
    if (this.bagli) {
      try { this.telefonaGonder({ t: 'koptu', neden: 'PC tarafı eşleşmeyi kaldırdı.' }); } catch { /* yoksay */ }
    }
    this.durdurBaglanti();
    this.anahtar = null;
    this.cihaz = '';
    this.sonGorulme = 0;
    await this.o.ayarlar.kasa.delete(GIZLI_ANAHTAR);
    this._durumYay();
    return this.durumBilgisi();
  }

  /** QR kodun URL'si: anahtar yalnızca #fragment içindedir -> sunucuya HTTP ile ASLA gitmez. */
  qrAdres() {
    if (!this.anahtar) return '';
    const sunucu = String(this.ayar.sunucu || VARSAYILAN_SUNUCU).replace(/\/+$/, '');
    const cihaz = encodeURIComponent(os.hostname().slice(0, 28));
    const kopru = this.ayar.kopru ? '&r=1' : '';
    return `${sunucu}/mobil#k=${p2p.anahtarMetin(this.anahtar)}&c=${cihaz}${kopru}`;
  }

  durumBilgisi() {
    const esli = !!this.anahtar;
    const adres = esli ? this.qrAdres() : '';
    return {
      esli,
      bagli: this.bagli,
      kip: this.kip,
      cihaz: this.cihaz,
      sonGorulme: this.sonGorulme,
      sunucu: this.ayar.sunucu || VARSAYILAN_SUNUCU,
      kopru: !!this.ayar.kopru,
      qr: adres ? qrDataUri(adres, 220) : '',
      anahtarB64: esli ? p2p.anahtarMetin(this.anahtar) : '',
    };
  }

  /** Üst başlık çubuğundaki kırmızı uyarı rozeti için hafif özet. */
  ozet() {
    return {
      esli: !!this.anahtar,
      bagli: this.bagli,
      kip: this.kip,
      cihaz: this.cihaz,
      sonGorulme: this.sonGorulme,
    };
  }

  _durumYay() {
    this.o.sohbet?.gonder({ t: 'telefonDurum', telefon: this.ozet() });
    this.o.panel?.tazele();
  }

  /** Tanıştırma sunucusuna (wss://<sunucu>/ws) anonim 5 dakikalık HMAC odasıyla bağlanır. */
  baglan() {
    if (!this.anahtar || this.bagli) return;
    this._wsKapat();
    const temel = String(this.ayar.sunucu || VARSAYILAN_SUNUCU).replace(/\/+$/, '');
    const wsUrl = temel.replace(/^http:/i, 'ws:').replace(/^https:/i, 'wss:') + '/ws';
    let ws;
    try { ws = new BasitWS(wsUrl); } catch { this._yenidenPlanla(); return; }
    this.ws = ws;
    ws.on('open', () => {
      if (this.ws !== ws) return;
      this._odaKatil();
      clearInterval(this.odaZaman);
      this.odaZaman = setInterval(() => this._odaKatil(), 60 * 1000);
    });
    ws.on('message', (raw) => this._wsMesaj(raw));
    ws.on('close', () => {
      if (this.ws === ws) this.ws = null;
      clearInterval(this.odaZaman);
      if (this.kip === 'kopru') { this.bagli = false; this.kip = ''; this._durumYay(); }
      if (this.anahtar && !this.bagli) this._yenidenPlanla();
    });
    ws.on('error', () => { /* close tetiklenir */ });
  }

  _odaKatil() {
    if (!this.ws?.acik || !this.anahtar) return;
    const odalar = p2p.odaPencereleri(this.anahtar);
    this.ws.send(JSON.stringify({ t: 'katil', rol: 'pc', odalar }));
  }

  _yenidenPlanla() {
    clearTimeout(this.yenidenZaman);
    if (!this.anahtar || this.bagli) return;
    this.yenidenZaman = setTimeout(() => this.baglan(), 5000);
  }

  _wsKapat() {
    clearInterval(this.odaZaman);
    clearTimeout(this.yenidenZaman);
    if (this.ws) { try { this.ws.close(); } catch { /* yoksay */ } this.ws = null; }
  }

  durdurBaglanti() {
    this._wsKapat();
    this.bagli = false;
    this.kip = '';
    this.oturum = null;
    this.parcalar.clear();
    this._kabukKapat();
    this._rtcMesaj({ t: 'rtcKapat' });
  }

  /** Chromium Webview'deki ham WebRTC taşıyıcısına mesaj gönderir. */
  _rtcMesaj(m) {
    const w = this.o.sohbet?.yonetici?.webview;
    if (w) w.postMessage(m);
  }

  /** Tanıştırma sunucusundan gelen şifreli mesajları işler. */
  _wsMesaj(raw) {
    if (!this.anahtar) return;
    let m; try { m = JSON.parse(raw); } catch { return; }
    if (m.t === 'eslesti' && m.oda) {
      this._aktifOda = m.oda;
      // Yeni ephemeral ECDH oturumu başlat
      this.oturum = new p2p.OturumSifre(this.anahtar, 'pc');
      const zarf = p2p.tanismaSifrele(this.anahtar, {
        t: 'merhaba',
        ecdh: this.oturum.acikAnahtar(),
        cihaz: os.hostname(),
        kopruIzin: !!this.ayar.kopru,
      }, m.oda);
      this.ws?.send(JSON.stringify({ t: 'ilet', oda: m.oda, zarf }));
      return;
    }
    if (m.t === 'ilet' && m.zarf && m.oda) {
      let veri;
      try { veri = p2p.tanismaCoz(this.anahtar, m.zarf, m.oda); } catch { return; } // MITM / geçersiz anahtar
      this._tanismaIsle(m.oda, veri);
      return;
    }
    // CGNAT 256-bit şifreli köprü yedeği (yalnızca kullanıcı kutuyu işaretlediyse)
    if (m.t === 'kopru' && m.paket && this.ayar.kopru && this.oturum?.hazir) {
      this._sifreliPaketAl(m.paket, 'kopru');
      return;
    }
    if (m.t === 'karsiKoptu' && this.kip === 'kopru') {
      this.bagli = false; this.kip = ''; this.oturum = null; this._durumYay();
    }
  }

  _tanismaIsle(oda, veri) {
    if (veri.t === 'merhaba' && veri.ecdh) {
      if (!this.oturum) this.oturum = new p2p.OturumSifre(this.anahtar, 'pc');
      try { this.oturum.elSikis(veri.ecdh); } catch { return; }
      this.cihaz = String(veri.cihaz || 'Telefon').slice(0, 60);
      this.sonGorulme = Date.now();
      // Eğer telefon doğrudan P2P teklifi istemiyorsa ve köprü seçtiyse (CGNAT yedeği)
      if (veri.kopru && this.ayar.kopru) {
        this.bagli = true;
        this.kip = 'kopru';
        this._durumYay();
        this.tamDurumGonder();
        return;
      }
      // Webview'deki ham RTCPeerConnection üzerinden P2P teklif oluştur
      this._rtcMesaj({ t: 'rtcBaslat', oda });
      return;
    }
    if (veri.t === 'yanit' && veri.sdp) {
      this._rtcMesaj({ t: 'rtcYanit', sdp: veri.sdp });
    } else if (veri.t === 'ice' && veri.aday) {
      this._rtcMesaj({ t: 'rtcIce', aday: veri.aday });
    } else if (veri.t === 'kopruGec' && this.ayar.kopru && this.oturum?.hazir) {
      this.bagli = true;
      this.kip = 'kopru';
      this.sonGorulme = Date.now();
      this._durumYay();
      this.tamDurumGonder();
    }
  }

  /** Webview'deki telefon_rtc.js'den gelen ham WebRTC olaylarını işler. */
  rtcOlay(m) {
    if (!this.anahtar) return;
    if (m.t === 'rtcTeklif' && m.sdp && this._aktifOda) {
      const zarf = p2p.tanismaSifrele(this.anahtar, { t: 'teklif', sdp: m.sdp }, this._aktifOda);
      this.ws?.send(JSON.stringify({ t: 'ilet', oda: this._aktifOda, zarf }));
    } else if (m.t === 'rtcIceYerel' && m.aday && this._aktifOda) {
      const zarf = p2p.tanismaSifrele(this.anahtar, { t: 'ice', aday: m.aday }, this._aktifOda);
      this.ws?.send(JSON.stringify({ t: 'ilet', oda: this._aktifOda, zarf }));
    } else if (m.t === 'rtcAcildi') {
      // P2P DataChannel açıldığı saniye tanıştırma sunucusu WebSocket'i kapatılır (bagliSoket: 0)!
      this.bagli = true;
      this.kip = 'p2p';
      this.sonGorulme = Date.now();
      this._wsKapat();
      this._durumYay();
      this.tamDurumGonder();
    } else if (m.t === 'rtcKapandi') {
      if (this.kip === 'p2p') {
        this.bagli = false;
        this.kip = '';
        this.oturum = null;
        this._durumYay();
        if (this.anahtar) this._yenidenPlanla();
      }
    } else if (m.t === 'rtcVeri' && typeof m.paket === 'string') {
      this._sifreliPaketAl(m.paket, 'p2p');
    }
  }

  /** Şifreli P2P veya köprü paketini çözer, parçalı çerçeveleri birleştirir. */
  _sifreliPaketAl(paket, kaynak) {
    if (!this.oturum?.hazir) return;
    let m;
    try { m = this.oturum.coz(paket); } catch { return; }
    this.sonGorulme = Date.now();
    if (m.t === 'parca') {
      const { mid, i, n, v } = m;
      if (!mid || n > EN_COK_PARCA || i < 0 || i >= n) return;
      let kayit = this.parcalar.get(mid);
      if (!kayit) { kayit = { n, dizi: new Array(n), adet: 0, zaman: Date.now() }; this.parcalar.set(mid, kayit); }
      if (kayit.dizi[i] === undefined) { kayit.dizi[i] = v; kayit.adet++; }
      if (kayit.adet === kayit.n) {
        this.parcalar.delete(mid);
        try { this._komutIsle(JSON.parse(kayit.dizi.join(''))); } catch { /* yoksay */ }
      }
      return;
    }
    this._komutIsle(m);
  }

  /** Telefona 256-bit şifreli (gerekirse parçalı) mesaj gönderir. */
  telefonaGonder(nesne) {
    if (!this.bagli || !this.oturum?.hazir) return;
    const metin = JSON.stringify(nesne);
    const ilet = (obj) => {
      const paket = this.oturum.sifrele(obj);
      if (this.kip === 'p2p') this._rtcMesaj({ t: 'rtcGonder', paket });
      else if (this.kip === 'kopru' && this.ws?.acik && this._aktifOda) this.ws.send(JSON.stringify({ t: 'kopru', oda: this._aktifOda, paket }));
    };
    if (metin.length <= PARCA_BOYUT) return ilet(nesne);
    const mid = crypto.randomBytes(6).toString('hex');
    const n = Math.ceil(metin.length / PARCA_BOYUT);
    if (n > EN_COK_PARCA) return;
    for (let i = 0; i < n; i++) ilet({ t: 'parca', mid, i, n, v: metin.slice(i * PARCA_BOYUT, (i + 1) * PARCA_BOYUT) });
  }

  /** PC arayüzündeki sohbet olaylarını telefona anlık yansıtır. */
  yansit(m) {
    if (!this.bagli) return;
    if (['durum', 'oge', 'plan', 'kuyruk', 'turbo', 'calisan', 'bulunan'].includes(m.t)) {
      this.telefonaGonder(m);
    }
  }

  /** PC'deki taslak metni telefona senkronlar. */
  taslakYay(metin) {
    this.sonTaslak = String(metin || '');
    if (this.bagli) this.telefonaGonder({ t: 'taslak', metin: this.sonTaslak });
  }

  /** Telefona tam başlangıç durumunu gönderir. */
  async tamDurumGonder() {
    const sohbet = this.o.sohbet;
    if (!sohbet) return;
    const g = sohbet.bakilan || sohbet.s, a = this.o.ayarlar, s = a.saglayici();
    this.telefonaGonder({
      t: 'durum',
      s: { id: g.id, baslik: g.baslik, kok: g.kok || this.o.kok(), ogeler: g.ogeler, plan: g.plan || [] },
      mesgul: !!sohbet.kesici && !sohbet.bakilan,
      calisan: sohbet.calisan(),
      basladi: sohbet.basladi || 0,
      kuyruk: sohbet.bakilan ? [] : sohbet.kuyruk.map((k) => k.metin),
      oturumlar: sohbet.liste(),
      projeler: sohbet.projeListe(),
      hazir: await a.hazirMi(),
      saglayici: s.ad,
      model: s.model,
      modeller: s.yerel ? s.modeller : ['otomatik', ...a.ozeller(s.id), ...s.modeller],
      kip: a.v.kip,
      calisma: a.v.calisma,
      turbo: sohbet.turbo,
      klasor: path.basename(this.etkinKok || this.o.kok()),
      etkinKok: this.etkinKok || this.o.kok(),
      taslak: this.sonTaslak,
      kipBaglanti: this.kip,
    });
  }

  /** Telefondan gelen komutları (modal diyalog takılmadan!) işler. */
  async _komutIsle(m) {
    const sohbet = this.o.sohbet;
    if (!sohbet) return;
    try {
      switch (m.t) {
        case 'hazir': return await this.tamDurumGonder();
        case 'taslak':
          this.sonTaslak = String(m.metin || '');
          sohbet.gonder({ t: 'taslak', metin: this.sonTaslak });
          return;
        case 'gonder': return await sohbet.mesaj({ t: 'gonder', metin: m.metin, ekler: m.ekler || [] });
        case 'durdur': return await sohbet.mesaj({ t: 'durdur' });
        case 'onay': return await sohbet.mesaj({ t: 'onay', id: m.id, izin: !!m.izin, hep: !!m.hep, not: m.not || '' });
        case 'yeni': return await sohbet.mesaj({ t: 'yeni' });
        case 'ac': {
          // Başka klasöre ait sohbet açıldığında PC penceresini kapatmadan anında yükle!
          const veri = JSON.parse(fs.readFileSync(sohbet.dosya(m.id), 'utf8'));
          if (veri.kok && fs.existsSync(veri.kok)) this.etkinKok = veri.kok;
          await sohbet.mesaj({ t: 'ac', id: m.id });
          return await this.tamDurumGonder();
        }
        case 'ara': {
          const q = String(m.metin || '').trim().toLocaleLowerCase('tr');
          sohbet.liste();
          const l = sohbet.ozet.filter((x) => x.baslik?.toLocaleLowerCase('tr').includes(q) || x.ara.includes(q)).map((x) => x.id);
          return this.telefonaGonder({ t: 'bulunan', q: m.metin, l });
        }
        case 'silOnayli': {
          // PC'de modal açmadan telefondaki onay sonrası siler
          if (sohbet.kesici && m.id === sohbet.s.id) throw new Error('Ajan çalışıyor.');
          fs.rmSync(sohbet.dosya(m.id), { force: true });
          fs.rmSync(path.join(this.o.depo, 'yerel', path.basename(m.id)), { recursive: true, force: true });
          sohbet.ozet = null;
          if (m.id === sohbet.bakilan?.id) sohbet.bakilan = null;
          if (m.id === sohbet.s.id) sohbet.bos();
          sohbet.durumGonder();
          return await this.tamDurumGonder();
        }
        case 'adlandirOnayli': {
          const ad = String(m.ad || '').trim().slice(0, 120);
          if (!ad) return;
          const f = sohbet.dosya(m.id), acik = [sohbet.s, sohbet.bakilan].find((x) => x?.id === m.id), s = acik || JSON.parse(fs.readFileSync(f, 'utf8'));
          s.baslik = ad; fs.writeFileSync(f, JSON.stringify(s)); sohbet.ozet = null;
          sohbet.durumGonder();
          return await this.tamDurumGonder();
        }
        case 'turboOnayli': {
          sohbet.turbo = !!m.acik;
          if (sohbet.turbo && sohbet.yedekAl) sohbet.yedekAl();
          if (sohbet.turbo) for (const [id, o] of [...sohbet.onaylar]) if (o.risk === '') { sohbet.onaylar.delete(id); o.coz({ izin: true }); }
          sohbet.gonder({ t: 'turbo', acik: sohbet.turbo });
          return;
        }
        case 'farkGetir': {
          const f = sohbet.farkVerisi.get(m.id);
          return this.telefonaGonder({ t: 'farkVeri', id: m.id, veri: f ? { yol: path.basename(f.yol), once: f.once ?? '', sonra: f.sonra ?? '' } : null });
        }
        case 'geriAl': return sohbet.geriAl(m.id);
        case 'turboGeriAl': return await sohbet.mesaj({ t: 'turboGeriAl', id: m.id });
        case 'model': return await sohbet.mesaj({ t: 'model', deger: m.deger });
        case 'kip': return await sohbet.mesaj({ t: 'kip', deger: m.deger });
        case 'dosyalar': {
          const kok = this.etkinKok || this.o.kok();
          const hedef = path.resolve(kok, String(m.yol || ''));
          if (!hedef.toLowerCase().startsWith(path.resolve(kok).toLowerCase())) throw new Error('Klasör dışına çıkılamaz.');
          const l = fs.readdirSync(hedef, { withFileTypes: true }).filter((e) => !/^\.|^(node_modules|__pycache__)$/.test(e.name)).slice(0, 500).map((e) => {
            const s = e.isFile() ? fs.statSync(path.join(hedef, e.name)) : null;
            return { ad: e.name, yol: path.relative(kok, path.join(hedef, e.name)), klasor: e.isDirectory(), boyut: s?.size };
          }).sort((a, b) => b.klasor - a.klasor || a.ad.localeCompare(b.ad, 'tr'));
          return this.telefonaGonder({ t: 'dosyalar', yol: path.relative(kok, hedef), kok: path.basename(kok), dosyalar: l });
        }
        case 'terminalKomut': return this._terminalCalistir(String(m.komut || ''));
        case 'terminalKes': return this._kabukKapat();
      }
    } catch (e) {
      this.telefonaGonder({ t: 'hata', metin: e.message });
    }
  }

  /** Canlı PowerShell / kabuk komutu çalıştırıp çıktıyı şifreli P2P kanalından aktarır. */
  _terminalCalistir(komut) {
    komut = komut.trim();
    if (!komut) return;
    this._kabukKapat();
    const cwd = (this.etkinKok && fs.existsSync(this.etkinKok)) ? this.etkinKok : this.o.kok();
    const win = process.platform === 'win32';
    const prog = win ? 'powershell.exe' : (process.env.SHELL || '/bin/sh');
    const args = win ? ['-NoLogo', '-NoProfile', '-Command', komut] : ['-c', komut];
    this.telefonaGonder({ t: 'terminalCikti', veri: `\r\nPS ${cwd}> ${komut}\r\n` });
    const p = spawn(prog, args, { cwd, windowsHide: true });
    this.kabuk = p;
    p.stdout.on('data', (d) => this.telefonaGonder({ t: 'terminalCikti', veri: d.toString('utf8') }));
    p.stderr.on('data', (d) => this.telefonaGonder({ t: 'terminalCikti', veri: d.toString('utf8') }));
    p.on('close', (kod) => {
      if (this.kabuk === p) this.kabuk = null;
      this.telefonaGonder({ t: 'terminalBitti', kod: kod ?? 0 });
    });
    p.on('error', (e) => {
      if (this.kabuk === p) this.kabuk = null;
      this.telefonaGonder({ t: 'terminalCikti', veri: `Hata: ${e.message}\r\n` });
      this.telefonaGonder({ t: 'terminalBitti', kod: 1 });
    });
  }

  _kabukKapat() {
    if (this.kabuk) { try { this.kabuk.kill(); } catch { /* yoksay */ } this.kabuk = null; }
  }

  dispose() {
    this.durdurBaglanti();
  }
}

module.exports = { TelefonSenkron, VARSAYILAN_SUNUCU };
