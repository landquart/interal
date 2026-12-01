#!/usr/bin/env python3
"""Enumerate source-native element hypotheses, not canonical normative elements.
Every source-bound hypothesis retains its type, form, reading and exact provenance.
"""
import collections,gzip,hashlib,json,math,os,resource,sqlite3,sys,time,unicodedata
from pathlib import Path
from historical_links import sha,canon,check,norm,LANGS,LANGMAP
PINS={'ru':'98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da','de':'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe','anchors':'f1b58c4d74561eadf8128a7f86b9a4dbf09ff110ab334724c16bb633e0b0b104'}
TYPES={'root':'root_source','prep':'preposition_source','postp':'postposition_source','prefix':'affix_source','suffix':'affix_source','affix':'affix_source','infix':'affix_source','circumfix':'affix_source','interfix':'affix_source'}
SEED='interal-stage61-element-source-frame-v1'
def priority(ed,l):return hashlib.sha256(f'{SEED}\0{ed}\0{l}'.encode()).hexdigest()
def run(ru,de,anchors,out):
 start=time.monotonic();sources={'ru':ru,'de':de,'anchors':anchors}
 for k,p in sources.items():check(sha(p)==PINS[k],'pin '+k)
 out.mkdir(exist_ok=True,parents=True);target=out/'frame.sqlite';part=out/'frame.partial.sqlite';receipt=out/'report.json';pending=out/'report.partial'
 ident=canon({'sources':PINS,'seed':SEED,'code_sha256':sha(Path(__file__))})
 if target.exists() or pending.exists():
  rp=receipt if receipt.exists() else pending;r=json.loads(rp.read_text());db=target if target.exists() else part
  check(r['identity']==json.loads(ident) and sha(db)==r['database_sha256'],'published checkpoint')
  if db==part:os.replace(part,target)
  if rp==pending:os.replace(pending,receipt)
  print(canon({'resumed':True,'seconds':time.monotonic()-start}));return
 d=sqlite3.connect(part);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768');d.execute('pragma synchronous=FULL')
 d.executescript('''create table if not exists meta(k text primary key,v text);create table if not exists done(phase text primary key,payload text);create table if not exists historical_anchor(id text primary key,language text,form text,gloss text,priority text,selected integer,screen_state text);create table if not exists element(edition text,line integer,language text,word text,pos text,role text,stratum text,priority text,raw_sha256 text,payload blob,selected integer default 0,normative_status text default 'not_assessed',primary key(edition,line)) without rowid;create table if not exists reading(edition text,line integer,slot integer,glosses text,payload text,primary key(edition,line,slot),foreign key(edition,line) references element(edition,line)) without rowid;create table if not exists candidate_article(edition text,line integer,language text,word text,pos text,raw_sha256 text,payload blob,primary key(edition,line)) without rowid;create table if not exists link(seed_edition text,seed_line integer,edition text,line integer,channel text,source_slot integer,primary key(seed_edition,seed_line,edition,line,channel,source_slot),foreign key(seed_edition,seed_line) references element(edition,line),foreign key(edition,line) references candidate_article(edition,line)) without rowid;''')
 old=d.execute("select v from meta where k='identity'").fetchone();check(old is None or old==(ident,),'checkpoint lock');d.execute('insert or ignore into meta values (?,?)',('identity',ident));d.commit()
 if not d.execute("select 1 from done where phase='anchors'").fetchone():
  with sqlite3.connect(f'file:{anchors}?mode=ro',uri=True) as a,d:
   d.executemany('insert into historical_anchor values (?,?,?,?,?,?,?)',((i,l,w,g,p,s,'target_gloss_present_type_unassessed' if g.strip() else 'target_gloss_unresolved') for i,l,w,g,p,s in a.execute('select * from anchor order by id')))
   counts=dict(d.execute('select screen_state,count(*) from historical_anchor group by screen_state'));check(sum(counts.values())==219619,'anchor denominator');d.execute('insert into done values (?,?)',('anchors',canon(counts)))
 for ed,archive in [('ru',ru),('de',de)]:
  phase='frame_'+ed
  if d.execute('select 1 from done where phase=?',(phase,)).fetchone():continue
  t=time.monotonic();counts=collections.Counter();n=0
  with gzip.open(archive,'rb') as f,d:
   for n,raw in enumerate(f,1):
    x=json.loads(raw);p=x.get('pos');l=x.get('lang_code');w=x.get('word')
    if p not in TYPES or not isinstance(w,str) or not isinstance(l,str):continue
    role=TYPES[p];stratum=role+'|'+(l if l in LANGS else 'other_source_languages');d.execute('insert into element(edition,line,language,word,pos,role,stratum,priority,raw_sha256,payload) values (?,?,?,?,?,?,?,?,?,?)',(ed,n,l,w,p,role,stratum,priority(ed,n),hashlib.sha256(raw).hexdigest(),raw));counts[role]+=1
    for i,r in enumerate(x.get('senses',[])):d.execute('insert into reading values (?,?,?,?,?)',(ed,n,i,canon(r.get('glosses',[])),canon(r)))
   strata=list(d.execute('select stratum,count(*) from element where edition=? group by stratum order by stratum',(ed,)))
   for st,num in strata:
    k=(num+99)//100;sel=d.execute('select line from element where edition=? and stratum=? order by priority,line limit ?',(ed,st,k)).fetchall();d.executemany('update element set selected=1 where edition=? and line=?',((ed,i) for i, in sel));check(len(sel)==k,'stratum count')
   r={'physical_rows':n,'by_role':dict(counts),'strata':[[st,num,(num+99)//100] for st,num in strata],'seconds':time.monotonic()-t};d.execute('insert into done values (?,?)',(phase,canon(r)))
  print(phase,canon(r),flush=True)
 # The selected units are complete source articles; all sense slots are retained.
 wanted=collections.defaultdict(list);selected=[]
 for ed,line,l,w,p,raw in d.execute('select edition,line,language,word,pos,payload from element where selected=1 order by edition,line'):
  wanted[l,norm(w)].append((ed,line));selected.append((ed,line,l,w,p,raw))
 # Exact same-language spelling and exact language-qualified historical link channels.
 # No automatic cross-language identity or normative allomorph inference.
 for ed,archive in [('ru',ru),('de',de)]:
  phase='retrieve_'+ed
  if d.execute('select 1 from done where phase=?',(phase,)).fetchone():continue
  t=time.monotonic();counts=collections.Counter();n=0
  with gzip.open(archive,'rb') as f,d:
   for n,raw in enumerate(f,1):
    x=json.loads(raw);l=x.get('lang_code');w=x.get('word');p=x.get('pos')
    if l not in LANGS or not isinstance(w,str):continue
    counts['control_articles']+=1;hits={(se,sl,'same_language_exact_spelling',-1) for se,sl in wanted.get((l,norm(w)),())}
    for i,link in enumerate(x.get('etymology_links',[])):
     if not isinstance(link,list) or len(link)!=2 or not all(isinstance(v,str) for v in link):continue
     surface,target_page=link;page,sep,frag=target_page.partition('#')
     if not sep or not page or not frag:continue
     label=frag.strip();m=label.rsplit('(',1);label=m[-1][:-1] if len(m)==2 and label.endswith(')') else label;ll=LANGMAP.get(norm(label))
     if ll is None:continue
     for form in {norm(surface),norm(page)}:
      hits.update((se,sl,'explicit_language_qualified_etymology_link',i) for se,sl in wanted.get((ll,form),()))
    if hits:
     d.execute('insert into candidate_article values (?,?,?,?,?,?,?)',(ed,n,l,w,p,hashlib.sha256(raw).hexdigest(),raw));d.executemany('insert into link values (?,?,?,?,?,?)',((se,sl,ed,n,ch,i) for se,sl,ch,i in sorted(hits)));counts['matched_articles']+=1;counts['candidate_links']+=len(hits)
   counts['physical_rows']=n;counts['seconds']=time.monotonic()-t;d.execute('insert into done values (?,?)',(phase,canon(counts)))
  print(phase,canon(counts),flush=True)
 check(d.execute('pragma integrity_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'integrity');check(d.execute('select count(*) from historical_anchor where selected=1').fetchone()[0]==2197,'historical sample');check(d.execute("select count(*) from element where normative_status<>'not_assessed'").fetchone()[0]==0,'promotion')
 for raw,h in d.execute('select payload,raw_sha256 from element union all select payload,raw_sha256 from candidate_article'):check(hashlib.sha256(raw).hexdigest()==h,'native hash')
 strata=list(d.execute('select edition,role,count(*),sum(selected) from element group by edition,role order by edition,role'));links=list(d.execute('select e.role,c.language,count(distinct l.seed_edition||\':\'||l.seed_line),count(*) from link l join element e on (e.edition,e.line)=(l.seed_edition,l.seed_line) join candidate_article c on (c.edition,c.line)=(l.edition,l.line) group by e.role,c.language order by e.role,c.language'));q={'typed_source_articles':d.execute('select count(*) from element').fetchone()[0],'typed_source_reading_slots':d.execute('select count(*) from reading').fetchone()[0],'typed_sample_articles':d.execute('select sum(selected) from element').fetchone()[0],'typed_sample_readings':d.execute('select count(*) from reading join element using(edition,line) where selected=1').fetchone()[0],'sample_candidate_articles':d.execute('select count(*) from candidate_article').fetchone()[0],'sample_candidate_links':d.execute('select count(*) from link').fetchone()[0],'sample_seeds_with_any_candidate':d.execute('select count(*) from (select distinct seed_edition,seed_line from link)').fetchone()[0]};r={'schema':'stage61-element-source-research-frame/1','identity':json.loads(ident),'source_frame_counts':q,'source_roles':strata,'source_link_counts_by_role_language':links,'phases':dict((p,json.loads(v)) for p,v in d.execute('select * from done')),'selected_ids_sha256':hashlib.sha256('\n'.join(f'{ed}:{n}' for ed,n,*_ in selected).encode()).hexdigest(),'canonical_normative_denominator':None,'new_memberships':0,'scientific_acceptance':False,'wall_seconds':time.monotonic()-start,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss};d.close();r['database_bytes']=part.stat().st_size;r['database_sha256']=sha(part)
 with pending.open('w') as f:f.write(canon(r)+'\n');f.flush();os.fsync(f.fileno())
 os.replace(part,target);os.replace(pending,receipt);print(canon(r))
if __name__=='__main__':run(*map(Path,sys.argv[1:5]))
