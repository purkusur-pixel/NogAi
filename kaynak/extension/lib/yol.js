'use strict';
// Bir dosyanın açık klasörün içinde olup olmadığı.
const fs = require('fs');
const path = require('path');

/** Yolun diskteki asıl hali; henüz olmayan dosyada var olan en yakın üst klasörden kurulur. */
function gercek(yol, P = path, asil = fs.realpathSync.native) {
  for (let v = yol; ; v = P.dirname(v)) {
    try { return P.join(asil(v), P.relative(v, yol)); } catch { if (P.dirname(v) === v) return yol; }
  }
}

/**
 * Köklerden birinin içindeyse yolu, değilse null döndürür.
 * Windows'ta aynı dosya iki türlü yazılabilir: VS Code "c:\", Python "C:\" verir; eşlenmiş sürücü ve
 * klasör bağlantısı da başka görünür. Bu yüzden önce yazıma, uymazsa iki tarafın diskteki asıl yerine bakılır.
 */
function icindeki(kokler, yol, P = path, asil) {
  const norm = (x) => (P.sep === '\\' ? x.toLowerCase() : x);
  const ic = (k, t) => norm(t) === norm(k) || norm(t).startsWith(norm(k).replace(/[\\/]$/, '') + P.sep);
  const t = P.resolve(yol), l = kokler.map((k) => P.resolve(k));
  if (l.some((k) => ic(k, t))) return t;
  const g = gercek(t, P, asil);
  for (const k of l) { const gk = gercek(k, P, asil); if (ic(gk, g)) return P.join(k, P.relative(gk, g)); }
  return null;
}

module.exports = { icindeki };
