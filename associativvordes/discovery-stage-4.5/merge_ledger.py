"""Merge independently reproducible candidate partitions, preserving original spelling and locator.
No word bucket is a lexeme or sense identity. Membership decisions are never inferred.
"""
import collections, gzip, hashlib, json, sqlite3, sys, unicodedata, zipfile
from pathlib import Path
try: from orjson import loads
except ImportError: from json import loads
LANGS=('en','de','fr','es','it','ru')
def stable(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(b):return hashlib.sha256(b).hexdigest()
def filehash(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def nfc(s):return unicodedata.normalize('NFC',s)
def receipt(db):return loads(db.execute("SELECT value FROM metadata WHERE key='receipt'").fetchone()[0])
def ro(path):return sqlite3.connect('file:'+str(Path(path).resolve())+'?mode=ro',uri=True)
def add_partition(db,name,descriptor,rows):
    assert name and db.execute('SELECT count(*) FROM partitions WHERE id=?',(name,)).fetchone()[0]==0
    db.execute('BEGIN');n=0;batch=[]
    try:
        for element,language,lemma,locator,channels,attested in rows:
            assert element and language in LANGS and isinstance(lemma,str) and lemma.strip() and locator is not None
            batch.append((element,language,nfc(lemma),name,stable(locator),stable(sorted(set(channels))),int(attested)))
            n+=1
            if len(batch)>=10000:
                db.executemany('INSERT INTO hits VALUES(?,?,?,?,?,?,?)',batch);batch.clear()
        db.executemany('INSERT INTO hits VALUES(?,?,?,?,?,?,?)',batch)
        db.execute('INSERT INTO partitions VALUES(?,?,?)',(name,stable(descriptor),n));db.commit()
    except BaseException:db.rollback();raise
    print(stable({'partition':name,'rows':n}),flush=True)
def init(path):
    assert not Path(path).exists();db=sqlite3.connect(path)
    db.executescript('''PRAGMA journal_mode=DELETE;PRAGMA synchronous=NORMAL;PRAGMA temp_store=FILE;PRAGMA cache_size=-65536;
    CREATE TABLE hits(element TEXT,language TEXT,lemma TEXT,partition TEXT,locator TEXT,channels TEXT,attested INTEGER,PRIMARY KEY(element,language,lemma,partition)) WITHOUT ROWID;
    CREATE TABLE partitions(id TEXT PRIMARY KEY,descriptor TEXT,rows INTEGER);
    CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);''');db.close()
def add_formal(db,name,path):
    src=ro(path);r=receipt(src);assert r['schema']=='interal-stage45-raw-space-diagnostic/1' and not r['productionChanged'] and not r['independentTestUsed']
    def rows():
        n=0
        for e,l,w,wid,channels in src.execute('SELECT element,language,lemma,word_id,group_concat(DISTINCT channel) FROM paths GROUP BY element,word_id ORDER BY element,word_id'):
            n+=1;yield e,l,w,{'wordId':wid,'sourceFingerprint':r['sourceFingerprint']},channels.split(','),True
        assert n==r['candidateWords']
    add_partition(db,name,{'kind':'formal_source_projection','sourceFingerprint':r['sourceFingerprint'],'planSHA256':r['planSHA256'],'fileSHA256':filehash(path),'receipt':{k:v for k,v in r.items() if k not in ('results','reference')}},rows());src.close()
def add_branches(db,name,path,kind):
    raw=Path(path).read_bytes();r=loads(raw);assert not r['productionChanged'] and not r['independentTestUsed']
    groups={}
    for i,p in enumerate(r['paths']):
        assert p['establishesMembership'] is False and p['establishesCorrespondence'] is False
        t=p['target'] if kind=='morph' else p
        k=(t['elementId'],t['language'],nfc(t['lemma']));g=groups.setdefault(k,{'pathOrdinals':[],'attested':False});g['pathOrdinals'].append(i);g['attested']|=t.get('wordId') is not None
    add_partition(db,name,{'kind':'scoped_source_claims','sourceFingerprint':r['sourceFingerprint'],'fileSHA256':sha(raw),'schema':r['schema']},((e,l,w,{'pathOrdinals':g['pathOrdinals']},['morphological_source_claim'],g['attested']) for (e,l,w),g in sorted(groups.items())))
def add_corpus(db,path):
    z=zipfile.ZipFile(path);raw=z.read('stage45-results/receipt.json');r=loads(raw)
    assert r['schema']=='interal-stage45-corpus-discovery/1' and not r['productionChanged'] and not r['independentTestUsed'] and r['plans']==24
    def rows():
        total=0
        for f in r['results']:
            assert f['exhaustive'];tasks={};paths={};n=0;file='stage45-results/'+f['file']
            with gzip.GzipFile(fileobj=z.open(file)) as g:
                for line in g:
                    obj=loads(line);kind,c=obj['kind'],obj['data']
                    if kind=='task':tasks[c['key']]=[o['channel'] for o in c['origins']]
                    elif kind=='path':paths[c['id']]=tasks.get(c.get('task'),[])
                    elif kind=='candidate':
                        assert c['establishesMembership'] is False and c['establishesCorrespondence'] is False
                        channels=set(k for pid in c['paths'] for k in paths[pid]);channels.update(o['kind'] for o in c['observations'])
                        n+=1;yield f['elementId'],c['language'],c['lemma'],{'file':file,'candidateId':c['id']},channels,bool(c['observations']) or 'etymological_source_claim' in channels
            assert n==f['candidateWords'],(f['elementId'],n,f['candidateWords']);total+=n
        assert total==r['candidateWords']
    add_partition(db,'corpus',{'kind':'integrated_frequency_etymology_graph_model','sourceFingerprint':r['sourceFingerprint'],'registryFingerprint':r['sourceRegistryFingerprint'],'artifactSHA256':filehash(path),'receiptSHA256':sha(raw),'aggregate':r['aggregate']},rows());z.close()
def add_models(db,path):
    raw=Path(path).read_bytes();r=loads(raw);assert r['schema']=='interal-stage45-model-dictionary-audit/1' and not r['productionChanged'] and not r['independentTestUsed']
    assert len(r['rows'])==728
    def rows():
        for i,x in enumerate(r['rows']):
            channels=['language_model'];channels+=['dictionary'] if x['lexicalDictionaryAttested'] else [];channels+=['dictionary_example'] if x['usageExampleAttested'] else []
            yield x['elementId'],x['language'],x['lemma'],{'proposalOrdinal':i},channels,x['lexicalDictionaryAttested'] or bool(x['morphology'])
    add_partition(db,'model_dictionary',{'kind':'cached_proposal_check','sourceFingerprint':r['sourceFingerprint'],'fileSHA256':sha(raw),'counts':r['counts']},rows())
def add_dictionary_links(db,path):
    raw=Path(path).read_bytes();r=loads(raw);assert r['schema']=='interal-stage45-dictionary-reference-audit/1' and not r['productionChanged'] and not r['independentTestUsed']
    groups={}
    for i,x in enumerate(r['paths']):
        assert not x['establishesMembership'] and not x['establishesCorrespondence']
        groups.setdefault((x['elementId'],x['language'],x['lemma']),[]).append(i)
    assert len(groups)==r['candidateWords']
    add_partition(db,'dictionary_reference',{'kind':'untyped_etymology_context_links','sourceFingerprint':r['sourceFingerprint'],'fileSHA256':sha(raw),'articles':r['articles'],'links':r['links']},((e,l,w,{'pathOrdinals':ii},['dictionary_reference'],True) for (e,l,w),ii in sorted(groups.items())))
def add_context(db,path):
    raw=Path(path).read_bytes();r=loads(raw);assert r['schema']=='interal-stage45-context-corpus/1' and not r['productionChanged'] and not r['independentTestUsed']
    assert len(r['inventory'])==6 and len(r['candidates'])==r['candidateWords']
    def rows():
        for i,x in enumerate(r['candidates']):
            assert x['establishesMembership'] is False and x['establishesCorrespondence'] is False and x['observations']
            yield x['elementId'],x['language'],x['lemma'],{'candidateOrdinal':i},['context_corpus',*[p['channel'] for p in x['paths']]],True
    add_partition(db,'context_corpus',{'kind':'pinned_ud_parallel_context_corpus','fileSHA256':sha(raw),'inventory':r['inventory'],'modelCacheSHA256':r['modelCacheSHA256']},rows())
def finalize(db,planpath,corpuszip,modelpath,contextpath,outpath):
    parts=[dict(id=i,descriptor=loads(d),rows=n) for i,d,n in db.execute('SELECT id,descriptor,rows FROM partitions ORDER BY id')];assert len(parts)==8
    plan=loads(Path(planpath).read_bytes());reference=plan['reference'];assert len(reference)==54
    z=zipfile.ZipFile(corpuszip);corpus=loads(z.read('stage45-results/receipt.json'));frequency=loads(z.read('model-frequency-audit.json')) if 'model-frequency-audit.json' in z.namelist() else None
    refs={r['id']:r for f in corpus['results'] for r in f['referenceRows']};assert len(refs)==93
    data=[];langs=collections.Counter();channels=collections.Counter();contribution=collections.Counter();combos=collections.Counter();per_element=collections.defaultdict(collections.Counter);total=attested=0
    order=['exact_formal','approximate_formal','confirmed_allomorph','historical_stem','cross_script','etymological','derivational','etymological_source_claim','morphological','morphological_source_claim','dictionary_reference','context_corpus','language_model']
    for e,l,w,ps,cs,a in db.execute('SELECT element,language,lemma,group_concat(partition),group_concat(channels,char(31)),max(attested) FROM hits GROUP BY element,language,lemma ORDER BY element,language,lemma'):
        p=set(ps.split(','));c=set(k for x in cs.split(chr(31)) for k in loads(x));total+=1;attested+=a;langs[l]+=1;per_element[e]['candidates']+=1;per_element[e]['attested']+=a
        for k in c:channels[k]+=1
        if len(p)==1:contribution[next(iter(p))]+=1
        combos['+'.join(sorted(p))]+=1
    check=db.execute('SELECT partition,channels,attested FROM hits WHERE element=? AND language=? AND lemma=? ORDER BY partition',('','',''))
    for r in reference:
        e,l,w=r['elementId'],r['language'],nfc(r['lemma']);hits=[dict(partition=p,channels=loads(c),attested=bool(a)) for p,c,a in db.execute('SELECT partition,channels,attested FROM hits WHERE element=? AND language=? AND lemma=? ORDER BY partition',(e,l,w))];s=refs[r['id']];data.append({**r,'partitions':hits,'retrieved':bool(hits),'sourceAttested':any(h['attested'] for h in hits),'frequencyEvidence':s['frequencyEvidence'],'legacyExact':s['legacyExact'],'legacyFormal':s['legacyFormal']})
    positives=[r for r in data if r['sourceAttested']];negative=[r for r in refs.values() if r['membership']=='rejected']
    membership_scopes=[dict(id=r['id'],status=r['membership'],language=r['language'],lemma=r['lemma'],appliesToExactReviewedScopeOnly=True) for r in refs.values()]
    models=loads(Path(modelpath).read_bytes());assert len(models['rows'])==728
    context=loads(Path(contextpath).read_bytes());context_index={(r['elementId'],r['language'],r['lemma']):r for r in context['modelChecks']};assert len(context_index)==728
    model_results=[];freq_index={(r['elementId'],r['language'],r['lemma']):r for r in frequency['rows']} if frequency else {}
    if frequency:assert len(freq_index)==728
    for r in models['rows']:
        e,l,w=r['elementId'],r['language'],r['lemma'];f=freq_index.get((e,l,w));corp=f['hasCorpusFrequency'] if f else None
        exact=bool(r['exactLexicalDictionaryAttested']);usage=bool(r['usageExampleAttested']);context_attested=bool(context_index[(e,l,w)]['observations'])
        hits=list(db.execute('SELECT partition,channels FROM hits WHERE element=? AND language=? AND lemma=?',(e,l,w)))
        ordinary=any(any(k in order[:-1] for k in loads(c)) for _,c in hits)
        reason=[]
        if not exact:reason.append('lexical_dictionary_sense_not_found_in_locked_snapshots')
        if corp is None:reason.append('corpus_frequency_check_unavailable')
        elif not corp:reason.append('no_lemma_frequency_record_in_available_lists')
        if not usage:reason.append('no_headword_usage_example_in_locked_dictionary')
        if not context_attested:reason.append('not_attested_in_pinned_context_corpus')
        model_results.append(dict(elementId=e,language=l,lemma=w,lexicalDictionaryAttested=exact,frequencyAttested=corp,usageExampleAttested=usage,contextCorpusAttested=context_attested,newToOrdinarySearch=not ordinary,status='dictionary_and_corpus_frequency_attested' if exact and corp else 'verification_incomplete',reasons=reason,establishesMembership=False))
    high=[r for r in data if any(f['ipm']>=100 for f in r['frequencyEvidence'])]
    metrics={'developmentConfirmed':54,'retrieved':len(positives),'baselineExact':sum(r['legacyExact'] for r in data),'baselineFormal':sum(r['legacyFormal'] for r in data),'modelReference':len({(r['elementId'],r['language'],r['model']) for r in data if r['model']}),'modelRetrieved':len({(r['elementId'],r['language'],r['model']) for r in positives if r['model']}),'allomorphReference':len({(r['elementId'],r['language'],r['correspondence']) for r in data}),'allomorphRetrieved':len({(r['elementId'],r['language'],r['correspondence']) for r in positives}),'highFrequencyReference':len(high),'highFrequencyRetrieved':sum(r['sourceAttested'] for r in high),'perChannel':{c:sum(any(c in h['channels'] for h in r['partitions']) for r in positives) for c in order},'cumulative':{c:sum(any(any(k in order[:i+1] for k in h['channels']) for h in r['partitions']) for r in positives) for i,c in enumerate(order)},'missed':[r['id'] for r in data if not r['sourceAttested']]}
    model_metrics={'proposals':len(model_results),'dictionaryAttested':sum(x['lexicalDictionaryAttested'] for x in model_results),'frequencyAttested':sum(x['frequencyAttested'] is True for x in model_results) if frequency else None,'bothAttested':sum(x['status']=='dictionary_and_corpus_frequency_attested' for x in model_results) if frequency else None,'newToOrdinarySearch':sum(x['newToOrdinarySearch'] for x in model_results),'newBothAttested':sum(x['newToOrdinarySearch'] and x['status']=='dictionary_and_corpus_frequency_attested' for x in model_results) if frequency else None,'contextCorpusAttested':sum(x['contextCorpusAttested'] for x in model_results),'bothDictionaryAndContextCorpus':sum(x['lexicalDictionaryAttested'] and x['contextCorpusAttested'] for x in model_results),'bothDictionaryAndAnyCorpus':sum(x['lexicalDictionaryAttested'] and (x['frequencyAttested'] or x['contextCorpusAttested']) for x in model_results),'pendingMembershipReview':len(model_results)}
    result={'schema':'interal-stage45-union-ledger/1','scope':'exact NFC spelling buckets, all source partitions retained; independent evaluation not used','partitions':parts,'candidateWords':total,'sourceAttestedWords':attested,'byLanguage':dict(langs),'byElement':{k:dict(v) for k,v in per_element.items()},'byChannel':dict(channels),'exclusivePartitions':dict(contribution),'partitionCombinations':dict(combos),'metrics':metrics,'reference':data,'previousReviewScopes':membership_scopes,'modelMetrics':model_metrics,'modelResults':model_results,'automaticallyConfirmedNewMembers':0,'productionChanged':False,'independentTestUsed':False}
    db.execute('INSERT OR REPLACE INTO metadata VALUES(?,?)',('receipt',stable(result)));db.commit();assert db.execute('PRAGMA quick_check').fetchone()[0]=='ok';raw=(stable(result)+'\n').encode();Path(outpath).write_bytes(raw);print(stable({'candidateWords':total,'sourceAttestedWords':attested,'byLanguage':dict(langs),'byChannel':dict(channels),'exclusivePartitions':dict(contribution),'metrics':metrics,'modelMetrics':model_metrics,'reportSHA256':sha(raw),'reportBytes':len(raw)}),flush=True);z.close()
if __name__=='__main__':
    cmd,path,*args=sys.argv[1:]
    if cmd=='init':init(path)
    else:
        db=sqlite3.connect(path);db.execute('PRAGMA cache_size=-65536');db.execute('PRAGMA temp_store=FILE')
        if cmd=='formal':add_formal(db,*args)
        elif cmd=='branches':add_branches(db,*args)
        elif cmd=='corpus':add_corpus(db,*args)
        elif cmd=='models':add_models(db,*args)
        elif cmd=='dictionary':add_dictionary_links(db,*args)
        elif cmd=='context':add_context(db,*args)
        elif cmd=='finalize':finalize(db,*args)
        else:raise ValueError(cmd)
        db.close()
