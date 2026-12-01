#!/usr/bin/env python3
"""Full native reading census; 1% stratified source-article replay, not normative families."""
import argparse, collections, gzip, hashlib, heapq, json, os, resource, sqlite3, time, unicodedata
from pathlib import Path
PINS={
 'ru':('98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da','cc4f4370ecf384296c8af49800f184cba7fd0eb01eb601245847e3248894188b',2737018,725193,898661),
 'de':('3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe','fdccc66b57f9c5b043ec0e1c44fca11028b11fed46b841403bc016466a197443',1344153,1136964,3376795)}
LANGS=('en','de','fr','es','it','ru')
SEED='interal-stage61-native-article-stratified-v1'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def check(b,m):
 if not b:raise ValueError(m)
def priority(ed,line):return int.from_bytes(hashlib.sha256(f'{SEED}\0{ed}\0{line}'.encode()).digest(),'big')
def classify(record,sense):
 tags=set(record.get('tags',[]))|set(sense.get('tags',[]))
 form=bool(record.get('form_of') or sense.get('form_of') or 'form-of' in tags)
 alt=bool(record.get('alt_of') or sense.get('alt_of') or 'alt-of' in tags)
 status='form_and_alternative' if form and alt else 'inflection_recorded' if form else 'alternative_recorded' if alt else 'not_marked_as_form_or_alternative'
 gloss=any(isinstance(x,str) and x.strip() for x in sense.get('glosses',[])) and 'no-gloss' not in tags
 return status, 'gloss_present' if gloss else 'gloss_missing_or_flagged'
def role(pos):
 if pos=='prep':return 'preposition'
 if pos=='suffix':return 'suffix'
 if pos=='prefix':return 'prefix'
 if pos in ('root','affix','circumfix','interfix','infix'):return 'other_bound'
 if pos in ('noun','verb','adj','adv'):return 'lexical_pos'
 return 'other_pos'
def run(ed,archive,index,out):
 start=time.monotonic();pin,ipin,physical,rows,slots=PINS[ed];check(sha(archive)==pin and sha(index)==ipin,'source pins')
 out.mkdir(parents=True,exist_ok=True);target=out/'sample.sqlite';part=out/'sample.partial.sqlite';receipt=out/'report.json';pending=out/'report.partial'
 identity={'edition':ed,'source_sha256':pin,'index_sha256':ipin,'code_sha256':sha(Path(__file__)),'seed':SEED,'stratum':'source edition, control language, source POS','sampling_unit':'whole native article with all reading slots'}
 if target.exists() or pending.exists():
  rp=receipt if receipt.exists() else pending;r=json.loads(rp.read_text());db=target if target.exists() else part
  check(r['identity']==identity and sha(db)==r['database_sha256'],'published checkpoint')
  if db==part:os.replace(part,target)
  if rp==pending:os.replace(pending,receipt)
  print(canon({'resumed':True,'seconds':time.monotonic()-start}));return
 check(not part.exists(),'unfinished source census retained; rerun in a fresh directory')
 src=sqlite3.connect(f'file:{index}?mode=ro',uri=True)
 limits={(l,p):(n+99)//100 for l,p,n in src.execute('select language,pos,count(*) from record group by language,pos')}
 def sample(reverse=False):
  h={k:[] for k in limits}
  for line,l,p in src.execute('select line,language,pos from record order by line '+('desc' if reverse else 'asc')):
   k=(l,p);v=(-priority(ed,line),-line);a=h[k]
   if len(a)<limits[k]:heapq.heappush(a,v)
   elif v>a[0]:heapq.heapreplace(a,v)
  return {(-line,k) for k,values in h.items() for _,line in values}
 selected=sample();check(selected==sample(True),'sample order changed')
 sel={line:k for line,k in selected};check(len(sel)==sum(limits.values()),'sample count')
 check(collections.Counter(sel.values())==limits,'strata')
 selhash=hashlib.sha256('\n'.join(str(i) for i in sorted(sel)).encode()).hexdigest()
 d=sqlite3.connect(part);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768')
 d.executescript('''create table article(line integer primary key,language text,pos text,word text,role text,raw_sha256 text,offset integer,length integer,payload blob);create table reading(line integer references article(line),slot integer,status text,gloss_status text,payload text,primary key(line,slot)) without rowid;create table census(language text,pos text,role text,status text,gloss_status text,n integer,primary key(language,pos,status,gloss_status)) without rowid;create table meta(key text primary key,value text);''')
 expected=src.execute('select line,language,word,pos,sense_slots,raw_sha256,offset,length from record order by line');cur=expected.fetchone()
 c=collections.Counter();sample_slots=collections.Counter();article_count=0;total_slots=0;offset=0;source_rows=0;raw_verified=0
 with gzip.open(archive,'rb') as f,d:
  for line,raw in enumerate(f,1):
   source_rows=line;begin=offset;offset+=len(raw)
   if cur is None or cur[0]!=line:continue
   _,l,w,p,n,h,o,b=cur;check((begin,len(raw),hashlib.sha256(raw).hexdigest())==(o,b,h),'record bytes')
   x=json.loads(raw);check((x['lang_code'],unicodedata.normalize('NFC',x['word']),x.get('pos'),len(x.get('senses',[])))==(l,w,p,n),'record identity')
   cur=expected.fetchone();raw_verified+=1;total_slots+=n
   if line in sel:
    check(sel[line]==(l,p),'sample stratum');d.execute('insert into article values (?,?,?,?,?,?,?,?,?)',(line,l,p,w,role(p),h,o,b,raw));article_count+=1
   for i,sense in enumerate(x.get('senses',[])):
    status,gloss=classify(x,sense);c[l,p,role(p),status,gloss]+=1
    if line in sel:d.execute('insert into reading values (?,?,?,?,?)',(line,i,status,gloss,canon(sense)));sample_slots[l,p,role(p),status,gloss]+=1
  check(cur is None and (source_rows,raw_verified,total_slots)==(physical,rows,slots),'whole source counts')
  d.executemany('insert into census values (?,?,?,?,?,?)',((*k,n) for k,n in sorted(c.items())))
  d.executemany('insert into meta values (?,?)',[('identity',canon(identity)),('selection_sha256',selhash)])
 check(article_count==len(sel) and d.execute('pragma integrity_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'integrity')
 check(sum(sample_slots.values())==d.execute('select count(*) from reading').fetchone()[0],'sample reading count')
 for line,b,h in d.execute('select line,payload,raw_sha256 from article'):
  x=json.loads(b);check(hashlib.sha256(b).hexdigest()==h,'sample source hash')
  actual=d.execute('select slot,status,gloss_status,payload from reading where line=? order by slot',(line,)).fetchall()
  check(actual==[(i,*classify(x,s),canon(s)) for i,s in enumerate(x.get('senses',[]))],'sample reading preservation')
 by_role=collections.Counter();by_status=collections.Counter();by_gloss=collections.Counter();by_language=collections.Counter();by_lang_role=collections.Counter()
 for (l,p,r,s,g),n in c.items():by_role[r]+=n;by_status[s]+=n;by_gloss[g]+=n;by_language[l]+=n;by_lang_role[l,r]+=n
 d.close();src.close();r={'schema':'stage61-full-native-reading-census/1','identity':identity,'physical_rows':source_rows,'control_articles':raw_verified,'sense_slots':total_slots,'by_source_role':dict(by_role),'by_form_status':dict(by_status),'by_gloss_status':dict(by_gloss),'by_language':dict(by_language),'by_language_role':{l:{r:n for (ll,r),n in by_lang_role.items() if ll==l} for l in LANGS},'sample_articles':article_count,'sample_senses':sum(sample_slots.values()),'sample_roles':{r:sum(n for (l,p,rr,s,g),n in sample_slots.items() if rr==r) for r in by_role},'strata':[[l,p,limits[l,p]] for l,p in sorted(limits)],'selection_sha256':selhash,'checks':{'all_control_raw_hashes_verified':True,'reversed_priority_order_equal':True,'all_sample_senses_preserved':True,'foreign_key_errors':0},'wall_seconds':time.monotonic()-start,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'database_bytes':part.stat().st_size,'database_sha256':sha(part),'canonical_lexemes':None,'canonical_senses':None,'normative_denominator':None,'scientific_acceptance':False}
 with pending.open('w') as f:f.write(canon(r)+'\n');f.flush();os.fsync(f.fileno())
 os.replace(part,target);os.replace(pending,receipt);print(canon(r),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('edition',choices=PINS);p.add_argument('archive',type=Path);p.add_argument('index',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.edition,a.archive,a.index,a.out)
