"""CPU contextual encoder comparison, development only. No score grants membership."""
import hashlib, json, os, pathlib, sys, urllib.request, time
from importlib.metadata import version
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
MODEL="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
REVISION="a3ded7f4d0d725c6fc251504622d65b2516a3aa1"
FILES={"onnx/model_quint8_avx2.onnx":"98a01d88b7de996cdea58c32ca71208c09968d143798814b2ea09d3439dc334f","tokenizer.json":"2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8"}
source=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);cache=pathlib.Path(sys.argv[3]);cache.mkdir(parents=True,exist_ok=True)
data=json.loads(source.read_text());assert data["independentTestUsed"] is False
rows=data["rows"];assert len(rows)==93 and all(r["role"]=="development_diagnostic" for r in rows)
def filehash(p):
    with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
files={}
try:
    for name,pin in FILES.items():
        path=cache/pathlib.Path(name).name
        if not path.exists():
            tmp=path.with_suffix(".partial")
            request=urllib.request.Request(f"https://huggingface.co/{MODEL}/resolve/{REVISION}/{name}",headers={"User-Agent":"Interal-stage53-development"})
            with urllib.request.urlopen(request,timeout=90) as r,open(tmp,"wb") as w:
                while chunk:=r.read(1048576):w.write(chunk)
            tmp.replace(path)
        h=filehash(path)
        if pin and h!=pin:raise ValueError("model SHA256 mismatch")
        files[name]={"sha256":h,"bytes":path.stat().st_size}
except (OSError,ValueError) as e:
    result={"schema":"stage53-model-experiment/1","status":"blocked_source_download","reason":str(e),"model":MODEL,"revision":REVISION,"files":files,"independentTestUsed":False,"establishesMembership":False}
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n");print("stage53 encoder "+json.dumps(result,ensure_ascii=False));sys.exit(0)
tokenizer=Tokenizer.from_file(str(cache/"tokenizer.json"));tokenizer.enable_truncation(max_length=128);tokenizer.enable_padding(pad_id=1,pad_token="<pad>")
opts=ort.SessionOptions();opts.intra_op_num_threads=2;opts.inter_op_num_threads=1
session=ort.InferenceSession(str(cache/"model_quint8_avx2.onnx"),sess_options=opts,providers=["CPUExecutionProvider"])
names={i.name for i in session.get_inputs()}
memo={};started=time.monotonic()
def encode(items):
    missing=list(dict.fromkeys(t for t in items if t not in memo))
    for k in range(0,len(missing),12):
        batch=missing[k:k+12];enc=tokenizer.encode_batch(batch)
        ids=np.asarray([e.ids for e in enc],dtype=np.int64);mask=np.asarray([e.attention_mask for e in enc],dtype=np.int64)
        available={"input_ids":ids,"attention_mask":mask,"token_type_ids":np.asarray([e.type_ids for e in enc],dtype=np.int64)}
        hidden=session.run(None,{n:available[n] for n in names})[0]
        if hidden.ndim==3:
            v=(hidden*mask[...,None]).sum(1)/np.maximum(mask.sum(1,keepdims=True),1)
        elif hidden.ndim==2:v=hidden
        else:raise ValueError("unexpected encoder output")
        v=v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-12)
        for t,x in zip(batch,v,strict=True):memo[t]=x
    return np.stack([memo[t] for t in items])
def sim(a,b):
    return float(np.clip(np.dot(a,b),-1,1))
targets=[r["target"] for r in rows]
gloss=[r["definition"] for r in rows]
contexts=[r["lemma"]+": "+r["definition"]+". "+r["documentaryContext"] for r in rows]
A,B,C,D,E=encode(targets),encode(gloss),encode(contexts),encode([r["lemma"]+": "+r["definition"] for r in rows]),encode([r["documentaryContext"] or r["definition"] for r in rows])
METHODS=["gloss_cosine","context_cosine","lemma_gloss_cosine","documentary_cosine","late_mean","late_max","late_min"]
predictions=[{"id":r["id"],"language":r["language"],"familyId":r["familyId"],"reference":r["reference"],"gloss_cosine":sim(a,b),"context_cosine":sim(a,c),"lemma_gloss_cosine":sim(a,d),"documentary_cosine":sim(a,e),"late_mean":(sim(a,b)+sim(a,e))/2,"late_max":max(sim(a,b),sim(a,e)),"late_min":min(sim(a,b),sim(a,e))} for r,a,b,c,d,e in zip(rows,A,B,C,D,E,strict=True)]
def metrics(rs,key):
    p=[r[key] for r in rs if r["reference"]=="confirmed"];n=[r[key] for r in rs if r["reference"]=="rejected"]
    if not p or not n:return {"positive":len(p),"negative":len(n),"auc":None,"thresholds":[]}
    auc=sum((a>b)+.5*(a==b) for a in p for b in n)/(len(p)*len(n))
    table=[]
    for threshold in [.25,.5,.75]:
        tp=sum(x>=threshold for x in p);fp=sum(x>=threshold for x in n);fn=len(p)-tp
        table.append({"diagnosticThreshold":threshold,"tp":tp,"fp":fp,"fn":fn,"precision":tp/(tp+fp) if tp+fp else None,"recall":tp/len(p),"f1":2*tp/(2*tp+fp+fn)})
    return {"positive":len(p),"negative":len(n),"auc":auc,"thresholds":table}
ranking=[]
for item in data["senseRanking"]:
    a=encode([item["query"]])[0];b=encode(item["alternatives"])
    scores=[sim(a,x) for x in b];order=sorted(range(len(scores)),key=lambda i:(-scores[i],i))
    ranking.append({**item,"scores":scores,"order":order,"rank":order.index(item["selected"])+1})
result={"schema":"stage53-model-experiment/1","status":"completed","model":MODEL,"revision":REVISION,"files":files,"inputSHA256":filehash(source),"configuration":{"pooling":"attention-mask mean pooling, L2 normalization","maxLength":128,"batch":12,"threads":2,"quantization":"quint8 AVX2","packages":{p:version(p) for p in ["numpy","onnxruntime","tokenizers"]}},"elapsedSeconds":time.monotonic()-started,"metrics":{k:metrics(predictions,k) for k in METHODS},"byLanguage":{l:{k:metrics([r for r in predictions if r["language"]==l],k) for k in METHODS} for l in ["en","de","fr","es","it","ru"]},"byFamily":{f:{k:metrics([r for r in predictions if r["familyId"]==f],k) for k in METHODS} for f in sorted(set(r["familyId"] for r in predictions))},"senseRanking":{"total":len(ranking),"top1":sum(r["rank"]==1 for r in ranking),"mrr":sum(1/r["rank"] for r in ranking)/len(ranking),"scope":"editorial selected reading alternatives, not automatic native identity or independent gold","rows":ranking},"predictions":predictions,"independentTestUsed":False,"establishesMembership":False,"affectsA":False,"thresholdPolicy":"Pre-existing diagnostic thresholds only; no membership or A threshold, no validation/test access."}
if len(sys.argv)>4:
    import importlib.util
    spec=importlib.util.spec_from_file_location('pud_context',pathlib.Path(__file__).with_name('pud-context.py'))
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    context=module.run(rows,predictions,A,B,encode,sim,metrics,pathlib.Path(sys.argv[4]))
    out.with_name('pud-context.json').write_text(json.dumps(context,ensure_ascii=False,indent=2)+"\n")
    print("stage53 pud "+json.dumps({k:v for k,v in context.items() if k not in ['rows','sourceReceipts','uncovered','byLanguage']},ensure_ascii=False))
out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
print("stage46 encoder "+json.dumps({k:v for k,v in result.items() if k not in ["predictions","byLanguage","byFamily","senseRanking"]}|{"senseRanking":{k:v for k,v in result["senseRanking"].items() if k!="rows"}},ensure_ascii=False))
