"""Locked Wiktextract and GLeMM full source inventory; no inferred identity."""
import argparse,bz2,collections,gzip,hashlib,io,json,os,re,sqlite3,unicodedata,zipfile
from pathlib import Path
try: from orjson import loads
except ImportError: from json import loads
LANGS=('en','de','fr','es','it','ru')
LANG3={'eng':'en','deu':'de','fra':'fr','esp':'es','ita':'it','rus':'ru'}
WIKI={'ru':('98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da',285783049,2737018,{'en':72487,'de':95123,'fr':33244,'es':16677,'it':17569,'ru':490093}),'de':('3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe',312173123,1344153,{'en':70914,'de':1023951,'fr':13452,'es':6958,'it':17914,'ru':3775})}
GLEMM='192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40'
REV='395020177a96a81177582fb59664509ff015f934'
GCOUNTS={'deu':(42438,136248),'eng':(271496,779170),'esp':(19548,70531),'fra':(86526,271343),'ita':(9569,121400),'rus':(261713,732633)}
def stable(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(b):return hashlib.sha256(b).hexdigest()
def filehash(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def nfc(s):return unicodedata.normalize('NFC',s)
def build(output,wiki,glemm):
    output=Path(output);tmp=output.with_suffix(output.suffix+'.partial')
    if output.exists() or tmp.exists():raise ValueError('immutable output already exists')
    db=sqlite3.connect(tmp);words={};pending=[];inventory=[]
    db.executescript('''PRAGMA journal_mode=OFF;PRAGMA synchronous=OFF;PRAGMA cache_size=-131072;PRAGMA temp_store=FILE;
    CREATE TABLE words(id INTEGER PRIMARY KEY,language TEXT,lemma TEXT,search_key TEXT);
    CREATE TABLE wiki(edition TEXT,physical INTEGER,word_id INTEGER,raw_sha TEXT,payload TEXT,PRIMARY KEY(edition,physical)) WITHOUT ROWID;
    CREATE TABLE glemm(artifact TEXT,physical INTEGER,left_id INTEGER,right_id INTEGER,raw_sha TEXT,pos1 TEXT,pos2 TEXT,parameters TEXT,PRIMARY KEY(artifact,physical)) WITHOUT ROWID;
    CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);''')
    def word(l,w):
        w=nfc(w);k=(l,w);v=words.get(k)
        if v is None:
            v=len(words)+1;words[k]=v;pending.append((v,l,w,w.lower()))
        return v
    def flush_words():
        if pending:db.executemany('INSERT INTO words VALUES(?,?,?,?)',pending);pending.clear()
    try:
        for edition,path in wiki:
            pin,size,expected,language_counts=WIKI[edition]
            assert os.stat(path).st_size==size and filehash(path)==pin
            counts=collections.Counter();senses=collections.Counter();examples=collections.Counter();rows=[];other=0;h=hashlib.sha256()
            with gzip.open(path,'rb') as f:
                for physical,b in enumerate(f,1):
                    h.update(b);r=loads(b);assert isinstance(r,dict);l=r.get('lang_code');w=r.get('word');p=r.get('pos')
                    if l not in LANGS:other+=1;continue
                    if edition=='de' and (not isinstance(w,str) or not w.strip() or not isinstance(p,str) or not p.strip()):other+=1;continue
                    assert isinstance(w,str) and w.strip();ss=r.get('senses') or [];assert isinstance(ss,list)
                    counts[l]+=1;senses[l]+=len(ss);readings=[];head_examples=[]
                    for i,s in enumerate(ss):
                        assert isinstance(s,dict)
                        sk=next((s[k] for k in ('id','sense_id','senseid') if k in s and s[k] is not None),'sense:'+str(i))
                        readings.append({'slot':i,'nativeKey':sk,'definition':s.get('glosses',s.get('raw_glosses')),'formOf':s.get('form_of') or [],'altOf':s.get('alt_of') or [],'tags':s.get('tags') or []})
                        for j,e in enumerate(s.get('examples') or []):
                            if not isinstance(e,dict) or not isinstance(e.get('text'),str):continue
                            t=e['text'];offsets=e.get('bold_text_offsets') or []
                            if re.search(r'(?<!\w)'+re.escape(nfc(w).lower())+r'(?!\w)',nfc(t).lower()):
                                head_examples.append({'slot':i,'example':j,'text':t,'source':e.get('ref'),'boldOffsets':offsets});examples[l]+=1
                    payload={'original':w,'pos':p,'branch':r.get('etymology_number'),'readings':readings,'etymologyText':r.get('etymology_texts',r.get('etymology_text')),'etymologyTemplates':r.get('etymology_templates') or [],'etymologyLinks':r.get('etymology_links') or [],'derived':r.get('derived') or [],'related':r.get('related') or [],'examples':head_examples}
                    rows.append((edition,physical,word(l,w),sha(b.rstrip(b'\r\n')),stable(payload)))
                    if len(rows)>=5000:flush_words();db.executemany('INSERT INTO wiki VALUES(?,?,?,?,?)',rows);rows.clear();db.commit()
            flush_words();db.executemany('INSERT INTO wiki VALUES(?,?,?,?,?)',rows);db.commit()
            assert physical==expected and counts==language_counts and physical==sum(counts.values())+other,(edition,physical,counts)
            item={'id':'Wiktextract:'+edition,'status':'verified','kind':'dictionary','sha256':pin,'bytes':size,'physicalRows':physical,'controlRecords':dict(counts),'senseSlots':dict(senses),'dictionaryExampleAttestations':dict(examples),'uncompressedSHA256':h.hexdigest(),'lineage':'Wiktionary','definitionLanguage':edition}
            inventory.append(item);print(stable(item),flush=True)
        if glemm:
            assert filehash(glemm)==GLEMM
            with zipfile.ZipFile(glemm) as z:
                arts=loads(z.read('source-lock.json'))['artifacts'];assert len(arts)==12 and len({a['id'] for a in arts})==12
                for a in arts:
                    assert a['revision']==REV and a['source']=='GLeMM' and a['license']=='CC-BY-4.0'
                    b=z.read(a['path']);assert len(b)==a['bytes'] and sha(b)==a['sha256']
                    l=LANG3[a['language']];rows=[];count=0
                    with bz2.BZ2File(io.BytesIO(b)) as f:
                        header=f.readline().decode('utf-8','strict').rstrip('\r\n').split('\t');assert len(header)==len(set(header)) and {'lemma1','cat1','lemma2','cat2','stem','exponent1','exponent2'}<=set(header)
                        for n,line in enumerate(f,2):
                            fields=line.decode('utf-8','strict').rstrip('\r\n').split('\t');assert len(fields)==len(header)
                            r=dict(zip(header,fields));assert r['lemma1'].strip() and r['lemma2'].strip()
                            params={k:r[k] for k in ('stem','exponent1','exponent2')};params.update({k:r[k] for k in ('definition2','lemmatized_definition2') if k in r})
                            rows.append((a['id'],n,word(l,r['lemma1']),word(l,r['lemma2']),sha(line),r['cat1'],r['cat2'],stable(params)));count+=1
                            if len(rows)>=10000:flush_words();db.executemany('INSERT INTO glemm VALUES(?,?,?,?,?,?,?,?)',rows);rows.clear();db.commit()
                    flush_words();db.executemany('INSERT INTO glemm VALUES(?,?,?,?,?,?,?,?)',rows);db.commit()
                    assert count==GCOUNTS[a['language']][int(a['format']=='glemm_pairs')],(a['id'],count)
                    item={'id':a['id'],'status':'verified','kind':'morphology','source':'GLeMM','revision':REV,'language':l,'sha256':a['sha256'],'bytes':a['bytes'],'records':count,'archiveSHA256':GLEMM,'lineage':a['lineage']}
                    inventory.append(item);print(stable(item),flush=True)
        db.executescript('CREATE UNIQUE INDEX word_lookup ON words(language,lemma);CREATE INDEX word_search ON words(language,search_key);CREATE INDEX wiki_word ON wiki(word_id);CREATE INDEX glemm_left ON glemm(left_id);CREATE INDEX glemm_right ON glemm(right_id);')
        receipt={'schema':'interal-stage45-external-source-db/1','inventory':inventory,'words':len(words),'byLanguage':[{'language':l,'words':n} for l,n in db.execute('SELECT language,count(*) FROM words GROUP BY language ORDER BY language')],'wikiRecords':db.execute('SELECT count(*) FROM wiki').fetchone()[0],'glemmRecords':db.execute('SELECT count(*) FROM glemm').fetchone()[0],'productionChanged':False,'independentTestUsed':False}
        receipt['fingerprint']=sha(stable(receipt).encode());db.execute('INSERT INTO metadata VALUES(?,?)',('receipt',stable(receipt)));db.commit()
        assert db.execute('PRAGMA quick_check').fetchone()[0]=='ok';db.close();tmp.rename(output)
        output.with_suffix('.receipt.json').write_text(stable(receipt)+'\n',encoding='utf-8');print('stage45 external '+stable(receipt),flush=True)
        return receipt
    except BaseException:
        db.close();tmp.unlink(missing_ok=True);raise
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--wiki-ru');p.add_argument('--wiki-de');p.add_argument('--glemm');a=p.parse_args();build(a.output,[(l,v) for l,v in [('ru',a.wiki_ru),('de',a.wiki_de)] if v],a.glemm)
