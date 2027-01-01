'use strict';
/* global NogAiP2P */
// nogai.com.tr — Ana Sayfa Sekme Yönetimi + PWA + 256-Bit P2P Mobil İstemci
(function () {
  const $ = (id) => document.getElementById(id);
  const KEY_STORAGE = 'nogai_p2p_key_v1';
  const RELAY_STORAGE = 'nogai_p2p_relay_v1';
  const PARCA_BOYUT = 48 * 1024;
  const ICE = [{ urls: ['stun:stun.l.google.com:19302', 'stun:stun1.l.google.com:19302'] }];

  // PWA Service Worker + Kurulum düğmesi
  if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => {});
  let installPrompt = null;
  window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault();
    installPrompt = e;
    $('btnInstallPwa').hidden = false;
  });
  $('btnInstallPwa').onclick = async () => {
    if (!installPrompt) return;
    installPrompt.prompt();
    await installPrompt.userChoice;
    installPrompt = null;
    $('btnInstallPwa').hidden = true;
  };

  // Sekme geçişi: Ana Sayfa <-> Telefondan Yönet (PWA)
  function setTab(mode, pushUrl = true) {
    const isPwa = mode === 'pwa';
    document.body.classList.toggle('in-pwa', isPwa);
    $('tabHome').classList.toggle('active', !isPwa);
    $('tabPwa').classList.toggle('active', isPwa);
    $('tabHome').setAttribute('aria-selected', String(!isPwa));
    $('tabPwa').setAttribute('aria-selected', String(isPwa));
    if (pushUrl) {
      const target = isPwa ? '/mobil' : '/';
      if (location.pathname !== target) history.replaceState(null, '', target);
    }
  }
  $('tabHome').onclick = () => setTab('home');
  $('tabPwa').onclick = () => setTab('pwa');

  // GitHub'dan son sürüm ve tam kurulum indirme bağlantılarını tazele (ana sayfa)
  // Not: Yeni sürümde yalnızca artımlı fark paketi varsa, sıfırdan kurulum düğmeleri son tam kurulum sürümüne (v1.19.4) yönlenir;
  // kurulan uygulama açılışta 1.20.0+ artımlı güncellemesini otomatik alır.
  const TAM_YEDEK = {
    'win32-x64': 'https://github.com/purkusur-pixel/NogAi/releases/download/v1.19.4/NogAiStudio-Kurulum-1.19.4.exe',
    'darwin-arm64': 'https://github.com/purkusur-pixel/NogAi/releases/download/v1.19.4/NogAiStudio-1.19.4-mac-arm64.dmg',
    'darwin-x64': 'https://github.com/purkusur-pixel/NogAi/releases/download/v1.19.4/NogAiStudio-1.19.4-mac-x64.dmg',
    'linux-x64': 'https://github.com/purkusur-pixel/NogAi/releases/download/v1.19.4/NogAiStudio-1.19.4-linux-x64.deb',
  };
  const uygulaIndir = (d) => {
    const win = d['win32-x64']?.dosya && !/Guncelleme-/.test(d['win32-x64'].dosya) ? d['win32-x64'].dosya : TAM_YEDEK['win32-x64'];
    $('dlWinHero').href = win; $('dlWin').href = win;
    $('dlMacArm').href = d['darwin-arm64']?.dosya || TAM_YEDEK['darwin-arm64'];
    $('dlMacX64').href = d['darwin-x64']?.dosya || TAM_YEDEK['darwin-x64'];
    $('dlLinux').href = d['linux-x64']?.dosya || TAM_YEDEK['linux-x64'];
  };
  uygulaIndir({});
  fetch('https://raw.githubusercontent.com/purkusur-pixel/NogAi/main/uygulama.json')
    .then((r) => (r.ok ? r.json() : null))
    .then((u) => {
      if (!u?.surum) return;
      $('verLabel').textContent = u.surum;
      uygulaIndir(u.dosyalar || {});
    })
    .catch(() => {});

  // ------------------------------------------------------------------ Durum & Kripto
  let anahtar = null; // Uint8Array(32)
  let ws = null, pc = null, dc = null, oturum = null, aktifOda = '';
  let bagli = false, kip = ''; // '' | 'p2p' | 'kopru'
  let odaTimer = null, reconTimer = null, p2pFallbackTimer = null;
  const parcalar = new Map();
  let durum = { ogeler: [], plan: [], oturumlar: [], projeler: [], mesgul: false, turbo: false, klasor: '', baslik: '' };
  let dosyaYolu = '';

  function durumRozeti(metin, sinif = '') {
    const el = $('topStatus');
    el.hidden = !anahtar;
    el.textContent = metin;
    el.className = 'pill' + (sinif ? ' ' + sinif : '');
    const mini = $('mMiniStat');
    if (mini) {
      mini.textContent = metin.replace('256-bit ', '');
      mini.className = 'm-bar-stat' + (sinif ? ' ' + sinif : '');
    }
  }

  function hataGoster(msg) {
    const el = $('pairError');
    el.textContent = msg || '';
    el.style.display = msg ? 'block' : 'none';
  }

  /** QR URL'sinden (#k=...) veya ham anahtardan 256-bit anahtarı çıkarır. */
  function anahtarCikar(girdi) {
    const s = String(girdi || '').trim();
    if (s.includes('#')) {
      const hash = s.slice(s.indexOf('#') + 1);
      const p = new URLSearchParams(hash);
      if (p.get('r') === '1') { localStorage.setItem(RELAY_STORAGE, '1'); $('chkRelay').checked = true; }
      if (p.get('k')) return NogAiP2P.anahtarCoz(p.get('k'));
    }
    return NogAiP2P.anahtarCoz(s);
  }

  function eslesmeKaydet(girdi) {
    try {
      anahtar = anahtarCikar(girdi);
      localStorage.setItem(KEY_STORAGE, NogAiP2P.b64url(anahtar));
      hataGoster('');
      kameraDurdur();
      ekranGuncelle();
      baglan();
      setTab('pwa');
    } catch (e) {
      hataGoster('Geçersiz karekod veya 256-bit anahtar: ' + e.message);
    }
  }

  function eslesmeKopar() {
    if (!confirm('Telefon eşleşmesi koparılsın mı? 256-bit anahtar bu cihazdan silinir.')) return;
    baglantiyiKapat();
    anahtar = null;
    localStorage.removeItem(KEY_STORAGE);
    ekranGuncelle();
  }

  function ekranGuncelle() {
    document.body.classList.toggle('paired', !!anahtar);
    $('pairBox').style.display = anahtar ? 'none' : 'block';
    $('mApp').classList.toggle('on', !!anahtar);
    $('topStatus').hidden = !anahtar;
    if (!anahtar) durumRozeti('Bağlı değil');
  }

  // ------------------------------------------------------------------ QR Kamera Okuyucu
  let qrStream = null, qrRaf = 0;
  async function kameraBaslat() {
    hataGoster('');
    if (!navigator.mediaDevices?.getUserMedia) {
      return hataGoster('Tarayıcı kameraya izin vermiyor (HTTPS gerekli). Telefon kameranızla doğrudan QR okutup bağlantıya dokunabilirsiniz.');
    }
    try {
      qrStream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
      const v = $('qrVideo');
      v.srcObject = qrStream;
      await v.play();
      $('qrVideoWrap').classList.add('on');
      if ('BarcodeDetector' in window) {
        const det = new window.BarcodeDetector({ formats: ['qr_code'] });
        const tara = async () => {
          if (!qrStream) return;
          try {
            const list = await det.detect(v);
            if (list.length && list[0].rawValue) return eslesmeKaydet(list[0].rawValue);
          } catch { /* devam */ }
          qrRaf = requestAnimationFrame(tara);
        };
        tara();
      } else if (typeof window.jsQR === 'function') {
        const c = document.createElement('canvas');
        const ctx = c.getContext('2d', { willReadFrequently: true });
        let son = 0;
        const tara = (ts) => {
          if (!qrStream) return;
          if (v.readyState >= 2 && v.videoWidth > 0 && ts - son > 120) {
            son = ts;
            const w = Math.min(640, v.videoWidth);
            const h = Math.round((v.videoHeight / v.videoWidth) * w);
            if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
            ctx.drawImage(v, 0, 0, w, h);
            const img = ctx.getImageData(0, 0, w, h);
            const kod = window.jsQR(img.data, w, h, { inversionAttempts: 'dontInvert' });
            if (kod && kod.data) return eslesmeKaydet(kod.data);
          }
          qrRaf = requestAnimationFrame(tara);
        };
        qrRaf = requestAnimationFrame(tara);
      } else {
        hataGoster('Telefonunuzun normal kamera uygulamasıyla PC\'deki karekodu okutup açılan bağlantıya dokunun (otomatik eşleşir).');
      }
    } catch (e) {
      hataGoster('Kamera açılamadı: ' + e.message);
    }
  }
  function kameraDurdur() {
    cancelAnimationFrame(qrRaf);
    if (qrStream) { qrStream.getTracks().forEach((t) => t.stop()); qrStream = null; }
    $('qrVideoWrap').classList.remove('on');
  }

  $('btnScanQr').onclick = kameraBaslat;
  $('btnStopQr').onclick = kameraDurdur;
  $('btnSaveManual').onclick = () => eslesmeKaydet($('manualKey').value);
  $('fileKey').onchange = async (e) => {
    const f = e.target.files?.[0];
    if (f) eslesmeKaydet(await f.text());
    e.target.value = '';
  };
  $('btnUnpair').onclick = eslesmeKopar;
  $('chkRelay').checked = localStorage.getItem(RELAY_STORAGE) === '1';
  $('chkRelay').onchange = () => {
    localStorage.setItem(RELAY_STORAGE, $('chkRelay').checked ? '1' : '0');
    if (anahtar && !bagli) baglan();
  };

  // ------------------------------------------------------------------ 256-Bit P2P + Köprü Bağlantısı
  function baglantiyiKapat() {
    clearInterval(odaTimer); clearTimeout(reconTimer); clearTimeout(p2pFallbackTimer);
    try { ws?.close(); } catch {}
    try { dc?.close(); } catch {}
    try { pc?.close(); } catch {}
    ws = null; pc = null; dc = null; oturum = null; aktifOda = ''; bagli = false; kip = '';
  }

  function baglan() {
    if (!anahtar || bagli) return;
    baglantiyiKapat();
    durumRozeti('PC aranıyor…', 'warn');
    $('mTitle').textContent = 'PC bekleniyor…';
    const wsUrl = (location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + '/ws';
    ws = new WebSocket(wsUrl);
    ws.onopen = async () => {
      await odayaKatil();
      odaTimer = setInterval(odayaKatil, 60000);
    };
    ws.onmessage = (e) => wsMesajIsle(e.data);
    ws.onclose = () => {
      clearInterval(odaTimer);
      if (kip === 'kopru') { bagli = false; kip = ''; durumRozeti('Bağlantı koptu', 'warn'); }
      if (anahtar && !bagli) { clearTimeout(reconTimer); reconTimer = setTimeout(baglan, 4000); }
    };
  }

  async function odayaKatil() {
    if (!ws || ws.readyState !== 1 || !anahtar) return;
    const odalar = await NogAiP2P.odaPencereleri(anahtar);
    ws.send(JSON.stringify({ t: 'katil', rol: 'mobil', odalar }));
  }

  async function wsMesajIsle(raw) {
    if (!anahtar) return;
    let m; try { m = JSON.parse(raw); } catch { return; }
    if (m.t === 'eslesti' && m.oda) {
      aktifOda = m.oda;
      oturum = new NogAiP2P.OturumSifreWeb(anahtar);
      const ecdh = await oturum.hazirla();
      const zarf = await NogAiP2P.tanismaSifrele(anahtar, {
        t: 'merhaba',
        ecdh,
        cihaz: navigator.userAgent.includes('iPhone') ? 'iPhone' : navigator.userAgent.includes('Android') ? 'Android' : 'Mobil Tarayıcı',
        kopru: $('chkRelay').checked,
      }, aktifOda);
      ws?.send(JSON.stringify({ t: 'ilet', oda: aktifOda, zarf }));
      durumRozeti('256-bit el sıkışması…', 'warn');
      return;
    }
    if (m.t === 'ilet' && m.zarf && m.oda) {
      let veri;
      try { veri = await NogAiP2P.tanismaCoz(anahtar, m.zarf, m.oda); } catch { return; }
      if (veri.t === 'merhaba' && veri.ecdh && oturum) {
        await oturum.elSikis(veri.ecdh);
        if ($('chkRelay').checked && veri.kopruIzin) {
          bagli = true; kip = 'kopru';
          durumRozeti('🔒 256-bit Köprü', 'ok');
          pcGonder({ t: 'hazir' });
        }
      } else if (veri.t === 'teklif' && veri.sdp) {
        await rtcYanitla(veri.sdp, m.oda);
      } else if (veri.t === 'ice' && veri.aday && pc) {
        await pc.addIceCandidate(new RTCIceCandidate(veri.aday)).catch(() => {});
      }
      return;
    }
    if (m.t === 'kopru' && m.paket && oturum?.hazir) {
      await sifreliAl(m.paket);
    }
  }

  async function rtcYanitla(sdp, oda) {
    try { pc?.close(); } catch {}
    pc = new RTCPeerConnection({ iceServers: ICE });
    pc.ondatachannel = (ev) => {
      dc = ev.channel;
      dc.onopen = () => {
        // P2P açıldığı saniye tanıştırma sunucusu WebSocket'i kapatılır!
        clearTimeout(p2pFallbackTimer);
        bagli = true; kip = 'p2p';
        try { ws?.close(); } catch {}
        ws = null;
        durumRozeti('🔒 256-bit P2P', 'ok');
        pcGonder({ t: 'hazir' });
      };
      dc.onclose = () => {
        if (kip === 'p2p') { bagli = false; kip = ''; durumRozeti('P2P koptu, yeniden bağlanıyor…', 'warn'); setTimeout(baglan, 3000); }
      };
      dc.onmessage = (e) => { if (typeof e.data === 'string') sifreliAl(e.data); };
    };
    pc.onicecandidate = async (e) => {
      if (e.candidate && ws?.readyState === 1) {
        const zarf = await NogAiP2P.tanismaSifrele(anahtar, { t: 'ice', aday: e.candidate.toJSON() }, oda);
        ws.send(JSON.stringify({ t: 'ilet', oda, zarf }));
      }
    };
    await pc.setRemoteDescription(new RTCSessionDescription(sdp));
    const yanit = await pc.createAnswer();
    await pc.setLocalDescription(yanit);
    const zarf = await NogAiP2P.tanismaSifrele(anahtar, { t: 'yanit', sdp: yanit }, oda);
    ws?.send(JSON.stringify({ t: 'ilet', oda, zarf }));

    // 10 sn içinde P2P açılmazsa ve CGNAT köprüsü seçiliyse şifreli köprüye geç
    clearTimeout(p2pFallbackTimer);
    p2pFallbackTimer = setTimeout(async () => {
      if (!bagli && $('chkRelay').checked && ws?.readyState === 1 && oturum?.hazir) {
        const z = await NogAiP2P.tanismaSifrele(anahtar, { t: 'kopruGec' }, oda);
        ws.send(JSON.stringify({ t: 'ilet', oda, zarf: z }));
        bagli = true; kip = 'kopru';
        durumRozeti('🔒 256-bit Köprü', 'ok');
        pcGonder({ t: 'hazir' });
      }
    }, 10000);
  }

  async function pcGonder(nesne, onIlerleme) {
    if (!bagli || !oturum?.hazir) return;
    const metin = JSON.stringify(nesne);
    const ilet = async (obj) => {
      const paket = await oturum.sifrele(obj);
      if (kip === 'p2p' && dc?.readyState === 'open') {
        while (dc.readyState === 'open' && dc.bufferedAmount > 4 * 1024 * 1024) {
          await new Promise((r) => setTimeout(r, 20));
        }
        if (dc.readyState === 'open') dc.send(paket);
      } else if (kip === 'kopru' && ws?.readyState === 1) {
        ws.send(JSON.stringify({ t: 'kopru', oda: aktifOda, paket }));
      }
    };
    if (metin.length <= PARCA_BOYUT) return ilet(nesne);
    const mid = Math.random().toString(36).slice(2, 10);
    const n = Math.ceil(metin.length / PARCA_BOYUT);
    for (let i = 0; i < n; i++) {
      await ilet({ t: 'parca', mid, i, n, v: metin.slice(i * PARCA_BOYUT, (i + 1) * PARCA_BOYUT) });
      if (onIlerleme && (i % 10 === 0 || i === n - 1)) onIlerleme(Math.round(((i + 1) / n) * 100));
    }
  }

  async function sifreliAl(paket) {
    if (!oturum?.hazir) return;
    let m; try { m = await oturum.coz(paket); } catch { return; }
    if (m.t === 'parca') {
      let k = parcalar.get(m.mid);
      if (!k) { k = { n: m.n, d: new Array(m.n), a: 0 }; parcalar.set(m.mid, k); }
      if (k.d[m.i] === undefined) { k.d[m.i] = m.v; k.a++; }
      if (k.a === k.n) { parcalar.delete(m.mid); try { pcOlayIsle(JSON.parse(k.d.join(''))); } catch {} }
      return;
    }
    pcOlayIsle(m);
  }

  // ------------------------------------------------------------------ Arayüz Güncelleme
  function esc(s) { return String(s || '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])); }
  function mdBasit(t) {
    return esc(t)
      .replace(/```([\s\S]*?)```/g, '<pre>$1</pre>')
      .replace(/`([^`\n]+)`/g, '<code>$1</code>')
      .replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>')
      .replace(/\n/g, '<br>');
  }

  // Medya önbelleği ve bekleyen dosya istekleri (resim, video, ses, dosya yükleme)
  const medyaCache = new Map(); // yol -> { url, ad, mime }
  const bekleyenDosya = new Map(); // istekId -> { resolve, reject }
  let dosyaIstekNo = 0;
  let seciliEkler = []; // [{ yol, ad }]

  const RESIM_UZ = /\.(png|jpe?g|webp|gif|svg)$/i;
  const VIDEO_UZ = /\.(mp4|webm|mov|m4v)$/i;
  const SES_UZ = /\.(mp3|wav|m4a|ogg)$/i;

  function b64ToBlobUrl(b64, mime) {
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return URL.createObjectURL(new Blob([bytes], { type: mime || 'application/octet-stream' }));
  }

  function dosyaGetir(yol) {
    if (medyaCache.has(yol)) return Promise.resolve(medyaCache.get(yol));
    const istekId = 'd' + (++dosyaIstekNo);
    return new Promise((resolve, reject) => {
      bekleyenDosya.set(istekId, { resolve, reject, tur: 'oku', yol });
      pcGonder({ t: 'dosyaOku', istekId, yol });
      setTimeout(() => { if (bekleyenDosya.has(istekId)) { bekleyenDosya.delete(istekId); reject(new Error('Zaman aşımı')); } }, 45000);
    });
  }

  function onizlemeAc(yol) {
    $('prevTitle').textContent = yol.split(/[\\/]/).pop() || 'Dosya';
    $('prevBody').innerHTML = '<div style="color:var(--muted)">256-bit P2P üzerinden yükleniyor…</div>';
    $('prevDownload').removeAttribute('href');
    $('drawerPreview').classList.add('on');
    dosyaGetir(yol).then((m) => {
      $('prevTitle').textContent = m.ad;
      $('prevDownload').href = m.url;
      $('prevDownload').download = m.ad;
      if (m.mime.startsWith('image/')) {
        $('prevBody').innerHTML = `<img src="${m.url}" alt="${esc(m.ad)}" style="max-width:100%;max-height:100%;object-fit:contain;border-radius:8px">`;
      } else if (m.mime.startsWith('video/')) {
        $('prevBody').innerHTML = `<video src="${m.url}" controls playsinline style="max-width:100%;max-height:100%;border-radius:8px"></video>`;
      } else if (m.mime.startsWith('audio/')) {
        $('prevBody').innerHTML = `<audio src="${m.url}" controls style="width:100%"></audio>`;
      } else if (m.mime.startsWith('text/') || m.mime === 'application/json') {
        fetch(m.url).then((r) => r.text()).then((t) => {
          $('prevBody').innerHTML = `<pre class="term-out" style="width:100%;height:100%;margin:0">${esc(t.slice(0, 100000))}</pre>`;
        });
      } else {
        $('prevBody').innerHTML = `<div style="text-align:center;color:var(--muted)"><p>📄 <b>${esc(m.ad)}</b></p><p>İndirmek için yukarıdaki <b>⬇ İndir</b> düğmesine dokunun.</p></div>`;
      }
    }).catch((e) => {
      $('prevBody').innerHTML = `<div style="color:var(--red)">Açılamadı: ${esc(e.message)}</div>`;
    });
  }

  function eklerCiz() {
    const box = $('mEkler');
    box.innerHTML = '';
    seciliEkler.forEach((e, i) => {
      const chip = document.createElement('span');
      chip.className = 'm-chip';
      chip.innerHTML = `<span>📎 ${esc(e.ad)}</span>`;
      const x = document.createElement('button');
      x.className = 'btn sm'; x.style.padding = '0 5px'; x.textContent = '×';
      x.onclick = () => { seciliEkler.splice(i, 1); eklerCiz(); };
      chip.appendChild(x);
      box.appendChild(chip);
    });
  }

  function fileToBase64(file) {
    return new Promise((resolve, reject) => {
      const r = new FileReader();
      r.onload = () => { const s = String(r.result || ''); resolve(s.slice(s.indexOf(',') + 1)); };
      r.onerror = () => reject(new Error('Dosya okunamadı.'));
      r.readAsDataURL(file);
    });
  }

  async function dosyaYukleP2P(file, hedefKlasor = '', onIlerleme) {
    if (!bagli) throw new Error('PC bağlı değil.');
    if (file.size > 500 * 1024 * 1024) throw new Error(`${file.name} çok büyük (en fazla 500 MB).`);
    const b64 = await fileToBase64(file);
    const istekId = 'u' + (++dosyaIstekNo);
    return new Promise((resolve, reject) => {
      bekleyenDosya.set(istekId, { resolve, reject, tur: 'yukle' });
      pcGonder({ t: 'dosyaYukle', istekId, ad: file.name, hedefKlasor, veri: b64 }, onIlerleme).catch(reject);
      setTimeout(() => { if (bekleyenDosya.has(istekId)) { bekleyenDosya.delete(istekId); reject(new Error('Yükleme zaman aşımı')); } }, 600000);
    });
  }

  function pcOlayIsle(m) {
    if (m.t === 'koptu') { alert(m.neden || 'PC eşleşmeyi kaldırdı.'); baglantiyiKapat(); anahtar = null; localStorage.removeItem(KEY_STORAGE); ekranGuncelle(); return; }
    if (m.t === 'dosyaVeri') {
      const b = bekleyenDosya.get(m.istekId);
      if (b) {
        bekleyenDosya.delete(m.istekId);
        const kayit = { url: b64ToBlobUrl(m.veri, m.mime), ad: m.ad, mime: m.mime, boyut: m.boyut };
        medyaCache.set(b.yol, kayit);
        b.resolve(kayit);
      }
      return;
    }
    if (m.t === 'dosyaHata') {
      const b = bekleyenDosya.get(m.istekId);
      if (b) { bekleyenDosya.delete(m.istekId); b.reject(new Error(m.hata || 'Dosya alınamadı.')); }
      return;
    }
    if (m.t === 'dosyaYuklendi') {
      const b = bekleyenDosya.get(m.istekId);
      if (b) { bekleyenDosya.delete(m.istekId); b.resolve(m); }
      return;
    }
    if (m.t === 'durum') {
      Object.assign(durum, m, m.s || {});
      if (typeof m.taslak === 'string' && $('mInput').value !== m.taslak) $('mInput').value = m.taslak;
      cizHepsi();
    } else if (m.t === 'oge') {
      durum.ogeler[m.i] = m.oge;
      cizAkis();
    } else if (m.t === 'plan') {
      durum.plan = m.plan || [];
      cizPlan();
    } else if (m.t === 'turbo') {
      durum.turbo = !!m.acik;
      cizTurbo();
    } else if (m.t === 'taslak') {
      if ($('mInput').value !== String(m.metin || '')) $('mInput').value = String(m.metin || '');
    } else if (m.t === 'bulunan') {
      durum.bulunan = m.l;
      cizSohbetListesi();
    } else if (m.t === 'dosyalar') {
      dosyaYolu = m.yol || '';
      $('filesTitle').textContent = `📁 ${m.kok}${dosyaYolu ? ' / ' + dosyaYolu : ''}`;
      $('filesList').innerHTML = '';
      (m.dosyalar || []).forEach((f) => {
        const b = document.createElement('button');
        b.className = 'chat-item';
        const ico = f.klasor ? '📁' : RESIM_UZ.test(f.ad) ? '🖼️' : VIDEO_UZ.test(f.ad) ? '🎬' : /\.(zip|rar|7z)$/i.test(f.ad) ? '🗜️' : '📄';
        b.innerHTML = `<div class="ci-main"><div class="ci-title">${ico} ${esc(f.ad)}</div></div>`;
        b.onclick = () => (f.klasor ? pcGonder({ t: 'dosyalar', yol: f.yol }) : onizlemeAc(f.yol));
        $('filesList').appendChild(b);
      });
    } else if (m.t === 'terminalCikti') {
      const o = $('termOut');
      o.textContent += m.veri;
      o.scrollTop = o.scrollHeight;
    } else if (m.t === 'farkVeri') {
      $('diffTitle').textContent = m.veri ? `Kod Farkı: ${m.veri.yol}` : 'Kod Farkı';
      $('diffBody').textContent = m.veri ? `--- ÖNCE ---\n${m.veri.once}\n\n+++ SONRA +++\n${m.veri.sonra}` : 'Fark verisi artık bellekte değil.';
      $('drawerDiff').classList.add('on');
    } else if (m.t === 'hata') {
      alert('NogAi Hata: ' + m.metin);
    }
  }

  function cizHepsi() {
    $('mTitle').textContent = [durum.klasor, durum.baslik].filter(Boolean).join(' / ') || 'NogAi Studio';
    $('btnSend').textContent = durum.mesgul && !$('mInput').value.trim() ? 'Durdur' : 'Gönder';
    cizTurbo(); cizPlan(); cizAkis(); cizSohbetListesi();
  }

  function cizTurbo() {
    $('btnTurbo').textContent = durum.turbo ? '⚡ Turbo: AÇIK' : '⚡ Turbo: Kapalı';
    $('btnTurbo').classList.toggle('primary', !!durum.turbo);
  }

  function cizPlan() {
    const p = durum.plan || [];
    $('mPlan').hidden = !p.length;
    if (!p.length) return;
    $('mPlan').innerHTML = '<b>Plan:</b> ' + p.map((x) => `${x.durum === 'bitti' ? '✅' : x.durum === 'suruyor' ? '⏳' : '○'} ${esc(x.metin)}`).join(' · ');
  }

  function cizAkis() {
    const box = $('mStream');
    box.innerHTML = '';
    if (!durum.ogeler?.length) {
      box.innerHTML = '<div style="text-align:center;color:var(--muted);margin:auto">Ne üzerinde çalışalım? PC ile 256-bit P2P senkronize.</div>';
      return;
    }
    durum.ogeler.forEach((o) => {
      const d = document.createElement('div');
      if (o.tip === 'kullanici') {
        d.className = 'm-msg-user'; d.textContent = o.metin || '';
        if (o.ekler?.length) {
          const ch = document.createElement('div'); ch.className = 'm-chips';
          o.ekler.forEach((a) => { const sp = document.createElement('span'); sp.className = 'm-chip'; sp.textContent = '📎 ' + a; ch.appendChild(sp); });
          d.appendChild(ch);
        }
      } else if (o.tip === 'ajan') {
        d.className = 'm-msg-ai'; d.innerHTML = mdBasit(o.metin || '');
      } else if (o.tip === 'dusunce') {
        d.className = 'm-tool'; d.innerHTML = `<details><summary>💭 Düşünce</summary><div class="t-sub">${esc(o.metin)}</div></details>`;
      } else if (o.tip === 'hata' || o.tip === 'bilgi') {
        d.className = 'm-tool'; d.style.color = o.tip === 'hata' ? 'var(--red)' : 'var(--muted)'; d.textContent = o.metin || '';
      } else if (o.tip === 'arac') {
        d.className = 'm-tool';
        d.innerHTML = `<div class="t-head">🔧 ${esc(o.skill || o.ad || 'Araç')} <span style="color:var(--muted);font-weight:400">${esc(o.ozet || '')}</span></div>` +
          (o.cikti ? `<details style="margin-top:4px"><summary style="cursor:pointer;color:var(--muted)">Çıktı</summary><div class="t-sub">${esc(String(o.cikti).slice(0, 4000))}</div></details>` : '');
        if (o.onay) {
          const onayDiv = document.createElement('div');
          onayDiv.className = 'm-onay';
          onayDiv.innerHTML = `<div><b>${esc(o.onay.baslik || 'Onay bekleniyor')}</b></div>` + (o.onay.ayrinti ? `<pre class="t-sub">${esc(o.onay.ayrinti)}</pre>` : '');
          const btns = document.createElement('div');
          btns.className = 'm-onay-btns';
          const bOk = document.createElement('button'); bOk.className = 'btn sm primary'; bOk.textContent = 'Uygula / İzin ver';
          bOk.onclick = () => pcGonder({ t: 'onay', id: o.onay.id, izin: true });
          const bNo = document.createElement('button'); bNo.className = 'btn sm danger'; bNo.textContent = 'Reddet';
          bNo.onclick = () => pcGonder({ t: 'onay', id: o.onay.id, izin: false });
          btns.append(bOk, bNo);
          if (o.onay.hep) {
            const bAll = document.createElement('button'); bAll.className = 'btn sm'; bAll.textContent = 'Bu sohbette hep izin ver';
            bAll.onclick = () => pcGonder({ t: 'onay', id: o.onay.id, izin: true, hep: true });
            btns.append(bAll);
          }
          if (o.farkId) {
            const bDiff = document.createElement('button'); bDiff.className = 'btn sm'; bDiff.textContent = 'Farkı gör';
            bDiff.onclick = () => pcGonder({ t: 'farkGetir', id: o.farkId });
            btns.append(bDiff);
          }
          onayDiv.append(btns);
          d.append(onayDiv);
        } else if (o.farkId) {
          const bDiff = document.createElement('button'); bDiff.className = 'btn sm'; bDiff.style.marginTop = '6px'; bDiff.textContent = 'Farkı gör';
          bDiff.onclick = () => pcGonder({ t: 'farkGetir', id: o.farkId });
          d.append(bDiff);
        }
        // Üretilen dosyalar: resim / video / ses satır içi otomatik önizlenir, diğerleri indirilebilir çip olur
        if (o.dosyalar?.length) {
          const mList = document.createElement('div'); mList.className = 'm-media-list';
          const chips = document.createElement('div'); chips.className = 'm-chips';
          o.dosyalar.forEach((yol) => {
            const ad = String(yol).split(/[\\/]/).pop() || yol;
            if (RESIM_UZ.test(ad) || VIDEO_UZ.test(ad) || SES_UZ.test(ad)) {
              const card = document.createElement('div'); card.className = 'm-media-card';
              const body = document.createElement('div'); body.style.color = 'var(--muted)'; body.style.fontSize = '12px'; body.textContent = `⏳ ${ad} yükleniyor…`;
              const foot = document.createElement('div'); foot.className = 'm-media-foot';
              const dl = document.createElement('a'); dl.className = 'btn sm'; dl.textContent = '⬇ İndir'; dl.download = ad;
              foot.append(Object.assign(document.createElement('span'), { textContent: ad }), dl);
              card.append(body, foot);
              mList.appendChild(card);
              dosyaGetir(yol).then((m) => {
                dl.href = m.url; dl.download = m.ad;
                if (m.mime.startsWith('image/')) {
                  const im = document.createElement('img'); im.src = m.url; im.alt = m.ad; im.onclick = () => onizlemeAc(yol);
                  body.replaceWith(im);
                } else if (m.mime.startsWith('video/')) {
                  const v = document.createElement('video'); v.src = m.url; v.controls = true; v.playsInline = true;
                  body.replaceWith(v);
                } else if (m.mime.startsWith('audio/')) {
                  const a = document.createElement('audio'); a.src = m.url; a.controls = true;
                  body.replaceWith(a);
                }
              }).catch((err) => { body.textContent = `⚠️ ${ad} yüklenemedi: ${err.message} (dokunup tekrar deneyin)`; body.style.cursor = 'pointer'; body.onclick = () => onizlemeAc(yol); });
            } else {
              const b = document.createElement('button'); b.className = 'm-chip';
              b.innerHTML = `<span>📄 ${esc(ad)}</span>`;
              b.onclick = () => onizlemeAc(yol);
              chips.appendChild(b);
            }
          });
          if (mList.children.length) d.appendChild(mList);
          if (chips.children.length) d.appendChild(chips);
        }
      } else return;
      box.appendChild(d);
    });
    box.scrollTop = box.scrollHeight;
  }

  function cizSohbetListesi() {
    const sel = $('chatFolderFilter');
    const seciliKlasor = sel.value;
    const klasorler = [...new Set((durum.oturumlar || []).map((o) => o.kok).filter(Boolean))];
    sel.innerHTML = '<option value="">Tüm klasörler (' + (durum.oturumlar || []).length + ')</option>' +
      klasorler.map((k) => `<option value="${esc(k)}">${esc(k.split(/[\\/]/).pop() || k)}</option>`).join('');
    sel.value = seciliKlasor;

    const list = $('chatList');
    list.innerHTML = '';
    const filtreli = (durum.oturumlar || []).filter((o) => {
      if (seciliKlasor && o.kok !== seciliKlasor) return false;
      if (durum.bulunan && !durum.bulunan.includes(o.id)) return false;
      return true;
    });
    filtreli.forEach((o) => {
      const row = document.createElement('div');
      row.className = 'chat-item' + (o.id === durum.id ? ' sel' : '');
      const main = document.createElement('div');
      main.className = 'ci-main';
      main.style.cursor = 'pointer';
      main.innerHTML = `<div class="ci-title">${esc(o.baslik || 'Sohbet')}</div><div class="ci-meta">${esc((o.kok || '').split(/[\\/]/).pop() || '')}</div>`;
      main.onclick = () => { pcGonder({ t: 'ac', id: o.id }); $('drawerChats').classList.remove('on'); };
      const bDel = document.createElement('button'); bDel.className = 'btn sm danger'; bDel.textContent = 'Sil';
      bDel.onclick = () => { if (confirm(`"${o.baslik}" silinsin mi?`)) pcGonder({ t: 'silOnayli', id: o.id }); };
      row.append(main, bDel);
      list.appendChild(row);
    });
  }

  // Kullanıcı etkileşimleri
  let taslakT = null;
  $('mInput').oninput = () => {
    $('btnSend').textContent = durum.mesgul && !$('mInput').value.trim() ? 'Durdur' : 'Gönder';
    clearTimeout(taslakT);
    taslakT = setTimeout(() => pcGonder({ t: 'taslak', metin: $('mInput').value }), 120);
  };
  $('btnSend').onclick = () => {
    const metin = $('mInput').value.trim();
    if (durum.mesgul && !metin && !seciliEkler.length) return pcGonder({ t: 'durdur' });
    if (!metin && !seciliEkler.length) return;
    pcGonder({ t: 'gonder', metin, ekler: seciliEkler.slice() });
    $('mInput').value = '';
    seciliEkler = []; eklerCiz();
    pcGonder({ t: 'taslak', metin: '' });
  };
  $('chatFileIn').onchange = async (e) => {
    const files = [...(e.target.files || [])];
    e.target.value = '';
    for (const f of files) {
      const gecici = { ad: `${f.name} (yükleniyor…)`, yol: '' };
      seciliEkler.push(gecici); eklerCiz();
      try {
        const r = await dosyaYukleP2P(f, '', (pct) => { gecici.ad = `${f.name} (%${pct})`; eklerCiz(); });
        gecici.ad = r.ad; gecici.yol = r.yol; eklerCiz();
      } catch (err) {
        seciliEkler = seciliEkler.filter((x) => x !== gecici); eklerCiz();
        alert(`Dosya yüklenemedi (${f.name}): ${err.message}`);
      }
    }
  };
  $('folderFileIn').onchange = async (e) => {
    const files = [...(e.target.files || [])];
    e.target.value = '';
    for (const f of files) {
      try {
        await dosyaYukleP2P(f, dosyaYolu || '.');
      } catch (err) {
        alert(`Dosya yüklenemedi (${f.name}): ${err.message}`);
      }
    }
    pcGonder({ t: 'dosyalar', yol: dosyaYolu });
  };
  $('btnGoHome').onclick = () => { $('drawerChats').classList.remove('on'); setTab('home'); };
  $('closePreview').onclick = () => $('drawerPreview').classList.remove('on');
  $('btnNewChat').onclick = () => pcGonder({ t: 'yeni' });
  $('btnTurbo').onclick = () => {
    if (!durum.turbo && !confirm('Turbo modu açılsın mı? Ajan proje klasöründe sormadan çalışır.')) return;
    pcGonder({ t: 'turboOnayli', acik: !durum.turbo });
  };
  $('btnChats').onclick = () => { cizSohbetListesi(); $('drawerChats').classList.add('on'); };
  $('closeChats').onclick = () => $('drawerChats').classList.remove('on');
  $('chatFolderFilter').onchange = cizSohbetListesi;
  $('chatSearch').oninput = () => {
    const q = $('chatSearch').value.trim();
    if (q) pcGonder({ t: 'ara', metin: q }); else { durum.bulunan = null; cizSohbetListesi(); }
  };
  $('btnFiles').onclick = () => { pcGonder({ t: 'dosyalar', yol: '' }); $('drawerFiles').classList.add('on'); };
  $('filesUp').onclick = () => { const ust = dosyaYolu.split(/[\\/]/).slice(0, -1).join('/'); pcGonder({ t: 'dosyalar', yol: ust }); };
  $('closeFiles').onclick = () => $('drawerFiles').classList.remove('on');
  $('btnTerm').onclick = () => $('drawerTerm').classList.add('on');
  $('closeTerm').onclick = () => $('drawerTerm').classList.remove('on');
  $('termRun').onclick = () => { const k = $('termIn').value.trim(); if (k) { pcGonder({ t: 'terminalKomut', komut: k }); $('termIn').value = ''; } };
  $('termIn').onkeydown = (e) => { if (e.key === 'Enter') $('termRun').click(); };
  $('termKill').onclick = () => pcGonder({ t: 'terminalKes' });
  $('closeDiff').onclick = () => $('drawerDiff').classList.remove('on');

  // Başlangıç: URL fragment (#k=...) varsa otomatik eşleştir ve fragment'ı temizle
  const hashKey = location.hash && location.hash.includes('k=') ? location.href : '';
  if (hashKey) {
    eslesmeKaydet(hashKey);
    history.replaceState(null, '', '/mobil');
  } else {
    const saved = localStorage.getItem(KEY_STORAGE);
    if (saved) {
      try { anahtar = NogAiP2P.anahtarCoz(saved); } catch { localStorage.removeItem(KEY_STORAGE); }
    }
    ekranGuncelle();
    if (location.pathname.startsWith('/mobil')) setTab('pwa', false);
    if (anahtar) baglan();
  }
})();
