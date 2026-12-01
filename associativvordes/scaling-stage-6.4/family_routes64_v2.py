#!/usr/bin/env python3
"""Versioned complete-source retrieval for known element queries; no membership inference."""
import collections, gzip, hashlib, json, os, sqlite3, sys, time, unicodedata, zipfile
from pathlib import Path
R=Path(__file__).resolve().parent; O=R/'result'; D=R.parent; DB=O/'family-routes64-v2.partial'
PINS={'ru':'98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da','de':'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'}
ARCHIVES={'ru':R/'ru/ru-original.gz','de':R/'de/german-original.gz'}; N={'ru':2737018,'de':1344153}
Z=D/'stage64-eval-b.zip'; ZPIN='8bac5bd17fe1ad3e8d7fd7fc6c0b63c99605c871ca771651a1280d2b2f00e5b1'
LANGS={'en','de','fr','es','it','ru'}
MARKERS={'Латинский':'la','Latein':'la','Древнегреческий':'grc','Altgriechisch':'grc','Праиндоевропейский':'ine-pro','Indogermanisch':'ine-pro','Английский':'en','Englisch':'en','Немецкий':'de','Deutsch':'de','Французский':'fr','Französisch':'fr','Испанский':'es','Spanisch':'es','Итальянский':'it','Italienisch':'it','Русский':'ru','Russisch':'ru'}
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def nfc(x):return unicodedata.normalize('NFC',x)
def ro(p):return p.resolve().as_uri()+'?mode=ro&immutable=1'
def need(b,m):
 if not b:raise ValueError(m)
def count(d,t):return d.execute('select count(*) from '+t).fetchone()[0]
def db():
 d=sqlite3.connect(DB);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768');d.execute('pragma synchronous=FULL')
 for k,f in [('cat','experimental-index.sqlite'),('prior','prior-decisions.sqlite'),('carrier','full-carriers.sqlite')]:d.execute('attach database ? as '+k,(ro(O/f),))
 return d

def init():
 need(sha(Z)==ZPIN,'archive pin');need(not DB.exists(),'preserve checkpoint')
 for e,p in ARCHIVES.items():need(sha(p)==PINS[e],e+' pin')
 d=db();d.executescript('''create table query(id text primary key,origin text,form text,meaning text,kind text,payload text);
 create table seed(query text references query(id),channel text,language text,form text,proof text,primary key(query,channel,language,form,proof)) without rowid;
 create table unit_route(query text references query(id),unit text,channel text,language text,form text,proof text,primary key(query,unit,channel,language,form,proof)) without rowid;
 create table candidate_route(query text references query(id),unit text,candidate text,primary key(query,unit,candidate)) without rowid;
 create table article(edition text,line integer,language text,word text,pos text,hash text,primary key(edition,line)) without rowid;
 create table dictionary_route(query text references query(id),edition text,line integer,link_slot integer,channel text,language text,form text,link_payload text,primary key(query,edition,line,link_slot,channel,language,form),foreign key(edition,line) references article(edition,line)) without rowid;
 create table checkpoint(edition text primary key,line integer,offset integer,done integer,seconds real);
 create table meta(k text primary key,v text);''')
 with d,zipfile.ZipFile(Z) as z:
  for sp in ('development','internal_validation'):
   for b in z.open(f'projections/{sp}/elements.jsonl'):
    x=json.loads(b);d.execute('insert into query values (?,?,?,?,?,?)',(x['id'],'archive_metadata',x['form'],x['meaning'],x['reported_kind'],canon(x)))
  need(count(d,'query')==140,'archive count')
  for eid,p in d.execute('select id,payload from prior.plan'):
   x=json.loads(p);old=d.execute('select form,meaning from query where id=?',(eid,)).fetchone()
   if old:need(old==(x['form'],x['meaning']),'scope changed '+eid)
   else:d.execute('insert into query values (?,?,?,?,?,?)',(eid,'compiled_plan',x['form'],x['meaning'],x['kind'],p))
  a=json.loads((R/'code/scaling-stage-6.1/normative-input-scope-audit.json').read_text())
  for x in a['affixCatalogue']['ids']:d.execute('insert or ignore into query values (?,?,?,?,?,?)',(x['id'],'affix_candidate',x['form'],x['meaning']['ru'],x['type'],canon(x)))
  for x in a['publicAcceptedCards']['ids']:d.execute('insert or ignore into query values (?,?,?,?,?,?)',(x['id'],'accepted_card',x['word'],x['translation'],x['type'],canon(x)))
  r=json.loads((R/'root-origin-input.json').read_text())
  for rid,w,ol,of,standalone,ruling in r['records']:
   if not standalone or ruling=='internationalism':continue
   d.execute('insert or ignore into query values (?,?,?,?,?,?)',(rid,'registered_word',w,None,'word',canon([rid,w,ol,of,standalone,ruling])))
   d.execute('insert or ignore into seed values (?,?,?,?,?)',(rid,'registered_origin',ol,nfc(of),r['source_blob']))
  for q,w in d.execute('select id,form from query where form is not null and length(form)>0'):d.execute('insert or ignore into seed values (?,?,?,?,?)',(q,'literal_query','',nfc(w),'element_metadata_only'))
  for i,p in d.execute('select id,payload from prior.scoped_decision'):
   x=json.loads(p);q=x['scope']['elementId']
   for v in (x.get('correspondence') or {}).get('decisions',[]):
    anc=v.get('ancestor')
    if v.get('status')=='confirmed' and isinstance(anc,list) and len(anc)==2 and all(isinstance(s,str) and s for s in anc):d.execute('insert or ignore into seed values (?,?,?,?,?)',(q,'reviewed_ancestor',anc[0],nfc(anc[1]),i+'|'+v['id']))
    sc=x['scope'];g=x.get('correspondence') or {};checks=v.get('checks') or {}
    if g.get('status')=='confirmed' and v.get('status')=='confirmed' and all(checks.get(k) is True for k in ('locality','structuralPreservation','morphology','localizable')) and all(g.get(k)==sc.get(k) for k in ('elementId','language','lexemeId','senseId','lemma','nationalForm')) and v.get('nationalForm')==sc.get('nationalForm') and isinstance(sc.get('nationalForm'),str):
     d.execute('insert or ignore into seed values (?,?,?,?,?)',(q,'reviewed_national_form_query',sc['language'],nfc(sc['nationalForm']),i+'|'+v['id']))
  for unit,e,p in d.execute('select unit,element_id,payload from cat.alignment'):
   x=json.loads(p);l,w,_=x['native'];d.execute('insert or ignore into seed values (?,?,?,?,?)',(e,'prior_alignment',l,nfc(w),unit))
  lookup=collections.defaultdict(list)
  for q,ch,l,w,p in d.execute('select * from seed order by query,channel,language,form,proof'):lookup[w].append((q,ch,l,w,p))
  for unit,l,w in d.execute('select id,language,form from cat.unit'):
   for q,ch,sl,sw,p in lookup.get(nfc(w),()):
    if not sl or sl==l:d.execute('insert or ignore into unit_route values (?,?,?,?,?,?)',(q,unit,ch,sl,sw,p))
  d.execute('insert into candidate_route select distinct r.query,c.unit,c.id from unit_route r join cat.candidate c on c.unit=r.unit')
  d.executemany('insert into checkpoint values (?,0,0,0,0)',((ed,) for ed in ARCHIVES));d.execute('insert into meta values (?,?)',('source_lock',canon({'dict':PINS,'archive':ZPIN,'catalog':sha(O/'experimental-index.sqlite'),'prior':sha(O/'prior-decisions.sqlite'),'carriers':sha(O/'full-carriers.sqlite'),'code':sha(Path(__file__))})))
 print('GRAPH',[(t,count(d,t)) for t in ('query','seed','unit_route','candidate_route')]);d.close()
def scan(ed,limit=500000):
 d=db();lock=json.loads(d.execute("select v from meta where k='source_lock'").fetchone()[0]);need(sha(Path(__file__))==lock['code'],'code lock');need(sha(ARCHIVES[ed])==PINS[ed],'source lock');n,off,done,seconds=d.execute('select line,offset,done,seconds from checkpoint where edition=?',(ed,)).fetchone()
 if done:return
 start=time.monotonic();last=n+limit;lookup=collections.defaultdict(set)
 for q,ch,l,w,_ in d.execute('select * from seed'):lookup[(l,w)].add((q,ch,l,w))
 with gzip.open(ARCHIVES[ed],'rb') as f,d:
  f.seek(off)
  while n<last:
   raw=f.readline()
   if not raw:done=1;break
   n+=1;off+=len(raw)
   if b'"etymology_links"' not in raw:continue
   x=json.loads(raw);l=x.get('lang_code');word=x.get('word')
   if l not in LANGS or not isinstance(word,str):continue
   hits=set()
   for ix,link in enumerate(x.get('etymology_links',[])):
    if not isinstance(link,list) or len(link)!=2 or not all(isinstance(s,str) for s in link):continue
    for q,ch,sl,sw in lookup.get(('',nfc(link[0])),()):hits.add((q,ix,'literal_link',sl,sw,canon(link)))
    if '#' in link[1]:
     base,section=link[1].split('#',1);dl=MARKERS.get(section) or next((v for k,v in MARKERS.items() if section.endswith(' ('+k+')')),None)
     if dl:
      for w in {nfc(base),nfc(link[0])}:
       for q,ch,sl,sw in lookup.get((dl,w),()):hits.add((q,ix,'qualified_donor:'+ch,sl,sw,canon(link)))
   if hits:
    h=hashlib.sha256(raw).digest();a=d.execute('select language,word,pos,raw_sha256 from carrier.article where edition=? and line=?',(ed,n)).fetchone();need(a==(l,word,x.get('pos'),h),'carrier identity '+ed+':'+str(n))
    d.execute('insert into article values (?,?,?,?,?,?)',(ed,n,l,word,x.get('pos'),h.hex()));d.executemany('insert into dictionary_route values (?,?,?,?,?,?,?,?)',((q,ed,n,ix,ch,sl,sw,p) for q,ix,ch,sl,sw,p in sorted(hits)))
  if n==N[ed]:done=1
  need(n<=N[ed] and (not done or n==N[ed]),'source count');d.execute('update checkpoint set line=?,offset=?,done=?,seconds=? where edition=?',(n,off,done,seconds+time.monotonic()-start,ed))
 print('SCAN',ed,n,done,'routes',count(d,'dictionary_route'),flush=True);d.close()
def finish():
 d=db();need(d.execute('select count(*) from checkpoint where done=1').fetchone()==(2,),'not complete');d.executescript('''create index if not exists route_article on dictionary_route(edition,line,query);
 create temp table found(query text,language text,word text,primary key(query,language,word)) without rowid;
 insert or ignore into found select r.query,c.language,c.word from candidate_route r join cat.candidate c on c.id=r.candidate;
 insert or ignore into found select r.query,a.language,a.word from dictionary_route r join article a using(edition,line);''')
 refs={};counts=collections.Counter();bylang=collections.Counter()
 with zipfile.ZipFile(Z) as z:
  for sp in ('development','internal_validation'):
   for r in z.open(f'projections/{sp}/families.jsonl'):
    x=json.loads(r);refs[x['id']]=x['element_id']
 with sqlite3.connect(ro(O/'reopened-reference-evidence.sqlite'),uri=True) as a:
  for sp,fam,lang,w in a.execute('select split,family_id,language,word from archive_scope'):
   if fam not in refs:counts[(sp,'unregistered_scope')]+=1;continue
   hit=bool(d.execute('select 1 from found where query=? and language=? and word=?',(refs[fam],lang,w)).fetchone());counts[(sp,'found' if hit else 'not_found')]+=1;bylang[(lang,'found' if hit else 'not_found')]+=1
 need(d.execute('pragma main.integrity_check').fetchone()==('ok',) and not d.execute('pragma main.foreign_key_check').fetchall(),'integrity');rep={'schema':'stage64-family-source-routing/2','source_lock':json.loads(d.execute("select v from meta where k='source_lock'").fetchone()[0]),'counts':{t:count(d,t) for t in ('query','seed','unit_route','candidate_route','article','dictionary_route')},'sources_scanned':[list(x) for x in d.execute('select * from checkpoint')],'query_origins':[list(x) for x in d.execute('select origin,count(*) from query group by origin')],'channels':[list(x) for x in d.execute('select channel,count(*) from dictionary_route group by channel')],'family_scoped_reference_exact_spelling':[list(k)+[v] for k,v in sorted(counts.items())],'by_language':[list(k)+[v] for k,v in sorted(bylang.items())],'source_reading_identity_preserved_in':'full-carriers.sqlite','reference_derivative_labels_not_used_as_new_seeds':True,'reviewed_ancestor_seeds_from_prior_development':True,'new_canonical_memberships':0,'new_canonical_models':0,'normative_universe_complete':False,'stage64_complete':False,'production_changed':False}
 d.commit();d.close();dest=O/'family-routes64-v2.sqlite';need(not dest.exists(),'immutable result');os.replace(DB,dest);rep['sha256']=sha(dest);rep['bytes']=dest.stat().st_size;(O/'family-routes64-v2-receipt.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2)+'\n');print(canon(rep))
if __name__=='__main__':
 if sys.argv[1]=='init':init()
 elif sys.argv[1]=='scan':scan(sys.argv[2],int(sys.argv[3]))
 elif sys.argv[1]=='finish':finish()
