#!/usr/bin/env python3
"""Targeted, new-revision Kaikki evidence acquisition. Does not replace frozen snapshots.
All requested exact headwords, no top-k or arbitrary linguistic cutoff. No memberships.
"""
import collections, concurrent.futures, gzip, hashlib, html, json, pathlib, re, sys, time, urllib.error, urllib.parse, urllib.request
NAMES={'en':('English','English'),'de':('German','Deutsch'),'fr':('French','Français'),'es':('Spanish','Español'),'it':('Italian','Italiano'),'ru':('Russian','Русский')}
UA='Interal-documentary-source-review/1.0 (github.com/landquart/interal)'
def sha(b):return hashlib.sha256(b).hexdigest()
def get(url):
    req=urllib.request.Request(url,headers={'User-Agent':UA,'Accept-Encoding':'identity'})
    with urllib.request.urlopen(req,timeout=18) as res:
        return res.read(),res.geturl(),dict(res.headers)
def u(s):return urllib.parse.quote(s,safe='')
def task(t):
    ed,l,w=t;name=NAMES[l][0 if ed=='en' else 1];base='dictionary' if ed=='en' else ed+'wiktionary'
    stem=f'https://kaikki.org/{base}/{u(name)}/meaning/{u(w[:1])}/{u(w[:2])}/{u(w)}'
    x={'edition':ed,'language':l,'word':w,'requested_page':stem+'.html','requested_raw':stem+'.jsonl'}
    try:
        b,actual,h=get(stem+'.html');page=b.decode('utf-8');text=html.unescape(re.sub(r'<[^>]+>',' ',page));text=' '.join(text.split());v=re.search(r'structured data extracted on (\d{4}-\d{2}-\d{2}) from the (\w+) dump dated (\d{4}-\d{2}-\d{2})',text)
        if not v:raise ValueError('source version footer absent')
        x.update(extracted=v[1],dump=v[2],dump_date=v[3],page_sha256=sha(b),page_url=actual)
        raw,loc,heads=get(stem+'.jsonl');rec=[];unmatched=0
        for i,line in enumerate(raw.splitlines(),1):
            if not line.strip():continue
            a=json.loads(line)
            if a.get('word')!=w or a.get('lang_code')!=l:unmatched+=1;continue
            rec.append({'line':i,'raw_sha256':sha(line),'article':a})
        if not rec:raise ValueError('no exact language/headword source record')
        x.update(raw_url=loc,raw_sha256=sha(raw),raw_bytes=len(raw),articles=rec,nonmatching_rows=unmatched,status='captured',license_note='Wiktionary contributor content; CC BY-SA attribution via page and Wiktionary revision history. Kaikki/Wiktextract (Tatu Ylonen, LREC 2022). New edition; do not identify with prior source hash.')
    except urllib.error.HTTPError as e:x.update(status='http_error',error=str(e),http_status=e.code)
    except Exception as e:x.update(status='unavailable_or_invalid',error=f'{type(e).__name__}: {e}')
    return x
if __name__=='__main__':
    p=pathlib.Path(sys.argv[1]);o=pathlib.Path(sys.argv[2]);o.mkdir(parents=True,exist_ok=True)
    keys=sorted(set(tuple(s.split('\t',1)) for s in p.read_text().splitlines() if s));tasks=sorted(set((ed,l,w) for l,w in keys for ed in ('en',l)))
    start=time.monotonic();probe=task(('it','it','manipolatore'));(o/'probe.json').write_text(json.dumps(probe,ensure_ascii=False,indent=2)+'\n')
    if probe['status']!='captured':
        # Fail fast on global connection error, not on word absence. Do not equate inaccessible source with missing entries.
        try:get('https://kaikki.org/itwiktionary/rawdata.html')
        except Exception as e:
            (o/'receipt.json').write_text(json.dumps({'requested':len(tasks),'captured':0,'unattempted':len(tasks),'status':'blocked_source_connection','reason':str(e),'target_sha256':sha(p.read_bytes()),'source_probe':probe,'new_memberships':0},ensure_ascii=False,indent=2)+'\n');print('SOURCE BLOCKED',str(e),flush=True);sys.exit(0)
    stats=collections.Counter();ver=collections.Counter();covered=set()
    # Four workers constrain simultaneous connections; all targets processed. No retries on 404 or malformed content.
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool,gzip.open(o/'target-records.jsonl.gz','wt',encoding='utf-8') as f:
        for i,x in enumerate(pool.map(task,tasks),1):
            f.write(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n');stats[x['status']]+=1
            if x['status']=='captured':covered.add((x['language'],x['word']));ver[(x['edition'],x['dump_date'],x['extracted'])]+=1
            if i%50==0:print(i,len(tasks),dict(stats),flush=True)
    receipt={'requested':len(tasks),'targets':len(keys),'captured_exact_spellings':len(covered),'counts':dict(stats),'versions':[list(k)+[v] for k,v in sorted(ver.items())],'target_sha256':sha(p.read_bytes()),'record_sha256':sha((o/'target-records.jsonl.gz').read_bytes()),'seconds':time.monotonic()-start,'status':'captured_new_revisions','new_memberships':0}
    (o/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n');print(receipt,flush=True)
