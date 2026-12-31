'use strict';
// Açık projenin neye ihtiyaç duyduğunu dosyalarına bakarak bulur: eklenti, program, modül.
const fs = require('fs');
const path = require('path');
const { calistir, WIN } = require('./python');

const ATLA = new Set(['.git', 'node_modules', '__pycache__', '.venv', 'venv', 'dist', 'build', 'target', '.evren', 'ciktilar']);
// Eklenti kimlikleri Open VSX'teki adlardır.
const DILLER = [
  { ad: 'Python', uz: ['.py'], eklenti: [['ms-python.python', 'Python: tamamlama, çalıştırma, hata ayıklama']] },
  { ad: 'Jupyter defteri', uz: ['.ipynb'], eklenti: [['ms-toolsai.jupyter', 'Jupyter: .ipynb dosyalarını açıp çalıştırır']] },
  { ad: 'R', uz: ['.r', '.rmd'], eklenti: [['REditorSupport.r', 'R dili desteği']], program: ['Rscript', 'R', 'https://cran.r-project.org/', 'RProject.R'] },
  { ad: 'JavaScript / TypeScript', uz: ['.js', '.ts', '.jsx', '.tsx', '.mjs'], eklenti: [['dbaeumer.vscode-eslint', 'ESLint: hataları yazarken gösterir']], program: ['node', 'Node.js', 'https://nodejs.org/', 'OpenJS.NodeJS.LTS'] },
  { ad: 'Vue', uz: ['.vue'], eklenti: [['Vue.volar', 'Vue desteği']] },
  { ad: 'Java', uz: ['.java'], eklenti: [['redhat.java', 'Java dili desteği'], ['vscjava.vscode-java-debug', 'Java hata ayıklama']], program: ['java', 'Java JDK', 'https://adoptium.net/', 'EclipseAdoptium.Temurin.21.JDK'] },
  { ad: 'C#', uz: ['.cs', '.csproj'], eklenti: [['muhammad-sammy.csharp', 'C# desteği']], program: ['dotnet', '.NET SDK', 'https://dotnet.microsoft.com/download', 'Microsoft.DotNet.SDK.8'] },
  { ad: 'C / C++', uz: ['.c', '.cpp', '.cc', '.h', '.hpp'], eklenti: [['llvm-vs-code-extensions.vscode-clangd', 'clangd: C/C++ tamamlama ve hata denetimi']], program: [WIN ? 'gcc' : 'cc', 'C/C++ derleyicisi', WIN ? 'https://www.msys2.org/' : process.platform === 'darwin' ? 'https://developer.apple.com/xcode/resources/' : 'https://packages.ubuntu.com/build-essential', 'MSYS2.MSYS2'] },
  { ad: 'Go', uz: ['.go'], eklenti: [['golang.Go', 'Go desteği']], program: ['go', 'Go', 'https://go.dev/dl/', 'GoLang.Go'] },
  { ad: 'Rust', uz: ['.rs'], eklenti: [['rust-lang.rust-analyzer', 'Rust desteği']], program: ['cargo', 'Rust', 'https://rustup.rs/', 'Rustlang.Rustup'] },
  { ad: 'PHP', uz: ['.php'], eklenti: [['bmewburn.vscode-intelephense-client', 'PHP desteği']], program: ['php', 'PHP', 'https://www.php.net/downloads', ''] },
  { ad: 'Dart / Flutter', uz: ['.dart'], eklenti: [['Dart-Code.dart-code', 'Dart desteği'], ['Dart-Code.flutter', 'Flutter desteği']], program: ['flutter', 'Flutter', 'https://docs.flutter.dev/get-started', ''] },
  { ad: 'LaTeX', uz: ['.tex'], eklenti: [['James-Yu.latex-workshop', 'LaTeX: derleme ve önizleme']], program: ['latexmk', 'LaTeX dağıtımı', 'https://miktex.org/download', 'MiKTeX.MiKTeX'] },
  { ad: 'YAML', uz: ['.yaml', '.yml'], eklenti: [['redhat.vscode-yaml', 'YAML denetimi']] },
];

function tara(kok) {
  const l = [], sira = [[kok, 0]];
  while (sira.length && l.length < 5000) {
    const [d, k] = sira.shift();
    let g; try { g = fs.readdirSync(d, { withFileTypes: true }); } catch { continue; }
    for (const e of g) {
      if (e.isDirectory()) { if (k < 5 && !ATLA.has(e.name)) sira.push([path.join(d, e.name), k + 1]); } else l.push(path.join(d, e.name));
    }
  }
  return l;
}

async function varMi(komut) {
  const r = await calistir(WIN ? 'where' : 'which', [komut], { sure: 8000 });
  return r.kod === 0;
}

const KOD = new Set(DILLER.filter((d) => !['LaTeX', 'YAML', 'Jupyter defteri', 'R'].includes(d.ad)).flatMap((d) => d.uz).concat('.rb', '.kt', '.swift', '.scala', '.lua', '.sql'));
/** Klasör bir yazılım projesi mi: birkaç betikten fazlası varsa evet. */
const kodProjesi = (kok, enAz = 8) => tara(kok).filter((f) => KOD.has(path.extname(f).toLowerCase()) && !/\.min\.m?js$/i.test(f)).length >= enAz;

/** @returns {{klasor, diller, ogeler:[{tur, ad, neden, tamam, kimlik?, komut?, adres?, tarif?}]}} */
async function projeIncele({ kok, python, eklentiVar }) {
  const dosyalar = tara(kok), say = {};
  for (const f of dosyalar) { const u = path.extname(f).toLowerCase(); say[u] = (say[u] || 0) + 1; }
  const ogeler = [], diller = [];
  for (const d of DILLER) {
    const n = d.uz.reduce((t, u) => t + (say[u] || 0), 0);
    if (!n) continue;
    diller.push(`${d.ad} (${n} dosya)`);
    for (const [kimlik, ad] of d.eklenti) ogeler.push({ tur: 'eklenti', kimlik, ad, neden: `${n} ${d.ad} dosyası var`, tamam: eklentiVar(kimlik) });
    if (d.program) {
      const [komut, ad, adres, winget] = d.program, tamam = await varMi(komut);
      ogeler.push({ tur: 'program', ad, neden: `${d.ad} dosyalarını çalıştırmak için`, tamam, adres, komut: WIN && winget && !tamam ? `winget install -e --id ${winget}` : '', tarif: tamam ? '' : 'Kurduktan sonra NogAi Studio\'yu kapatıp açın.' });
    }
  }
  for (const f of dosyalar.filter((x) => path.basename(x) === 'package.json').slice(0, 10)) {
    let j; try { j = JSON.parse(fs.readFileSync(f, 'utf8')); } catch { continue; }
    const l = Object.keys({ ...j.dependencies, ...j.devDependencies }), k = path.dirname(f), g = path.relative(kok, k);
    const eksik = l.filter((x) => !fs.existsSync(path.join(k, 'node_modules', x)) && !fs.existsSync(path.join(kok, 'node_modules', x)));
    if (l.length) ogeler.push({ tur: 'modul', ad: eksik.length ? `npm: ${eksik.slice(0, 8).join(', ')}${eksik.length > 8 ? ` ve ${eksik.length - 8} tane daha` : ''}` : `npm: ${l.length} modül`, neden: path.join(g, 'package.json'), tamam: !eksik.length, komut: eksik.length ? `${g ? `cd "${g}" && ` : ''}npm install` : '' });
  }
  const py = dosyalar.filter((f) => /\.(py|ipynb)$/i.test(f)).slice(0, 500), gerek = dosyalar.filter((f) => /^requirements[\w.-]*\.txt$/i.test(path.basename(f)) && path.dirname(f) === kok);
  if (py.length || gerek.length) {
    const venv = path.join(kok, '.venv', WIN ? 'Scripts/python.exe' : 'bin/python'), ortam = fs.existsSync(venv);
    const r = await python.betik('evren_proje.py', { kok, dosyalar: py, gerek, python: ortam ? venv : '' }, { sure: 60000 });
    const pip = `${WIN ? '.venv\\Scripts\\python' : '.venv/bin/python'} -m pip install `;
    ogeler.push({
      tur: 'modul', ad: r.eksik.length ? `Python: ${r.eksik.join(', ')}` : r.hepsi.length ? `Python: ${r.hepsi.join(', ')}` : 'Python: ek modül gerekmiyor', neden: gerek.length ? 'requirements.txt ve import satırları' : 'import satırları', tamam: !r.eksik.length,
      komut: r.eksik.length ? (ortam ? '' : 'python -m venv .venv && ') + pip + (gerek.length ? `-r ${path.basename(gerek[0])}` : r.eksik.join(' ')) : '',
      tarif: r.eksik.length ? 'Modüller projenin içindeki .venv klasörüne kurulur, bilgisayardaki başka projeleri etkilemez.' : '',
    });
  }
  return { klasor: path.basename(kok), diller, ogeler: ogeler.sort((a, b) => a.tamam - b.tamam) };
}

async function eklentiAra(sorgu, sinyal) {
  const y = await fetch(`https://open-vsx.org/api/-/search?size=12&query=${encodeURIComponent(sorgu)}`, { signal: sinyal || AbortSignal.timeout(20000) }).catch((e) => { if (sinyal?.aborted) throw e; throw new Error('Eklenti kataloğuna ulaşılamadı. İnternet bağlantınızı denetleyin.'); });
  if (!y.ok) throw new Error(`Eklenti kataloğu yanıt vermedi (${y.status}).`);
  return ((await y.json()).extensions || []).map((e) => ({ kimlik: `${e.namespace}.${e.name}`, ad: e.displayName || e.name, aciklama: e.description || '', indirme: e.downloadCount || 0 }));
}

/** Uygulamanın kendi önerdiği eklentiler; Turbo'da sorulmadan kurulabilir. */
const TANINAN = new Set(DILLER.flatMap((d) => (d.eklenti || []).map(([k]) => k.toLowerCase())));

module.exports = { TANINAN, projeIncele, eklentiAra, kodProjesi };
