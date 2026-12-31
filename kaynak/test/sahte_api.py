"""Test için OpenAI uyumlu sahte sunucu: akışlı sohbet, araç çağrısı, gömme, şartlar."""
import hashlib, json, re, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
SART = {"accepted": False}
KAYIT = []
SENARYO = {}
def gom(t):
    v=[0.0]*64
    for k in re.findall(r"\w+",t.lower()): v[int(hashlib.md5(k[:6].encode()).hexdigest(),16)%64]+=1
    n=sum(x*x for x in v)**.5 or 1
    return [x/n for x in v]
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def j(self,d,c=200):
        b=json.dumps(d).encode(); self.send_response(c); self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def yetki(self):
        if self.headers.get("Authorization")!="Bearer test-anahtar": self.j({"error":{"message":"Invalid API key"}},401); return False
        return True
    def do_GET(self):
        if self.path=="/kayit": return self.j(KAYIT)
        if not self.yetki(): return
        if self.path.endswith("/models"): return self.j({"data":[{"id":"sahte-model"},{"id":"sahte-embedding"}]})
        if self.path.endswith("/terms/status"): return self.j({"accepted":SART["accepted"],"current_version":"1.0"})
        if self.path.endswith("/terms/text"): return self.j({"version":"1.0","text":"Örnek kullanım şartları metni. "*60})
        self.j({"error":"yok"},404)
    def do_POST(self):
        ham=self.rfile.read(int(self.headers["Content-Length"]))
        if self.path.endswith("/audio/transcriptions"):
            KAYIT.append({"ses":len(ham),"model":b"qwen3-asr" in ham}); return self.yetki() and self.j({"text":"Merhaba, bu bir ses kaydıdır."})
        g=json.loads(ham)
        if self.path=="/senaryo": SENARYO.clear(); SENARYO.update(g); KAYIT.clear(); return self.j({})
        if not self.yetki(): return
        if self.path.endswith("/terms/accept"): SART["accepted"]=True; return self.j({"ok":True})
        if self.path.endswith("/ocr"): KAYIT.append({"ocr":g["model"],"tur":g["image"][:22]}); return self.j({"model":g["model"],"text":"Taranmış sayfanın tanınan metni burada yer alır, yeterince uzundur."})
        if self.path.endswith("/audio/speech"):
            self.send_response(200); self.send_header("Content-Type","audio/wav"); self.end_headers(); return self.wfile.write(b"RIFFdeneme")
        if self.path.endswith("/rerank"): return self.j({"results":[{"index":i,"relevance_score":1/(i+1)} for i in range(len(g["documents"]))]})
        if self.path.endswith("/embeddings"): return self.j({"data":[{"index":i,"embedding":gom(t)} for i,t in enumerate(g["input"])]})
        KAYIT.append(g)
        ms=g["messages"]; son=ms[-1]; sis=str(ms[0].get("content"))
        if "graphic designer" in sis: return self.j({"choices":[{"message":{"content":"```svg\n"+open("/tmp/z/gorsel-uretici/ornek.svg").read()+"\n```"}}]})
        if not g.get("stream"):
            t="\n".join(str(m.get("content")) for m in ms)
            if "entity" in t.lower() and "---Role---" in t and "extract" in t.lower():
                return self.j({"choices":[{"message":{"content":"entity<|#|>Karadeniz<|#|>location<|#|>Kuzeyde bir deniz\nentity<|#|>Trabzon<|#|>location<|#|>Bir şehir\nrelation<|#|>Trabzon<|#|>Karadeniz<|#|>kıyı<|#|>Trabzon Karadeniz kıyısındadır\n<|COMPLETE|>"}}]})
            if "keyword" in t.lower() and "high_level" in t: return self.j({"choices":[{"message":{"content":'{"high_level_keywords":["şehir"],"low_level_keywords":["Trabzon"]}'}}]})
            return self.j({"usage":{"prompt_tokens":len(t)//4,"completion_tokens":12},"choices":[{"message":{"content":"MODEL="+g["model"]+" BAGLAM_UZUNLUGU="+str(len(t))+" VAR="+str("Trabzon" in t)}}]})
        # akış: son kullanıcı mesajından sonraki araç mesajı sayısına göre senaryo adımı
        k=next(i for i in range(len(ms)-1,-1,-1) if ms[i]["role"]=="user")
        adim=sum(1 for m in ms[k:] if m["role"]=="assistant")
        ad=next((a for a in SENARYO if a in str(ms[k]["content"])),None)
        ad=SENARYO.get(ad,[{"metin":"Merhaba! Nasıl yardımcı olabilirim?"}]); a=ad[min(adim,len(ad)-1)]
        self.send_response(200); self.send_header("Content-Type","text/event-stream"); self.end_headers()
        def y(d,fr=None): self.wfile.write(("data: "+json.dumps({"choices":[{"index":0,"delta":d,"finish_reason":fr}]})+"\n\n").encode()); self.wfile.flush()
        for p in re.findall(r"\S+\s*",a.get("metin","")): y({"content":p}); time.sleep(a.get("bekle",0.005))
        for i,c in enumerate(a.get("araclar",[])):
            y({"tool_calls":[{"index":i,"id":f"c{adim}_{i}","type":"function","function":{"name":c["ad"],"arguments":""}}]})
            s=json.dumps(c["args"],ensure_ascii=False)
            for q in range(0,len(s),40): y({"tool_calls":[{"index":i,"function":{"arguments":s[q:q+40]}}]})
        y({},"tool_calls" if a.get("araclar") else "stop"); self.wfile.write(b"data: "+json.dumps({"choices":[],"usage":{"prompt_tokens":1840,"completion_tokens":60,"prompt_tokens_details":{"cached_tokens":1200}}}).encode()+b"\n\n"); self.wfile.write(b"data: [DONE]\n\n")
if __name__=="__main__": ThreadingHTTPServer(("127.0.0.1",int(sys.argv[1])),H).serve_forever()
