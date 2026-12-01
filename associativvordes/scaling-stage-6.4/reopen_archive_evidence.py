#!/usr/bin/env python3
"""Reopen all available hash-pinned dictionary citations, without inferring membership.
The archived evaluation labels are neither changed nor used to train the algorithm.
"""
import collections, gzip, hashlib, json, os, re, sqlite3, time, unicodedata, zipfile
from full_carriers import R,O,PINS,sha,check,save,canon,classify
ZIP=R.parent/'stage64-eval-b.zip'
ZIP_PIN='8bac5bd17fe1ad3e8d7fd7fc6c0b63c99605c871ca771651a1280d2b2f00e5b1'
REF=re.compile(r'([a-z]+)wiktionary@([a-f0-9]{64}):(\d+)(?:#sense-(\d+))?')
REL=re.compile(r'recovery_sources/etymdb\.jsonl:relation-line-(\d+)')
SPLITS=('development','internal_validation','archive_quarantine')
def nfc(s):return unicodedata.normalize('NFC',s)
def key(s):return ' '.join(nfc(s).split())
def rows(z,p):return [json.loads(x) for x in z.read(p).splitlines() if x.strip()]
def run():
 t=time.monotonic();check(sha(ZIP)==ZIP_PIN,'archive lock')
 carrier=O/'full-carriers.sqlite';check(sha(carrier)==json.loads((O/'full-carriers-receipt.json').read_text())['sha256'],'carrier lock')
 dest=O/'reopened-reference-evidence.sqlite';tmp=dest.with_suffix('.partial');check(not dest.exists() and not tmp.exists(),'preserve prior checkpoint')
 d=sqlite3.connect(tmp);d.execute('pragma foreign_keys=on');d.execute('pragma synchronous=FULL');d.execute('pragma cache_size=-32768')
 d.executescript('''create table archive_scope(id text primary key,split text,family_id text,lexeme_id text,sense_id text,language text,word text,pos text,gloss text,payload text);
 create table archive_evidence(id text primary key,scope text references archive_scope(id),payload text);
 create table citation(evidence text references archive_evidence(id),edition text,archive_sha256 text,line integer,cited_sense integer not null,field text,status text,primary key(evidence,edition,archive_sha256,line,cited_sense)) without rowid;
 create table source_article(edition text,line integer,language text,word text,pos text,raw_sha256 text,raw blob,primary key(edition,line)) without rowid;
 create table source_reading(edition text,line integer,slot integer,status text,glosses text,primary key(edition,line,slot),foreign key(edition,line) references source_article(edition,line)) without rowid;
 create table reading_match(scope text references archive_scope(id),evidence text references archive_evidence(id),edition text,line integer,slot integer,state text,primary key(scope,evidence,edition,line,slot),foreign key(edition,line,slot) references source_reading(edition,line,slot)) without rowid;
 create table relation_citation(evidence text references archive_evidence(id),line integer,status text,primary key(evidence,line)) without rowid;
 create table native_relation(line integer primary key,raw_sha256 text,raw blob);
 create table meta(key text primary key,value text);''')
 tasks=collections.defaultdict(dict);scope={};relation_tasks=collections.defaultdict(set)
 with zipfile.ZipFile(ZIP) as z,d:
  for split in SPLITS:
   p='projections/'+split+'/'
   for f,h in json.loads(z.read(p+'SHA256SUMS.json')).items():check(hashlib.sha256(z.read(p+f)).hexdigest()==h,'archive ledger '+p+f)
   lex={x['id']:x for x in rows(z,p+'lexemes.jsonl')};sense={x['id']:x for x in rows(z,p+'senses.jsonl')}
   for m in rows(z,p+'effective_memberships.jsonl'):
    l=lex[m['lexeme_id']];s=sense[m['sense_id']];check(s['lexeme_id']==l['id'],'sense scope')
    info=(l['language'],nfc(l['lemma_candidate']),l.get('pos'),s.get('gloss'));scope[m['id']]=info
    d.execute('insert into archive_scope values (?,?,?,?,?,?,?,?,?,?)',(m['id'],split,m['family_id'],l['id'],s['id'],*info,canon(m)))
   for e in rows(z,p+'evidence.jsonl'):
    mid=e.get('membership_id');check(mid in scope,'scope missing');d.execute('insert into archive_evidence values (?,?,?)',(e['id'],mid,canon(e)))
    text=e.get('raw_text') or ''
    for match in REF.finditer(text):
     ed,h,ln,slot=match.groups();ln=int(ln);slot=int(slot) if slot else -1;available=ed in PINS and PINS[ed][1]==h
     d.execute('insert or ignore into citation values (?,?,?,?,?,?,?)',(e['id'],ed,h,ln,slot,e.get('field'),'awaiting_raw_reopen' if available else 'exact_snapshot_unavailable'))
     if available:tasks[ed].setdefault(ln,set()).add((e['id'],slot,mid))
    for match in REL.finditer(text):
     line=int(match.group(1));relation_tasks[line].add(e['id']);d.execute('insert or ignore into relation_citation values (?,?,?)',(e['id'],line,'awaiting_raw_reopen'))
 check(len(scope)==13240,'archive scope count')
 c=sqlite3.connect(carrier.resolve().as_uri()+'?mode=ro',uri=True)
 for ed,(path,pin,expected) in sorted(PINS.items()):
  check(sha(R/path)==pin,'source pin '+ed);wanted=tasks[ed];seen=set()
  with gzip.open(R/path,'rb') as f,d:
   for n,raw in enumerate(f,1):
    if n not in wanted:continue
    seen.add(n);a=json.loads(raw);w=nfc(a['word']);l=a['lang_code'];p=a.get('pos');h=hashlib.sha256(raw).digest();ss=a.get('senses',[])
    cv=c.execute('select language,word,pos,raw_sha256,sense_count from article where edition=? and line=?',(ed,n)).fetchone()
    if cv is not None:check(cv==(l,w,p,h,len(ss)),'carrier raw identity')
    d.execute('insert into source_article values (?,?,?,?,?,?,?)',(ed,n,l,w,p,h.hex(),raw))
    d.executemany('insert into source_reading values (?,?,?,?,?)',((ed,n,i,classify(a,s),canon(s.get('glosses',[]))) for i,s in enumerate(ss)))
    for eid,slot,mid in sorted(wanted[n]):
     ml,mw,mp,mg=scope[mid];matches=[]
     if (l,w)!=(ml,mw):state='language_or_exact_spelling_mismatch'
     elif not mp or mp!=p:state='pos_not_exact'
     else:
      matches=[i for i,s in enumerate(ss) if mg and any(key(g)==key(mg) for g in s.get('glosses',[]) if isinstance(g,str))]
      if slot!=-1:
       if not 1<=slot<=len(ss):state='cited_sense_out_of_range'
       elif slot-1 not in matches:state='cited_gloss_not_exact'
       else:matches=[slot-1];state='exact_cited_reading' if classify(a,ss[slot-1])=='unmarked_reading' else 'exact_cited_form_or_alternative'
      elif len(matches)==1:state='exact_unique_gloss_reading' if classify(a,ss[matches[0]])=='unmarked_reading' else 'exact_form_or_alternative'
      elif not matches:state='article_only_gloss_not_exact'
      else:state='multiple_exact_gloss_readings'
     if state.startswith('exact_') or state=='multiple_exact_gloss_readings':
      d.executemany('insert or ignore into reading_match values (?,?,?,?,?,?)',((mid,eid,ed,n,i,state) for i in matches))
     d.execute('update citation set status=? where evidence=? and edition=? and archive_sha256=? and line=? and cited_sense=?',(state,eid,ed,pin,n,slot))
   check(n==expected,'dictionary full scan');d.execute("update citation set status='line_not_found' where edition=? and status='awaiting_raw_reopen'",(ed,))
  print('REOPEN',ed,'wanted',len(wanted),'found',len(seen),flush=True)
 c.close()
 finish(d,tmp,dest,carrier,t,len(scope),relation_tasks)

def finish(d,tmp,dest,carrier,t,scope_count,relation_tasks):
 relation=R/'sources/etymdb_links_info.csv';check(sha(relation)=='d7c91df0e4fdc549ad26208ea99a7c881603dcd9cbc6b80d6200b0fed9363c10','EtymDB relation lock')
 with relation.open('rb') as f,d:
  for n,b in enumerate(f,1):
   if n in relation_tasks:
    d.execute('insert into native_relation values (?,?,?)',(n,hashlib.sha256(b).hexdigest(),b))
    d.executemany("update relation_citation set status='raw_relation_reopened_scope_not_proved' where line=? and evidence=?",((n,e) for e in sorted(relation_tasks[n])))
  check(n==724906,'relation source count');d.execute("update relation_citation set status='line_not_found' where status='awaiting_raw_reopen'")
  d.executemany('insert into meta values (?,?)',[('archive_sha256',ZIP_PIN),('carrier_sha256',sha(carrier)),('policy','owner-2026-12-02-index'),('meaning','source evidence alignment only, not membership confirmation')])
 check(d.execute('pragma integrity_check').fetchone()==('ok',) and not d.execute('pragma foreign_key_check').fetchall(),'integrity');check(not d.execute("select 1 from citation where status='awaiting_raw_reopen' limit 1").fetchone(),'uncompleted reopen')
 stats={'schema':'stage64-archive-evidence-reopen/1','archive_pin':ZIP_PIN,'scope_count':scope_count,'evidence_records':d.execute('select count(*) from archive_evidence').fetchone()[0],'citations':d.execute('select count(*) from citation').fetchone()[0],'citation_states':dict(d.execute('select status,count(*) from citation group by status')),'article_count':d.execute('select count(*) from source_article').fetchone()[0],'source_reading_count':d.execute('select count(*) from source_reading').fetchone()[0],'exact_unmarked_reading_scopes':d.execute("select count(distinct scope) from reading_match where state in ('exact_cited_reading','exact_unique_gloss_reading')").fetchone()[0],'exact_unmarked_scope_by_language':dict(d.execute("select s.language,count(distinct m.scope) from reading_match m join archive_scope s on s.id=m.scope where m.state in ('exact_cited_reading','exact_unique_gloss_reading') group by s.language")),'unavailable_exact_source_editions':[list(x) for x in d.execute("select edition,archive_sha256,count(*) from citation where status='exact_snapshot_unavailable' group by edition,archive_sha256")],'native_relation_citation_states':dict(d.execute('select status,count(*) from relation_citation group by status')),'native_relations_reopened':d.execute('select count(*) from native_relation').fetchone()[0],'new_memberships':0,'labels_changed':0,'production_changed':False,'seconds':time.monotonic()-t}
 d.close();os.replace(tmp,dest);stats['sha256']=sha(dest);stats['bytes']=dest.stat().st_size;save(O/'reopened-reference-evidence-receipt.json',stats);print(canon(stats),flush=True)
def resume():
 # Resume after the complete dictionary phase; verify every available citation was reopened.
 t=time.monotonic();carrier=O/'full-carriers.sqlite';dest=O/'reopened-reference-evidence.sqlite';tmp=dest.with_suffix('.partial')
 check(tmp.exists() and not dest.exists(),'resume requires partial database');check(sha(ZIP)==ZIP_PIN,'archive lock')
 check(sha(carrier)==json.loads((O/'full-carriers-receipt.json').read_text())['sha256'],'carrier lock')
 d=sqlite3.connect(tmp);d.execute('pragma foreign_keys=on');d.execute('pragma synchronous=FULL')
 check(d.execute('pragma integrity_check').fetchone()==('ok',),'partial integrity')
 check(d.execute('select count(*) from archive_scope').fetchone()[0]==13240,'scope count')
 check(not d.execute("select 1 from citation where status='awaiting_raw_reopen' limit 1").fetchone(),'dictionary phase incomplete')
 check(not d.execute('select 1 from native_relation limit 1').fetchone(),'relation phase not fresh')
 for ed,(path,pin,_) in sorted(PINS.items()):
  check(sha(R/path)==pin,'source lock')
  check(not d.execute('select distinct line from citation where edition=? and archive_sha256=? except select line from source_article where edition=?',(ed,pin,ed)).fetchone(),'article coverage')
 for ed,n,h,raw in d.execute('select edition,line,raw_sha256,raw from source_article'):
  check(hashlib.sha256(raw).hexdigest()==h,'partial raw bytes')
 tasks=collections.defaultdict(set)
 for e,n in d.execute('select evidence,line from relation_citation'):tasks[n].add(e)
 finish(d,tmp,dest,carrier,t,13240,tasks)
if __name__=='__main__':
 import sys
 resume() if '--resume' in sys.argv else run()
