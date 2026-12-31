'use strict';
// Belge koleksiyonları (RAG). Motor ayarlardan seçilir: kapali | basit | raganything.
const fs = require('fs');
const path = require('path');
const { calistir, ortamOnar, WIN } = require('./python');
const { yeniMi } = require('./site');

const PAKETLER = ['raganything', 'six']; // six: MinerU kullanıyor ama bağımlılık olarak yazmıyor

class Rag {
  constructor({ ayarlar, python, klasor, ortam, gomulu = '' }) {
    Object.assign(this, { ayarlar, python, klasor, ortam, gomulu });
    fs.mkdirSync(klasor, { recursive: true });
    this.sira = Promise.resolve();
  }

  get motor() { return this.ayarlar.v.rag.motor; }
  ortamPython() { return path.join(this.ortam, WIN ? 'Scripts/python.exe' : 'bin/python'); }

  /** Uygulamayla gelen kopya ile sonradan güncellenen ortamdan sürümü yeni olan. */
  secili() {
    const bak = (python, kitaplik) => { try { return { python: fs.existsSync(python) ? python : '', surum: /^raganything-(.+)\.dist-info$/.exec(fs.readdirSync(kitaplik).find((x) => /^raganything-.+\.dist-info$/.test(x)))[1] }; } catch { return { python: '', surum: '' }; } };
    const lib = path.join(this.ortam, 'lib'), py = !WIN && fs.existsSync(lib) ? fs.readdirSync(lib).find((x) => /^python3/.test(x)) || '' : '';
    const g = this.gomulu ? (WIN ? bak(path.join(this.gomulu, 'python.exe'), path.join(this.gomulu, 'Lib/site-packages')) : bak(path.join(this.gomulu, 'bin/python3'), path.join(this.gomulu, 'lib/python3.13/site-packages'))) : { python: '', surum: '' };
    const o = bak(fs.existsSync(this.ortam) && ortamOnar(this.ortam, this.python.yol()) ? this.ortamPython() : '', WIN ? path.join(this.ortam, 'Lib/site-packages') : path.join(lib, py, 'site-packages'));
    return o.python && (!g.python || yeniMi(o.surum, g.surum)) ? o : g.python ? { ...g, gomulu: true } : { python: '', surum: '' };
  }

  async istek(eylem, ek = {}, secenek = {}) {
    const r = this.ayarlar.v.rag;
    const anything = r.motor === 'raganything' && ['ekle', 'sorgu'].includes(eylem);
    if (anything && !this.surum()) throw new Error('RAG-Anything seçili ama kurulu değil. Ayarlar > Belgeler bölümünden kurun veya basit aramayı seçin.');
    if ((anything || eylem === 'gomme_test') && !this.ayarlar.gidebilir(r.gommeSaglayici || this.ayarlar.v.saglayici, r.gommeModel)) throw new Error(`Yerel model seçiliyken belgeleriniz internetteki ${this.ayarlar.saglayici(r.gommeSaglayici).ad} gömme modeline gönderilmez. Ayarlar > Belgeler bölümünden Ollama'daki bir gömme modelini veya basit aramayı seçin.`);
    const g = await this.ayarlar.baglanti(r.gommeSaglayici || undefined);
    const is = async () => {
      const y = await this.python.betik('evren_rag.py', {
        eylem, kok: this.klasor, motor: r.motor, ayristirici: r.ayristirici, llm: await this.ayarlar.skillBaglanti(),
        gomme: { base_url: g.base_url, api_key: g.api_key, model: r.gommeModel, boyut: r.gommeBoyut }, ...ek,
      }, { python: anything ? this.secili().python : undefined, sure: 3600000, ...secenek });
      if (!y.ok) throw new Error(y.hata);
      return y;
    };
    // Aynı depoya iki süreç birden yazmasın.
    const sonuc = this.sira.then(is, is);
    this.sira = sonuc.catch(() => {});
    return sonuc;
  }

  /** Kurulu RAG-Anything sürümü; kurulu değilse boş metin. */
  surum() { return this.secili().surum; }

  async sonSurum() {
    try { return (await (await fetch('https://pypi.org/pypi/raganything/json', { signal: AbortSignal.timeout(8000) })).json()).info.version; } catch { return ''; }
  }

  async kur({ cikti, sinyal }) {
    if (!ortamOnar(this.ortam, this.python.yol())) {
      const r = await calistir(this.python.yol(), ['-I', '-m', 'venv', '--clear', this.ortam], { cikti, sinyal, sure: 300000 });
      if (r.kod !== 0) throw new Error('Sanal ortam oluşturulamadı: ' + (r.err || r.out).trim().slice(-300));
    }
    const r = await calistir(this.ortamPython(), ['-I', '-m', 'pip', 'install', '--disable-pip-version-check', '--no-input', '--upgrade', ...PAKETLER],
      { cikti, sinyal, sure: 7200000 });
    if (r.neden === 'iptal') throw new Error('Kurulum durduruldu.');
    if (r.kod !== 0) throw new Error('RAG-Anything kurulamadı: ' + r.err.trim().split('\n').slice(-3).join(' '));
    return this.surum();
  }
}

module.exports = { Rag };
