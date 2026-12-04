"""Public dictionary recovery, separate source lock and evidence-only output."""
from pathlib import Path
from collections import defaultdict, Counter
from hashlib import sha256
import concurrent.futures, gzip, json, sys, time, unicodedata as U, urllib.request, urllib.parse
from audit_stage643_short_latin_lookup import sweep, latin, LS_PIN
from audit_stage643_med_short_routes import matches, key, XML_PIN
HERE=Path(__file__).parent
OUT=Path(sys.argv[1]); OUT.mkdir(parents=True,exist_ok=True)
ROUTES=[(l,h) for line in (HERE/'stage643-historical-open-routes.tsv').read_text().splitlines() for l,hs in [line.split('\t')] for h in hs.split('|')]
canonical=''.join(l+'\t'+h+'\n' for l,h in ROUTES).encode()
assert len(ROUTES)==len(set(ROUTES))==457
assert sha256(canonical).hexdigest()=='f4e9096af0007bcc9a5fecf3635f2b07fac250f7b0838431a34f2eae4114063d'
LAT={l for l,h in ROUTES if l=='la' or l.startswith('la-')}
LANG={'enm':'Middle English','fro':'Old French','frm':'Middle French','xno':'Anglo-Norman','osp':'Old Spanish','ang':'Old English','gmh':'Middle High German','grc':'Ancient Greek','gkm':'Medieval Greek','roa-oit':'Old Italian'}
def download(url,p,limit=350_000_000):
    request=urllib.request.Request(url,headers={'User-Agent':'Interal lexicographic research; source recovery'})
    with urllib.request.urlopen(request,timeout=35) as f,p.open('wb') as o:
        h=sha256(); n=0
        while b:=f.read(1024*1024):
            n+=len(b)
            if n>limit:raise ValueError('source too large for this isolated CI run')
            h.update(b);o.write(b)
        return {'url':url,'resolved_url':f.geturl(),'bytes':n,'sha256':h.hexdigest(),'etag':f.headers.get('ETag'),'last_modified':f.headers.get('Last-Modified')}
def fixed(task):
    name,url,pin,select=task
    start=time.monotonic(); dest=OUT/(name+'.source.tmp')
    res={'source':name,'attempted_url':url,'expected_sha256':pin}
    try:
        meta=download(url,dest);res.update(meta)
        if meta['sha256']!=pin:raise ValueError('source-lock mismatch')
        raw=dest.read_bytes()
        if name=='LS':
            q=sweep(raw,{latin(h) for l,h in select})
            result=[{'route':[l,h],'entries':q[latin(h)],'chronological_and_sense_fit_not_inferred':True} for l,h in select]
        else:
            q,count,_=matches(raw,{key(h) for l,h in select});res['source_entries']=count
            result=[{'route':[l,h],'entries':q[key(h)],'chronological_and_sense_fit_not_inferred':True} for l,h in select]
        res.update(status='locked_source_processed',route_count=len(result),positive=sum(bool(r['entries']) for r in result),results=result)
    except Exception as e:res.update(status='unavailable_or_pin_mismatch',error=str(e),route_count=len(select),results=[])
    finally:dest.unlink(missing_ok=True)
    res['seconds']=round(time.monotonic()-start,3);return res
def normalized(l,w):
    if l in LAT:return latin(w)
    return U.normalize('NFC',w).casefold()
def wiki(task):
    name,url,select=task;start=time.monotonic();dest=OUT/(name+'.source.tmp');res={'source':name,'attempted_url':url,'source_role':'supplemental_new_edition_retrieval_only','source_independence':'Wiktionary extraction; not independent of existing Wiktionary evidence'}
    try:
        meta=download(url,dest);res.update(meta);index=defaultdict(list)
        for l,h in select:index[normalized(l,h)].append((l,h))
        result=defaultdict(list);count=0;langcounts=Counter()
        with dest.open('rb') as f:
            for i,b in enumerate(f,1):
                a=json.loads(b);count+=1;l=a.get('lang_code');word=a.get('word');langcounts[l]+=1
                if not isinstance(word,str):continue
                for route in index.get(normalized('la' if name=='wiki-la-fr' else select[0][0],word),()):
                    k,h=route
                    if l!=k and not (k in LAT and l=='la'):continue
                    senses=[{'slot':j,'glosses':s.get('glosses',[]),'tags':s.get('tags',[]),'form_of':s.get('form_of'),'alt_of':s.get('alt_of')} for j,s in enumerate(a.get('senses',[]))]
                    result[route].append({'line':i,'raw_sha256':sha256(b).hexdigest(),'word':word,'lang_code':l,'pos':a.get('pos'),'senses':senses,'etymology_text':a.get('etymology_text',a.get('etymology_texts',[])),'etymology_templates':a.get('etymology_templates',[]),'chronology_requires_review':k!=l,'exact_surface':U.normalize('NFC',word)==U.normalize('NFC',h)})
        rows=[{'route':list(k),'entries':result[k],'historical_sense_not_inferred':True} for k in select]
        res.update(status='new_source_processed_unapproved',rows_scanned=count,source_language_counts=dict(langcounts),route_count=len(rows),positive=sum(bool(r['entries']) for r in rows),results=rows)
    except Exception as e:res.update(status='unavailable',error=str(e),route_count=len(select),results=[])
    finally:dest.unlink(missing_ok=True)
    res['seconds']=round(time.monotonic()-start,3);return res
def run():
    latin_routes=[r for r in ROUTES if r[0] in LAT]; med=[r for r in ROUTES if r[0]=='enm']
    fixed_tasks=[('LS','https://raw.githubusercontent.com/PerseusDL/lexica/1c34cdf756c63cf37db61bd366d733431dbd7aa0/CTS_XML_TEI/perseus/pdllex/lat/ls/lat.ls.perseus-eng2.xml',LS_PIN,latin_routes),('MED','https://websites.umich.edu/~pfs/mec/med/headwords_202210.xml',XML_PIN,med)]
    wik=[('wiki-la-fr','https://kaikki.org/frwiktionary/Latin/kaikki.org-dictionary-Latin.jsonl',latin_routes)]
    for l,name in LANG.items():
        url='https://kaikki.org/dictionary/'+urllib.parse.quote(name)+'/kaikki.org-dictionary-'+name.replace(' ','')+'.jsonl'
        wik.append(('wiki-'+l,url,[r for r in ROUTES if r[0]==l]))
    def single(route):
        l,h=route;name={'de':'German','fr':'French','it':'Italian','en-ear':'English'}[l]
        url='https://kaikki.org/dictionary/'+urllib.parse.quote(name)+'/meaning/'+urllib.parse.quote(h[:1])+'/'+urllib.parse.quote(h[:2])+'/'+urllib.parse.quote(h)+'.jsonl'
        return wiki(('wiki-single-'+l+'-'+sha256(h.encode()).hexdigest()[:10],url,[route]))
    singles=[r for r in ROUTES if r[0] in {'de','fr','it','en-ear'}]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        future=[pool.submit(fixed,x) for x in fixed_tasks]+[pool.submit(wiki,x) for x in wik]+[pool.submit(single,x) for x in singles]
        results=[f.result() for f in future]
    attempted=defaultdict(list);positive=defaultdict(list)
    for result in results:
        for r in result['results']:
            k=tuple(r['route']);attempted[k].append(result['source'])
            if r['entries']:positive[k].append(result['source'])
        records=result.pop('results')
        raw=''.join(json.dumps(r,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n' for r in records).encode()
        target=OUT/(result['source']+'.jsonl.gz');target.write_bytes(gzip.compress(raw,mtime=0));result['output_sha256']=sha256(raw).hexdigest()
    census=[{'route':list(r),'successfully_scanned_sources':attempted.get(r,[]),'positive_sources':positive.get(r,[]),'model_assigned':False} for r in ROUTES]
    raw=''.join(json.dumps(r,sort_keys=True,ensure_ascii=False)+'\n' for r in census).encode();(OUT/'route-results.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0))
    receipt={'schema':'stage643-public-historical-source-recovery/1','route_input_sha256':sha256(canonical).hexdigest(),'routes':len(ROUTES),'routes_with_successful_source_scan':sum(bool(x['successfully_scanned_sources']) for x in census),'routes_with_positive_entries':sum(bool(x['positive_sources']) for x in census),'route_output_sha256':sha256(raw).hexdigest(),'source_results':results,'new_model_decisions':0,'protected_labels_accessed':False,'production_changed':False}
    (OUT/'receipt.json').write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+'\n');print(json.dumps(receipt,ensure_ascii=False))
if __name__=='__main__':run()
