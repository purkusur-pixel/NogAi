"""rapor_doldur denemesi: gerçek tarayıcı, sahte rapor sitesi.  xvfb-run -a <playwright kurulu python> test/toplu_deneme.py"""
import http.server, json, os, subprocess, sys, tempfile, threading, urllib.parse, pathlib
E = pathlib.Path(__file__).resolve().parent.parent / 'extension'
P = [str(E / 'python'), str(E / 'skills/tarayici/scripts')]
k = tempfile.mkdtemp(); os.environ['XDG_DATA_HOME'] = k + '/v'; os.environ['PYTHONDONTWRITEBYTECODE'] = '1'; os.chdir(k)
AD = ['A.1.1. Yönetim modeli', 'A.2.1. Misyon ve vizyon', 'B.1.1. Hizmet içi eğitim', 'C.1.1. Uzay çalışmaları', 'D.1.1. Arşiv']
D = [{'metin': '', 'duzey': '1', 'kanit': ''} for _ in AD]; D[3]['metin'] = 'Eski elle yazılmış metin'; KAY = []; GON = []
SORU = {1: 'Kaydedilsin mi?', 4: 'Rapor onaya gönderilecek, emin misiniz?'}
def rapor():
    b = ''
    for i, d in enumerate(D):
        s = ''.join(f"<option {'selected' if str(n) == d['duzey'] else ''} value={n}>{n}. seviye</option>" for n in range(1, 6))
        soru = f"if(!confirm('{SORU[i]}'))return false;" if i in SORU else ''
        b += f'''<h3>{AD[i]}</h3><form method=post action="/kaydet?i={i}" onsubmit="{soru}document.getElementById('t{i}').value=document.getElementById('f{i}').contentDocument.body.innerHTML">
<iframe id=f{i} style="height:80px" srcdoc='<body contenteditable=true aria-label="Zengin metin">{d['metin']}</body>'></iframe><textarea name=metin id=t{i} style="display:none"></textarea>
<select name=duzey id="{i}d">{s}</select><input name=kanit placeholder="Kanıt" value="{d['kanit']}"><button>Kaydet</button></form>'''
    return '<h1>KİDR</h1>' + ('<div class=alert>Kayıt başarılı</div>' if KAY else '') + b + '<form method=post action=/gonder><button>Raporu Gönder</button></form>'
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s): s.send_response(200); s.send_header('Content-Type', 'text/html;charset=utf-8'); s.end_headers(); s.wfile.write(('<meta charset=utf8><title>KİDR</title>' + rapor()).encode())
    def do_POST(s):
        q = urllib.parse.parse_qs(s.rfile.read(int(s.headers['content-length'])).decode())
        if s.path == '/gonder': GON.append(1)
        else: i = int(s.path[-1]); KAY.append(i); D[i] = {a: q.get(a, [''])[0] for a in D[i]}
        s.send_response(302); s.send_header('Location', '/r'); s.end_headers()
h = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); threading.Thread(target=h.serve_forever, daemon=True).start()
R = f'http://127.0.0.1:{h.server_port}/r'
K = f'import sys,json;sys.path[:0]={P!r};from tarayici import *;from form_toplu import *;g=json.loads(sys.argv[1]);print(globals()[g.pop("f")](**g))'
def d(**g):
    r = subprocess.run([sys.executable, '-c', K, json.dumps(g)], capture_output=True, text=True, timeout=110); o = r.stdout or r.stderr[-900:]; print(o[:1800], '\n--'); return o
b = lambda i, m, dz: {'baslik': AD[i], 'alanlar': [{'alan': 'metin düzenleyici', 'deger': m}, {'alan': 'select', 'deger': dz}, {'alan': 'Kanıt', 'deger': R + '#k'}]}
try:
    d(f='tarayici_kullan', url=R, adimlar=[{'eylem': 'alanlar'}])
    o = d(f='rapor_doldur', bolumler=[b(i, f'Birimimizde {AD[i]} yürütülür.\n\n[Kanıt sayfası]({R})', '2. seviye') for i in range(5)] + [{'baslik': 'Z.9 Yok', 'alanlar': [{'deger': 'x'}]}], beklenen_site='127.0.0.1')
    assert KAY == [0, 1, 2], KAY
    assert all(D[i]['duzey'] == '2' and f'<a href="{R}">' in D[i]['metin'] and D[i]['kanit'] for i in range(3)), D
    assert D[3]['metin'] == 'Eski elle yazılmış metin' and 'alan dolu' in o and 'Z.9 Yok: YAPILAMADI' in o
    assert not GON and '3/6' in o, o
    assert 'D.1.1' not in pathlib.Path('rapor-ilerleme.md').read_text()
    o = d(f='rapor_doldur', bolumler=[b(3, 'Birimimizde uzay çalışması yoktur.', '1. seviye')], uzerine_yaz=True); assert KAY == [0, 1, 2, 3] and 'Eski' not in D[3]['metin'], D[3]
    o = d(f='rapor_doldur', bolumler=[{**b(0, 'x', '1'), 'kaydet_secici': 'text=Raporu Gönder'}], uzerine_yaz=True); assert not GON and 'YAPILAMADI' in o
    o = d(f='rapor_doldur', bolumler=[b(0, 'x', '1')], beklenen_site='baska.edu.tr'); assert 'kullanıcı izni' in o and len(KAY) == 4
    print(pathlib.Path('rapor-ilerleme.md').read_text()); print('toplu doldurma denemesi tamam')
finally:
    d(f='tarayici_kullan', adimlar=[{'eylem': 'kapat'}])
