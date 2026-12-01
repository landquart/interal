#!/usr/bin/env python3
"""Full-source retrieval from explicit etymology page links; never membership proof."""
import collections,functools,gzip,hashlib,json,os,re,resource,sqlite3,sys,time,unicodedata
from pathlib import Path
PINS={'ru':'98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da','de':'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe','anchors':'f1b58c4d74561eadf8128a7f86b9a4dbf09ff110ab334724c16bb633e0b0b104','graph':'5bf9a0a39f672f9fb4e6c2dc6b17671d11bc4787dbfa6288246ee52dbb861629','ru_search':'4e2445f61aaebe55b6fac7f4e2a1cfe4e88d4be37d8afa4a88b1f606de8aca80','de_search':'06c629a25c0a69bc60f16ab5e1077235fa3340130cb1638adc04fb28ccaa1c56'}
LANGS=('en','de','fr','es','it','ru')
QUERIES='audi senti mori aperi veni act adapt anthrop archae auto bio cap chron col cord corpor creat cura dat em fer fid flect fract fug gastr gen geo graph human hydr ject lact log loqu luc magn mater mensur metr micro migr min mit morph mut nat nov oper pass path patr phon phot press psych punct quer rect rupt sci scop solv spect sta strict tang techn tect tele text therm tract vers volv'.split()
Q={q:1<<i for i,q in enumerate(QUERIES)}
assert len(Q)==75
CROSS={'a':['а'],'b':['б'],'c':['к','ц'],'d':['д'],'e':['е','э'],'f':['ф'],'g':['г'],'i':['и'],'j':['й'],'k':['к'],'l':['л'],'m':['м'],'n':['н'],'o':['о'],'p':['п'],'r':['р'],'s':['с','з'],'t':['т'],'u':['у'],'v':['в'],'x':['кс'],'z':['з']}
LANGMAP={'латинский':'la','латинский язык':'la','древнегреческий':'grc','древнегреческий язык':'grc','греческий':'el','греческий язык':'el','праиндоевропейский':'ine-pro','праиндоевропейский язык':'ine-pro','английский':'en','немецкий':'de','французский':'fr','испанский':'es','итальянский':'it','русский':'ru','latein':'la','altgriechisch':'grc','griechisch':'el','englisch':'en','deutsch':'de','französisch':'fr','spanisch':'es','italienisch':'it','russisch':'ru','altfranzösisch':'fro','mittelfranzösisch':'frm','mittelenglisch':'enm','altenglisch':'ang','althochdeutsch':'goh','mittelhochdeutsch':'gmh','altspanisch':'osp','altitalienisch':'it-old','старофранцузский':'fro','среднефранцузский':'frm','среднеанглийский':'enm','древнеанглийский':'ang','древневерхненемецкий':'goh','средневерхненемецкий':'gmh','староиспанский':'osp'}
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def check(b,m):
 if not b:raise ValueError(m)
def norm(w):return unicodedata.normalize('NFC',w).lower()
def deaccent(w):return ''.join(c for c in unicodedata.normalize('NFD',norm(w)) if not unicodedata.combining(c))
def cross(q):
 out=['']
 for c in q:
  if c not in CROSS:return []
  out=[a+b for a in out for b in CROSS[c]]
 return out

def run(ru,de,anchors,graph,ru_search,de_search,out):
 start=time.monotonic();paths={'ru':ru,'de':de,'anchors':anchors,'graph':graph,'ru_search':ru_search,'de_search':de_search}
 for k,p in paths.items():check(sha(p)==PINS[k],'pin '+k)
 out.mkdir(exist_ok=True,parents=True);target=out/'links.sqlite';part=out/'links.partial.sqlite';receipt=out/'report.json';pending=out/'report.partial'
 ident=canon({'sources':PINS,'queries':QUERIES,'code_sha256':sha(Path(__file__))})
 if target.exists() or pending.exists():
  rp=receipt if receipt.exists() else pending;r=json.loads(rp.read_text());db=target if target.exists() else part
  check(r['identity']==json.loads(ident) and sha(db)==r['database_sha256'],'published checkpoint')
  if db==part:os.replace(part,target)
  if rp==pending:os.replace(pending,receipt)
  print(canon({'resumed':True,'seconds':time.monotonic()-start}));return
 a=sqlite3.connect(f'file:{anchors}?mode=ro',uri=True);a.execute('attach database ? as g',(f'file:{graph}?mode=ro',));seed=collections.defaultdict(int);untyped=collections.defaultdict(int)
 for q,_,l,w in a.execute('select s.query,s.native_id,a.language,a.form from g.seed s join anchor a on a.id=s.native_id'):
  seed[l,norm(w)]|=Q[q];untyped[norm(w)]|=Q[q]
 patterns={q:Q[q] for q in Q}
 for q in Q:
  for w in cross(q):patterns[w]=patterns.get(w,0)|Q[q]
 prefixes={s[:i] for s in patterns for i in range(1,len(s)+1)}
 @functools.lru_cache(maxsize=200000)
 def literal(w):
  m=0
  for i in range(len(w)):
   for j in range(i+1,len(w)+1):
    p=w[i:j]
    if p not in prefixes:break
    m|=patterns.get(p,0)
  return m
 a.close();d=sqlite3.connect(part);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768');d.execute('pragma synchronous=FULL')
 d.executescript('''create table if not exists meta(k text primary key,v text);create table if not exists done(edition text primary key,payload text);create table if not exists article(edition text,line integer,language text,word text,pos text,raw_sha256 text,payload blob,primary key(edition,line)) without rowid;create table if not exists evidence(edition text,line integer,slot integer,surface text,target text,link_language text,exact_seed_mask text,untyped_seed_mask text,literal_mask text,primary key(edition,line,slot),foreign key(edition,line) references article(edition,line)) without rowid;create table if not exists proposal(edition text,language text,word text,exact_mask text,seed_mask text,literal_mask text,primary key(edition,language,word)) without rowid;''')
 old=d.execute("select v from meta where k='identity'").fetchone();check(old is None or old==(ident,),'checkpoint lock');d.execute('insert or ignore into meta values (?,?)',('identity',ident));d.commit()
 for ed,archive in [('ru',ru),('de',de)]:
  if d.execute('select 1 from done where edition=?',(ed,)).fetchone():continue
  t=time.monotonic();counts=collections.Counter();proposals=collections.defaultdict(lambda:[0,0,0]);arts=[];ev=[];n=0
  with gzip.open(archive,'rb') as f,d:
   for n,raw in enumerate(f,1):
    r=json.loads(raw);l=r.get('lang_code');word=r.get('word');p=r.get('pos')
    if l not in LANGS or not isinstance(word,str):continue
    counts['articles']+=1;links=r.get('etymology_links',[]);counts['native_link_slots']+=len(links)
    if not links:continue
    local=[];am=bm=cm=0
    for i,link in enumerate(links):
     if not isinstance(link,list) or len(link)!=2 or not all(isinstance(x,str) for x in link):counts['unparsed_links']+=1;continue
     surface,target_page=link;page,sep,frag=target_page.partition('#')
     if not sep or not page or not frag:continue
     label=frag.strip();m=re.search(r'\(([^()]*)\)\s*$',label);label=m.group(1) if m else label
     ll=LANGMAP.get(norm(label))
     if ll is None:counts['unrecognized_language_link']+=1;continue
     counts['typed_links']+=1;ex=un=li=0
     for form in {norm(page),norm(surface)}:
      ex|=seed.get((ll,form),0);un|=untyped.get(form,0);li|=literal(deaccent(form))
     if not (ex or un or li):continue
     am|=ex;bm|=un;cm|=li;local.append((ed,n,i,surface,target_page,ll,hex(ex),hex(un),hex(li)))
    if local:
     arts.append((ed,n,l,unicodedata.normalize('NFC',word),p,hashlib.sha256(raw).hexdigest(),raw));ev.extend(local);v=proposals[l,norm(word)];v[0]|=am;v[1]|=bm;v[2]|=cm
     if len(arts)>=1000:d.executemany('insert into article values (?,?,?,?,?,?,?)',arts);d.executemany('insert into evidence values (?,?,?,?,?,?,?,?,?)',ev);arts.clear();ev.clear()
   d.executemany('insert into article values (?,?,?,?,?,?,?)',arts);d.executemany('insert into evidence values (?,?,?,?,?,?,?,?,?)',ev)
   d.executemany('insert into proposal values (?,?,?,?,?,?)',((ed,l,w,*map(hex,v)) for (l,w),v in sorted(proposals.items())))
   counts['physical_rows']=n;counts['proposals']=len(proposals);counts['exact_pairs']=sum(x[0].bit_count() for x in proposals.values());counts['all_pairs']=sum((x[0]|x[1]|x[2]).bit_count() for x in proposals.values());counts['seconds']=time.monotonic()-t;d.execute('insert into done values (?,?)',(ed,canon(counts)))
  print(ed,canon(counts),flush=True)
 d.execute('attach database ? as r',(f'file:{ru_search}?mode=ro',));d.execute('attach database ? as e',(f'file:{de_search}?mode=ro',));d.execute('drop table if exists main.diagnostic');d.execute('create table diagnostic(language text,query text,word text,previous integer,exact_link integer,any_link integer,primary key(language,query,word)) without rowid');d.execute('create index if not exists proposal_by_word on proposal(language,word)')
 by=collections.defaultdict(collections.Counter)
 with d:
  for l,q,w,rf,rr,rl,rd,ef,ee,el,ed in d.execute('select r.language,r.query,r.word,r.frequency,r.etymdb,r.wiki_literal,r.wiki_derived,e.frequency,e.etymdb,e.wiki_literal,e.wiki_derived from r.diagnostic r join e.diagnostic e using(language,query,word) order by r.language,r.query,r.word'):
   check((rf,rr)==(ef,ee),'baseline mismatch');old=bool(rf or rr or rl or rd or el or ed);m=[0,0,0]
   for x in d.execute('select exact_mask,seed_mask,literal_mask from proposal where language=? and word=?',(l,w)):
    for i,v in enumerate(x):m[i]|=int(v,16)
   exact=bool(m[0]&Q[q]);anyhit=bool((m[0]|m[1]|m[2])&Q[q]);d.execute('insert into diagnostic values (?,?,?,?,?,?)',(l,q,w,int(old),int(exact),int(anyhit)))
   b=by[l];b['reference']+=1;b['old']+=old;b['exact_union']+=old or exact;b['all_union']+=old or anyhit;b['new_exact']+=not old and exact;b['new_any']+=not old and anyhit
 check(sum(x['reference'] for x in by.values())==5992 and sum(x['old'] for x in by.values())==4677,'reference replay')
 check(d.execute('pragma integrity_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'integrity');narticles=d.execute('select count(*) from article').fetchone()[0];nedges=d.execute('select count(*) from evidence').fetchone()[0]
 for raw,h in d.execute('select payload,raw_sha256 from article'):check(hashlib.sha256(raw).hexdigest()==h,'native article hash')
 results=dict((ed,json.loads(x)) for ed,x in d.execute('select * from done'));d.close();report={'schema':'stage61-explicit-etymology-link-retrieval/1','identity':json.loads(ident),'source_counts':results,'retained_raw_articles':narticles,'retained_native_links':nedges,'diagnostic':dict(by),'total':{k:sum(v[k] for v in by.values()) for k in ('reference','old','exact_union','all_union','new_exact','new_any')},'wall_seconds':time.monotonic()-start,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'database_bytes':part.stat().st_size,'database_sha256':sha(part),'new_memberships':0,'scientific_acceptance':False}
 with pending.open('w') as f:f.write(canon(report)+'\n');f.flush();os.fsync(f.fileno())
 os.replace(part,target);os.replace(pending,receipt);print(canon(report))
if __name__=='__main__':run(*map(Path,sys.argv[1:8]))
