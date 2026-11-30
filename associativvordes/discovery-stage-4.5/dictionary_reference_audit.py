"""Reverse lookup of actual links in Wiktextract etymology fields.
A link may be a gloss or a contrast. It remains a source proposal, not proof.
"""
import collections,hashlib,json,sqlite3,sys,unicodedata
from pathlib import Path
try: from orjson import loads
except ImportError: from json import loads
ANCHORS={'ag':['*ag-','agere'],'anim':['anima'],'aud':['audire'],'civ':['civis'],'dent':['dens'],'ferr':['ferrum'],'flu':['fluere'],'form':['forma'],'liber':['liber'],'manu':['manus'],'mor':['mors'],'pan':['panis'],'ped':['pes'],'regul':['regula'],'sal':['sal'],'son':['sonus'],'tag':['*tag-','tangere','tactum'],'voc':['vox'],'scrib':['scribere','scriptum'],'posit':['ponere','positio'],'solu':['solvere'],'inter':['inter'],'ment':[],'struct':['struere','structura']}
def stable(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(b):return hashlib.sha256(b).hexdigest()
def nfc(s):return unicodedata.normalize('NFC',s)
def latin(s):return unicodedata.normalize('NFC',''.join(c for c in unicodedata.normalize('NFD',s) if c not in '\u0304\u0306')).lower()
def run(dbpath,formalpath,planpath,outpath):
    db=sqlite3.connect('file:'+str(Path(dbpath).resolve())+'?mode=ro',uri=True);db.row_factory=sqlite3.Row
    f=sqlite3.connect('file:'+str(Path(formalpath).resolve())+'?mode=ro',uri=True)
    receipt=loads(db.execute("SELECT value FROM metadata WHERE key='receipt'").fetchone()[0]);fr=loads(f.execute("SELECT value FROM metadata WHERE key='receipt'").fetchone()[0])
    planb=Path(planpath).read_bytes();assert fr['sourceFingerprint']==receipt['fingerprint'] and fr['planSHA256']==sha(planb)
    plan=loads(planb);byform={p['form']:p['elementId'] for p in plan['plans']};assert set(byform)==set(ANCHORS)
    hist=collections.defaultdict(list);national=collections.defaultdict(list)
    for form,anchors in ANCHORS.items():
        for anchor in anchors:hist[latin(anchor)].append({'elementId':byform[form],'anchor':anchor,'anchorKind':'historical_search_proposal','origin':'stage4.4 native-discovery anchorForms and original reviewed histories'})
    for r in plan['reference']:national[nfc(r['lemma'])].append({'elementId':r['elementId'],'anchor':r['lemma'],'anchorLanguage':r['language'],'anchorKind':'reviewed_development_lemma','origin':r['id']})
    pins={x['definitionLanguage']:x['sha256'] for x in receipt['inventory'] if x.get('definitionLanguage')};out=[];read=links=0;byedition=collections.Counter();unique=set();new=set();seen=set()
    for r in db.execute('SELECT w.language,w.lemma,w.id,wiki.edition,wiki.physical,wiki.raw_sha,wiki.payload FROM wiki JOIN words w ON w.id=wiki.word_id ORDER BY wiki.edition,wiki.physical'):
        read+=1;p=loads(r['payload']);refs=p['etymologyLinks'];links+=len(refs)
        for i,link in enumerate(refs):
            if not isinstance(link,list) or len(link)!=2 or not all(isinstance(s,str) for s in link):continue
            display,target=link;title,_,fragment=target.partition('#');explicit_latin=('Латинский' in fragment or '(Latein)' in fragment or '(Lateinisch)' in fragment)
            if fragment and not explicit_latin:hm=[]
            else:hm=[a for x in sorted({latin(display),latin(title)}) for a in hist.get(x,[])]
            nm=[a for x in sorted({nfc(display),nfc(title)}) for a in national.get(x,[]) if a['anchorLanguage']==r['language'] and not explicit_latin]
            for a in hm+nm:
                k=(a['elementId'],r['edition'],r['physical'],i,a['anchor'],a['origin']);
                if k in seen:continue
                seen.add(k);wordkey=(a['elementId'],r['language'],r['lemma']);unique.add(wordkey)
                present=bool(f.execute('SELECT 1 FROM paths WHERE element=? AND word_id=? LIMIT 1',(a['elementId'],r['id'])).fetchone())
                if not present:new.add(wordkey)
                out.append({**a,'language':r['language'],'lemma':r['lemma'],'wordId':r['id'],'formalCandidate':present,'source':'Wiktextract:'+r['edition'],'locator':{'artifactSha256':pins[r['edition']],'line':r['physical'],'rawSHA256':r['raw_sha'],'field':'etymologyLinks','slot':i},'link':link,'linkLanguageStatus':'explicit_latin' if explicit_latin else 'requires_alignment','status':'untyped_etymology_context_link','direction':'unknown','establishesMembership':False,'establishesCorrespondence':False});byedition[r['edition']]+=1
    out.sort(key=stable)
    assert read==receipt['wikiRecords']
    result={'schema':'interal-stage45-dictionary-reference-audit/1','sourceFingerprint':receipt['fingerprint'],'planSHA256':sha(planb),'scope':'all source articles in the two locked dictionary inventories; exact documented historical/lexical reference proposals, no direction or meaning inferred from hyperlinks','articles':read,'links':links,'paths':out,'candidateWords':len(unique),'additionalToFormal':len(new),'byEdition':dict(byedition),'productionChanged':False,'independentTestUsed':False,'automaticallyPromoted':0}
    raw=(stable(result)+'\n').encode();o=Path(outpath);assert not o.exists();tmp=Path(str(o)+'.partial');tmp.write_bytes(raw);tmp.rename(o)
    print(stable({'articles':read,'links':links,'paths':len(out),'candidateWords':len(unique),'additionalToFormal':len(new),'byEdition':dict(byedition),'sha256':sha(raw),'bytes':len(raw)}))
if __name__=='__main__':run(*sys.argv[1:])
