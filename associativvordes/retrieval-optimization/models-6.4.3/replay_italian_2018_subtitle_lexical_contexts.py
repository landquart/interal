"""Case-preserving Italian OPUS archive replay using official member checksums."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
import json,struct,zlib
from zipfile import ZipFile
import reconstruct_open_subtitles_2016_spanish_title_sample as upstream

URL="https://object.pouta.csc.fi/OPUS-OpenSubtitles/v2018/xml/it.zip"
SIZE=6246572290
CENTRAL=6224612390
ETAG='"20019716cde68cbbfc081e23feb36e66"'
W=set("non di che il e la un per una sono processo processi modello modelli nazionale nazionali struttura strutture".split())
WB={x.encode() for x in W}
CONTEXTS={
 b"processi":{b"i",b"dei",b"nei",b"questi"},
 b"modelli":{b"i",b"dei",b"nei",b"questi"},
 b"nazionale":{b"squadra",b"governo",b"territorio",b"inno",b"esercito",b"livello",b"interesse"},
 b"nazionali":{b"squadre",b"governi",b"territori",b"inni",b"eserciti",b"livelli",b"interessi"},
}
def fetch(a,b,rows):
    buf=upstream.get(a,b);c=Counter();examples=[];maybe=Counter();n=0
    for q in rows:
        x=q.header_offset-a
        h=struct.unpack_from("<4s5H3I2H",buf,x)
        if h[0]!=b"PK\x03\x04":raise ValueError("wrong official IT ZIP member header")
        y=x+30+h[-2]+h[-1]
        body=zlib.decompress(buf[y:y+q.compress_size],-15)
        if len(body)!=q.file_size or zlib.crc32(body)!=q.CRC:raise ValueError("original IT subtitle member CRC drift")
        end=0;prev=b""
        for m in upstream.TOK.finditer(body):
            w=m[1];lower=w.lower();n+=1
            if lower in WB:c[lower.decode()]+=1
            if w in CONTEXTS and prev in CONTEXTS[w] and not body[end:m.start()].strip():
                maybe[w.decode()]+=1
                if len(examples)<6:examples.append([q.filename,m.start(),w.decode(),prev.decode()])
            prev=lower;end=m.end()
    return dict(documents=len(rows),words=n,normalized=dict(c),adjacent_pos_contexts=dict(maybe),loci=examples)

def go(w,index,wordforms):
    if index.stat().st_size!=SIZE:raise ValueError("foreign central directory")
    with ZipFile(index) as z:
        first={};a=z.infolist()
        if len(a)!=190680:raise ValueError("wrong Italian ZIP64 census")
        for q in a:
            if q.filename.startswith("OpenSubtitles/xml/it/") and q.filename.endswith(".xml"):
                first.setdefault(q.filename.rsplit("/",1)[0].lower(),q)
    if len(first)!=55829:raise ValueError("different title selection universe")
    batch=[]
    for q in sorted(first.values(),key=lambda e:e.header_offset):
        a=q.header_offset;b=min(CENTRAL,a+q.compress_size+1200)
        if batch and a-batch[-1][1]<4*1024*1024 and b-batch[-1][0]<=64*1024*1024:
            prev=batch[-1];batch[-1]=(prev[0],max(b,prev[1]),prev[2]+[q])
        else:batch.append((a,b,[q]))
    upstream.URL=URL
    p=w/"opus2018-it-exact-case-context-checkpoint.json"
    got={x["batch"]:x for x in json.loads(p.read_text())} if p.exists() else {}
    if any(not 0<=i<len(batch) or x["documents"]!=len(batch[i][2]) for i,x in got.items()):
        raise ValueError("checkpoint no longer matches verified article ranges")
    with ThreadPoolExecutor(max_workers=4) as e:
        jobs={e.submit(fetch,*x):i for i,x in enumerate(batch) if i not in got}
        for f in as_completed(jobs):
            i=jobs[f];got[i]=dict(f.result(),batch=i)
            if len(got)%5==0 or len(got)==len(batch):
               tmp=p.with_suffix(".unfinished")
               tmp.write_text(json.dumps([got[i] for i in sorted(got)],ensure_ascii=False)+"\n")
               tmp.replace(p)
               print("Italian XML",len(got),"/",len(batch),flush=True)
    a=Counter();b=Counter()
    for r in got.values():
        a.update(r["normalized"]);b.update(r["adjacent_pos_contexts"])
    prior={q[0]:int(q[1]) for ln in wordforms.open() if (q:=ln.strip().rsplit(" ",1)) and q[0] in W}
    comparison={s:[a[s],prior[s]] for s in sorted(prior)}
    r=dict(official_source=URL,pinned_original_identity=ETAG,full_crc_verified_unique_films=sum(x["documents"] for x in got.values()),
      total_XML_word_tags=sum(x["words"] for x in got.values()),independent_spelling_controls=comparison,
      matched_all_candidate_controls=len(comparison)==len(W) and all(x[0]==x[1] for x in comparison.values()),
      case_preserving_strict_adjacent_loci=dict(b),frequency_not_assigned_by_this_retrieval=True,production_changed=False)
    (w/"opus2018-it-exact-case-context-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","index","wordforms"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();go(a.work,a.index,a.wordforms)
