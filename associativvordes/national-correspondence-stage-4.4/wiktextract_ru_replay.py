"""Replay the original locked Russian Wiktextract snapshot; all records stay source claims."""
import collections, gzip, hashlib, json, pathlib, sys, unicodedata
from urllib.parse import quote
try:
    import orjson
    loads = orjson.loads
except ImportError:
    loads = json.loads
PIN = '98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da'
REV = 'provided snapshot, date unknown'
QUERY_SHA = 'db633783d651dfc544ff380bc0e28a3927b3d80bb606ef3575f6a6cec710ed01'
EXPECTED = {'de':95123,'en':72487,'es':16677,'fr':33244,'it':17569,'ru':490093}
def sha(b): return hashlib.sha256(b).hexdigest()
def stable(x): return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(',',':'), allow_nan=False)
def identity(kind, *parts): return 'stage42:'+kind+':'+quote(stable(parts), safe="~!*'()-._")
def key(l,w): return l,unicodedata.normalize('NFC',w).lower()
def form_of(s): return bool(s.get('form_of') or 'form-of' in (s.get('tags') or []))
def project(line,b,r):
    l=r['lang_code']; ns=('Wiktextract',PIN,REV,l,str(line),'article')
    senses=r.get('senses') or []; assert isinstance(senses,list)
    slots=[(i,s) for i,s in enumerate(senses) if not form_of(s)]
    lex=identity('lexeme',*ns) if slots or not senses else None
    keys=[next((s[k] for k in ('id','sense_id','senseid') if k in s and s[k] is not None),'sense:'+str(i)) for i,s in slots]
    counts=collections.Counter(stable(k) for k in keys)
    readings=[]
    for (i,s),k in zip(slots,keys):
        sid=identity('sense',lex,k) if counts[stable(k)]==1 else identity('sense',lex,k,'sense:'+str(i))
        readings.append(dict(slot=i,senseId=sid,definition=s.get('glosses',s.get('raw_glosses')),nativeKey=k))
    return dict(line=line,rawSHA256=sha(b.rstrip(b'\r\n')),language=l,lemma=r['word'],pos=r.get('pos'),lexemeId=lex,
                senses=readings,sourceSenseSlots=len(senses),formOnly=lex is None,
                hasEtymology=bool(r.get('etymology_texts') or r.get('etymology_text') or r.get('etymology_templates') or r.get('etymology_links')),
                establishesCorrespondence=False,establishesMembership=False)
def run(archive,query,output):
    archive,query,output=map(pathlib.Path,(archive,query,output))
    assert archive.stat().st_size==285783049
    with archive.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==PIN
    qb=query.read_bytes(); assert sha(qb)==QUERY_SHA
    qs=json.loads(qb); assert len(qs)==130 and len({q[0] for q in qs})==130
    targets={key(l,w) for _,l,w in qs}; found=collections.defaultdict(list)
    counts=collections.Counter(); sensecounts=collections.Counter(); etymcounts=collections.Counter(); rows=[]; h=hashlib.sha256()
    with gzip.open(archive,'rb') as f:
        for n,b in enumerate(f,1):
            h.update(b); r=loads(b); assert isinstance(r,dict); l=r.get('lang_code')
            if l not in EXPECTED: continue
            w=r['word']; assert isinstance(w,str) and w.strip(); counts[l]+=1
            ss=r.get('senses') or []; assert isinstance(ss,list); sensecounts[l]+=len(ss)
            etymcounts[l]+=bool(r.get('etymology_texts') or r.get('etymology_text') or r.get('etymology_templates') or r.get('etymology_links'))
            k=key(l,w)
            if k in targets:
                rows.append(project(n,b,r)); found[k].append(n)
    assert n==2737018 and counts==EXPECTED
    cases=[dict(id=i,language=l,lemma=w,lines=found[key(l,w)]) for i,l,w in qs]
    result=dict(schema='interal-stage44-wiktextract-ru-replay/1',archiveSHA256=PIN,bytes=archive.stat().st_size,revision=REV,definitionLanguage='ru',querySHA256=sha(qb),physicalRows=n,controlRecords=dict(counts),controlSenseSlots=dict(sensecounts),controlRecordsWithEtymology=dict(etymcounts),uncompressedSHA256=h.hexdigest(),otherOrRedirect=n-sum(counts.values()),cases=len(cases),casesWithCandidates=sum(bool(c['lines']) for c in cases),developmentCasesWithCandidates=sum(bool(c['lines']) for c in cases[:106]),originalControlsWithCandidates=sum(bool(c['lines']) for c in cases[106:]),selectedRecords=len(rows),selectedSenseSlots=sum(r['sourceSenseSlots'] for r in rows),selectedLexicalSenses=sum(len(r['senses']) for r in rows),selectedRecordsWithEtymology=sum(r['hasEtymology'] for r in rows),caseResults=cases,locators=rows,automaticallyPromoted=0,productionChanged=False,independentTestUsed=False)
    content=(stable(result)+'\n').encode(); tmp=output.with_suffix(output.suffix+'.partial'); assert not output.exists()
    with tmp.open('xb') as f:f.write(content)
    tmp.rename(output)
    print(stable({k:v for k,v in result.items() if k not in ('caseResults','locators')}),flush=True)
    print('reportSHA256',sha(content),'reportBytes',len(content),flush=True)
if __name__=='__main__': run(*sys.argv[1:])
