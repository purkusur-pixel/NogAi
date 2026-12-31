"""GitHub'daki açık depo, konu ve tartışmaları, V2EX'teki konuları açık API'lerinden okur. Giriş, çerez veya belirteç kullanmaz."""
from __future__ import annotations

import base64
import json
import re
import time
import urllib.error
import urllib.request
from urllib.parse import quote, urlencode

GH, V2 = "https://api.github.com", "https://www.v2ex.com/api"
SINIR = 1 << 20


class _Yonlenme(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith((GH + "/", "https://www.v2ex.com/")):     # başka sunucuya geçilmez
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _al(adres: str, ad: str):
    istek = urllib.request.Request(adres, headers={"User-Agent": "NogAiStudio", "Accept": "application/vnd.github+json" if adres.startswith(GH) else "application/json"})
    try:
        with urllib.request.build_opener(_Yonlenme).open(istek, timeout=30) as r:
            b = r.read(SINIR * 4 + 1)
    except urllib.error.HTTPError as e:
        if e.code in (403, 429) and e.headers.get("X-RateLimit-Remaining") == "0":
            dk = max(1, (int(e.headers.get("X-RateLimit-Reset") or 0) - int(time.time())) // 60 + 1)
            raise RuntimeError(f"GitHub'ın girişsiz okuma sınırı doldu (saatte 60 istek). Yaklaşık {min(dk, 60)} dakika sonra yeniden deneyin.") from None
        if e.code == 404:
            raise ValueError(f"{ad} üzerinde bulunamadı. Adres yanlış, silinmiş veya gizli olabilir.") from None
        raise RuntimeError(f"{ad} {e.code} yanıtı verdi.") from None
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
        raise RuntimeError(f"{ad} sunucusuna ulaşılamadı: {getattr(e, 'reason', e)}") from None
    if len(b) > SINIR * 4:
        raise RuntimeError("Yanıt çok büyük, okunmadı.")
    try:
        return json.loads(b)
    except ValueError:
        raise RuntimeError(f"{ad} anlaşılmayan yanıt verdi.") from None


def _kirp(m: str | None, n: int) -> str:
    m = re.sub(r"<!--.*?-->", "", m or "", flags=re.S).strip()
    return m if len(m) <= n else m[:n].rstrip() + f"\n[... {len(m) - n} karakter daha var]"


def _depo(s: str) -> str:
    m = re.fullmatch(r"(?:https?://)?(?:www\.)?(?:github\.com/)?([A-Za-z0-9-]{1,39})/([A-Za-z0-9._-]{1,100}?)(?:\.git)?(?:/.*)?", s.strip())
    if not m or set(m[2]) <= {"."}:
        raise ValueError("Depoyu sahibi/ad biçiminde veya GitHub adresiyle verin.")
    return f"{m[1]}/{m[2]}"


def _g(t: str | None) -> str:
    return (t or "")[:10]


def github_ara(sorgu: str, tur: str = "depo", adet: int = 10) -> str:
    adet = max(1, min(int(adet), 30))
    if tur == "depo":
        r = _al(f"{GH}/search/repositories?" + urlencode({"q": sorgu, "per_page": adet}), "GitHub")
        s = [f"- **{x['full_name']}** · {x['stargazers_count']} yıldız · {x.get('language') or 'dil yok'} · {((x.get('license') or {}).get('spdx_id') or 'lisans belirtilmemiş').replace('NOASSERTION', 'lisansı elle denetleyin')} · son değişiklik {_g(x.get('pushed_at'))}"
             + (" · ARŞİVLENMİŞ" if x.get("archived") else "") + f"\n  {_kirp(x.get('description'), 240)}\n  {x['html_url']}" for x in r["items"]]
    elif tur == "konu":
        if not re.search(r"\b(is|type):", sorgu):
            sorgu += " is:issue"
        r = _al(f"{GH}/search/issues?" + urlencode({"q": sorgu, "per_page": adet}), "GitHub")
        s = [f"- **{x['title']}** · {'açık' if x['state'] == 'open' else 'kapalı'} · {x.get('comments', 0)} yorum · {_g(x.get('created_at'))}\n  {x['html_url']}" for x in r["items"]]
    else:
        raise ValueError("tur: depo veya konu")
    return f"{r['total_count']} sonuç, ilk {len(s)}:\n" + "\n".join(s) if s else "Sonuç bulunamadı. Daha az veya İngilizce sözcükle deneyin."


def github_depo(depo: str, dosya: str = "") -> str:
    d = _depo(depo)
    if dosya:
        if ".." in dosya.split("/"):
            raise ValueError("Dosya yolu geçersiz.")
        x = _al(f"{GH}/repos/{d}/contents/{quote(dosya.strip('/'))}", "GitHub")
        if isinstance(x, list):
            return f"{d}/{dosya}:\n" + "\n".join(f"- {i['name']}{'/' if i['type'] == 'dir' else ''}" for i in x[:300])
        if x.get("encoding") != "base64":
            raise ValueError("Bu dosya metin olarak okunamıyor (çok büyük veya alt depo).")
        return f"{x['html_url']}\n\n" + _kirp(base64.b64decode(x["content"]).decode("utf-8", "replace"), 30000)
    x = _al(f"{GH}/repos/{d}", "GitHub")
    s = [f"# {x['full_name']}", _kirp(x.get("description"), 400), "", f"- Yıldız {x['stargazers_count']}, açık konu {x['open_issues_count']}, dil {x.get('language') or 'belirtilmemiş'}",
         f"- Lisans: {(x.get('license') or {}).get('name') or 'belirtilmemiş (izin verilmiş sayılmaz)'}", f"- Açılış {_g(x.get('created_at'))}, son gönderim {_g(x.get('pushed_at'))}" + (", ARŞİVLENMİŞ" if x.get("archived") else ""), f"- {x['html_url']}"]
    try:
        o = _al(f"{GH}/repos/{d}/readme", "GitHub")
        s += ["", "## README", _kirp(base64.b64decode(o["content"]).decode("utf-8", "replace"), 12000)]
    except ValueError:
        s += ["", "README yok."]
    return "\n".join(s)


def github_konu(adres: str, en_cok_yorum: int = 20) -> str:
    m = re.search(r"github\.com/([^/\s]+/[^/\s]+)/(?:issues|pull)/(\d+)", adres) or re.fullmatch(r"\s*([^/\s#]+/[^/\s#]+)#(\d+)\s*", adres)
    if not m:
        raise ValueError("Konu veya pull request adresini verin, örnek: https://github.com/sahip/depo/issues/12")
    d, n = _depo(m[1]), max(0, min(int(en_cok_yorum), 100))
    x = _al(f"{GH}/repos/{d}/issues/{m[2]}", "GitHub")
    s = [f"# {x['title']}", f"{'Pull request' if x.get('pull_request') else 'Konu'} · {'açık' if x['state'] == 'open' else 'kapalı'} · {x['user']['login']} · {_g(x['created_at'])} · {x['html_url']}", "", _kirp(x.get("body"), 6000)]
    if n and x.get("comments"):
        y = _al(f"{GH}/repos/{d}/issues/{m[2]}/comments?per_page={n}", "GitHub")
        s += ["", f"## Yorumlar ({len(y)} / {x['comments']}, eskiden yeniye)"] + [f"\n**{c['user']['login']}** ({_g(c['created_at'])}, {(c.get('reactions') or {}).get('+1', 0)} beğeni):\n{_kirp(c.get('body'), 1500)}" for c in y]
    return "\n".join(s)


def v2ex_oku(konu: str = "", liste: str = "gundem") -> str:
    if konu:
        m = re.search(r"/t/(\d+)", konu) or re.fullmatch(r"\s*(\d+)\s*", konu)
        if not m:
            raise ValueError("V2EX konu adresini veya numarasını verin.")
        x = _al(f"{V2}/topics/show.json?id={m[1]}", "V2EX")
        if not x:
            raise ValueError("Konu bulunamadı.")
        x, y = x[0], _al(f"{V2}/replies/show.json?topic_id={m[1]}&page=1", "V2EX")
        return "\n".join([f"# {x['title']}", f"{x['member']['username']} · {x['replies']} yanıt · https://www.v2ex.com/t/{m[1]}", "", _kirp(x.get("content"), 6000), "", "## Yanıtlar", *[f"- **{c['member']['username']}**: {_kirp(c.get('content'), 800)}" for c in y[:50]]])
    if liste not in ("gundem", "yeni"):
        raise ValueError("liste: gundem veya yeni")
    x = _al(f"{V2}/topics/{'hot' if liste == 'gundem' else 'latest'}.json", "V2EX")
    return "\n".join(f"- {i['title']} · {i['replies']} yanıt · {i['node']['title']} · https://www.v2ex.com/t/{i['id']}" for i in x[:30]) or "Liste boş."
