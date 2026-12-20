#!/usr/bin/env python3
"""Independent Stage2 byte and document coverage verification using the system zstd decoder."""
import argparse,collections,hashlib,json,re,subprocess,unicodedata
from pathlib import Path
C=collections.Counter
Q={'conversation':3_000_000,'speech':3_000_000,'journalism':4_000_000,'fiction':5_000_000,'encyclopedia':5_000_000,'news':10_000_000,'blog':10_000_000,'forum':10_000_000}
WORD=re.compile(r"[^\W\d_]+(?:[’'][^\W\d_]+)*|\d+(?:[.,]\d+)*")
def h(s):return hashlib.sha256(s).hexdigest()
def run(path):
    f=path/'clean-manifest.json';m=json.loads(f.read_text());ids={};full=set();norm=set();counts=C();docs=C();haveq=set();wantq=set()
    for b in sorted(m['blocks'],key=lambda x:x['block']):
        p=path/b['filename']
        if hashlib.file_digest(p.open('rb'),'sha256').hexdigest()!=b['sha256']:raise ValueError('compressed SHA')
        checks=hashlib.sha256();part=0;words=0;gs=set()
        with subprocess.Popen(['zstd','-qd','-c','--',str(p)],stdout=subprocess.PIPE) as z:
            for row in z.stdout:
                checks.update(row);d=json.loads(row);t=d['text'];k=d['id'];g=d['genre'];n=len(WORD.findall(t));hh=h(t.encode());nfc=h(' '.join(unicodedata.normalize("NFKC",t).casefold().split()).encode())
                if hh!=d['sha256'] or n!=d['words'] or k in ids or hh in full or nfc in norm:raise ValueError('word count / hash / duplicate')
                if not d.get('license') or len(d['original_text_sha256'])!=64 or not d.get('attribution'):raise ValueError('provenance lost')
                if any(not (0<=a<e<=len(t)) for a,e,*_ in d['stage2_technical_spans']):raise ValueError('invalid original offset')
                if g=='forum':
                    tid=d.get('thread_id')
                    if not tid:raise ValueError('thread lost')
                    if tid==k:haveq.add(k)
                    else:wantq.add(tid)
                ids[k]=b['block'];full.add(hh);norm.add(nfc);counts[g]+=n;docs[g]+=1;part+=1;words+=n;gs.add(g)
            if z.wait():raise ValueError('zstd decode')
        if checks.hexdigest()!=b['jsonl_sha256'] or words!=b['preliminary_words'] or part!=b['documents'] or sorted(gs)!=b['genres']:raise ValueError('shard manifest reconciliation')
    if counts!=Q or not (len(ids)==len(full)==len(norm)) or wantq-haveq:raise ValueError('overall quotas / duplicates / thread coverage')
    return {'verification':'independent streaming zstd and full exact Unicode hash','blocks':len(m['blocks']),'documents':len(ids),'clean_words':sum(counts.values()),'no_repeat_ids_or_exact_or_normalized_texts':True,'quotas_checked':counts,'docs_by_genre':docs,'forum_answers_without_questions':0,'locked_clean_manifest_sha256':h(f.read_bytes())}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('stage2',type=Path);a.add_argument('out',type=Path);x=a.parse_args();d=run(x.stage2);x.out.write_text(json.dumps(d,indent=2,sort_keys=True)+'\n');print(json.dumps(d,sort_keys=True))

