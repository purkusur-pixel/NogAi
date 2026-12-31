'use strict';
// Node veya NogAi Studio'nun içindeki Electron ile çalışır. stdin'den JSON alır, stdout'a JSON yazar.
const fs = require('fs'), path = require('path'), vm = require('vm');
const ist = JSON.parse(fs.readFileSync(0, 'utf8')), kut = (ad) => fs.readFileSync(path.join(__dirname, '..', 'kutuphane', ad), 'utf8');
function bitir(y) { let b = Buffer.from(JSON.stringify(y)), i = 0; while (i < b.length) { try { i += fs.writeSync(1, b, i); } catch (e) { if (e.code !== 'EAGAIN') throw e; } } process.exit(0); }
(async () => {
  if (ist.is === 'adimla') {
    // Ayrı bağlam: metinden kod üretme kapalı, Node nesnelerinin hiçbiri verilmez.
    const c = vm.createContext(Object.create(null), { codeGeneration: { strings: false, wasm: false } });
    vm.runInContext(kut('acorn.js'), c); vm.runInContext(fs.readFileSync(path.join(__dirname, 'yorumlayici.js'), 'utf8'), c);
    const s = vm.runInContext(`JSON.stringify(Yorumlayici.yorumla(${JSON.stringify(String(ist.kod))}, { acorn, enCokAdim: ${Number(ist.enCokAdim) || 1000} }))`, c);
    return bitir(JSON.parse(s));
  }
  if (ist.is === 'dot') {
    globalThis.location ??= { href: 'file:///' }; // Viz.js bunu bulamazsa require arıyor
    vm.runInThisContext(kut('viz-global.js'));
    const v = await globalThis.Viz.instance(), r = v.render(String(ist.dot), { format: 'svg', engine: ist.motor || 'dot' });
    return bitir({ ok: r.status === 'success', svg: r.output || '', hata: r.errors.map((e) => e.message).join('; ') });
  }
  if (ist.is === 'denetle') { try { new vm.Script(`(async () => {${ist.kod}\n})`, { filename: 'gorsel.js' }); return bitir({ ok: true }); } catch (e) { const m = /gorsel\.js:(\d+)/.exec(e.stack || ''); return bitir({ ok: false, hata: e.message + (m ? ` (${m[1]}. satır)` : '') }); } }
  throw new Error('bilinmeyen iş');
})().catch((e) => bitir({ ok: false, hata: String(e.message || e) }));
