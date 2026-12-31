'use strict';
// Sıfır bağımlılıklı, standart ISO/IEC 18004 QR Kod (Byte modu, ECC-L, Sürüm 1-10) SVG üretici.
// En fazla ~271 baytlık URL/metinler (ör. https://nogai.com.tr/mobil#k=<43>&c=<ad>) için kesin taranabilir QR üretir.

const EXP = new Uint8Array(512), LOG = new Uint8Array(256);
{
  let x = 1;
  for (let i = 0; i < 255; i++) { EXP[i] = x; LOG[x] = i; x <<= 1; if (x & 0x100) x ^= 0x11d; }
  for (let i = 255; i < 512; i++) EXP[i] = EXP[i - 255];
}
const gfMul = (a, b) => (a && b ? EXP[LOG[a] + LOG[b]] : 0);

function rsPoly(ecLen) {
  let p = [1];
  for (let i = 0; i < ecLen; i++) {
    const next = new Array(p.length + 1).fill(0);
    for (let j = 0; j < p.length; j++) { next[j] ^= p[j]; next[j + 1] ^= gfMul(p[j], EXP[i]); }
    p = next;
  }
  return p;
}

function rsEncode(data, ecLen) {
  const gen = rsPoly(ecLen);
  const res = new Uint8Array(data.length + ecLen);
  res.set(data);
  for (let i = 0; i < data.length; i++) {
    const f = res[i];
    if (f) for (let j = 0; j < gen.length; j++) res[i + j] ^= gfMul(gen[j], f);
  }
  return res.subarray(data.length);
}

// Sürüm 1-10 (ECC-L): [toplamVeriKod, ecPerBlock, blok1Sayi, blok1Veri, blok2Sayi, blok2Veri, hizalamaPozisyonlari]
const TABLO = {
  1: [19, 7, 1, 19, 0, 0, []],
  2: [34, 10, 1, 34, 0, 0, [6, 18]],
  3: [55, 15, 1, 55, 0, 0, [6, 22]],
  4: [80, 20, 1, 80, 0, 0, [6, 26]],
  5: [108, 26, 1, 108, 0, 0, [6, 30]],
  6: [136, 18, 2, 68, 0, 0, [6, 34]],
  7: [156, 20, 2, 78, 0, 0, [6, 22, 38]],
  8: [194, 24, 2, 97, 0, 0, [6, 24, 42]],
  9: [232, 30, 2, 116, 0, 0, [6, 26, 46]],
  10: [274, 18, 2, 68, 2, 69, [6, 28, 50]],
};

function formatBits(mask) {
  // ECC-L = 01
  const data = (0b01 << 3) | mask;
  let rem = data << 10;
  for (let i = 14; i >= 10; i--) if (rem & (1 << i)) rem ^= 0x537 << (i - 10);
  return ((data << 10) | rem) ^ 0x5412;
}

function versionBits(v) {
  let rem = v << 12;
  for (let i = 17; i >= 12; i--) if (rem & (1 << i)) rem ^= 0x1f25 << (i - 12);
  return (v << 12) | rem;
}

function qrMatris(metin) {
  const bytes = Buffer.from(String(metin), 'utf8');
  let v = 0;
  for (let i = 1; i <= 10; i++) {
    const cap = TABLO[i][0] - (i < 10 ? 2 : 3);
    if (bytes.length <= cap) { v = i; break; }
  }
  if (!v) throw new Error('QR verisi çok uzun (en fazla 271 bayt).');
  const [totalData, ecLen, b1, d1, b2, d2, align] = TABLO[v];

  // Bit akışı: Byte modu (0100) + uzunluk + baytlar + sonlandırıcı + dolgu
  const bits = [];
  const push = (val, len) => { for (let i = len - 1; i >= 0; i--) bits.push((val >> i) & 1); };
  push(0b0100, 4);
  push(bytes.length, v < 10 ? 8 : 16);
  for (const b of bytes) push(b, 8);
  const maxBits = totalData * 8;
  for (let i = 0; i < 4 && bits.length < maxBits; i++) bits.push(0);
  while (bits.length % 8) bits.push(0);
  const pad = [0xec, 0x11];
  for (let pi = 0; bits.length < maxBits; pi ^= 1) push(pad[pi], 8);

  const codewords = new Uint8Array(totalData);
  for (let i = 0; i < totalData; i++) {
    let byte = 0;
    for (let j = 0; j < 8; j++) byte = (byte << 1) | bits[i * 8 + j];
    codewords[i] = byte;
  }

  // Bloklara böl ve RS ECC hesapla
  const dBlocks = [], eBlocks = [];
  let off = 0;
  for (let i = 0; i < b1; i++) { const d = codewords.subarray(off, off + d1); off += d1; dBlocks.push(d); eBlocks.push(rsEncode(d, ecLen)); }
  for (let i = 0; i < b2; i++) { const d = codewords.subarray(off, off + d2); off += d2; dBlocks.push(d); eBlocks.push(rsEncode(d, ecLen)); }

  const stream = [];
  const maxD = Math.max(d1, d2);
  for (let i = 0; i < maxD; i++) for (const b of dBlocks) if (i < b.length) stream.push(b[i]);
  for (let i = 0; i < ecLen; i++) for (const b of eBlocks) stream.push(b[i]);

  const size = v * 4 + 17;
  const mod = Array.from({ length: size }, () => new Int8Array(size)); // 0=boş, 1=siyah, -1=beyaz
  const func = Array.from({ length: size }, () => new Uint8Array(size));
  const setF = (r, c, dark) => { if (r >= 0 && r < size && c >= 0 && c < size) { mod[r][c] = dark ? 1 : -1; func[r][c] = 1; } };

  // Bulucu desenler (3 köşe)
  const finder = (r0, c0) => {
    for (let dr = -1; dr <= 7; dr++) for (let dc = -1; dc <= 7; dc++) {
      const dark = dr >= 0 && dr <= 6 && dc >= 0 && dc <= 6 && (dr === 0 || dr === 6 || dc === 0 || dc === 6 || (dr >= 2 && dr <= 4 && dc >= 2 && dc <= 4));
      setF(r0 + dr, c0 + dc, dark);
    }
  };
  finder(0, 0); finder(0, size - 7); finder(size - 7, 0);

  // Zamanlama çizgileri
  for (let i = 8; i < size - 8; i++) { setF(6, i, i % 2 === 0); setF(i, 6, i % 2 === 0); }

  // Hizalama desenleri
  for (const r of align) for (const c of align) {
    if ((r === 6 && c === 6) || (r === 6 && c === size - 7) || (r === size - 7 && c === 6)) continue;
    for (let dr = -2; dr <= 2; dr++) for (let dc = -2; dc <= 2; dc++) setF(r + dr, c + dc, Math.max(Math.abs(dr), Math.abs(dc)) !== 1);
  }

  // Karanlık modül + format alanlarını ayır
  setF(size - 8, 8, true);
  for (let i = 0; i < 9; i++) { if (i !== 6) { func[8][i] = 1; func[i][8] = 1; } }
  for (let i = 0; i < 8; i++) { func[8][size - 1 - i] = 1; func[size - 1 - i][8] = 1; }
  if (v >= 7) {
    const vb = versionBits(v);
    for (let i = 0; i < 18; i++) {
      const bit = (vb >> i) & 1, r = Math.floor(i / 3), c = size - 11 + (i % 3);
      setF(r, c, !!bit); setF(c, r, !!bit);
    }
  }

  // Veri bitlerini zikzak yerleştir (Maske 0: (r + c) % 2 === 0)
  const mask = 0;
  let bi = 0;
  for (let right = size - 1; right >= 1; right -= 2) {
    if (right === 6) right = 5;
    for (let vert = 0; vert < size; vert++) {
      const upward = ((right + 1) & 2) === 0;
      const r = upward ? size - 1 - vert : vert;
      for (let j = 0; j < 2; j++) {
        const c = right - j;
        if (func[r][c]) continue;
        let dark = bi < stream.length * 8 ? ((stream[bi >> 3] >> (7 - (bi & 7))) & 1) === 1 : false;
        bi++;
        if ((r + c) % 2 === 0) dark = !dark;
        mod[r][c] = dark ? 1 : -1;
      }
    }
  }

  // Format bilgisi
  const fb = formatBits(mask);
  for (let i = 0; i <= 5; i++) setF(8, i, ((fb >> (14 - i)) & 1) === 1);
  setF(8, 7, ((fb >> 8) & 1) === 1);
  setF(8, 8, ((fb >> 7) & 1) === 1);
  setF(7, 8, ((fb >> 6) & 1) === 1);
  for (let i = 9; i < 15; i++) setF(14 - i, 8, ((fb >> (14 - i)) & 1) === 1);
  for (let i = 0; i < 8; i++) setF(8, size - 1 - i, ((fb >> i) & 1) === 1);
  for (let i = 0; i < 7; i++) setF(size - 7 + i, 8, ((fb >> (14 - i)) & 1) === 1);

  return mod;
}

/** Verilen metni data:image/svg+xml veya ham SVG olarak döndürür. */
function qrSvg(metin, boyut = 220) {
  const m = qrMatris(metin), n = m.length, pad = 4, tot = n + pad * 2;
  let d = '';
  for (let r = 0; r < n; r++) {
    for (let c = 0; c < n; c++) {
      if (m[r][c] === 1) d += `M${c + pad},${r + pad}h1v1h-1z`;
    }
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${tot} ${tot}" width="${boyut}" height="${boyut}" shape-rendering="crispEdges"><rect width="${tot}" height="${tot}" fill="#ffffff"/><path d="${d}" fill="#0c0d0f"/></svg>`;
}

function qrDataUri(metin, boyut = 220) {
  return 'data:image/svg+xml;base64,' + Buffer.from(qrSvg(metin, boyut), 'utf8').toString('base64');
}

module.exports = { qrMatris, qrSvg, qrDataUri };
