'use strict';
/* global vs */
// Chromium Webview içindeki ham RTCPeerConnection taşıyıcısı.
// Tüm 256-bit şifreleme ve dış wss:// tanıştırma trafiği Node.js (lib/telefon.js) tarafında yürür;
// bu betik CSP'yi delmeden yalnızca ham SDP/ICE ve şifreli paket çerçevelerini taşır.
(function () {
  let pc = null, dc = null;
  const ICE = [{ urls: ['stun:stun.l.google.com:19302', 'stun:stun1.l.google.com:19302'] }];

  function kapat() {
    try { dc?.close(); } catch { /* yoksay */ }
    try { pc?.close(); } catch { /* yoksay */ }
    dc = null; pc = null;
  }

  async function baslat() {
    kapat();
    if (typeof RTCPeerConnection === 'undefined') return;
    pc = new RTCPeerConnection({ iceServers: ICE });
    dc = pc.createDataChannel('nogai-p2p', { ordered: true });
    dc.onopen = () => vs.postMessage({ t: 'rtcAcildi' });
    dc.onclose = () => vs.postMessage({ t: 'rtcKapandi' });
    dc.onmessage = (e) => {
      if (typeof e.data === 'string') vs.postMessage({ t: 'rtcVeri', paket: e.data });
    };
    pc.onicecandidate = (e) => {
      if (e.candidate) vs.postMessage({ t: 'rtcIceYerel', aday: e.candidate.toJSON() });
    };
    pc.onconnectionstatechange = () => {
      if (['failed', 'disconnected', 'closed'].includes(pc?.connectionState)) vs.postMessage({ t: 'rtcKapandi' });
    };
    const teklif = await pc.createOffer();
    await pc.setLocalDescription(teklif);
    vs.postMessage({ t: 'rtcTeklif', sdp: teklif });
  }

  window.addEventListener('message', async (e) => {
    const m = e.data;
    if (!m || !m.t) return;
    try {
      if (m.t === 'rtcBaslat') await baslat();
      else if (m.t === 'rtcYanit' && pc && m.sdp) await pc.setRemoteDescription(new RTCSessionDescription(m.sdp));
      else if (m.t === 'rtcIce' && pc && m.aday) await pc.addIceCandidate(new RTCIceCandidate(m.aday));
      else if (m.t === 'rtcGonder' && dc?.readyState === 'open' && typeof m.paket === 'string') dc.send(m.paket);
      else if (m.t === 'rtcKapat') kapat();
    } catch { /* bağlantı yenilenecek */ }
  });
})();
