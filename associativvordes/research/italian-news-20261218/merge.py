"""Python 3.12. Run with source directory and empty output directory as arguments."""
import csv, subprocess, re, sys, hashlib, json, collections, unicodedata
from pathlib import Path
src,dst=map(Path,sys.argv[1:])
dst.mkdir(exist_ok=True,parents=True)
csv.field_size_limit(10000000)
def digest(s):
    return hashlib.sha256(s.encode()).digest()[:16]
def norm(s):
    return ' '.join(unicodedata.normalize('NFC',s).lower().split())
def lines():
    with subprocess.Popen(['zstdcat',src/'itnew.zst'],stdout=subprocess.PIPE,text=True,encoding='utf8') as proc:
        row={}
        import itertools
        for line in itertools.chain(proc.stdout, ['\n']):
            if line.startswith('# '):
                key,_,value=line[2:].rstrip('\n').partition(' = ')
                row[key]=value
            elif line=='\n' and row:
                yield 'leipzig',{'id':'L:'+row['sent_id'],'url':row.get('source'),'date':row.get('date'),'text':row['text']}
                row={}
        assert not row and proc.wait()==0
    for name in ['ilpost','fanpage']:
        for split in ['test','train','val']:
            with (src/f'{name}-{split}.csv').open(encoding='utf8',newline='') as f:
                for i,r in enumerate(csv.DictReader(f),1):
                    yield name,{'id':name[0].upper()+':'+split+':'+str(i),'text':r['source']}
words=re.compile(r"[^\W\d_]+(?:[’'][^\W\d_]+)*")
boundary=re.compile(r'(?<=[.!?])\s+(?=[A-ZÀ-Ö«“"])|[\r\n]+')
seen={}; spans={}; totals=collections.defaultdict(collections.Counter)
def emit(f,r):
    f.write(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n')
with (dst/'corpus.jsonl').open('w',encoding='utf8') as out,(dst/'duplicates.jsonl').open('w',encoding='utf8') as dup:
    for name,r in lines():
        ident=r['id']; text=r['text']; h=digest(norm(text)); t=totals[name];t['input']+=1
        if h in seen:
            t['duplicate_rows']+=1
            r.pop('text')
            emit(dup,dict(r,duplicate_of=seen[h]))
            continue
        seen[h]=ident
        # Keep original context. Store only non-overlapping excluded character ranges.
        cut=[]; start=0; n=0
        for end in [m.end() for m in boundary.finditer(text)]+[len(text)]:
            s=text[start:end];k=len(words.findall(s))
            if k>=12:
                key=digest(norm(s).replace('’',"'"))
                if key in spans:
                    prev=spans[key]
                    cut.append([start,end,prev])
                    t['repeated_passages']+=1;t['excluded_words']+=k
                    if prev[0]!=ident[0]:t['cross_source_passages']+=1
                    k=0
                else:spans[key]=ident
            n+=k; start=end
        if cut:r['exclude']=cut
        if n==0:t['zero_weight']+=1
        t['rows']+=1;t['words']+=n
        r['words']=n
        emit(out,r)
        if t['input']%200000==0:print(name,t,flush=True)
assert [v['input'] for v in totals.values()]==[1000000,44001,84365]
(dst/'stats.json').write_text(json.dumps(totals,indent=2)+'\n')
print(totals)
