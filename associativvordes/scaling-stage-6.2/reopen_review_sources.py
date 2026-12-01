#!/usr/bin/env python3
"""Reopen all exact native dictionary article candidates for the recovered internal review.
Record all senses; do not infer identity or re-adjudicate owner or provisional labels.
"""
import collections,gzip,hashlib,json,os,sqlite3,sys,time,unicodedata
from pathlib import Path
LEDGER='3d92f860781ada0c6e67edfc38378b369e7519b9c44f7b5797a2c769af6292df'
PINS={'ru':('98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da','cc4f4370ecf384296c8af49800f184cba7fd0eb01eb601245847e3248894188b'),'de':('3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe','fdccc66b57f9c5b043ec0e1c44fca11028b11fed46b841403bc016466a197443')}
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def check(b,m):
 if not b:raise ValueError(m)
def norm(w):return unicodedata.normalize('NFC',w)
def role(record,sense):
 tags=set(record.get('tags',[]))|set(sense.get('tags',[]));f=bool(record.get('form_of') or sense.get('form_of') or 'form-of' in tags);a=bool(record.get('alt_of') or sense.get('alt_of') or 'alt-of' in tags)
 return 'form_and_alternative' if f and a else 'form' if f else 'alternative' if a else 'not_marked_form_or_alternative'
def run(ledger,ru,ri,de,di,out):
 t=time.monotonic();check(sha(ledger)==LEDGER,'review ledger pin');out.mkdir(exist_ok=True,parents=True);target=out/'source-recheck.sqlite';part=out/'source-recheck.partial.sqlite';check(not part.exists() and not target.exists(),'fresh directory required')
 rows=json.loads(ledger.read_text())['rows'];check(len(rows)==833,'review count');scopes={r['scope']['candidate_id']:r for r in rows};d=sqlite3.connect(part);d.execute('pragma foreign_keys=on');d.executescript('''create table review_scope(id text primary key,family_id text,language text,word text,status text,reading text,raw_review text);create table article(edition text,line integer,language text,word text,pos text,raw_sha256 text,offset integer,length integer,payload blob,primary key(edition,line)) without rowid;create table reading(edition text,line integer,slot integer,role text,glosses text,payload text,primary key(edition,line,slot),foreign key(edition,line) references article(edition,line)) without rowid;create table match(scope_id text references review_scope(id),edition text,line integer,channel text,primary key(scope_id,edition,line,channel),foreign key(edition,line) references article(edition,line)) without rowid;create table exact_gloss(scope_id text references review_scope(id),edition text,line integer,slot integer,primary key(scope_id,edition,line,slot),foreign key(edition,line,slot) references reading(edition,line,slot)) without rowid;create table meta(key text primary key,value text);''')
 with d:
  for i,r in sorted(scopes.items()):
   x=r['scope'];d.execute('insert into review_scope values (?,?,?,?,?,?,?)',(i,x['family_id'],x['language'],norm(x['spelling']),r['status'],r['pass2'].get('reading'),canon(r)))
  d.executemany('insert into meta values (?,?)',[('ledger',LEDGER),('pins',canon(PINS)),('scope','source-native attestation and sense proposals, not adjudication')])
 source_results={}
 for ed,archive,index in [('ru',ru,ri),('de',de,di)]:
  start=time.monotonic();check((sha(archive),sha(index))==PINS[ed],'source pin '+ed)
  s=sqlite3.connect(f'file:{index}?mode=ro',uri=True);wants=collections.defaultdict(list);selected={}
  for i,r in sorted(scopes.items()):
   x=r['scope'];l=x['language'];w=norm(x['spelling']);
   for rec in s.execute('select line,offset,length,language,word,pos,sense_slots,raw_sha256 from record where language=? and word=?',(l,w)):
    selected[rec[0]]=rec;wants[rec[0]].append(i)
  s.close();readings=0;links=0;exact=0
  with gzip.open(archive,'rb') as f,d:
   for line,offset,length,l,w,p,n,h in sorted(selected.values(),key=lambda x:x[1]):
    f.seek(offset);raw=f.read(length);check(hashlib.sha256(raw).hexdigest()==h and len(raw)==length,'record hash');r=json.loads(raw);check((r['lang_code'],norm(r['word']),r.get('pos'),len(r.get('senses',[])))==(l,w,p,n),'source identity')
    d.execute('insert into article values (?,?,?,?,?,?,?,?,?)',(ed,line,l,w,p,h,offset,length,raw))
    for i,x in enumerate(r.get('senses',[])):
     d.execute('insert into reading values (?,?,?,?,?,?)',(ed,line,i,role(r,x),canon(x.get('glosses',[])),canon(x)));readings+=1
    for sid in sorted(wants[line]):
     d.execute('insert into match values (?,?,?,?)',(sid,ed,line,'exact_NFC_spelling_not_identity'));links+=1
     g=scopes[sid]['pass2'].get('reading')
     if not isinstance(g,str) or not g.strip():continue
     for i,x in enumerate(r.get('senses',[])):
      if any(isinstance(v,str) and norm(v.strip())==norm(g.strip()) for v in x.get('glosses',[])):
       d.execute('insert into exact_gloss values (?,?,?,?)',(sid,ed,line,i));exact+=1
  source_results[ed]={'articles':len(selected),'readings':readings,'scope_article_links':links,'literal_prior_gloss_matches':exact,'seconds':time.monotonic()-start}
  print(ed,canon(source_results[ed]),flush=True)
 by=collections.defaultdict(collections.Counter);tot=collections.defaultdict(collections.Counter);tier=collections.defaultdict(collections.Counter)
 for i,f,l,w,status,reading,raw in d.execute('select * from review_scope order by id'):
  a=d.execute('select count(*) from match where scope_id=?',(i,)).fetchone()[0];nr=d.execute("select count(*) from match m join reading r on (r.edition,r.line)=(m.edition,m.line) where m.scope_id=? and role='not_marked_form_or_alternative'",(i,)).fetchone()[0];ne=d.execute('select count(*) from exact_gloss where scope_id=?',(i,)).fetchone()[0]
  cat='has_unmarked_source_reading' if nr else 'only_form_alt_or_zero_senses' if a else 'no_exact_article_in_these_editions'
  for c in (by[l,status],tot[status],tier[scopes[i]['pass2']['evidence_tier'],status]):c['total']+=1;c[cat]+=1;c['literal_prior_gloss_match']+=bool(ne)
 check(d.execute('pragma integrity_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'integrity');check(sum(x['total'] for x in tot.values())==833,'no lost decisions');d.close();os.replace(part,target)
 result={'schema':'stage62-recovered-review-source-attestation/1','review_ledger_sha256':LEDGER,'source_pins':PINS,'by_edition':source_results,'by_status':dict(tot),'by_language_status':{l:{s:dict(c) for (ll,s),c in by.items() if l==ll} for l in sorted({l for l,s in by})},'by_evidence_tier_status':{k:{s:dict(c) for (kk,s),c in tier.items() if kk==k} for k in sorted({k for k,s in tier})},'canonical_reading_matches_certified':0,'scientific_acceptance':False,'original_review_status_changes':0,'database_sha256':sha(target),'database_bytes':target.stat().st_size,'seconds':time.monotonic()-t}
 (out/'report.json').write_text(canon(result)+'\n');print(canon({'by_status':result['by_status'],'database_sha256':result['database_sha256'],'seconds':result['seconds']}))
if __name__=='__main__':run(*map(Path,sys.argv[1:7]))
