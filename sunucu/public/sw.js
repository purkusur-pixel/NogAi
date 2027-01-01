const CACHE = 'nogai-pwa-v1.20.3';
const ASSETS = ['/', '/mobil', '/index.html', '/stil.css', '/jsqr.js', '/p2p-web.js', '/mobil.js', '/simge.png', '/manifest.webmanifest'];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(ASSETS)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});

self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET' || e.request.url.includes('/ws') || e.request.url.includes('/saglik')) return;
  e.respondWith(
    fetch(e.request).then((r) => {
      if (r.ok && e.request.url.startsWith(self.location.origin)) {
        const copy = r.clone();
        caches.open(CACHE).then((c) => c.put(e.request, copy));
      }
      return r;
    }).catch(() => caches.match(e.request).then((m) => m || caches.match('/index.html')))
  );
});
