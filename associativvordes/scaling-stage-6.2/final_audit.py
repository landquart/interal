#!/usr/bin/env python3
"""Audit and consolidate stage62 finite source-proposal experiment.
The frozen normative registry, source identities and proposals remain distinct.
"""
import collections,decimal,hashlib,json,math,os,re,resource,sqlite3,sys,time,zipfile
from pathlib import Path
from native_compact import sha,check,canon,ro
from frequency_mass import W,fold,calculate
from support_join import nfc,project
from typed_cache import selected
D=decimal.Decimal
ROOT=Path(__file__).parent

def eq(a,b,tables):
 with ro(a) as d:
  d.execute('attach database ? as b',(str(b),))
  for tab in tables:check(not d.execute(f'select * from main.{tab} except select * from b.{tab}').fetchone() and not d.execute(f'select * from b.{tab} except select * from main.{tab}').fetchone(),'unequal '+tab)

def numeric(db,root):
 t=time.monotonic();d=ro(db);sources={k:json.loads(v) for k,v in d.execute('select * from source')};check(len(sources)==23,'sources');unknown=0;worst=0.;raw_count=0;bylang=collections.defaultdict(list)
 for s in sources.values():
  bylang[s['language']].append(s);p=root/s['id'];check(sha(p)==s['sha256'],'source pin');raw=json.loads(p.read_bytes());check(len(raw)==s['records'],'source count')
  for rank,w,ipm in d.execute('select rank,spelling,ipm from raw where source=?',(s['id'],)):check(raw[rank]=={w:ipm},'raw observation');raw_count+=1
  del raw
 observed={};counts=collections.Counter();sums=collections.defaultdict(lambda:D(0));present=set()
 for l,w,mode,sid,rank,match,spelling,ipm in d.execute('select h.language,h.word,h.mode,h.source,h.rank,h.match,r.spelling,r.ipm from hit h join raw r using(source,rank)'):
  key=(l,w,mode,sid);counts[key]+=1;check(sources[sid]['language']==l,'frequency language');
  if mode=='projection':check(l=='ru' and project(nfc(spelling))==w and match=='source_transliteration','projection');present.add(key);sums[key]+=D(str(ipm))
  else:
   check(fold(spelling)==fold(w) and match==('exact' if nfc(spelling)==w else 'case_or_diacritic_variant'),'spelling match')
   if match=='exact':present.add(key);sums[key]+=D(str(ipm))
 for l,w,mode,sid,upper,n in d.execute('select * from observation'):
  key=(l,w,mode,sid);s=sources[sid];check(counts[key]==n,'observation rows');x=sums[key] if key in present else None if mode=='projection' else D(0) if s['coverage']=='full' else D(str(s['cutoffIpm'])) if s['coverage']=='truncated' and s['cutoffIpm'] is not None else None
  check((upper is None and x is None) or x is not None and upper is not None and math.isclose(upper,float(x),rel_tol=1e-12,abs_tol=1e-12),'observation bounds');observed[key]=x;unknown+=x is None
 with decimal.localcontext() as ctx:
  ctx.prec=45;n=0
  ln301=D(301).ln()
  for l,w,mode,fl,fh,il,ih,details in d.execute('select * from profile'):
   n+=1;cats=collections.defaultdict(list)
   for s in bylang[l]:cats[s['category']].append(observed[l,w,mode,s['id']])
   total=sum(D(str(W[k])) for k in cats);fs=D(0);ips=D(0);unbounded=False
   for k,vals in cats.items():
    wt=D(str(W[k]))/total;x=None if None in vals else sum(vals)/D(len(vals));fs+=wt*(D(100) if x is None else min(D(100),(D(1)+x).ln()/ln301*100))
    if x is None:unbounded=True
    else:ips+=wt*x
   err=abs(float(fs)-fh);worst=max(worst,err);check(fl==il==0 and err<1e-10 and (ih is None if unbounded else ih is not None and math.isclose(ih,float(ips),rel_tol=1e-12,abs_tol=1e-12)),'numeric oracle')
 check(n==31676 and raw_count==87251 and len(observed)==123863,'frequency inventory');d.close();return {'profiles':n,'rawRowsRecheckedAgainstOriginalFiles':raw_count,'sourceObservations':len(observed),'unknownUpperIPM':unknown,'maximumFAbsoluteError':worst,'seconds':time.monotonic()-t}

def copy(d,prefix,path):
 d.execute('attach database ? as src',(str(path),));tables=d.execute("select name,sql from src.sqlite_master where type='table' order by rowid").fetchall();d.execute('begin immediate')
 with d:
  d.execute('pragma defer_foreign_keys=on')
  for tab,ddl in tables:
   ddl=re.sub(r'(?i)\bcreate table\s+(?:if not exists\s+)?'+tab+r'\b','CREATE TABLE '+prefix+'_'+tab,ddl,count=1);ddl=re.sub(r'(?i)\breferences\s+([A-Za-z_][A-Za-z_0-9]*)',lambda m:'REFERENCES '+prefix+'_'+m.group(1),ddl);d.execute(ddl)
  for tab,_ in tables:
   x=prefix+'_'+tab;d.execute(f'insert into main.{x} select * from src.{tab}');check(not d.execute(f'select * from main.{x} except select * from src.{tab}').fetchone() and not d.execute(f'select * from src.{tab} except select * from main.{x}').fetchone(),'copy loss '+x)
 d.execute('detach database src')

def prior_check(root):
 s=root.parent/'stage61-final/store/source-store.sqlite';p=root/'support-one';checks={}
 for name,old,table,cols in [('wiki-ru',s,'wiki_link','line,channel'),('wiki-de',root.parent/'stage61-work/wiki-de/wiktextract.sqlite','link','line,channel'),('glemm',s,'glemm_link','source_id,line,endpoint,channel'),('vasmer',s,'graph_vasmer_link','article,channel')]:
  with ro(p/(name+'.sqlite')) as d:
   d.execute('attach database ? as old',(str(old),));a=f"select 'E:'||anchor||':'||native_id,{cols} from old.{table}";b=f"select candidate,{cols} from main.link where candidate like 'E:%'";check(not d.execute(a+' except '+b).fetchone() and not d.execute(b+' except '+a).fetchone(),'prior '+name);checks[name]=d.execute('select count(*) from ('+a+')').fetchone()[0]
 old=ro(s);f=ro(root/'freq-one/frequency.sqlite');n=0;no=0;err=0.
 for ch,a,i,payload in old.execute('select channel,anchor,native_id,payload from frequency_profile'):
  x=json.loads(payload);mode='projection' if ch=='ru_projection' else 'exact';cid=f'E:{a}:{i}';q=f.execute('select language,word,mode from candidate_profile where candidate=? and mode=?',(cid,mode)).fetchone();v=f.execute('select F_low,F_high,ipm_low,ipm_high from profile where (language,word,mode)=(?,?,?)',q).fetchone();want=x['conditionalF']['interval']+x['conditionalF']['weightedIpm'];n+=1
  for aa,bb in zip(v,want):check((aa is None and bb is None) or aa is not None and bb is not None and math.isclose(aa,bb,rel_tol=1e-12,abs_tol=1e-12),'prior F');err=max(err,abs(aa-bb) if aa is not None else 0)
  for o in x['observations']:
   u=f.execute('select upper from observation where (language,word,mode,source)=(?,?,?,?)',(*q,o['sourceId'])).fetchone()[0];v=o['ipm'][1];check((u is None and v is None) or u is not None and v is not None and math.isclose(u,v,rel_tol=1e-12,abs_tol=1e-12),'prior IPM');no+=1
   arows=set(f.execute('select h.rank,r.spelling,r.ipm,h.match from hit h join raw r using(source,rank) where (h.language,h.word,h.mode,h.source)=(?,?,?,?)',(*q,o['sourceId'])));brows={(r['rank'],r['spelling'],r['ipm'],r.get('match','source_transliteration')) for r in o['rows']};check(arows==brows,'prior frequency rows')
 old.close();f.close();check(n==9825 and no==38742,'prior profile count');return {'priorSourceLinks':checks,'priorFrequencyProfiles':n,'priorFrequencyObservations':no,'maximumFOrIPMAbsoluteError':err}

def model_replay(frozen):
 t=time.monotonic()
 with zipfile.ZipFile(frozen) as z:
  discovery=json.loads(z.read('discovery.json'));ix=json.loads(z.read('index.json'));search=json.loads(z.read('model-search.json'));ev=json.loads(z.read('evaluation.json'));props={(r['elementId'],r['language'],r['lemma']) for r in search['rows'] if 'stage4.5_proposal' in r['channels']};c=collections.Counter();labels=collections.defaultdict(set)
  for b in discovery['families']:
   for r in b['candidates']:
    if (b['elementId'],r['language'],r['lemma']) in props:c['matched']+=1;c['scoped']+=bool(r.get('scopes'));c[r.get('modelVerification',{}).get('status','no_model_verification')]+=1
  for st in ['working','frequencyPending','excluded','deferred']:
   for r in ix[st]:q=r['scope'];labels[q['elementId'],q['language'],q['lemma']].add(st)
  check(len(props)==c['matched']==728,'model proposal archive');return {'cachedScopedProposals':len(props),'cacheReplaySeconds':time.monotonic()-t,'verificationCounts':dict(c),'admissibleScopedSpellingBuckets':sum(bool(labels[k]&{'working','frequencyPending'}) for k in props),'excludedScopedSpellingBuckets':sum('excluded' in labels[k] for k in props),'noScopedDecision':sum(not labels[k] for k in props),'onlyModelChannelInGraphSearch':sum(r['channels']==['stage4.5_proposal'] for r in search['rows']),'developmentMetrics':ev['overall']['documentedLinguisticDecision']['known_inclusion'],'developmentCases':ev['overall']['caseCount'],'independentTestUsed':False,'liveExternalModelCalls':0,'liveLatencyTokenCostUnavailable':True,'frozenIndexSHA256':hashlib.sha256(z.read('index.json')).hexdigest(),'frozenPartitions':{k:len(ix[k]) for k in ['working','frequencyPending','excluded','deferred','unreviewed']}}

def run(root,output):
 t=time.monotonic();output.mkdir(exist_ok=True,parents=True);frame=root.parent/'stage61-proof/frame/frame.sqlite';frozen=root.parent/'stage55-frozen-integration.zip';p1=root/'support-one';p5=root/'support-five';cache=root/'compact-five-4/native.sqlite';typed=root/'typed-five/typed.sqlite';freq=root/'freq-five/frequency.sqlite'
 checks=prior_check(root)
 for n in ('wiki-ru','wiki-de','glemm','vasmer'):
  with ro(p5/(n+'.sqlite')) as d:tabs=[v[0] for v in d.execute("select name from sqlite_master where type='table'")]
  eq(p5/(n+'.sqlite'),root/'support-inc'/(n+'.sqlite'),tabs);eq(p5/(n+'.sqlite'),root/'support-five-serial'/(n+'.sqlite'),tabs)
 eq(freq,root/'freq-inc/frequency.sqlite',['source','raw','observation','hit','profile','candidate_profile']);oracle=numeric(freq,root/'frequency');model=model_replay(frozen)
 paths={'native':cache,'typed':typed,'scope':p5/'candidates.sqlite','ru':p5/'wiki-ru.sqlite','de':p5/'wiki-de.sqlite','glemm':p5/'glemm.sqlite','vasmer':p5/'vasmer.sqlite','frequency':freq};pins={k:sha(p) for k,p in paths.items()};dest=output/'experimental-proposal-index.sqlite';tmp=dest.with_suffix('.partial');check(not dest.exists() and not tmp.exists(),'fresh destination');d=sqlite3.connect(tmp);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768');d.execute('pragma synchronous=FULL');d.executescript('''create table unit(id text primary key,source_kind text,language text,form text,gloss text,source_role text,canonical_element_id text,normative_status text);create table seed_article(edition text,line integer,raw_sha256 text,payload blob,primary key(edition,line)) without rowid;create table seed_reading(edition text,line integer,slot integer,glosses text,payload text,primary key(edition,line,slot),foreign key(edition,line) references seed_article(edition,line)) without rowid;create table receipt(name text primary key,payload text);''')
 for k,p in paths.items():copy(d,k,p);print('copied',k,flush=True)
 d.execute('attach database ? as frame',(str(frame),))
 with d:
  d.execute("insert into unit select 'E:'||a.id,'etymdb_anchor',a.language,a.form,a.gloss,'historical_anchor',NULL,'not_assessed' from frame.historical_anchor a join native_completed c on a.id=c.anchor")
  d.execute("insert into unit select 'W:'||e.edition||':'||e.line,'typed_source_article',e.language,e.word,NULL,e.role,NULL,'not_assessed' from frame.element e join typed_seed s using(edition,line)")
  d.execute('insert into seed_article select e.edition,e.line,e.raw_sha256,e.payload from frame.element e join typed_seed s using(edition,line)');d.execute('insert into seed_reading select r.* from frame.reading r join typed_seed s using(edition,line)')
 d.execute('detach database frame');check(d.execute('select count(*) from unit').fetchone()[0]==11711,'units');check(d.execute('select count(*) from seed_article').fetchone()[0]==730,'typed seeds')
 d.executescript('''create table review_queue(candidate text primary key references scope_candidate(id),unit text references unit(id),language text,ru_links integer,de_links integer,glemm_links integer,vasmer_links integer,frequency_profiles integer,canonical_lexeme_id text,canonical_sense_id text,lexical_head_id text,correspondence text,semantic_proof text,membership text,model_id text,representative text,A_low real,A_high real,P_low real,P_high real);''')
 with d:
  d.execute('''insert into review_queue with r as (select candidate,count(*) n from ru_link group by candidate),e as (select candidate,count(*) n from de_link group by candidate),g as (select candidate,count(*) n from glemm_link group by candidate),v as (select candidate,count(*) n from vasmer_link group by candidate),f as (select candidate,count(*) n from frequency_candidate_profile group by candidate) select c.id,c.unit,c.language,coalesce(r.n,0),coalesce(e.n,0),coalesce(g.n,0),coalesce(v.n,0),coalesce(f.n,0),NULL,NULL,NULL,NULL,NULL,'not_assessed',NULL,NULL,NULL,NULL,NULL,NULL from scope_candidate c left join r on c.id=r.candidate left join e on c.id=e.candidate left join g on c.id=g.candidate left join v on c.id=v.candidate left join f on c.id=f.candidate''')
  d.executemany('insert into receipt values (?,?)',[('source_pins',canon(pins)),('prior_checks',canon(checks)),('numeric',canon(oracle)),('model_replay',canon(model)),('scientific_gate',canon({'normativeDenominator':None,'independentPrecisionRecallF1':None,'newConfirmedMemberships':0,'productionChanged':False}))])
 check(d.execute('pragma integrity_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'consolidated integrity');check(d.execute("select count(*) from review_queue where frequency_profiles=0 or membership<>'not_assessed' or canonical_sense_id is not null or model_id is not null").fetchone()[0]==0,'unassessed state')
 for tab in ('ru_link','de_link','glemm_link','vasmer_link','frequency_candidate_profile'):check(not d.execute(f'select candidate from {tab} except select id from scope_candidate').fetchone(),'orphan '+tab)
 counts={k:d.execute('select count(*) from '+k).fetchone()[0] for k, in d.execute("select name from sqlite_master where type='table'")};coverage={l:[n,r,e,g,v,a] for l,n,r,e,g,v,a in d.execute('''select language,count(*),sum(ru_links>0),sum(de_links>0),sum(glemm_links>0),sum(vasmer_links>0),sum(ru_links+de_links+glemm_links+vasmer_links>0) from review_queue group by language''')};roles=d.execute('select source_role,count(*) from unit group by source_role').fetchall();d.close();os.replace(tmp,dest);report={'schema':'stage62-finite-proposal-index/1','unitDenominator':233933,'selectedUnits':11711,'actualFraction':11711/233933,'inputPins':pins,'counts':counts,'supportCoverageColumns':['candidates','ru_wiktextract','de_wiktextract','glemm','vasmer','any_support'],'supportCoverageByLanguage':coverage,'sourceRoles':dict(roles),'priorChecks':checks,'numericOracle':oracle,'modelReplay':model,'completeEqualsIncremental':True,'serialEqualsParallel':True,'sourceLevelOnly':True,'normativeDenominator':None,'independentMetrics':None,'newConfirmedMemberships':0,'stage62Complete':False,'productionChanged':False,'databaseSHA256':sha(dest),'databaseBytes':dest.stat().st_size,'seconds':time.monotonic()-t,'peakRSSKiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss};(output/'report.json').write_text(canon(report)+'\n');print(canon(report),flush=True)
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
