"""Numerical checks on pinned French OPUS archive ranges for exact sure-adjective contexts."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor,as_completed
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json,re,struct,subprocess,zlib
from reconstruct_open_subtitles_2016_spanish_title_sample import TOK

URL="https://object.pouta.csc.fi/OPUS-OpenSubtitles/v2018/xml/fr.zip"
ETAG='"a5cb40e89e1c3e7ae9f1aa75204ab9ed"'
SIZE=6311975458
START=6289795477
DIR="8c06f8b6528815d3120e7966b5fb87cc24b33e65abfbcbe931504b78554713e1"
WORDS={s.encode() for s in "je tu il elle nous vous ils elles suis es est sommes êtes sont étais était étions étiez étaient être été n’était sûre sûr sûrs sûres sécurité assurer assurances assurance que de le la et pas non les dans oui à".split()}
ADJECTIVES={s.encode() for s in "sûr sûre sûrs sûres".split()}
COPULAS={s.encode() for s in "suis es est sommes êtes sont étais était étions étiez étaient être été".split()}
CONTROL=set("je de le la et pas non les dans oui à sûr sûre sûrs sûres sécurité assurer assurance".split())

def source(a,b):
    c=subprocess.run(["curl","-fLsS","--retry","2","--max-time","120","--max-filesize",str(b-a),
          "-r",f"{a}-{b-1}","-D","/dev/stderr",URL],capture_output=True,check=True)
    if len(c.stdout)!=b-a or ETAG.encode() not in c.stderr or not re.search(rb"(?im)^HTTP/2 206\b",c.stderr):
        raise ValueError(("incorrect verified request range",a,b))
    return c.stdout

def analyze(a,b,rows):
    blob=source(a,b); forms=Counter();contexts=Counter();docs=0;n=0
    for q in rows:
        x=q.header_offset-a
        hd=struct.unpack_from("<4s5H3I2H",blob,x)
        if hd[0]!=b"PK\x03\x04" or hd[3]!=8:raise ValueError("original local member header changed")
        y=x+30+hd[-2]+hd[-1]
        src=zlib.decompress(blob[y:y+q.compress_size],-15)
        if len(src)!=q.file_size or zlib.crc32(src)!=q.CRC:raise ValueError("selected member CRC fails")
        docs+=1;end=0;prev=b""
        for m in TOK.finditer(src):
            s=m[1]
            if not s:continue
            n+=1
            ws=s.lower()
            if ws in WORDS:forms[ws.decode()]+=1
            # Exact written forms, a preceding unambiguous copula, and no
            # intervening markup that would cross a sentence boundary.
            if s in ADJECTIVES and prev in COPULAS and not src[end:m.start()].strip():
                contexts[s.decode()]+=1
            prev=ws;end=m.end()
    return dict(verified_documents=docs,xml_word_tags=n,source_control_counts=dict(forms),strict_adjacent_copula_context_counts=dict(contexts))

def run(work,index,original,max_new):
    with index.open("rb") as f:
        if index.stat().st_size!=SIZE:raise ValueError("different sparse public ZIP")
        f.seek(START)
        if sha256(f.read()).hexdigest()!=DIR:raise ValueError("unverified French central directory")
    first={}
    with ZipFile(index) as z:
        entries=z.infolist()
        if len(entries)!=193997:raise ValueError("official archive member count changed")
        for q in entries:
            if q.filename.startswith("OpenSubtitles/xml/fr/") and q.filename.endswith(".xml"):
                first.setdefault(q.filename.rsplit("/",1)[0].casefold(),q)
    if len(first)!=66677:raise ValueError("first-document title inventory differs")
    batches=[]
    for q in sorted(first.values(),key=lambda x:x.header_offset):
        a=q.header_offset;b=min(START,a+q.compress_size+1200)
        if batches and a-batches[-1][1]<=3*1024*1024 and b-batches[-1][0]<=32*1024*1024:
            a0,b0,xs=batches[-1];batches[-1]=(a0,max(b,b0),xs+[q])
        else:batches.append((a,b,[q]))
    approved={l.split()[0]:int(l.split()[1]) for l in original.read_text().splitlines() if l.split() and l.split()[0] in CONTROL}
    file=work/"fr-opus-first-title-context-progress.json"; received={}
    if file.exists():received={a["batch"]:a for a in json.loads(file.read_text())}
    if any(not 0<=k<len(batches) or len(batches[k][2])!=v["verified_documents"] for k,v in received.items()):
        raise ValueError("prior independently verified archive range is stale")
    manifest=sha256(json.dumps([(a,b,len(q)) for a,b,q in batches]).encode()).hexdigest()
    missing=[i for i in range(len(batches)) if i not in received]
    def note():
        counts=Counter();adj=Counter();nd=0
        for r in received.values():counts.update(r["source_control_counts"]);adj.update(r["strict_adjacent_copula_context_counts"]);nd+=r["verified_documents"]
        if any(counts[w]>k for w,k in approved.items()):raise ValueError("selected range's spellings exceed the frozen source")
        control={w:[counts[w],n] for w,n in sorted(approved.items())}
        complete=len(received)==len(batches)
        p=dict(original_public_identity=ETAG,sparse_directory_sha256=DIR,all_ranges_manifest_sha256=manifest,
               crc_checked_title_members=nd,all_first_title_members=len(first),range_count_verified=len(received),all_ranges=len(batches),
               frozen_controls=control,strict_copula_adjectival_contexts=dict(adj),full_original_release_control_parity_verified=complete and all(a==b for a,b in control.values()),
               no_lexical_frequency_granted_until_source_parity=True,source_text_not_shared=True,production_changed=False)
        (work/"fr-opus-first-title-context-receipt.json").write_text(json.dumps(p,indent=2,sort_keys=True)+"\n")
        print(nd,len(received),len(batches),dict(adj),flush=True)
    if not missing:note();return
    with ThreadPoolExecutor(max_workers=3) as e:
        f={e.submit(analyze,*batches[i]):i for i in missing[:max_new]}
        for a in as_completed(f):
            k=f[a];received[k]=a.result()|dict(batch=k)
            tmp=file.with_suffix(".tmp");tmp.write_text(json.dumps(list(received.values()),ensure_ascii=False));tmp.replace(file)
            if len(received)%4==0:note()
    note()
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for z in ("work","index","original"):p.add_argument("--"+z,type=Path,required=True)
    p.add_argument("--max-new-ranges",type=int,default=8)
    a=p.parse_args();run(a.work,a.index,a.original,a.max_new_ranges)
