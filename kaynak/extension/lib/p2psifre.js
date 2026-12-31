'use strict';
// Sıfır-sızıntılı (Zero-Knowledge) 256-bit P2P kriptografi modülü (sıfır harici bağımlılık).
// - 32 baytlık anahtar yalnızca PC SecretStorage ve telefonda durur; sunucuya asla gönderilmez.
// - 5 dakikalık dönen anonim oda: HMAC-SHA256(anahtar, zamanPenceresi)
// - Tanışma (SDP/ICE) zarfları: HKDF-SHA256 -> AES-256-GCM (MITM koruması)
// - P2P oturumu: Geçici ECDH P-256 + 256-bit PSK -> HKDF-SHA256 -> AES-256-GCM + artan sıra no (PFS + Replay koruması)
const crypto = require('crypto');

const PENCERE_MS = 5 * 60 * 1000;
const B64URL = (buf) => Buffer.from(buf).toString('base64').replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const B64URL_COZ = (str) => {
  const s = String(str || '').trim().replace(/-/g, '+').replace(/_/g, '/');
  return Buffer.from(s + '='.repeat((4 - (s.length % 4)) % 4), 'base64');
};

/** Yeni 256-bit (32 bayt) kriptografik anahtar üretir. */
function yeniAnahtar() {
  return crypto.randomBytes(32);
}

/** 32 baytlık anahtarı base64url veya 64 haneli hex biçiminden çözer. */
function anahtarCoz(girdi) {
  if (Buffer.isBuffer(girdi) && girdi.length === 32) return girdi;
  const s = String(girdi || '').trim();
  if (/^[0-9a-f]{64}$/i.test(s)) return Buffer.from(s, 'hex');
  const b = B64URL_COZ(s);
  if (b.length !== 32) throw new Error('Geçersiz 256-bit anahtar (32 bayt olmalı).');
  return b;
}

function anahtarMetin(buf) {
  return B64URL(anahtarCoz(buf));
}

/** 5 dakikalık dönen anonim oda kimliği. offset: -1, 0, +1 (±5 dk saat farkı toleransı). */
function odaKimligi(anahtar, offset = 0, simdi = Date.now()) {
  const k = anahtarCoz(anahtar);
  const pencere = Math.floor(simdi / PENCERE_MS) + offset;
  return crypto.createHmac('sha256', k).update(`nogai-p2p-oda-v1:${pencere}`).digest('hex').slice(0, 32);
}

/** Şu anki + önceki/sonraki 5 dk penceresi için oda listesi. */
function odaPencereleri(anahtar, simdi = Date.now()) {
  return [0, -1, 1].map((o) => odaKimligi(anahtar, o, simdi));
}

/** HKDF-SHA256 (32 bayt). */
function hkdf32(ikm, salt, info) {
  return Buffer.from(crypto.hkdfSync('sha256', Buffer.from(ikm), Buffer.from(salt), Buffer.from(info), 32));
}

/** Sunucudan geçen tanışma (SDP/ICE/ECDH) zarfını AES-256-GCM ile şifreler. */
function tanismaSifrele(anahtar, nesne, oda = '') {
  const k = hkdf32(anahtarCoz(anahtar), 'nogai-tanisma-salt-v1', `nogai-tanisma-v1:${oda}`);
  const iv = crypto.randomBytes(12);
  const c = crypto.createCipheriv('aes-256-gcm', k, iv);
  if (oda) c.setAAD(Buffer.from(oda, 'utf8'));
  const duz = Buffer.from(JSON.stringify(nesne), 'utf8');
  const sif = Buffer.concat([c.update(duz), c.final()]);
  const tag = c.getAuthTag();
  return B64URL(Buffer.concat([iv, tag, sif]));
}

/** Sunucudan gelen şifreli tanışma zarfını doğrular ve çözer. */
function tanismaCoz(anahtar, paket, oda = '') {
  const raw = B64URL_COZ(paket);
  if (raw.length < 29) throw new Error('Tanışma paketi bozuk.');
  const iv = raw.subarray(0, 12), tag = raw.subarray(12, 28), sif = raw.subarray(28);
  const k = hkdf32(anahtarCoz(anahtar), 'nogai-tanisma-salt-v1', `nogai-tanisma-v1:${oda}`);
  const d = crypto.createDecipheriv('aes-256-gcm', k, iv);
  if (oda) d.setAAD(Buffer.from(oda, 'utf8'));
  d.setAuthTag(tag);
  const duz = Buffer.concat([d.update(sif), d.final()]);
  return JSON.parse(duz.toString('utf8'));
}

/**
 * İleri Gizlilik (PFS: Ephemeral ECDH P-256 + 256-bit PSK) + Tekrar Saldırısı (Replay) Korumalı oturum şifreleyici.
 */
class OturumSifre {
  constructor(anahtar, rol = 'pc') {
    this.psk = anahtarCoz(anahtar);
    this.rol = rol; // 'pc' veya 'mobil'
    this.ecdh = crypto.createECDH('prime256v1');
    this.ecdh.generateKeys();
    this.gonderAnahtar = null;
    this.alAnahtar = null;
    this.gonderSeq = 0;
    this.sonAlSeq = 0;
    this.hazir = false;
  }

  /** Karşı tarafa (şifreli tanışma zarfı içinde) gönderilecek geçici açık anahtar (65 bayt uncompressed P-256, base64url). */
  acikAnahtar() {
    return B64URL(this.ecdh.getPublicKey());
  }

  /** Karşı tarafın geçici ECDH açık anahtarıyla çift yönlü oturum anahtarlarını türetir. */
  elSikis(karsiAcikB64) {
    const karsi = B64URL_COZ(karsiAcikB64);
    const ortak = this.ecdh.computeSecret(karsi);
    const birlesik = Buffer.concat([ortak, this.psk]);
    const kPcToMobil = hkdf32(birlesik, 'nogai-pfs-salt-v1', 'nogai-pc-to-mobil-v1');
    const kMobilToPc = hkdf32(birlesik, 'nogai-pfs-salt-v1', 'nogai-mobil-to-pc-v1');
    this.gonderAnahtar = this.rol === 'pc' ? kPcToMobil : kMobilToPc;
    this.alAnahtar = this.rol === 'pc' ? kMobilToPc : kPcToMobil;
    this.gonderSeq = 0;
    this.sonAlSeq = 0;
    this.hazir = true;
  }

  /** Veriyi artan sıra numarası + AES-256-GCM ile şifreler. */
  sifrele(veri) {
    if (!this.hazir) throw new Error('P2P oturum anahtarı henüz hazır değil.');
    const seq = ++this.gonderSeq;
    const iv = Buffer.alloc(12);
    iv.writeUInt32BE(Math.floor(seq / 0x100000000), 0);
    iv.writeUInt32BE(seq >>> 0, 4);
    crypto.randomBytes(4).copy(iv, 8);
    const aad = Buffer.alloc(8);
    aad.writeBigUInt64BE(BigInt(seq), 0);
    const c = crypto.createCipheriv('aes-256-gcm', this.gonderAnahtar, iv);
    c.setAAD(aad);
    const duz = Buffer.isBuffer(veri) ? veri : Buffer.from(typeof veri === 'string' ? veri : JSON.stringify(veri), 'utf8');
    const sif = Buffer.concat([c.update(duz), c.final()]);
    const tag = c.getAuthTag();
    return B64URL(Buffer.concat([aad, iv, tag, sif]));
  }

  /** Gelen şifreli paketi replay (tekrar) ve bütünlük denetimiyle çözer. */
  coz(paket) {
    if (!this.hazir) throw new Error('P2P oturum anahtarı henüz hazır değil.');
    const raw = B64URL_COZ(paket);
    if (raw.length < 36) throw new Error('Şifreli paket geçersiz.');
    const aad = raw.subarray(0, 8), iv = raw.subarray(8, 20), tag = raw.subarray(20, 36), sif = raw.subarray(36);
    const seq = Number(aad.readBigUInt64BE(0));
    if (!Number.isSafeInteger(seq) || seq <= this.sonAlSeq) throw new Error(`Tekrar saldırısı engellendi (seq=${seq} <= ${this.sonAlSeq}).`);
    const d = crypto.createDecipheriv('aes-256-gcm', this.alAnahtar, iv);
    d.setAAD(aad);
    d.setAuthTag(tag);
    const duz = Buffer.concat([d.update(sif), d.final()]);
    this.sonAlSeq = seq;
    return JSON.parse(duz.toString('utf8'));
  }
}

module.exports = {
  PENCERE_MS,
  B64URL,
  B64URL_COZ,
  yeniAnahtar,
  anahtarCoz,
  anahtarMetin,
  odaKimligi,
  odaPencereleri,
  tanismaSifrele,
  tanismaCoz,
  OturumSifre,
};
