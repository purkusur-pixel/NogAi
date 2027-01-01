'use strict';
// Tarayıcı WebCrypto API ile 256-Bit Sıfır-Sızıntılı P2P Kriptografi (lib/p2psifre.js ile %100 uyumlu).
(function (global) {
  const PENCERE_MS = 5 * 60 * 1000;
  const enc = new TextEncoder(), dec = new TextDecoder();

  function b64url(u8) {
    let s = '';
    for (let i = 0; i < u8.length; i++) s += String.fromCharCode(u8[i]);
    return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  }

  function b64urlCoz(str) {
    const s = String(str || '').trim().replace(/-/g, '+').replace(/_/g, '/');
    const pad = s + '='.repeat((4 - (s.length % 4)) % 4);
    const bin = atob(pad);
    const out = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  }

  function anahtarCoz(girdi) {
    if (girdi instanceof Uint8Array && girdi.length === 32) return girdi;
    const s = String(girdi || '').trim();
    if (/^[0-9a-f]{64}$/i.test(s)) {
      const out = new Uint8Array(32);
      for (let i = 0; i < 32; i++) out[i] = parseInt(s.slice(i * 2, i * 2 + 2), 16);
      return out;
    }
    const b = b64urlCoz(s);
    if (b.length !== 32) throw new Error('Geçersiz 256-bit anahtar.');
    return b;
  }

  async function hmacHex(keyBytes, metin) {
    const k = await crypto.subtle.importKey('raw', keyBytes, { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
    const sig = new Uint8Array(await crypto.subtle.sign('HMAC', k, enc.encode(metin)));
    return Array.from(sig).map((x) => x.toString(16).padStart(2, '0')).join('');
  }

  async function odaPencereleri(anahtar, simdi = Date.now()) {
    const k = anahtarCoz(anahtar);
    const base = Math.floor(simdi / PENCERE_MS);
    return Promise.all([0, -1, 1].map(async (o) => (await hmacHex(k, `nogai-p2p-oda-v1:${base + o}`)).slice(0, 32)));
  }

  async function hkdfAes(ikmBytes, saltStr, infoStr) {
    const baseKey = await crypto.subtle.importKey('raw', ikmBytes, 'HKDF', false, ['deriveKey']);
    return crypto.subtle.deriveKey(
      { name: 'HKDF', hash: 'SHA-256', salt: enc.encode(saltStr), info: enc.encode(infoStr) },
      baseKey,
      { name: 'AES-GCM', length: 256 },
      false,
      ['encrypt', 'decrypt']
    );
  }

  async function tanismaSifrele(anahtar, nesne, oda = '') {
    const k = await hkdfAes(anahtarCoz(anahtar), 'nogai-tanisma-salt-v1', `nogai-tanisma-v1:${oda}`);
    const iv = crypto.getRandomValues(new Uint8Array(12));
    const duz = enc.encode(JSON.stringify(nesne));
    const params = { name: 'AES-GCM', iv, tagLength: 128 };
    if (oda) params.additionalData = enc.encode(oda);
    const ctTag = new Uint8Array(await crypto.subtle.encrypt(params, k, duz));
    // WebCrypto AES-GCM çıktısı: [ciphertext || tag(16)] -> Node biçimine çevir: [iv(12) || tag(16) || ciphertext]
    const sif = ctTag.subarray(0, ctTag.length - 16);
    const tag = ctTag.subarray(ctTag.length - 16);
    const birlesik = new Uint8Array(12 + 16 + sif.length);
    birlesik.set(iv, 0); birlesik.set(tag, 12); birlesik.set(sif, 28);
    return b64url(birlesik);
  }

  async function tanismaCoz(anahtar, paket, oda = '') {
    const raw = b64urlCoz(paket);
    if (raw.length < 29) throw new Error('Tanışma paketi bozuk.');
    const iv = raw.subarray(0, 12), tag = raw.subarray(12, 28), sif = raw.subarray(28);
    const ctTag = new Uint8Array(sif.length + 16);
    ctTag.set(sif, 0); ctTag.set(tag, sif.length);
    const k = await hkdfAes(anahtarCoz(anahtar), 'nogai-tanisma-salt-v1', `nogai-tanisma-v1:${oda}`);
    const params = { name: 'AES-GCM', iv, tagLength: 128 };
    if (oda) params.additionalData = enc.encode(oda);
    const duz = await crypto.subtle.decrypt(params, k, ctTag);
    return JSON.parse(dec.decode(duz));
  }

  class OturumSifreWeb {
    constructor(anahtar) {
      this.psk = anahtarCoz(anahtar);
      this.keyPair = null;
      this.gonderAnahtar = null;
      this.alAnahtar = null;
      this.gonderSeq = 0;
      this.sonAlSeq = 0;
      this.hazir = false;
    }

    async hazirla() {
      this.keyPair = await crypto.subtle.generateKey({ name: 'ECDH', namedCurve: 'P-256' }, true, ['deriveBits']);
      const rawPub = new Uint8Array(await crypto.subtle.exportKey('raw', this.keyPair.publicKey));
      return b64url(rawPub);
    }

    async elSikis(karsiAcikB64) {
      const karsiBytes = b64urlCoz(karsiAcikB64);
      const karsiKey = await crypto.subtle.importKey('raw', karsiBytes, { name: 'ECDH', namedCurve: 'P-256' }, false, []);
      const ortak = new Uint8Array(await crypto.subtle.deriveBits({ name: 'ECDH', public: karsiKey }, this.keyPair.privateKey, 256));
      const birlesik = new Uint8Array(ortak.length + this.psk.length);
      birlesik.set(ortak, 0); birlesik.set(this.psk, ortak.length);
      // Mobil rolü: gönder=mobil->pc, al=pc->mobil
      this.alAnahtar = await hkdfAes(birlesik, 'nogai-pfs-salt-v1', 'nogai-pc-to-mobil-v1');
      this.gonderAnahtar = await hkdfAes(birlesik, 'nogai-pfs-salt-v1', 'nogai-mobil-to-pc-v1');
      this.gonderSeq = 0;
      this.sonAlSeq = 0;
      this.hazir = true;
    }

    async sifrele(nesne) {
      if (!this.hazir) throw new Error('Oturum hazır değil.');
      const seq = ++this.gonderSeq;
      const aad = new Uint8Array(8);
      const dv = new DataView(aad.buffer);
      dv.setBigUint64(0, BigInt(seq), false);
      const iv = new Uint8Array(12);
      iv.set(aad, 0);
      crypto.getRandomValues(iv.subarray(8));
      const duz = enc.encode(JSON.stringify(nesne));
      const ctTag = new Uint8Array(await crypto.subtle.encrypt({ name: 'AES-GCM', iv, additionalData: aad, tagLength: 128 }, this.gonderAnahtar, duz));
      const sif = ctTag.subarray(0, ctTag.length - 16), tag = ctTag.subarray(ctTag.length - 16);
      const out = new Uint8Array(8 + 12 + 16 + sif.length);
      out.set(aad, 0); out.set(iv, 8); out.set(tag, 20); out.set(sif, 36);
      return b64url(out);
    }

    async coz(paket) {
      if (!this.hazir) throw new Error('Oturum hazır değil.');
      const raw = b64urlCoz(paket);
      if (raw.length < 36) throw new Error('Şifreli paket geçersiz.');
      const aad = raw.subarray(0, 8), iv = raw.subarray(8, 20), tag = raw.subarray(20, 36), sif = raw.subarray(36);
      const seq = Number(new DataView(aad.buffer, aad.byteOffset, 8).getBigUint64(0, false));
      if (!Number.isSafeInteger(seq) || seq <= this.sonAlSeq) throw new Error('Tekrar saldırısı engellendi.');
      const ctTag = new Uint8Array(sif.length + 16);
      ctTag.set(sif, 0); ctTag.set(tag, sif.length);
      const duz = await crypto.subtle.decrypt({ name: 'AES-GCM', iv, additionalData: aad, tagLength: 128 }, this.alAnahtar, ctTag);
      this.sonAlSeq = seq;
      return JSON.parse(dec.decode(duz));
    }
  }

  global.NogAiP2P = { b64url, b64urlCoz, anahtarCoz, odaPencereleri, tanismaSifrele, tanismaCoz, OturumSifreWeb };
})(window);
