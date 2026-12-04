"""Capture fresh documentary sources for exact development queue, with provenance.
New editions are evidence supplements, never replacements for frozen sources."""
import argparse, concurrent.futures, gzip, hashlib, json, pathlib, urllib.parse, urllib.request, time, collections, re, base64, datetime
HERE=pathlib.Path(__file__).resolve().parent
def sha(x):return hashlib.sha256(x).hexdigest()
LANG={'en':('English','English'),'de':('German','Deutsch'),'fr':('French','Français'),'es':('Spanish','Español'),'it':('Italian','Italiano'),'ru':('Russian','Русский')}
def enc(s):return urllib.parse.quote(s,safe='')
def raw_url(lang,word,edition):
    a,b=LANG[lang];p='dictionary/'+a if edition=='en' else edition+'wiktionary/'+enc(b)
    return 'https://kaikki.org/'+p+'/meaning/'+enc(word[:1])+'/'+enc(word[:2])+'/'+enc(word)+'.jsonl'
def publisher(lang,word):
    w=enc(word)
    return {'en':'https://www.ahdictionary.com/word/search.html?q='+w,'de':'https://www.dwds.de/wb/'+w,'fr':'https://www.cnrtl.fr/etymologie/'+w,'es':'https://dle.rae.es/'+w,'it':'https://www.treccani.it/vocabolario/'+w+'/','ru':'https://ru.wiktionary.org/wiki/'+w}[lang]
def fetch(task):
    lang,word,kind,url=task; t=time.monotonic(); out=dict(language=lang,word=word,kind=kind,url=url)
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'Interal source-verification research (GitHub landquart/interal)','Accept':'application/json,text/html,*/*'})
        with urllib.request.urlopen(req,timeout=15) as r:
            b=r.read(8*1024*1024+1)
            if len(b)>8*1024*1024: raise ValueError('response exceeds 8 MiB safety limit')
            out.update(status='captured',final_url=r.url,http_status=r.status,headers={k:v for k,v in r.headers.items() if k.lower() in {'date','last-modified','etag','content-type'}},sha256=sha(b),bytes=len(b),raw_base64=base64.b64encode(b).decode())
        if kind.startswith('kaikki'):
            articles=[]
            for n,line in enumerate(b.splitlines(),1):
                try:a=json.loads(line)
                except Exception:continue
                if a.get('lang_code')==lang and a.get('word')==word:articles.append(dict(line=n,raw_sha256=sha(line),article=a))
            out.update(articles=articles)
            if not articles:out['status']='no_exact_article'
    except Exception as e:out.update(status='failed',error=type(e).__name__+': '+str(e))
    out['seconds']=round(time.monotonic()-t,3)
    return out
def main(out):
    start=time.monotonic();q=HERE/'stage642-development-membership-queue.jsonl.gz'
    with gzip.open(q,'rt') as f: rows=[json.loads(l) for l in f]
    pending=[x for x in rows if x['status']=='pending_current_admissibility']
    assert len(pending)==247 and len({(x['language'],x['word']) for x in pending})==247
    jobs=[]
    for x in pending:
        lang,word=x['language'],x['word']
        jobs.append((lang,word,'kaikki_en',raw_url(lang,word,'en')))
        if lang!='en':jobs.append((lang,word,'kaikki_native',raw_url(lang,word,lang)))
        jobs.append((lang,word,'publisher',publisher(lang,word)))
    # Batch independently by request, retain every failure and all exact response bytes.
    out.mkdir(parents=True,exist_ok=True)
    records=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        for i,r in enumerate(ex.map(fetch,jobs),1):
            records.append(r)
            if i%50==0:print('captured',i,'of',len(jobs),flush=True)
    records.sort(key=lambda r:(r['language'],r['word'],r['kind']))
    data=(''.join(json.dumps(r,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n' for r in records)).encode()
    (out/'stage642-fresh-source-capture.jsonl.gz').write_bytes(gzip.compress(data,mtime=0))
    receipt=dict(queue_sha256=sha(q.read_bytes()),capture_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),records=len(records),word_count=len(pending),status_counts=dict(collections.Counter(r['status'] for r in records)),source_counts=dict(collections.Counter(r['kind']+':'+r['status'] for r in records)),sha256=sha(data),seconds=time.monotonic()-start,membership_admissions=0,production_changed=False)
    (out/'stage642-fresh-source-capture-receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
    print(receipt)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args();main(a.out)
