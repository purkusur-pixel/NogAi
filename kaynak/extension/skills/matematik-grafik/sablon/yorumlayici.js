/* Küçük JavaScript yorumlayıcısı. Kodu gerçek motora vermez; sözdizim ağacını (acorn) kendisi yürütür
   ve her adımda çağrı yığınını, değişkenleri, konsolu ve görev kuyruklarını kaydeder. Ağ, dosya ve sayfa erişimi yoktur. */
(function (kok) {
'use strict';
class Sinir extends Error {}
class Desteksiz extends Error {}
const IC = (e) => e instanceof Sinir || e instanceof Desteksiz;
const ISLEVSEL = [function () {}, function* () {}, async function () {}, async function* () {}].map((f) => Object.getPrototypeOf(f).constructor);
const YASAK = new Set([...ISLEVSEL, eval]);
const TDZ = Symbol('tdz');
const HATALAR = { Error, TypeError, RangeError, SyntaxError, ReferenceError, EvalError, URIError, AggregateError };

class Kapsam {
  constructor(ust, islev) { this.ust = ust; this.islev = !!islev; this.d = new Map(); this.buKutu = null; this.ev = null; this.ozel = null; this.yeniHedef = undefined; }
  bul(ad) { for (let k = this; k; k = k.ust) if (k.d.has(ad)) return k.d.get(ad); return null; }
  tanimla(ad, tur, v) { this.d.set(ad, { v, tur }); }
  ara(alan) { for (let k = this; k; k = k.ust) if (k[alan]) return k[alan]; return null; }
}

function yorumla(kod, ayar) {
  const { acorn, enCokAdim = 1500, enCokKonsol = 500 } = ayar;
  const adimlar = [], konsol = [], yigin = [], mikro = [], makro = [];
  let saat = 0, gorevNo = 0, cerceveNo = 0, islem = 0, oncekiDurum = null, kesildi = '', nesneSayaci = 0;
  const meta = new WeakMap(), no = new WeakMap(), uretec = new WeakSet();
  const satirNo = (n) => (n && n.loc ? n.loc.start.line : 0);
  const kes = (n, u = 46) => { const t = kod.slice(n.start, n.end).replace(/\s+/g, ' '); return t.length > u ? t.slice(0, u - 1) + '…' : t; };
  const numara = (o) => { if (!no.has(o)) no.set(o, ++nesneSayaci); return no.get(o); };

  // ------------------------------------------------------------ değerleri yazıya çevirme
  const anahtarYaz = (k) => (typeof k === 'symbol' ? (k.description?.startsWith('#') ? k.description : `[${String(k)}]`) : /^[\p{L}_$][\p{L}\p{N}_$]*$/u.test(k) ? k : JSON.stringify(k));
  function yaz(v, derin = 2, gorulen = []) {
    if (v === TDZ) return '(henüz tanımlanmadı)';
    if (typeof v === 'string') return gorulen.duz && !gorulen.length ? v : JSON.stringify(v.length > 120 ? v.slice(0, 119) + '…' : v);
    if (typeof v === 'bigint') return v + 'n';
    if (Object.is(v, -0)) return '-0';
    if (typeof v === 'function') { const m = meta.get(v); return m?.sinif ? `class ${v.name || '(adsız)'}` : `ƒ ${v.name || '(adsız)'}()`; }
    if (v === null || typeof v !== 'object') return String(v);
    if (gorulen.includes(v)) return '[döngüsel]';
    const g2 = [...gorulen, v], ic = (x) => yaz(x, derin - 1, g2);
    if (v instanceof Soz) return `Promise {${v.durum === 'bekliyor' ? 'bekliyor' : v.durum + ': ' + ic(v.deger)}}`;
    if (v instanceof Error) return `${v.name}: ${v.message}`;
    if (v instanceof Date) return isNaN(v) ? 'Invalid Date' : v.toISOString();
    if (v instanceof RegExp) return String(v);
    if (uretec.has(v)) return 'Generator {}';
    if (derin < 0) return Array.isArray(v) ? '[…]' : '{…}';
    const kisalt = (l, n, a, b) => (l.length ? a + l.slice(0, n).join(', ') + (l.length > n ? `, … +${l.length - n}` : '') + b : a.trim() + b.trim());
    if (Array.isArray(v)) { const l = []; for (let i = 0; i < Math.min(v.length, 21); i++) l.push(i in v ? ic(v[i]) : 'boş'); if (v.length > 21) l.length = v.length; return kisalt(l, 20, '[', ']'); }
    if (v instanceof Map) return `Map(${v.size}) ` + kisalt([...Map.prototype.entries.call(v)].map(([a, b]) => `${ic(a)} => ${ic(b)}`), 12, '{', '}');
    if (v instanceof Set) return `Set(${v.size}) ` + kisalt([...Set.prototype.values.call(v)].map(ic), 12, '{', '}');
    const p = Object.getPrototypeOf(v), ad = p && p !== Object.prototype ? Object.getOwnPropertyDescriptor(p, 'constructor')?.value?.name || '' : '';
    const l = [...Object.keys(v), ...Object.getOwnPropertySymbols(v).filter((s) => s.description?.startsWith('#'))].map((k) => {
      const t = Object.getOwnPropertyDescriptor(v, k);
      return `${anahtarYaz(k)}: ${t.get ? '[getter]' : t.set ? '[setter]' : ic(t.value)}`;
    });
    return (ad ? ad + ' ' : '') + kisalt(l, 12, '{', '}');
  }
  const goster = (v) => yaz(v) + (v !== null && (typeof v === 'object') && !(v instanceof Error) ? ` #${numara(v)}` : '');

  // ------------------------------------------------------------ adım kaydı
  function durumAl() {
    const y = yigin.map((c, i) => {
      const l = [], gor = new Set();
      let k = c.kapsam, grup = 'yerel';
      for (; k && k !== evrensel; k = k.ust) {
        if (k === genel && i > 0) break;
        for (const [ad, b] of k.d) if (!gor.has(ad) && b.tur !== 'gizli') { gor.add(ad); l.push([ad, goster(b.v), grup]); }
        if (k.buKutu && grup === 'yerel' && k.buKutu.v !== undefined && i > 0) l.unshift(['this', k.buKutu.v === TDZ ? '(henüz yok)' : goster(k.buKutu.v), grup]);
        if (k.islev) grup = 'kapanış';
      }
      return { no: c.no, ad: c.ad, satir: c.satir, d: l };
    });
    return { yigin: y, konsol: konsol.length, mikro: mikro.map((m) => m.ad), makro: [...makro].sort((a, b) => a.zaman - b.zaman || a.no - b.no).map((m) => [m.ad, m.zaman]), saat };
  }
  function kaydet(satir, metin, son) {
    if (++islem > enCokAdim) { kesildi = `Kod ${enCokAdim} adımdan sonra durduruldu. Sonsuz döngü olabilir ya da örnek uzundur.`; throw new Sinir(kesildi); }
    const c = yigin[yigin.length - 1];
    if (c && satir) c.satir = satir;
    const d = durumAl(), fark = [];
    if (oncekiDurum) {
      const once = new Map(oncekiDurum.yigin.map((x) => [x.no, new Map(x.d.map((v) => [v[0], v[1]]))]));
      const son1 = d.yigin[d.yigin.length - 1];
      if (son1 && once.has(son1.no)) for (const [ad, v] of son1.d) { const e = once.get(son1.no).get(ad); if (e !== v && v !== '(henüz tanımlanmadı)' && ad !== 'this') fark.push(e === undefined || e === '(henüz tanımlanmadı)' ? `${ad} = ${v}` : `${ad}: ${e} → ${v}`); }
      for (const k of konsol.slice(oncekiDurum.konsol)) fark.push(`konsola yazıldı: ${k.metin}`);
      if (d.mikro.length > oncekiDurum.mikro.length) fark.push(`mikro görev eklendi: ${d.mikro.slice(oncekiDurum.mikro.length).join(', ')}`);
      if (d.makro.length > oncekiDurum.makro.length) fark.push('zamanlayıcı kuruldu');
    }
    adimlar.push({ satir: satir || 0, metin: [metin, !son && fark.slice(0, 4).join('; ')].filter(Boolean).join('. '), ...d });
    oncekiDurum = d;
  }

  // ------------------------------------------------------------ Promise ve olay döngüsü
  function Soz(yurut) {
    if (!new.target) throw new TypeError("Promise 'new' ile çağrılmalı");
    if (typeof yurut !== 'function') throw new TypeError('Promise bir fonksiyon ister');
    kur(this);
    let bitti = false;
    const bir = (f) => (v) => { if (!bitti) { bitti = true; f(this, v); } };
    const c = bir(cozumle), r = bir(reddet);
    try { yurut(adlandir(c, 'resolve'), adlandir(r, 'reject')); } catch (e) { if (IC(e)) throw e; r(e); }
  }
  const adlandir = (f, ad) => Object.defineProperty(f, 'name', { value: ad });
  const kur = (p) => { for (const [k, v] of Object.entries({ durum: 'bekliyor', deger: undefined, bekleyen: [], ele: false })) Object.defineProperty(p, k, { value: v, writable: true, enumerable: false }); return p; };
  const bosSoz = () => kur(Object.create(Soz.prototype));
  function yerlestir(p, durum, v) {
    if (p.durum !== 'bekliyor') return;
    p.durum = durum; p.deger = v;
    if (durum === 'reddedildi') reddedilen.push(p);
    for (const b of p.bekleyen) sira(p, b);
    p.bekleyen = [];
  }
  const reddedilen = [];
  const reddet = (p, e) => yerlestir(p, 'reddedildi', e);
  function cozumle(p, v) {
    if (v === p) return reddet(p, new TypeError('Promise kendisiyle çözülemez'));
    let sonra;
    try { sonra = v !== null && (typeof v === 'object' || typeof v === 'function') ? v.then : undefined; } catch (e) { if (IC(e)) throw e; return reddet(p, e); }
    if (typeof sonra !== 'function') return yerlestir(p, 'çözüldü', v);
    mikro.push({ ad: 'dönen Promise izleniyor', f() { let b = false; const t = (g) => (x) => { if (!b) { b = true; g(p, x); } }; const r = t(reddet); try { sonra.call(v, t(cozumle), r); } catch (e) { if (IC(e)) throw e; r(e); } } });
  }
  function sira(p, b) {
    const basarili = p.durum === 'çözüldü', f = basarili ? b.tamam : b.hata;
    mikro.push({ ad: b.ad || (typeof f === 'function' ? `${basarili ? 'then' : 'catch'}: ${f.name || 'ok fonksiyonu'}` : 'then: değeri aktar'), sessiz: b.ic || typeof f !== 'function', f() {
      if (typeof f !== 'function') { if (b.p) (basarili ? cozumle : reddet)(b.p, p.deger); return; }
      let v;
      try { v = f(p.deger); } catch (e) { if (IC(e)) throw e; if (b.p) reddet(b.p, e); return; }
      if (b.p) cozumle(b.p, v);
    } });
  }
  function sonra(p, b) { p.ele = true; if (p.durum === 'bekliyor') p.bekleyen.push(b); else sira(p, b); return b.p; }
  const soza = (v) => { if (v instanceof Soz) return v; const p = bosSoz(); cozumle(p, v); return p; };
  Object.defineProperty(Soz, 'name', { value: 'Promise' });
  const yontem = (o, l) => { for (const [k, f] of Object.entries(l)) Object.defineProperty(o, k, { value: f, writable: true, configurable: true, enumerable: false }); };
  yontem(Soz.prototype, {
    then(t, h) { return sonra(this, { tamam: t, hata: h, p: bosSoz() }); },
    catch(h) { return this.then(undefined, h); },
    finally(f) { return typeof f === 'function' ? this.then((v) => soza(f()).then(() => v), (e) => soza(f()).then(() => { throw e; })) : this.then(f, f); },
  });
  Object.defineProperty(Soz.prototype, Symbol.toStringTag, { value: 'Promise', configurable: true });
  const topla = (bas) => function (l) {
    const p = bosSoz();
    try {
      const d = [...l], out = []; let n = d.length;
      const s = { out, bitir: () => { if (!--n) s.son(); }, son: () => cozumle(p, out), p, n };
      if (!n && bas !== yaris) { if (bas === herhangi) reddet(p, new AggregateError([], 'All promises were rejected')); else s.son(); }
      d.forEach((x, i) => { const [t, h] = bas(s, i); soza(x).then(t, h); });
    } catch (e) { if (IC(e)) throw e; reddet(p, e); }
    return p;
  };
  const hepsi = (s, i) => [(v) => { s.out[i] = v; s.bitir(); }, (e) => reddet(s.p, e)];
  const yaris = (s) => [(v) => cozumle(s.p, v), (e) => reddet(s.p, e)];
  const yerlesen = (s, i) => [(value) => { s.out[i] = { status: 'fulfilled', value }; s.bitir(); }, (reason) => { s.out[i] = { status: 'rejected', reason }; s.bitir(); }];
  const herhangi = (s, i) => { s.son = () => reddet(s.p, new AggregateError(s.out, 'All promises were rejected')); return [(v) => cozumle(s.p, v), (e) => { s.out[i] = e; s.bitir(); }]; };
  yontem(Soz, {
    resolve: soza, reject(e) { const p = bosSoz(); reddet(p, e); return p; },
    all: topla(hepsi), race: topla(yaris), allSettled: topla(yerlesen), any: topla(herhangi),
    withResolvers() { const promise = bosSoz(); return { promise, resolve: (v) => cozumle(promise, v), reject: (e) => reddet(promise, e) }; },
  });
  function zamanla(ad, f, ms, args, tekrar) {
    if (typeof f !== 'function') throw new TypeError(`${ad} bir fonksiyon ister`);
    const t = { no: ++gorevNo, ad: `${ad}: ${f.name || 'ok fonksiyonu'}`, f, args, sure: Math.max(tekrar ? 1 : 0, Number(ms) || 0), tekrar };
    t.zaman = saat + t.sure; makro.push(t);
    return t.no;
  }
  const birak = (n) => { const i = makro.findIndex((t) => t.no === n); if (i >= 0) makro.splice(i, 1); };

  // ------------------------------------------------------------ hazır nesneler
  const konsolYaz = (tur) => (...a) => {
    let l = a;
    if (typeof a[0] === 'string' && /%[sdifoOc]/.test(a[0])) { const k = a.slice(1); l = [a[0].replace(/%([sdifoOc])/g, (m, h) => (!k.length ? m : h === 'c' ? (k.shift(), '') : h === 'd' || h === 'i' ? String(parseInt(k.shift(), 10)) : typeof k[0] === 'string' ? k.shift() : yaz(k.shift()))), ...k]; }
    const metin = l.map((x) => (typeof x === 'string' ? x : yaz(x, 3))).join(' ');
    konsol.push({ tur, metin: metin.length > 2000 ? metin.slice(0, 2000) + '…' : metin });
    if (konsol.length > enCokKonsol) { kesildi = `Konsola ${enCokKonsol} satırdan çok yazıldı, durduruldu.`; throw new Sinir(kesildi); }
  };
  const Tarih = class Date extends kok.Date { constructor(...a) { if (a.length) super(...a); else super(kok.Date.now() + saat + islem); } static now() { return kok.Date.now() + saat + islem; } };
  const DISARI = {
    Object, Array, String, Number, Boolean, Symbol, BigInt, Math, JSON, Map, Set, WeakMap, WeakSet, RegExp, Date: Tarih, ...HATALAR,
    parseInt, parseFloat, isNaN, isFinite, encodeURIComponent, decodeURIComponent, encodeURI, decodeURI, NaN, Infinity, undefined, Intl, Promise: Soz,
    Uint8Array, Int32Array, Float64Array, ArrayBuffer,
    console: { log: konsolYaz('log'), info: konsolYaz('log'), debug: konsolYaz('log'), dir: konsolYaz('log'), table: konsolYaz('log'), warn: konsolYaz('uyari'), error: konsolYaz('hata') },
    setTimeout: (f, ms, ...a) => zamanla('setTimeout', f, ms, a, false), setInterval: (f, ms, ...a) => zamanla('setInterval', f, ms, a, true),
    clearTimeout: birak, clearInterval: birak,
    queueMicrotask(f) { if (typeof f !== 'function') throw new TypeError('queueMicrotask bir fonksiyon ister'); mikro.push({ ad: `queueMicrotask: ${f.name || 'ok fonksiyonu'}`, f }); },
    structuredClone: (v) => kopyala(v),
  };
  function kopyala(v, m = new Map()) {
    if (typeof v === 'function' || typeof v === 'symbol') throw new Error(`${yaz(v)} could not be cloned.`);
    if (v === null || typeof v !== 'object') return v;
    if (m.has(v)) return m.get(v);
    if (v instanceof Date) return new Tarih(v.getTime());
    const o = Array.isArray(v) ? new Array(v.length) : v instanceof Map ? new Map() : v instanceof Set ? new Set() : {};
    m.set(v, o);
    if (v instanceof Map) { for (const [a, b] of v) o.set(kopyala(a, m), kopyala(b, m)); return o; }
    if (v instanceof Set) { for (const a of v) o.add(kopyala(a, m)); return o; }
    for (const a of Object.keys(v)) o[a] = kopyala(v[a], m);
    return o;
  }
  const YOK = { fetch: 'ağ isteği', document: 'sayfa', window: 'sayfa', require: 'Node modülü', process: 'Node', localStorage: 'tarayıcı deposu', alert: 'tarayıcı penceresi', prompt: 'tarayıcı penceresi', eval: 'eval', Function: 'Function', Proxy: 'Proxy', Reflect: 'Reflect', XMLHttpRequest: 'ağ isteği', globalThis: 'globalThis', WebAssembly: 'WebAssembly' };
  const KORUNAN = new Set(Object.values(DISARI).filter((x) => x && /object|function/.test(typeof x)).flatMap((x) => [x, x.prototype]).filter(Boolean));
  const evrensel = new Kapsam(null, true), genel = new Kapsam(evrensel, true);
  for (const [k, v] of Object.entries(DISARI)) evrensel.tanimla(k, 'const', v);
  genel.buKutu = { v: undefined };
  const uretecProto = Object.create(Object.getPrototypeOf(Object.getPrototypeOf([][Symbol.iterator]())));   // map, filter gibi yineleyici yardımcıları

  const denet = (v) => { if (typeof v === 'function' && YASAK.has(v)) throw new Desteksiz('Metinden kod üretme (Function, eval) bu görselleştiricide kapalı.'); return v; };
  const anahtar = (k) => (typeof k === 'symbol' ? k : String(k));
  function oku(o, k, n) {
    if (o === null || o === undefined) throw new TypeError(`Cannot read properties of ${o} (reading '${String(k)}')`);
    denet(o);
    return denet(o[k]);
  }
  function yazAlan(o, k, v) {
    if (o === null || o === undefined) throw new TypeError(`Cannot set properties of ${o} (setting '${String(k)}')`);
    if (KORUNAN.has(o) && (Object.hasOwn(o, k) || k === 'prepareStackTrace')) throw new Desteksiz(`Hazır '${String(k)}' özelliği değiştirilemez.`);
    if (typeof o === 'object' || typeof o === 'function') o[k] = v; else throw new TypeError(`Cannot create property '${String(k)}' on ${typeof o}`);
  }

  // ------------------------------------------------------------ fonksiyonlar
  function surdur(g, c, y, v) {
    if (yigin.length >= 160) throw new RangeError('Maximum call stack size exceeded');
    yigin.push(c);
    try { return g[y](v); } finally { yigin.pop(); }
  }
  function eszamansiz(g, c, p = bosSoz()) {
    const it = (y, v) => {
      let r;
      try { r = surdur(g, c, y, v); } catch (e) { if (IC(e)) throw e; reddet(p, e); return; }
      if (r.done) return cozumle(p, r.value);
      sonra(soza(r.value.v), { tamam: (x) => it('next', x), hata: (e) => it('throw', e), ad: `await devamı: ${c.ad}`, ic: false });
    };
    it('next');
    return p;
  }
  function uretecYap(g, c, proto) {
    const o = Object.create(proto || uretecProto);
    let bitti = false;
    const it = (y) => (v) => {
      if (bitti && y === 'next') return { value: undefined, done: true };
      let r;
      try { r = surdur(g, c, y, v); } catch (e) { bitti = true; throw e; }
      if (r.done) { bitti = true; return { value: r.value, done: true }; }
      if (r.value.t === 'await') throw new Desteksiz('Eşzamansız üreteç (async function*) desteklenmiyor.');
      return { value: r.value.v, done: false };
    };
    yontem(o, { next: it('next'), return: it('return'), throw: it('throw') });
    uretec.add(o);
    return o;
  }
  function* govde(f, m, buKutu, args, yeniHedef, k, c) {
    const n = m.node;
    k.d.set('arguments', { v: args, tur: 'gizli' });
    if (n.type === 'FunctionExpression' && n.id) k.d.set(n.id.name, { v: f, tur: 'gizli' });
    yield* parametreler(n.params, args, k);
    if (n.body.type !== 'BlockStatement') {
      kaydet(satirNo(n), `${c.ad} çağrıldı`);
      const v = yield* de(n.body, k);
      if (!m.async && !m.uretec) kaydet(satirNo(n.body), `${c.ad} ${goster(v)} döndürdü`);
      return v;
    }
    kaldir(n.body.body, k, true);
    kaydet(satirNo(n), `${c.ad} çağrıldı`);
    const r = yield* dizi(n.body.body, k);
    if (r && r.t === 'return') return r.v;
    if (!m.kurucu) kaydet(n.loc.end.line, `${c.ad} bitti`);
    return undefined;
  }
  function* parametreler(l, args, k) {
    for (let i = 0; i < l.length; i++) {
      const p = l[i];
      if (p.type === 'RestElement') yield* bagla(p.argument, args.slice(i), 'let', k);
      else yield* bagla(p, args[i], 'let', k);
    }
  }
  function cagir(f, buDeger, args, yeniHedef) {
    const m = meta.get(f), ok = m.node.type === 'ArrowFunctionExpression';
    const k = new Kapsam(m.kapsam, true);
    if (!ok) { k.buKutu = { v: buDeger }; k.ev = m.ev; k.yeniHedef = yeniHedef; }
    const c = { no: ++cerceveNo, ad: (f.name || 'ok fonksiyonu') + '()', kapsam: k, satir: satirNo(m.node) };
    const g = govde(f, m, k.buKutu, args, yeniHedef, k, c);
    c.g = g;
    if (m.uretec) { if (m.async) throw new Desteksiz('Eşzamansız üreteç (async function*) desteklenmiyor.'); return uretecYap(g, c, f.prototype); }
    if (m.async) return eszamansiz(g, c);
    const r = surdur(g, c, 'next');
    return m.kurucu ? { r: r.value, bu: k.buKutu.v } : r.value;
  }
  function islevYap(node, kapsam, ad, { ev = null, yontemMi = false } = {}) {
    const ok = node.type === 'ArrowFunctionExpression';
    let f;
    if (ok || yontemMi || node.async) f = ({ x(...a) { return cagir(f, this, a); } }).x;
    else f = function (...a) {
      if (!new.target) return cagir(f, this, a);
      if (node.generator) throw new TypeError(`${f.name} is not a constructor`);
      const o = Object.create(new.target.prototype), r = cagir(f, o, a, new.target);
      return r !== null && /object|function/.test(typeof r) ? r : o;
    };
    if (node.generator) Object.defineProperty(f, 'prototype', { value: Object.create(uretecProto), writable: true });
    const uz = node.params.findIndex((p) => p.type === 'AssignmentPattern' || p.type === 'RestElement');
    Object.defineProperty(f, 'name', { value: ad || node.id?.name || '', configurable: true });
    Object.defineProperty(f, 'length', { value: uz < 0 ? node.params.length : uz, configurable: true });
    Object.defineProperty(f, 'toString', { value: () => kod.slice(node.start, node.end), configurable: true });
    meta.set(f, { node, kapsam, async: node.async, uretec: node.generator, ev });
    return f;
  }

  // ------------------------------------------------------------ sınıflar
  function* sinifYap(n, kapsam, ad) {
    const k = new Kapsam(kapsam);
    if (n.id) k.tanimla(n.id.name, 'gizli', TDZ);
    k.ozel = new Map();
    const ust = n.superClass ? yield* de(n.superClass, k) : undefined;
    if (n.superClass && ust !== null && typeof ust !== 'function') throw new TypeError(`Class extends value ${yaz(ust)} is not a constructor or null`);
    const alanlar = [], ozelYontem = [];
    const kurucu = n.body.body.find((x) => x.type === 'MethodDefinition' && x.kind === 'constructor');
    const C = function (...a) {
      if (!new.target) throw new TypeError(`Class constructor ${C.name} cannot be invoked without 'new'`);
      const hedef = new.target;
      const kurAlan = (o) => {
        for (const [s, t] of ozelYontem) Object.defineProperty(o, s, { ...t, enumerable: false });
        for (const [anah, deger, ozel] of alanlar) {
          let v;
          if (deger) { const fk = new Kapsam(k, true); fk.buKutu = { v: o }; fk.ev = C.prototype; const g = de(deger, fk, typeof anah === 'string' ? anah : ''); v = g.next().value; }
          Object.defineProperty(o, anah, { value: v, writable: true, configurable: true, enumerable: !ozel });
        }
        return o;
      };
      if (!kurucu) return kurAlan(n.superClass ? Reflect.construct(Object.getPrototypeOf(C), a, hedef) : Object.create(hedef.prototype));
      const sahte = kurucuF;
      const m = meta.get(sahte);
      const kk = new Kapsam(k, true);
      kk.buKutu = { v: n.superClass ? TDZ : kurAlan(Object.create(hedef.prototype)), kurAlan, C, hedef };
      kk.ev = C.prototype; kk.yeniHedef = hedef;
      const c = { no: ++cerceveNo, ad: `new ${C.name}()`, kapsam: kk, satir: satirNo(kurucu) };
      const r = surdur(govde(sahte, m, kk.buKutu, a, hedef, kk, c), c, 'next').value;
      if (r !== null && typeof r === 'object') return r;
      if (kk.buKutu.v === TDZ) throw new ReferenceError("Must call super constructor in derived class before accessing 'this' or returning from derived constructor");
      return kk.buKutu.v;
    };
    Object.defineProperty(C, 'name', { value: ad || n.id?.name || '', configurable: true });
    Object.defineProperty(C, 'toString', { value: () => kod.slice(n.start, n.end) });
    if (n.superClass) { if (ust) Object.setPrototypeOf(C, ust); C.prototype = Object.create(ust ? ust.prototype : null); }
    Object.defineProperty(C.prototype, 'constructor', { value: C, enumerable: false, writable: true, configurable: true });
    Object.defineProperty(C, 'prototype', { writable: false });
    meta.set(C, { sinif: true, node: n });
    const kurucuF = kurucu && islevYap(kurucu.value, k, C.name, { yontemMi: true });
    if (kurucuF) meta.get(kurucuF).kurucu = true;
    if (n.id) k.d.get(n.id.name).v = C;
    for (const x of n.body.body) if (x.key?.type === 'PrivateIdentifier' && !k.ozel.has(x.key.name)) k.ozel.set(x.key.name, Symbol('#' + x.key.name));
    for (const x of n.body.body) {
      if (x === kurucu) continue;
      const sk = new Kapsam(k, true); sk.buKutu = { v: C }; sk.ev = C;
      if (x.type === 'StaticBlock') { kaldir(x.body, sk, true); yield* dizi(x.body, sk); continue; }
      const ozel = x.key.type === 'PrivateIdentifier';
      const anah = ozel ? k.ozel.get(x.key.name) : x.computed ? anahtar(yield* de(x.key, k)) : anahtar(x.key.name ?? x.key.value);
      const hedef = x.static ? C : C.prototype;
      if (x.type === 'PropertyDefinition') {
        if (x.static) Object.defineProperty(C, anah, { value: x.value ? yield* de(x.value, sk, String(x.key.name || '')) : undefined, writable: true, configurable: true, enumerable: !ozel });
        else alanlar.push([anah, x.value, ozel]);
        continue;
      }
      const f = islevYap(x.value, k, (ozel ? '#' : '') + String(x.key.name ?? x.key.value ?? ''), { ev: hedef, yontemMi: true });
      const once = ozel && !x.static ? ozelYontem.find((y) => y[0] === anah)?.[1] : Object.getOwnPropertyDescriptor(hedef, anah);
      const t = x.kind === 'get' ? { get: f, set: once?.set, configurable: true } : x.kind === 'set' ? { get: once?.get, set: f, configurable: true } : { value: f, writable: true, configurable: true };
      if (ozel && !x.static) { if (once) Object.assign(once, t); else ozelYontem.push([anah, t]); } else Object.defineProperty(hedef, anah, { ...t, enumerable: false });
    }
    return C;
  }
  function ozelSimge(ad, k) { for (let x = k; x; x = x.ust) if (x.ozel?.has(ad)) return x.ozel.get(ad); throw new SyntaxError(`Private field '#${ad}' must be declared in an enclosing class`); }
  function ozelOku(o, s) { if (o === null || o === undefined || !(s in Object(o))) throw new TypeError(`Cannot read private member ${s.description} from an object whose class did not declare it`); return o[s]; }

  // ------------------------------------------------------------ desenler ve hoisting
  function* bagla(p, v, tur, k) {
    switch (p.type) {
      case 'Identifier':
        if (tur === 'atama') return ata(p.name, v, k);
        if (tur === 'var') { const b = k.bul(p.name); b.v = v; return; }
        k.tanimla(p.name, tur, v); return;
      case 'MemberExpression': { const [o, a] = yield* uye(p, k); yazAlan(o, a, v); return; }
      case 'AssignmentPattern': yield* bagla(p.left, v === undefined ? yield* de(p.right, k, p.left.name) : v, tur, k); return;
      case 'ArrayPattern': {
        if (v === null || v === undefined || typeof v[Symbol.iterator] !== 'function') throw new TypeError(`${yaz(v)} is not iterable`);
        const it = v[Symbol.iterator](); let bit = false;
        for (const e of p.elements) {
          if (e && e.type === 'RestElement') { const l = []; while (!bit) { const r = it.next(); if (r.done) bit = true; else l.push(r.value); } yield* bagla(e.argument, l, tur, k); break; }
          let x; if (!bit) { const r = it.next(); if (r.done) bit = true; else x = r.value; }
          if (e) yield* bagla(e, x, tur, k);
        }
        if (!bit) it.return?.();
        return;
      }
      case 'ObjectPattern': {
        if (v === null || v === undefined) throw new TypeError(`Cannot destructure '${v}' as it is ${v}.`);
        const alinan = new Set();
        for (const e of p.properties) {
          if (e.type === 'RestElement') { const o = {}; for (const a of Reflect.ownKeys(Object(v))) if (!alinan.has(a) && Object.prototype.propertyIsEnumerable.call(v, a)) o[a] = v[a]; yield* bagla(e.argument, o, tur, k); continue; }
          const a = e.computed ? anahtar(yield* de(e.key, k)) : anahtar(e.key.name ?? e.key.value);
          alinan.add(a); yield* bagla(e.value, oku(v, a), tur, k);
        }
        return;
      }
      default: throw new Desteksiz(`Desteklenmeyen atama biçimi: ${p.type}`);
    }
  }
  function ata(ad, v, k) {
    const b = k.bul(ad);
    if (!b) throw new ReferenceError(`${ad} is not defined`);
    if (b.v === TDZ) throw new ReferenceError(`Cannot access '${ad}' before initialization`);
    if (b.tur === 'const') throw new TypeError('Assignment to constant variable.');
    b.v = v;
  }
  function adlar(p, out = []) {
    if (!p) return out;
    if (p.type === 'Identifier') out.push(p.name);
    else if (p.type === 'AssignmentPattern') adlar(p.left, out);
    else if (p.type === 'RestElement') adlar(p.argument, out);
    else if (p.type === 'ArrayPattern') p.elements.forEach((e) => adlar(e, out));
    else if (p.type === 'ObjectPattern') p.properties.forEach((e) => adlar(e.value || e, out));
    return out;
  }
  function varlar(n, out) {
    if (!n || typeof n !== 'object') return;
    if (Array.isArray(n)) return n.forEach((x) => varlar(x, out));
    if (/Function|Class/.test(n.type || '')) return;
    if (n.type === 'VariableDeclaration' && n.kind === 'var') n.declarations.forEach((d) => adlar(d.id, out));
    for (const a in n) if (a !== 'loc' && n[a] && typeof n[a] === 'object') varlar(n[a], out);
  }
  function kaldir(govdeler, k, islevMi) {
    if (islevMi) { const v = []; varlar(govdeler, v); v.forEach((ad) => { if (!k.d.has(ad)) k.tanimla(ad, 'var', undefined); }); }
    for (const s of govdeler) {
      if (s.type === 'VariableDeclaration' && s.kind !== 'var') s.declarations.forEach((d) => adlar(d.id).forEach((ad) => k.tanimla(ad, s.kind, TDZ)));
      if (s.type === 'ClassDeclaration') k.tanimla(s.id.name, 'let', TDZ);
    }
    for (const s of govdeler) if (s.type === 'FunctionDeclaration') k.tanimla(s.id.name, 'let', islevYap(s, k));
  }

  // ------------------------------------------------------------ deyimler
  function* dizi(l, k) { for (const s of l) { const r = yield* deyim(s, k); if (r) return r; } }
  function* kapsamda(k, f) { const c = yigin[yigin.length - 1], e = c.kapsam; c.kapsam = k; try { return yield* f(); } finally { c.kapsam = e; } }
  const dongu = (r, etiket) => (!r ? 0 : r.t === 'break' && (!r.e || etiket.includes(r.e)) ? 1 : r.t === 'continue' && (!r.e || etiket.includes(r.e)) ? 0 : 2);
  function* deyim(n, k, etiket = []) {
    const st = satirNo(n);
    const c = yigin[yigin.length - 1]; if (c) c.satir = st;
    switch (n.type) {
      case 'EmptyStatement': case 'FunctionDeclaration': return;
      case 'ExpressionStatement': yield* de(n.expression, k); if (!n.directive) kaydet(st, kes(n.expression)); return;
      case 'VariableDeclaration':
        for (const d of n.declarations) {
          if (!d.init && n.kind === 'var') continue;
          const v = d.init ? yield* de(d.init, k, d.id.name) : undefined;
          if (n.kind !== 'var') { for (const ad of adlar(d.id)) if (!k.d.has(ad)) k.tanimla(ad, n.kind, TDZ); }
          yield* bagla(d.id, v, n.kind, k);
          kaydet(satirNo(d), `${n.kind} ${kes(d)}`);
        }
        return;
      case 'ClassDeclaration': k.d.get(n.id.name).v = yield* sinifYap(n, k); kaydet(st, `${n.id.name} sınıfı tanımlandı`); return;
      case 'ReturnStatement': { const v = n.argument ? yield* de(n.argument, k) : undefined; kaydet(st, `${goster(v)} döndürülüyor`); return { t: 'return', v }; }
      case 'BlockStatement': { const b = new Kapsam(k); kaldir(n.body, b); return yield* kapsamda(b, () => dizi(n.body, b)); }
      case 'IfStatement': { const v = yield* de(n.test, k); kaydet(satirNo(n.test), `Koşul ${kes(n.test)}: ${v ? 'doğru' : 'yanlış'}`); return v ? yield* deyim(n.consequent, k) : n.alternate ? yield* deyim(n.alternate, k) : undefined; }
      case 'WhileStatement':
        for (;;) { const v = yield* de(n.test, k); kaydet(satirNo(n.test), `Koşul ${kes(n.test)}: ${v ? 'doğru' : 'yanlış, döngü bitti'}`); if (!v) return; const r = yield* deyim(n.body, k), s = dongu(r, etiket); if (s) return s === 1 ? undefined : r; }
      case 'DoWhileStatement':
        for (;;) { const r = yield* deyim(n.body, k), s = dongu(r, etiket); if (s) return s === 1 ? undefined : r; const v = yield* de(n.test, k); kaydet(satirNo(n.test), `Koşul ${kes(n.test)}: ${v ? 'doğru' : 'yanlış, döngü bitti'}`); if (!v) return; }
      case 'ForStatement': {
        let b = new Kapsam(k); const let_ = n.init?.type === 'VariableDeclaration' && n.init.kind === 'let';
        const cc = yigin[yigin.length - 1], eski = cc.kapsam;
        const kopya = () => { if (!let_) return; const y = new Kapsam(k); for (const [a, x] of b.d) y.d.set(a, { ...x }); b = y; cc.kapsam = b; };
        cc.kapsam = b;
        try {
          if (n.init) { if (n.init.type === 'VariableDeclaration') { kaldir([n.init], b); yield* deyim(n.init, b); } else yield* de(n.init, b); }
          kopya();
          for (;;) {
            if (n.test) { const v = yield* de(n.test, b); kaydet(satirNo(n.test), `Koşul ${kes(n.test)}: ${v ? 'doğru' : 'yanlış, döngü bitti'}`); if (!v) return; }
            const r = yield* deyim(n.body, b), s = dongu(r, etiket); if (s) return s === 1 ? undefined : r;
            kopya();
            if (n.update) { yield* de(n.update, b); kaydet(satirNo(n.update), kes(n.update)); } else if (!n.test) kaydet(st, 'Döngü başa döndü');
          }
        } finally { cc.kapsam = eski; }
      }
      case 'ForInStatement': case 'ForOfStatement': {
        const o = yield* de(n.right, k);
        let it, bit = false;
        if (n.type === 'ForInStatement') { const l = []; if (o !== null && o !== undefined) for (const a in Object(o)) l.push(a); it = l[Symbol.iterator](); }
        else { if (o === null || o === undefined || typeof o[Symbol.iterator] !== 'function') throw new TypeError(`${kes(n.right)} is not iterable`); it = o[Symbol.iterator](); }
        try {
          for (;;) {
            const r0 = it.next(); if (r0.done) { bit = true; kaydet(st, 'Sıradaki öğe yok, döngü bitti'); return; }
            const v = n.await ? yield { t: 'await', v: r0.value } : r0.value;
            const b = new Kapsam(k);
            const r = yield* kapsamda(b, function* () {
              if (n.left.type === 'VariableDeclaration') yield* bagla(n.left.declarations[0].id, v, n.left.kind, b); else yield* bagla(n.left, v, 'atama', k);
              kaydet(st, 'Sıradaki öğe alındı');
              return yield* deyim(n.body, b);
            });
            const s = dongu(r, etiket); if (s) return s === 1 ? undefined : r;
          }
        } catch (e) { bit = bit || IC(e); throw e; } finally { if (!bit) it.return?.(); }
      }
      case 'BreakStatement': kaydet(st, 'break'); return { t: 'break', e: n.label?.name };
      case 'ContinueStatement': kaydet(st, 'continue'); return { t: 'continue', e: n.label?.name };
      case 'LabeledStatement': { const r = yield* deyim(n.body, k, [...etiket, n.label.name]); return r?.t === 'break' && r.e === n.label.name ? undefined : r; }
      case 'ThrowStatement': { const v = yield* de(n.argument, k); kaydet(st, `Hata fırlatıldı: ${yaz(v)}`); throw v; }
      case 'TryStatement': {
        let r;
        try { r = yield* deyim(n.block, k); }
        catch (e) {
          if (IC(e) || !n.handler) throw e;
          const b = new Kapsam(k);
          r = yield* kapsamda(b, function* () { if (n.handler.param) yield* bagla(n.handler.param, e, 'let', b); kaydet(satirNo(n.handler), 'Hata yakalandı'); return yield* deyim(n.handler.body, b); });
        } finally { if (n.finalizer && !kesildi) { const f = yield* deyim(n.finalizer, k); if (f) return f; } }
        return r;
      }
      case 'SwitchStatement': {
        const v = yield* de(n.discriminant, k), b = new Kapsam(k); kaldir(n.cases.flatMap((x) => x.consequent), b);
        return yield* kapsamda(b, function* () {
          let i = -1;
          for (let j = 0; j < n.cases.length; j++) if (n.cases[j].test && (yield* de(n.cases[j].test, b)) === v) { i = j; break; }
          if (i < 0) i = n.cases.findIndex((x) => !x.test);
          kaydet(i < 0 ? st : satirNo(n.cases[i]), i < 0 ? 'Eşleşen case yok' : `${n.cases[i].test ? 'case ' + kes(n.cases[i].test) : 'default'} seçildi`);
          for (; i >= 0 && i < n.cases.length; i++) { const r = yield* dizi(n.cases[i].consequent, b); if (r) return r.t === 'break' && !r.e ? undefined : r; }
        });
      }
      default: throw new Desteksiz(`${st}. satır: '${n.type}' desteklenmiyor` + (/Import|Export/.test(n.type) ? ' (tek dosyalık örnek verin).' : '.'));
    }
  }

  // ------------------------------------------------------------ ifadeler
  const IKILI = {
    '+': (a, b) => a + b, '-': (a, b) => a - b, '*': (a, b) => a * b, '/': (a, b) => a / b, '%': (a, b) => a % b, '**': (a, b) => a ** b,
    '==': (a, b) => a == b, '!=': (a, b) => a != b, '===': (a, b) => a === b, '!==': (a, b) => a !== b, '<': (a, b) => a < b, '>': (a, b) => a > b, '<=': (a, b) => a <= b, '>=': (a, b) => a >= b,
    '&': (a, b) => a & b, '|': (a, b) => a | b, '^': (a, b) => a ^ b, '<<': (a, b) => a << b, '>>': (a, b) => a >> b, '>>>': (a, b) => a >>> b, in: (a, b) => a in b, instanceof: (a, b) => a instanceof b,
  };
  function* uye(n, k) {
    if (n.object.type === 'Super') { const ev = k.ara('ev'); return [Object.getPrototypeOf(ev), n.computed ? anahtar(yield* de(n.property, k)) : n.property.name, bu(k)]; }
    const o = yield* de(n.object, k);
    if (n.optional && (o === null || o === undefined)) return [KISA];
    if (n.property.type === 'PrivateIdentifier') { const s = ozelSimge(n.property.name, k); ozelOku(o, s); return [o, s, o]; }
    return [o, n.computed ? anahtar(yield* de(n.property, k)) : n.property.name, o];
  }
  const KISA = { kisa: true };
  const bu = (k) => { const b = k.ara('buKutu'); if (b && b.v === TDZ) throw new ReferenceError("Must call super constructor in derived class before accessing 'this' or returning from derived constructor"); return b ? b.v : undefined; };
  function* argumanlar(l, k) { const a = []; for (const x of l) if (x.type === 'SpreadElement') a.push(...(yield* de(x.argument, k))); else a.push(yield* de(x, k)); a.forEach(denet); return a; }
  const uyeOku = ([o, a, b], n) => (b !== o && b !== undefined ? denet(Reflect.get(o, a, b)) : oku(o, a, n));
  function* zincir(n, k) {
    if (n.type === 'MemberExpression') { if (n.object.type !== 'Super') { const o = yield* zincir(n.object, k); if (o === KISA) return KISA; if (n.optional && (o === null || o === undefined)) return KISA; if (n.property.type === 'PrivateIdentifier') return ozelOku(o, ozelSimge(n.property.name, k)); return oku(o, n.computed ? anahtar(yield* de(n.property, k)) : n.property.name, n); } return yield* de(n, k); }
    if (n.type === 'CallExpression') {
      let f, t;
      if (n.callee.type === 'MemberExpression' && n.callee.object.type !== 'Super') {
        t = yield* zincir(n.callee.object, k); if (t === KISA || (n.callee.optional && (t === null || t === undefined))) return KISA;
        f = n.callee.property.type === 'PrivateIdentifier' ? ozelOku(t, ozelSimge(n.callee.property.name, k)) : oku(t, n.callee.computed ? anahtar(yield* de(n.callee.property, k)) : n.callee.property.name, n);
      } else f = yield* zincir(n.callee, k);
      if (f === KISA || (n.optional && (f === null || f === undefined))) return KISA;
      return yaptir(f, t, yield* argumanlar(n.arguments, k), n);
    }
    return yield* de(n, k);
  }
  function yaptir(f, t, a, n) {
    if (typeof f !== 'function') throw new TypeError(`${kes(n.callee || n.tag)} is not a function`);
    denet(f); denet(t);
    const c = yigin[yigin.length - 1], st = c?.satir;
    if (c) c.satir = satirNo(n);
    const r = denet(Reflect.apply(f, t, a));
    if (c) c.satir = st;
    return r;
  }
  function* de(n, k, ad) {
    switch (n.type) {
      case 'Literal': return n.regex ? new RegExp(n.regex.pattern, n.regex.flags) : n.bigint ? BigInt(n.bigint) : n.value;
      case 'Identifier': {
        const b = k.bul(n.name);
        if (!b) { if (YOK[n.name]) throw new Desteksiz(`${satirNo(n)}. satır: '${n.name}' (${YOK[n.name]}) bu görselleştiricide yok. Bunun yerine setTimeout veya Promise ile benzet.`); throw new ReferenceError(`${n.name} is not defined`); }
        if (b.v === TDZ) throw new ReferenceError(`Cannot access '${n.name}' before initialization`);
        return denet(b.v);
      }
      case 'ThisExpression': return bu(k);
      case 'TemplateLiteral': { let s = ''; for (let i = 0; i < n.quasis.length; i++) { s += n.quasis[i].value.cooked; if (n.expressions[i]) s += `${yield* de(n.expressions[i], k)}`; } return s; }
      case 'TaggedTemplateExpression': { const f = yield* de(n.tag, k), h = n.quasi.quasis.map((q) => q.value.cooked); h.raw = n.quasi.quasis.map((q) => q.value.raw); return yaptir(f, undefined, [h, ...(yield* argumanlar(n.quasi.expressions, k))], n); }
      case 'ArrayExpression': { const l = []; for (const x of n.elements) { if (!x) l.length++; else if (x.type === 'SpreadElement') { const v = yield* de(x.argument, k); if (v === null || v === undefined || typeof v[Symbol.iterator] !== 'function') throw new TypeError(`${kes(x.argument)} is not iterable`); l.push(...v); } else l.push(yield* de(x, k)); } return l; }
      case 'ObjectExpression': {
        const o = {};
        for (const p of n.properties) {
          if (p.type === 'SpreadElement') { Object.assign(o, yield* de(p.argument, k)); continue; }
          const a = p.computed ? anahtar(yield* de(p.key, k)) : anahtar(p.key.name ?? p.key.value), adi = typeof a === 'symbol' ? a.description : a;
          if (p.kind !== 'init') { const f = islevYap(p.value, k, adi, { ev: o, yontemMi: true }); Object.defineProperty(o, a, { [p.kind]: f, enumerable: true, configurable: true }); continue; }
          if (!p.computed && !p.shorthand && a === '__proto__') { const v = yield* de(p.value, k); if (v === null || typeof v === 'object') Object.setPrototypeOf(o, v); continue; }
          Object.defineProperty(o, a, { value: p.method ? islevYap(p.value, k, adi, { ev: o, yontemMi: true }) : yield* de(p.value, k, adi), enumerable: true, configurable: true, writable: true });
        }
        return o;
      }
      case 'FunctionExpression': case 'ArrowFunctionExpression': return islevYap(n, k, n.id?.name || ad);
      case 'ClassExpression': return yield* sinifYap(n, k, n.id?.name || ad);
      case 'UnaryExpression': {
        if (n.operator === 'typeof' && n.argument.type === 'Identifier' && !k.bul(n.argument.name)) return 'undefined';
        if (n.operator === 'delete') { if (n.argument.type !== 'MemberExpression') return true; const [o, a] = yield* uye(n.argument, k); if (KORUNAN.has(o)) throw new Desteksiz('Hazır nesneler değiştirilemez.'); return delete o[a]; }
        const v = yield* de(n.argument, k);
        return { '-': () => -v, '+': () => +v, '!': () => !v, '~': () => ~v, typeof: () => typeof v, void: () => undefined }[n.operator]();
      }
      case 'BinaryExpression': {
        if (n.left.type === 'PrivateIdentifier') return ozelSimge(n.left.name, k) in (yield* de(n.right, k));
        const a = yield* de(n.left, k), b = yield* de(n.right, k);
        if (n.operator === '**' && typeof a === 'bigint' && b > 10000n) throw new RangeError('Üs çok büyük');
        return IKILI[n.operator](a, b);
      }
      case 'LogicalExpression': { const a = yield* de(n.left, k); return (n.operator === '&&' ? a : n.operator === '||' ? !a : a === null || a === undefined) ? yield* de(n.right, k) : a; }
      case 'ConditionalExpression': return (yield* de(n.test, k)) ? yield* de(n.consequent, k) : yield* de(n.alternate, k);
      case 'SequenceExpression': { let v; for (const x of n.expressions) v = yield* de(x, k); return v; }
      case 'AssignmentExpression': {
        if (n.operator === '=') {
          if (n.left.type === 'MemberExpression') { const [o, a] = yield* uye(n.left, k), v = yield* de(n.right, k); yazAlan(o, a, v); return v; }
          const v = yield* de(n.right, k, n.left.name); yield* bagla(n.left, v, 'atama', k); return v;
        }
        const h = n.left.type === 'MemberExpression' ? yield* uye(n.left, k) : null, e = h ? uyeOku(h, n.left) : yield* de(n.left, k), op = n.operator.slice(0, -1);
        if ((op === '&&' && !e) || (op === '||' && e) || (op === '??' && e !== null && e !== undefined)) return e;
        const s = yield* de(n.right, k), v = IKILI[op] ? IKILI[op](e, s) : s;
        if (h) yazAlan(h[0], h[1], v); else ata(n.left.name, v, k);
        return v;
      }
      case 'UpdateExpression': {
        const h = n.argument.type === 'MemberExpression' ? yield* uye(n.argument, k) : null, ham = h ? uyeOku(h, n.argument) : yield* de(n.argument, k);
        const e = typeof ham === 'bigint' ? ham : Number(ham), v = typeof e === 'bigint' ? (n.operator === '++' ? e + 1n : e - 1n) : n.operator === '++' ? e + 1 : e - 1;
        if (h) yazAlan(h[0], h[1], v); else ata(n.argument.name, v, k);
        return n.prefix ? v : e;
      }
      case 'MemberExpression': { const h = yield* uye(n, k); return uyeOku(h, n); }
      case 'ChainExpression': { const v = yield* zincir(n.expression, k); return v === KISA ? undefined : v; }
      case 'CallExpression': {
        if (n.callee.type === 'Super') {
          const b = k.ara('buKutu');
          if (!b.C) throw new SyntaxError("'super' keyword unexpected here");
          const a = yield* argumanlar(n.arguments, k);
          const o = Reflect.construct(Object.getPrototypeOf(b.C), a, b.hedef);
          if (b.v !== TDZ) throw new ReferenceError('Super constructor may only be called once');
          b.v = b.kurAlan(o); return o;
        }
        if (n.callee.type === 'MemberExpression') { const h = yield* uye(n.callee, k), f = uyeOku(h, n.callee); return yaptir(f, h[2], yield* argumanlar(n.arguments, k), n); }
        const f = yield* de(n.callee, k);
        return yaptir(f, undefined, yield* argumanlar(n.arguments, k), n);
      }
      case 'NewExpression': { const f = yield* de(n.callee, k), a = yield* argumanlar(n.arguments, k); let o; try { if (typeof f !== 'function') throw 0; Reflect.construct(Object, [], f); } catch { throw new TypeError(`${kes(n.callee)} is not a constructor`); } o = Reflect.construct(f, a); return o; }
      case 'AwaitExpression': { const v = yield* de(n.argument, k); kaydet(satirNo(n), `await: ${yigin[yigin.length - 1].ad} burada bekliyor`); const r = yield { t: 'await', v }; kaydet(satirNo(n), `${yigin[yigin.length - 1].ad} kaldığı yerden sürüyor, gelen değer ${goster(r)}`); return r; }
      case 'YieldExpression': {
        if (n.delegate) { const it = (yield* de(n.argument, k))[Symbol.iterator](); let r = it.next(); while (!r.done) r = it.next(yield { t: 'yield', v: r.value }); return r.value; }
        const v = n.argument ? yield* de(n.argument, k) : undefined; kaydet(satirNo(n), `yield ${goster(v)}`); return yield { t: 'yield', v };
      }
      case 'ParenthesizedExpression': return yield* de(n.expression, k);
      case 'MetaProperty': if (n.meta.name === 'new') { for (let x = k; x; x = x.ust) if (x.buKutu) return x.yeniHedef; return undefined; }
      // eslint-disable-next-line no-fallthrough
      default: throw new Desteksiz(`${satirNo(n)}. satır: '${n.type}' desteklenmiyor.`);
    }
  }

  // ------------------------------------------------------------ yürütme
  let hata = null;
  const hataYaz = (e, on) => { const m = `${on}: ${yaz(e, 2)}`; konsol.push({ tur: 'hata', metin: m }); if (!hata) hata = { metin: yaz(e, 2), satir: oncekiDurum?.yigin.at(-1)?.satir || 0 }; kaydet(0, m, true); };
  const sozReddi = () => { for (const p of reddedilen.splice(0)) if (!p.ele) hataYaz(p.deger, 'Yakalanmamış Promise hatası'); };
  const mikroBitir = () => { while (mikro.length) { const m = mikro.shift(); if (!m.sessiz) kaydet(0, `Mikro görev çalışıyor: ${m.ad}`, true); try { m.f(); } catch (e) { if (IC(e)) throw e; hataYaz(e, 'Yakalanmamış hata'); } } sozReddi(); };
  try {
    let agac;
    try { agac = acorn.parse(kod, { ecmaVersion: 'latest', locations: true, sourceType: 'script', allowAwaitOutsideFunction: true }); }
    catch (e) { return { dil: 'javascript', kod, adimlar: [], konsol: [], kesildi: '', hata: { metin: 'Yazım hatası: ' + e.message, satir: e.loc?.line || 0 } }; }
    const c = { no: ++cerceveNo, ad: 'Ana program', kapsam: genel, satir: 1 };
    const ana = (function* () { kaldir(agac.body, genel, true); kaydet(0, 'Program başlıyor; fonksiyon bildirimleri belleğe alındı', true); yield* dizi(agac.body, genel); })();
    const p = eszamansiz(ana, c); p.ele = true;
    let bildirildi = false;
    const anaHata = () => { if (!bildirildi && p.durum === 'reddedildi') { bildirildi = true; hataYaz(p.deger, 'Yakalanmamış hata'); } };
    anaHata();
    mikroBitir(); anaHata();
    while (makro.length) {
      makro.sort((a, b) => a.zaman - b.zaman || a.no - b.no);
      const t = makro.shift();
      saat = Math.max(saat, t.zaman);
      if (t.tekrar) makro.push({ ...t, zaman: saat + t.sure });
      kaydet(0, `Zamanlayıcı görevi çalışıyor (${saat} ms): ${t.ad}`, true);
      try { t.f(...t.args); } catch (e) { if (IC(e)) throw e; hataYaz(e, 'Yakalanmamış hata'); }
      mikroBitir(); anaHata();
    }
    kaydet(0, 'Program bitti', true);
  } catch (e) {
    if (e instanceof Desteksiz) hata = { metin: e.message, satir: yigin.at(-1)?.satir || oncekiDurum?.yigin.at(-1)?.satir || 0, desteksiz: true };
    else if (!(e instanceof Sinir)) { if (e instanceof RangeError) hata = { metin: String(e.message), satir: 0 }; else throw e; }
  }
  return { dil: 'javascript', kod, adimlar, konsol, kesildi, hata };
}

kok.Yorumlayici = { yorumla };
if (typeof module !== 'undefined' && module.exports) module.exports = kok.Yorumlayici;
})(typeof globalThis !== 'undefined' ? globalThis : this);
