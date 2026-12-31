import json,subprocess,shutil,sys,time
from pathlib import Path
K=Path(__file__).parent.parent/"extension/python/evren_rag.py"; R=Path("/tmp/ragdepo"); shutil.rmtree(R,ignore_errors=True)
Path("/tmp/is/not.md").write_text("Trabzon, Karadeniz kıyısında bir şehirdir. Sümela Manastırı Maçka ilçesindedir.\n\n"+"Öğrenci yönetmeliği 12. madde kayıt yenilemeyi anlatır. "*5,encoding="utf8")
L={"base_url":"http://127.0.0.1:8099/v1","api_key":"test-anahtar"}
def c(motor,**k):
    t=time.time(); py="/tmp/ragvenv/bin/python" if motor=="raganything" else "/tmp/skvenv/bin/python"
    r=subprocess.run([py,"-I","-X","utf8",K],input=json.dumps({"kok":str(R),"koleksiyon":"Şehir Notları","motor":motor,"llm":{**L,"model":"sahte-model"},"gomme":{**L,"model":"sahte-embedding","boyut":64},**k}),capture_output=True,text=True)
    print(motor,k.get("eylem"),round(time.time()-t,1),"sn",r.stdout[:400] or r.stderr[-1500:]); return r
c("basit",eylem="ekle",dosya="/tmp/is/not.md"); c("basit",eylem="sorgu",soru="Sümela nerede?"); c("basit",eylem="gomme_test"); c("basit",eylem="liste")
if len(sys.argv)>1:
    c("raganything",eylem="sorgu",soru="Trabzon nerede?")
    r=c("raganything",eylem="ekle",dosya="/tmp/is/not.md"); print(r.stderr[-1200:]); r=c("raganything",eylem="sorgu",soru="Trabzon nerede?"); print(r.stderr[-800:])
    r=c("raganything",eylem="ekle",dosya="/tmp/is/ciktilar/Evren Deneme Raporu.pdf"); print(r.stderr[-900:])
