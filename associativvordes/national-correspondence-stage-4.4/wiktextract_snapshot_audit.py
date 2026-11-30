"""Audit the separately pinned German Wiktextract snapshot; no identity transfers."""
import collections, gzip, hashlib, json, pathlib, sys, unicodedata
PIN='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
OLD='98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da'
QUERY_BLOB='93328de6b388c1fd81063c37c654a5de54ffed35'
LANGS=('de','en','es','fr','it','ru')
def sha(b): return hashlib.sha256(b).hexdigest()
def stable(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def key(l,w): return l,unicodedata.normalize('NFC',w).lower()
def run(archive,query,output):
    archive,query,output=map(pathlib.Path,(archive,query,output))
    with archive.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==PIN
    assert archive.stat().st_size==312173123
    qb=query.read_bytes(); assert hashlib.sha1(b'blob '+str(len(qb)).encode()+b'\0'+qb).hexdigest()==QUERY_BLOB
    queries=json.loads(qb); assert len(queries)==106 and len(set(x[0] for x in queries))==106
    targets=collections.defaultdict(list)
    for i,l,w in queries: targets[key(l,w)].append(i)
    counts=collections.Counter(); senses=collections.Counter(); etym=collections.Counter(); other=0; selected=[]; bycase=collections.defaultdict(list); raw_hash=hashlib.sha256()
    with gzip.open(archive,'rb') as f:
        for n,b in enumerate(f,1):
            raw_hash.update(b); r=json.loads(b); assert isinstance(r,dict)
            l,w,p=r.get('lang_code'),r.get('word'),r.get('pos')
            if l not in LANGS or not isinstance(w,str) or not w.strip() or not isinstance(p,str) or not p.strip(): other+=1; continue
            ss=r.get('senses') or []; assert isinstance(ss,list)
            e=bool(r.get('etymology_texts') or r.get('etymology_text') or r.get('etymology_templates') or r.get('etymology_links'))
            counts[l]+=1; senses[l]+=len(ss); etym[l]+=e
            k=key(l,w)
            if k not in targets: continue
            lex='wiktextract:'+PIN+':'+str(n)
            selected.append(dict(line=n,rawSHA256=sha(b.rstrip(b'\r\n')),language=l,lemma=w,pos=p,lexemeSourceId=lex,senseSourceIds=[lex+':sense:'+str(j) for j in range(len(ss))],hasEtymology=e,establishesCorrespondence=False,establishesMembership=False))
            for i in targets[k]: bycase[i].append(n)
    cases=[dict(id=i,language=l,lemma=w,lines=bycase[i]) for i,l,w in queries]
    result=dict(schema='interal-stage44-wiktextract-additional-snapshot/1',source='Wiktextract',edition='German extraction; dump date unknown',definitionLanguage='de',archiveSHA256=PIN,bytes=archive.stat().st_size,uncompressedSHA256=raw_hash.hexdigest(),previousSnapshotSHA256=OLD,previousSnapshotReplayed=False,physicalRows=n,controlRecords=dict(counts),controlSenses=dict(senses),controlRecordsWithEtymology=dict(etym),otherOrRedirect=other,queryGitBlob=QUERY_BLOB,querySHA256=sha(qb),cases=len(cases),casesWithCandidates=sum(bool(c['lines']) for c in cases),selectedRecords=len(selected),selectedSenses=sum(len(r['senseSourceIds']) for r in selected),selectedRecordsWithEtymology=sum(r['hasEtymology'] for r in selected),caseResults=cases,locators=selected,automaticallyPromoted=0,productionChanged=False,independentTestUsed=False)
    assert sum(counts.values())+other==n
    content=stable(result)+'\n'; tmp=output.with_suffix(output.suffix+'.partial'); assert not output.exists()
    with tmp.open('x',encoding='utf-8') as f:f.write(content)
    tmp.rename(output)
    print(stable({k:v for k,v in result.items() if k not in ('caseResults','locators')}),flush=True)
    print('reportSHA256',sha(content.encode()),flush=True)
if __name__=='__main__': run(*sys.argv[1:])
