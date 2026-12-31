// Three.js ile döndürülebilen üç boyutlu yüzey, eğri ve noktalar.
(() => {
  const K = document.getElementById('kok'), p = VERI.kaydirici.map((k) => k.deger), alan = E('div', { className: 'alan' }), acik = VERI.seriler.map(() => true), efsane = E('div', { className: 'efsane' });
  let cizer;
  try { cizer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); } catch { hataGoster(TR ? 'Bu tarayıcıda WebGL kapalı olduğu için üç boyutlu şekil çizilemiyor. Grafiği "duragan" çıktı ile yeniden isteyin.' : 'WebGL is not available in this browser.'); return; }
  alan.append(cizer.domElement);
  const sahne = new THREE.Scene(), kam = new THREE.PerspectiveCamera(38, 1.8, 0.1, 100), sekil = new THREE.Group(), kutu = new THREE.Group();
  sahne.add(sekil, kutu, new THREE.HemisphereLight(0xffffff, 0x8890a0, 2.4)); const isik = new THREE.DirectionalLight(0xffffff, 1.4); isik.position.set(3, 6, 4); sahne.add(isik);
  const ilk = [2.7, 2.1, 3.3]; kam.position.set(...ilk);
  const ctl = new EKLENTI.OrbitControls(kam, cizer.domElement); ctl.enableDamping = true; ctl.target.set(0, 0, 0);
  const lerp3 = (r, t) => { const i = Math.min(r.length - 2, Math.floor(t * (r.length - 1))), u = t * (r.length - 1) - i; return r[i].clone().lerp(r[i + 1], u); };
  const koyuMu = () => { const c = new THREE.Color(renk('kart')); return c.r + c.g + c.b < 1; };
  const rampa = () => (koyuMu() ? ['#1d4b86', '#338ced', '#d6e8ff'] : ['#cfe1f8', '#257de0', '#0d3a70']).map((c) => new THREE.Color(c));
  let sin = null, olcek = null, veriler = [], N = 0;

  function hesapla() {
    veriler = VERI.seriler.map((s, k) => {
      if (VERI.tur === 'nokta3b') return { x: s.x, y: s.y, z: s.z };
      if (VERI.tur === 'egri3b') { if (s.ornek) return { x: s.ornek[1], y: s.ornek[2], z: s.ornek[3] }; const n = 1500, u = Array.from({ length: n }, (_, i) => VERI.at[0] + ((VERI.at[1] - VERI.at[0]) * i) / (n - 1)); return { x: u.map((t) => ISLEV[k][0](t, p)), y: u.map((t) => ISLEV[k][1](t, p)), z: u.map((t) => ISLEV[k][2](t, p)) }; }
      N = s.izgara || 110; const x = [], y = [], z = [];
      for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const a = VERI.ax[0] + ((VERI.ax[1] - VERI.ax[0]) * i) / (N - 1), b = VERI.ay[0] + ((VERI.ay[1] - VERI.ay[0]) * j) / (N - 1); x.push(a); y.push(b); const v = s.deger ? s.deger[0][j * N + i] : ISLEV[k][0](a, b, p); z.push(Number.isFinite(v) ? v : null); }
      return { x, y, z };
    });
  }
  function sinirla() {
    const uc = (e) => { let a = Infinity, b = -Infinity; for (const v of veriler) for (const q of v[e]) if (q !== null && Number.isFinite(q)) { if (q < a) a = q; if (q > b) b = q; } return a === b ? [a - 1, b + 1] : a < b ? [a, b] : [0, 1]; };
    let z = uc('z');
    if (VERI.tur === 'yuzey') { const l = veriler[0].z.filter((v) => v !== null).sort((a, b) => a - b), a = l[Math.floor(l.length * 0.1)], b = l[Math.floor(l.length * 0.9)]; if (z[1] - z[0] > 8 * (b - a) && b > a) z = [Math.max(z[0], a - 1.5 * (b - a)), Math.min(z[1], b + 1.5 * (b - a))]; }
    sin = { x: uc('x'), y: uc('y'), z };
    const ax = sin.x[1] - sin.x[0], ay = sin.y[1] - sin.y[0], oran = Math.max(ax, ay) / Math.min(ax, ay) < 5 ? Math.max(ax, ay) : 0;
    olcek = { x: oran ? 2 / oran : 2 / ax, y: oran ? 2 / oran : 2 / ay, z: 1.3 / (z[1] - z[0]) };
  }
  // Matematik ekseni z yukarı; sahnede y yukarı.
  const yer = (x, y, z) => new THREE.Vector3((x - (sin.x[0] + sin.x[1]) / 2) * olcek.x, (z - (sin.z[0] + sin.z[1]) / 2) * olcek.z, -(y - (sin.y[0] + sin.y[1]) / 2) * olcek.y);
  const bosalt = (g) => { g.traverse((o) => { o.geometry?.dispose(); if (o.material) { o.material.map?.dispose(); o.material.dispose(); } }); g.clear(); };
  function yazi(m, konum, r, b = 0.085, kalin = false) {
    const c = E('canvas'), x = c.getContext('2d'), f = `${kalin ? 600 : 400} 44px "Segoe UI","Liberation Sans",sans-serif`; x.font = f; c.width = Math.ceil(x.measureText(m).width) + 8; c.height = 56; x.font = f; x.fillStyle = r; x.textBaseline = 'middle'; x.fillText(m, 4, 30);
    const d = new THREE.CanvasTexture(c); d.colorSpace = THREE.SRGBColorSpace; const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: d, transparent: true, depthWrite: false })); s.scale.set((b * c.width) / c.height, b, 1); s.position.copy(konum); kutu.add(s);
  }
  const adimlar = ([a, b], n = 5) => { const h = (b - a) / n, u = 10 ** Math.floor(Math.log10(h)), k = [1, 2, 5, 10].find((q) => q * u >= h) * u, l = []; for (let v = Math.ceil(a / k) * k; v <= b + k * 1e-9; v += k) l.push(+v.toPrecision(12)); return l; };
  function eksenler() {
    bosalt(kutu); const iz = new THREE.Color(renk('cizgi')), so = renk('soluk'), me = renk('metin'), l = [], cz = (a, b) => l.push(a.x, a.y, a.z, b.x, b.y, b.z), [x0, x1] = sin.x, [y0, y1] = sin.y, [z0, z1] = sin.z;
    const kay = (v, dx, dy, dz) => v.add(new THREE.Vector3(dx, dy, dz));
    for (const v of adimlar(sin.x)) { cz(yer(v, y0, z0), yer(v, y1, z0)); cz(yer(v, y1, z0), yer(v, y1, z1)); yazi(bicimle(v, 4), kay(yer(v, y0, z0), 0, -0.05, 0.13), so); }
    for (const v of adimlar(sin.y)) { cz(yer(x0, v, z0), yer(x1, v, z0)); cz(yer(x0, v, z0), yer(x0, v, z1)); yazi(bicimle(v, 4), kay(yer(x1, v, z0), 0.13, -0.05, 0), so); }
    for (const v of adimlar(sin.z, 4)) { cz(yer(x0, y0, v), yer(x0, y1, v)); cz(yer(x0, y1, v), yer(x1, y1, v)); yazi(bicimle(v, 4), kay(yer(x0, y0, v), -0.1, 0, 0.1), so); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(l, 3)); kutu.add(new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: iz })));
    yazi(VERI.x_adi || 'x', kay(yer((x0 + x1) / 2, y0, z0), 0, -0.13, 0.34), me, 0.11, true); yazi(VERI.y_adi || 'y', kay(yer(x1, (y0 + y1) / 2, z0), 0.36, -0.13, 0), me, 0.11, true); yazi(VERI.z_adi || 'z', kay(yer(x0, y0, z1), -0.1, 0.16, 0.1), me, 0.11, true);
  }
  function sekiller() {
    bosalt(sekil); const R = RENKLER(), rs = rampa();
    veriler.forEach((v, k) => {
      if (!acik[k]) return;
      if (VERI.tur === 'yuzey') {
        const n = v.x.length, po = new Float32Array(n * 3), co = new Float32Array(n * 3), ix = [], ok = v.z.map((q) => q !== null && q >= sin.z[0] - 1e-9 && q <= sin.z[1] + 1e-9);
        for (let i = 0; i < n; i++) { const q = v.z[i] === null ? sin.z[0] : Math.min(sin.z[1], Math.max(sin.z[0], v.z[i])); yer(v.x[i], v.y[i], q).toArray(po, i * 3); lerp3(rs, (q - sin.z[0]) / (sin.z[1] - sin.z[0])).toArray(co, i * 3); }
        for (let j = 0; j < N - 1; j++) for (let i = 0; i < N - 1; i++) { const a = j * N + i, b = a + 1, c = a + N, d = c + 1; if (ok[a] && ok[b] && ok[c]) ix.push(a, b, c); if (ok[b] && ok[d] && ok[c]) ix.push(b, d, c); }
        const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(po, 3)); g.setAttribute('color', new THREE.BufferAttribute(co, 3)); g.setIndex(ix); g.computeVertexNormals();
        sekil.add(new THREE.Mesh(g, new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.DoubleSide, roughness: 0.75 })));
      } else if (VERI.tur === 'egri3b') {
        let l = []; const bitir = () => { if (l.length > 1) { const c = new THREE.CatmullRomCurve3(l); sekil.add(new THREE.Mesh(new THREE.TubeGeometry(c, Math.min(1500, l.length), 0.011, 8), new THREE.MeshStandardMaterial({ color: R[k], roughness: 0.6 }))); } l = []; };
        for (let i = 0; i < v.x.length; i++) { if ([v.x[i], v.y[i], v.z[i]].every((q) => q !== null && Number.isFinite(q))) l.push(yer(v.x[i], v.y[i], v.z[i])); else bitir(); } bitir();
      } else {
        const m = new THREE.InstancedMesh(new THREE.SphereGeometry(v.x.length > 5000 ? 0.012 : v.x.length > 500 ? 0.02 : 0.032, 12, 8), new THREE.MeshStandardMaterial({ color: R[k], roughness: 0.6 }), v.x.length), t = new THREE.Matrix4();
        for (let i = 0; i < v.x.length; i++) m.setMatrixAt(i, t.setPosition(yer(v.x[i], v.y[i], v.z[i]))); m.userData.k = k; sekil.add(m);
      }
    });
  }
  function boya() { sahne.background = new THREE.Color(renk('kart')); eksenler(); sekiller(); if (VERI.tur === 'yuzey') cetvel(); iste(); }
  function cetvel() { const c = E('span'); c.style.cssText = `width:160px;height:12px;border-radius:3px;background:linear-gradient(90deg,${rampa().map((r) => '#' + r.getHexString()).join(',')})`; efsane.style.alignItems = 'center'; efsane.replaceChildren(E('span', { className: 'soluk', textContent: `${VERI.z_adi || VERI.seriler[0].ad}: ${bicimle(sin.z[0], 3)} ` }), c, E('span', { className: 'soluk', textContent: bicimle(sin.z[1], 3) })); }
  let istendi = false, doner = false;
  const iste = () => { if (!istendi) { istendi = true; requestAnimationFrame(kare); } };
  function kare() { istendi = false; ctl.autoRotate = doner; const h = ctl.update(); cizer.render(sahne, kam); if (h || doner) iste(); }
  ctl.addEventListener('change', iste);
  function boyut() { const g = alan.clientWidth || 960, y = Math.max(340, Math.min(innerHeight - 190, g * 0.62)); cizer.setPixelRatio(Math.min(2, devicePixelRatio)); cizer.setSize(g, y); kam.aspect = g / y; kam.updateProjectionMatrix(); iste(); }
  const isin = new THREE.Raycaster(), fare = new THREE.Vector2();
  cizer.domElement.addEventListener('pointermove', (ev) => {
    if (ev.buttons) return ipucuGizle();
    const r = cizer.domElement.getBoundingClientRect(); fare.set(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1); isin.setFromCamera(fare, kam);
    const h = isin.intersectObjects(sekil.children)[0]; if (!h) return ipucuGizle();
    let x = h.point.x / olcek.x + (sin.x[0] + sin.x[1]) / 2, y = -h.point.z / olcek.y + (sin.y[0] + sin.y[1]) / 2, z = h.point.y / olcek.z + (sin.z[0] + sin.z[1]) / 2, ad = '';
    if (h.instanceId !== undefined) { const v = veriler[h.object.userData.k]; [x, y, z] = [v.x[h.instanceId], v.y[h.instanceId], v.z[h.instanceId]]; ad = VERI.seriler[h.object.userData.k].ad; }
    ipucuGoster(ev, ad || VERI.seriler[0].ad, [[null, `x = ${bicimle(x, 4)}, y = ${bicimle(y, 4)}`], [null, `z = ${bicimle(z, 4)}`]]);
  });
  cizer.domElement.addEventListener('pointerleave', ipucuGizle);
  if (VERI.seriler.length > 1) VERI.seriler.forEach((s, k) => { const i = E('i'); i.style.background = `var(--s${k + 1})`; const d = E('button', { type: 'button', 'aria-pressed': 'true', onclick() { acik[k] = !acik[k]; d.setAttribute('aria-pressed', acik[k]); sekiller(); iste(); } }, i, s.ad); efsane.append(d); });
  K.append(E('div', { className: 'ust' }, E('h1', { textContent: VERI.baslik || document.title }),
    E('button', { type: 'button', textContent: TR ? 'Görünümü sıfırla' : 'Reset view', onclick() { kam.position.set(...ilk); ctl.target.set(0, 0, 0); ctl.update(); iste(); } }),
    E('button', { type: 'button', textContent: TR ? 'Döndür' : 'Rotate', 'aria-pressed': 'false', onclick(ev) { doner = !doner; ev.currentTarget.setAttribute('aria-pressed', doner); iste(); } }),
    E('button', { type: 'button', textContent: 'PNG', onclick() { cizer.render(sahne, kam); cizer.domElement.toBlob((b) => indir(dosyaAdi() + '.png', b)); } }),
    E('button', { type: 'button', textContent: 'STL', title: TR ? '3B yazıcı ve CAD için' : 'For 3D printing and CAD', hidden: VERI.tur === 'nokta3b', onclick: () => indir(dosyaAdi() + '.stl', new EKLENTI.STLExporter().parse(sekil)) }), temaDugmesi()),
  VERI.kaydirici.length ? kaydiriciKur(VERI.kaydirici, p, () => { hesapla(); sinirla(); boya(); }) : '', efsane, alan,
  E('p', { className: 'not', textContent: TR ? 'Sürükleyince döner, tekerlek yakınlaştırır, sağ tuşla kayar.' : 'Drag to rotate, scroll to zoom, right-drag to pan.' }));
  hesapla(); sinirla(); boya(); boyut(); addEventListener('resize', boyut); temaDinle(boya);
})();
