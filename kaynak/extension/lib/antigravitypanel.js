'use strict';
// Antigravity (MCP) bağlantısının uygulama tarafı: onay penceresi, Antigravity eklenti kurulumu ve ayar sayfası.
const vscode = require('vscode');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { AntigravityKontrol, ARAC_SEMALARI } = require('./antigravity');

function kur(o) {
  const { panel } = o;
  let saat = null;
  const ag = new AntigravityKontrol(o, {
    vscode,
    dosya: path.join(o.depo, 'antigravity-mcp.json'),
    oturumDosya: path.join(o.depo, 'antigravity-oturumlar.json'),
    degisti: () => {
      saat ??= setTimeout(() => {
        saat = null;
        panel.p?.webview.postMessage({ t: 'antigravity', d: durum(o) });
      }, 250);
    },
    sor: async (istek) => {
      const ayrinti = String(istek.ayrinti || '').slice(0, 1800);
      const s = await vscode.window.showWarningMessage(
        `Antigravity: ${istek.baslik || 'İşlem onayı'}`,
        { modal: true, detail: `Antigravity MCP istiyor · Klasör: ${o.kok()}\n\n${ayrinti}` },
        'İzin ver',
        'Otonom kipe geç (bir daha sorma)'
      );
      if (s === 'Otonom kipe geç (bir daha sorma)') {
        ag.ayarYaz({ onayKipi: 'otomatik' });
        return { izin: true, hep: true };
      }
      return { izin: s === 'İzin ver', hep: false };
    },
  });
  return ag;
}

function sunucuBetikYolu(o) {
  return path.join(o.context.extensionPath, 'antigravity', 'index.js');
}

function mcpAyarMetni(o, sunucuYolu = sunucuBetikYolu(o)) {
  return JSON.stringify({
    mcpServers: {
      'nogai-kontrol': {
        command: process.execPath,
        args: [sunucuYolu],
        env: {
          ELECTRON_RUN_AS_NODE: '1',
          NOGAI_DEPO: o.depo,
          NOGAI_BAGLANTI: o.antigravity?.dosya || path.join(o.depo, 'antigravity-mcp.json'),
        },
      },
    },
  }, null, 2);
}

function durum(o) {
  const ag = o.antigravity;
  const bilgi = ag?.baglantiBilgisi?.();
  return {
    acik: !!ag?.acik,
    port: bilgi?.port || 0,
    son: ag?.son || 0,
    klasor: o.kok(),
    depo: o.depo,
    dosya: ag?.dosya || path.join(o.depo, 'antigravity-mcp.json'),
    sunucuBetik: sunucuBetikYolu(o),
    ayar: ag?.ayar || { acik: true, onayKipi: 'otomatik', kodCalistir: true },
    aracSayisi: ARAC_SEMALARI.length,
    mcpJson: mcpAyarMetni(o),
    gunluk: (ag?.gunluk || []).slice(0, 20),
  };
}

/** Antigravity global plugin klasörüne (~/.gemini/config/plugins/nogai-kontrol) tam kontrol paketini kurar. */
function eklentiKur(o) {
  const hedefKok = path.join(os.homedir(), '.gemini', 'config', 'plugins', 'nogai-kontrol');
  const kaynakKok = path.join(o.context.extensionPath, 'antigravity');
  const surum = o.context.extension.packageJSON.version;
  fs.mkdirSync(path.join(hedefKok, 'server'), { recursive: true });
  fs.mkdirSync(path.join(hedefKok, 'assets'), { recursive: true });
  fs.mkdirSync(path.join(hedefKok, 'skills', 'nogai-kontrol'), { recursive: true });
  fs.mkdirSync(path.join(hedefKok, 'rules'), { recursive: true });

  const sunucuHedef = path.join(hedefKok, 'server', 'index.js');
  fs.copyFileSync(path.join(kaynakKok, 'index.js'), sunucuHedef);
  fs.copyFileSync(path.join(o.context.extensionPath, 'media', 'logo.svg'), path.join(hedefKok, 'assets', 'logo.svg'));

  const araclar = ARAC_SEMALARI.map(({ function: f }) => ({
    name: f.name,
    description: f.description,
    inputSchema: f.parameters,
    annotations: f.annotations,
  }));
  fs.writeFileSync(path.join(hedefKok, 'server', 'araclar.json'), JSON.stringify({ surum, araclar }, null, 2), 'utf8');

  fs.writeFileSync(path.join(hedefKok, 'plugin.json'), JSON.stringify({
    name: 'nogai-kontrol',
    displayName: 'NogAi Studio Tam Kontrol',
    version: surum,
    description: "NogAi Studio'yu Antigravity içinden kodla ve MCP araçlarıyla tamamen yönetin: sohbet, ajan, onaylar, Turbo, 55+ skill, model/API, proje ve güncelleme.",
    logo: 'assets/logo.svg',
    author: { name: 'NogAi Studio', url: 'https://nogai.com.tr' },
    homepage: 'https://github.com/purkusur-pixel/NogAi',
    repository: 'https://github.com/purkusur-pixel/NogAi',
    suggestedPrompts: [
      "NogAi Studio'nun anlık durumunu, açık klasörünü ve aktif sohbetini göster",
      "NogAi Studio'yu başlat, Turbo'yu aç ve açık klasörde görev çalıştır",
      "NogAi Studio'daki açık skill'leri listele ve yeni bir Python skill'i ekle",
    ],
  }, null, 2) + '\n', 'utf8');

  fs.writeFileSync(path.join(hedefKok, 'mcp_config.json'), mcpAyarMetni(o, sunucuHedef) + '\n', 'utf8');

  if (fs.existsSync(path.join(kaynakKok, 'SKILL.md'))) {
    fs.copyFileSync(path.join(kaynakKok, 'SKILL.md'), path.join(hedefKok, 'skills', 'nogai-kontrol', 'SKILL.md'));
  }
  if (fs.existsSync(path.join(kaynakKok, 'AGENTS.md'))) {
    fs.copyFileSync(path.join(kaynakKok, 'AGENTS.md'), path.join(hedefKok, 'rules', 'AGENTS.md'));
  }
  return hedefKok;
}

const YONTEM = {
  antigravityDurum() {
    return durum(this.o);
  },
  async antigravityYaz(v = {}) {
    const o = this.o, ag = o.antigravity;
    const yama = {};
    if (v.acik !== undefined) {
      yama.acik = !!v.acik;
      if (yama.acik) await ag.baslat(); else ag.durdur();
    }
    if (v.onayKipi && ['otomatik', 'sor'].includes(v.onayKipi)) yama.onayKipi = v.onayKipi;
    if (v.kodCalistir !== undefined) yama.kodCalistir = !!v.kodCalistir;
    ag.ayarYaz(yama);
    return durum(o);
  },
  async antigravityEkle() {
    const o = this.o;
    await o.antigravity.baslat();
    o.antigravity.ayarYaz({ acik: true });
    const hedef = eklentiKur(o);
    return `Antigravity tam kontrol eklentisi kuruldu: ${hedef}. Antigravity bir sonraki turda 'nogai-kontrol' MCP sunucusunu ve 14 tam kontrol aracını kendiliğinden yükler.`;
  },
  async antigravityKopyala() {
    await vscode.env.clipboard.writeText(mcpAyarMetni(this.o));
    return 'MCP yapılandırması (mcp_config.json) panoya kopyalandı.';
  },
};

module.exports = { kur, durum, eklentiKur, YONTEM };
