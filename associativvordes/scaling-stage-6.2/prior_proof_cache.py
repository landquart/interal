#!/usr/bin/env python3
"""Preserve reviewed canonical scopes and recover their exact native dictionary evidence.
The cache is keyed by the original complete scope. Source-article links to new proposals
are evidence access only: a source reading does not identify a normative family.
"""
import collections,gzip,hashlib,json,os,sqlite3,sys,time,unicodedata,zipfile
from pathlib import Path
PINS={'frozen':'8947e4c85dae4095066614d02023606b751014685c363050fd3521f10e4e685d','index':'ac8d5471abca6c639a27e03ea9fe4724ae713c90cb13782a2dff28a8e2b10964','owner':'98a893ee57a8b79e0689274214665a472faa32d4e6c154f58c512b7b1a6bd682','model':'eea6b8a0799090b8225c4dd13756d18ab1db06a8e534a80f6bf8db45a2e0426f','ru':'98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da','de':'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe','ri':'cc4f4370ecf384296c8af49800f184cba7fd0eb01eb601245847e3248894188b','di':'fdccc66b57f9c5b043ec0e1c44fca11028b11fed46b841403bc016466a197443'}
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def check(b,m):
 if not b:raise ValueError(m)
def norm(x):return unicodedata.normalize('NFC',x)
def lookup(d,scope):return d.execute('select status,payload from reviewed_scope where id=?',(canon(scope),)).fetchone()
def run(frozen,index,owner,model,ru,de,ri,di,out):
 t=time.monotonic();files=dict(zip(PINS,(frozen,index,owner,model,ru,de,ri,di)));check(all(sha(p)==PINS[k] for k,p in files.items()),'input lock')
 with zipfile.ZipFile(frozen) as z:j=json.loads(z.read('index.json'))
 old=[(k,v) for k in ('working','frequencyPending','excluded','deferred') for v in j[k]];check(len(old)==len({v['id'] for _,v in old})==151,'scope count')
 ow=json.loads(owner.read_text())['rows'];mo=json.loads(model.read_text());check(len(ow)==16 and len(mo['rows'])==12,'owner scope counts')
 out.mkdir(exist_ok=True,parents=True);target=out/'proof-cache.sqlite';part=out/'proof-cache.partial.sqlite';check(not target.exists() and not part.exists(),'fresh build required');d=sqlite3.connect(part);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768')
 d.executescript('''create table plan(element_id text primary key,family_id text,form text,meaning text,kind text,payload text);create table reviewed_scope(id text primary key,element_id text references plan(element_id),family_id text,language text,lemma text,sense_id text,lexeme_id text,national_form text,status text,bucket text,payload text);create table model(id text primary key,payload text);create table model_scope(model_id text references model(id),scope_id text references reviewed_scope(id),payload text,primary key(model_id,scope_id)) without rowid;create table model_registry(key text primary key,payload text);create table owner_scope(task text primary key,payload text);create table owner_archival_model(register_id text primary key,payload text);create table owner_model_receipt(key text primary key,payload text);create table article(edition text,line integer,language text,word text,pos text,raw_sha256 text,payload blob,primary key(edition,line)) without rowid;create table reading(edition text,line integer,slot integer,payload text,primary key(edition,line,slot),foreign key(edition,line) references article(edition,line)) without rowid;create table reviewed_reading(scope_id text references reviewed_scope(id),edition text,line integer,slot integer,primary key(scope_id,edition,line,slot),foreign key(edition,line,slot) references reading(edition,line,slot)) without rowid;create table owner_reading(task text references owner_scope(task),edition text,line integer,slot integer,primary key(task,edition,line,slot),foreign key(edition,line,slot) references reading(edition,line,slot)) without rowid;create table proposal_access(candidate text,edition text,line integer,slot integer,channel text,primary key(candidate,edition,line,slot,channel),foreign key(edition,line,slot) references reading(edition,line,slot)) without rowid;create table meta(key text primary key,value text);''')
 wants=collections.defaultdict(list);counts=collections.Counter();model_counts=collections.Counter();hash_conventions=collections.Counter();controls=0
 with d:
  for p in j['plans']:d.execute('insert into plan values (?,?,?,?,?,?)',(p['elementId'],p['familyId'],p['form'],p['meaning'],p['kind'],canon(p)))
  for bucket,v in old:
   x=v['scope'];sid=v['id'];key=json.loads(sid);check(sid==canon(key),'canonical scope serialization');check((key[0],key[2],key[3],key[4],key[5],key[6])==(x.get('familyId'),x['elementId'],x['language'],v['lexemeId'],v['senseId'],v['nationalForm']),'scope identity');check(x['lemma']==v['lexeme'],'lemma identity')
   d.execute('insert into reviewed_scope values (?,?,?,?,?,?,?,?,?,?,?)',(sid,x['elementId'],x.get('familyId'),x['language'],x['lemma'],v['senseId'],v['lexemeId'],v['nationalForm'],v['status'],bucket,canon(v)))
   counts[bucket]+=1
   loc=v.get('identity',{}).get('sourceLocator')
   if loc:
    e=loc['edition'];check(loc['archiveSHA256']==PINS[e] and loc['language']==x['language'] and loc['lemma']==x['lemma'],'native scope identity')
    wants[e,loc['line']].append(('reviewed',sid,loc['slot'],x['language'],x['lemma'],loc['rawSHA256'],v['identity']['gloss']))
  for m in j['modelRegistry']['models']:
   d.execute('insert into model values (?,?)',(m['id'],canon(m)))
   for r in m['readings']:
    rec=d.execute('select family_id,language,sense_id,lexeme_id,lemma from reviewed_scope where id=?',(r['scope'],)).fetchone();check(rec==(m['familyId'],m['language'],r['senseId'],r['lexemeId'],r['lemma']),'reviewed model scope');d.execute('insert into model_scope values (?,?,?)',(m['id'],r['scope'],canon(r)));model_counts[m['language']]+=1
  d.executemany('insert into model_registry values (?,?)',((k,canon(v)) for k,v in sorted(j['modelRegistry'].items())))
  for x in ow:
   d.execute('insert into owner_scope values (?,?)',(x['task'],canon(x)));ev=x['evidence']
   if ev['type']=='native_reading':wants[ev['edition'],ev['line']].append(('owner',x['task'],ev['slot'],x['language'],x['lemma'],ev['raw_sha256'],ev['gloss']))
  d.executemany('insert into owner_archival_model values (?,?)',((x['registerId'],canon(x)) for x in mo['rows']));d.executemany('insert into owner_model_receipt values (?,?)',((k,canon(v)) for k,v in sorted(mo.items()) if k!='rows'))
  d.executemany('insert into meta values (?,?)',[('input_pins',canon(PINS)),('code_sha256',sha(Path(__file__))),('scope','exact prior decisions; no propagation to unaligned proposal families')])
 # Read exact bytes by verified source offsets; preserve all alternative senses of the articles.
 for e,ar,ix in [('ru',ru,ri),('de',de,di)]:
  s=sqlite3.connect(f'file:{ix}?mode=ro',uri=True);selected=[]
  for ee,line in wants:
   if ee==e:
    rec=s.execute('select line,offset,length,language,word,pos,sense_slots,raw_sha256 from record where line=?',(line,)).fetchone();check(rec is not None,'missing locator');selected.append(rec)
  s.close()
  with gzip.open(ar,'rb') as f,d:
   for line,off,size,l,w,p,n,h in sorted(selected,key=lambda x:x[1]):
    f.seek(off);raw=f.read(size);x=json.loads(raw);check(hashlib.sha256(raw).hexdigest()==h and (x['lang_code'],norm(x['word']),x.get('pos'),len(x.get('senses',[])))==(l,w,p,n),'source byte identity')
    d.execute('insert into article values (?,?,?,?,?,?,?)',(e,line,l,w,p,h,raw));d.executemany('insert into reading values (?,?,?,?)',((e,line,i,canon(s)) for i,s in enumerate(x['senses'])))
    for kind,sid,slot,ll,ww,hh,gloss in wants[e,line]:
     convention='raw_line' if hh==h else 'line_without_CR_LF' if hh==hashlib.sha256(raw.rstrip(b'\r\n')).hexdigest() else None
     check((l,w)==(ll,norm(ww)) and convention is not None and gloss in x['senses'][slot].get('glosses',[]),'exact reading scope '+sid);hash_conventions[kind+':'+convention]+=1
     d.execute('insert into '+('reviewed_reading' if kind=='reviewed' else 'owner_reading')+' values (?,?,?,?)',(sid,e,line,slot))
 # Cross-reference the exact article with existing proposals; no new membership, no cross-scope reuse.
 d.execute('attach database ? as mass',(f'file:{index}?mode=ro',));covered=collections.Counter()
 with d:
  for e in ('ru','de'):
   for cid,line,slot,ch in d.execute(f'select m.candidate,m.line,r.slot,m.channel from mass.{e}_link m join reading r on r.edition=? and r.line=m.line join (select edition,line,slot from reviewed_reading union select edition,line,slot from owner_reading) t on (t.edition,t.line,t.slot)=(r.edition,r.line,r.slot) order by m.candidate,m.line,r.slot,m.channel',(e,)):
    d.execute('insert into proposal_access values (?,?,?,?,?)',(cid,e,line,slot,ch));covered[e]+=1
 # Lookup is authorized only by the original complete scope, not word or article alone.
 for _,x in old:
  key=json.loads(x['id']);got=lookup(d,key);check(got==(x['status'],canon(x)),'prior decision preservation')
  for i in range(len(key)):
   bad=key.copy();bad[i]='__stage62_unrelated__:'+str(bad[i]);check(lookup(d,bad) is None,'scope spillover');controls+=1
 check(d.execute('pragma integrity_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'integrity');check(d.execute('select count(*) from reviewed_reading').fetchone()[0]==24 and d.execute('select count(*) from owner_reading').fetchone()[0]==8,'native locators')
 tables=('plan','reviewed_scope','model','model_scope','owner_scope','owner_archival_model','article','reading','reviewed_reading','owner_reading','proposal_access');ns={k:d.execute('select count(*) from '+k).fetchone()[0] for k in tables};d.close();os.replace(part,target)
 r={'schema':'stage62-prior-proof-cache/1','pins':PINS,'database_sha256':sha(target),'database_bytes':target.stat().st_size,'counts':ns,'reviewed_status_counts':dict(counts),'model_readings_by_language':dict(model_counts),'proposal_access_by_edition':dict(covered),'negative_scope_controls':controls,'hash_conventions':dict(hash_conventions),'membership_changes':0,'new_model_assignments':0,'scientific_acceptance':False,'seconds':time.monotonic()-t};(out/'report.json').write_text(canon(r)+'\n');print(canon(r))
if __name__=='__main__':run(*map(Path,sys.argv[1:10]))
