#!/usr/bin/env python3
"""Apply immutable owner decisions, preserve all original candidates, audit full archived model pools.
Do not treat working labels or spelling frequency as scientific labels/sense IPM.
"""
import collections as C, gzip, hashlib, json, math, pathlib as P, shutil, sqlite3, sys, time, unicodedata as U, zipfile
from decimal import Decimal as D, localcontext
ROOT=P.Path(sys.argv[1]); OUT=P.Path(sys.argv[2]); OUT.mkdir(exist_ok=True,parents=True); HERE=P.Path(__file__).parent
sys.path.insert(0,str(ROOT/'owner64'));sys.path.insert(0,str(HERE/'64_resume'))
from owner_scope import sha,stable,check_payload,PIN
from frequency_lookup import calculate,fold,nfc,project,W,PIN as FPIN

def need(x,m):
 if not x:raise ValueError(m)
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def save(n,x):(OUT/n).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def ro(p):return p.resolve().as_uri()+'?mode=ro&immutable=1'
ref=ROOT/'Interal_reference_projection.zip';cat=ROOT/'review_extract/result/experimental-index.sqlite';old=HERE/'64_resume/final/retrieval-final.sqlite';ownerfile=ROOT/'owner64/owner-decisions.json';ov=ROOT/'owner64/owner-overlay.sqlite';sc=HERE/'scopes/new-scopes.sqlite';frz=json.loads((HERE/'64_resume/final/freeze-final.json').read_text());o=json.loads(ownerfile.read_text());receipt=json.loads((ROOT/'owner64/receipt.json').read_text());sr=json.loads((HERE/'scopes/new-scope-receipt.json').read_text());need(sha(cat)==PIN['catalog'] and sha(ref)==PIN['reference'],'source pins');need(sha(old)==frz['database_sha256'] and sha(ov)==receipt['db_sha256'] and sha(ownerfile)==receipt['owner_payload_sha256'] and sha(sc)==sr['database_sha256'],'overlay pins');need(check_payload(o)=={'eligible':10,'excluded':6},'owner decisions')
# Immutable full base copy plus additive owner tables. Historical rows and all source masks preserved.
target=OUT/'effective-index.sqlite';part=target.with_suffix('.partial');need(not target.exists() and not part.exists(),'fresh build');shutil.copyfile(old,part);d=sqlite3.connect(part);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768');d.execute('attach database ? as owner',(ro(ov),));d.execute('attach database ? as newscope',(ro(sc),));d.execute('attach database ? as catalog',(ro(cat),))
d.executescript('''create table owner_family(id text primary key,payload text not null);
create table owner_entry(id text primary key,language text,word text,lexeme_id text,sense_id text,payload text);
create table owner_decision(id text primary key,entry_id text references owner_entry(id),family_id text,status text,payload text,unique(entry_id,family_id));
create table owner_supersedes(prior_id text primary key,entry_id text references owner_entry(id),payload text);
create table owner_role_routing(id text primary key,route text,payload text);
create table owner_proposal(query text references owner_family(id),language text,word text,mask integer check(mask>0),primary key(query,language,word)) without rowid;
create table owner_confirmed_membership(id text primary key,decision_id text unique references owner_decision(id),family_id text,language text,word text,lexeme_id text,sense_id text,payload text,unique(family_id,language,lexeme_id,sense_id));
create table archival_diagnostic(id text primary key,family text,language text,word text,lexeme_id text,sense_id text,role text,model_id text,split text,status text,payload text);
create table archival_model_audit(id text primary key,family text,language text,status text,payload text);
create table prior_model_audit(id text primary key,status text,payload text);
create table owner_model_proposal(id text primary key,membership_id text references owner_confirmed_membership(id),family text,language text,status text,model_key text,payload text);
create table spelling_frequency(language text,word text,mode text,payload text,primary key(language,word,mode)) without rowid;
create table closure_meta(key text primary key,value text);
create view effective_query as select id,'frozen' as source from query union all select id,'owner_scope' from owner_family;
create view effective_proposal as select query,language,word,mask,'frozen' as channel_namespace from proposal union all select query,language,word,mask,'owner_scope' from owner_proposal;
create view effective_decision as select id,family,language,lemma as word,sense,eligibility as status,authority,canonical_id,working_membership,payload,'prior' as provenance from catalog_decision p where not exists(select 1 from owner_supersedes s where s.prior_id=p.id) union all select x.id,x.family_id,e.language,e.word,json_extract(e.payload,'$.gloss'),x.status,'owner_explicit',null,case when x.status='eligible' then 1 else 0 end,x.payload,'owner' from owner_decision x join owner_entry e on e.id=x.entry_id;
''')
with d:
 for src,dst in [('family','owner_family'),('owner_entry','owner_entry'),('decision','owner_decision'),('supersedes','owner_supersedes'),('role_routing','owner_role_routing')]:d.execute(f'insert into main.{dst} select * from owner.{src}')
 d.execute('insert into owner_proposal select * from newscope.proposal')
 for e in o['entries']:
  for x in e['decisions']:
   if x['status']!='eligible':continue
   mid=stable('stage64:confirmed-membership',x['family_id'],e['language'],e['lexeme_id'],e['sense_id']);p=dict(scope=x['family_id'],lexeme_id=e['lexeme_id'],sense_id=e['sense_id'],identity_aliases=e['identity_aliases'],archive_membership_id=e['archive_membership_id'],owner_decision=x['id'],source_reading=e['reading'],authority='owner_explicit',normative_acceptance='not_assessed',scientific_gold=False,model_status='pending')
   d.execute('insert into owner_confirmed_membership values (?,?,?,?,?,?,?,?)',(mid,x['id'],x['family_id'],e['language'],e['word'],e['lexeme_id'],e['sense_id'],js(p)))
# Check all prior decision and links, not just row count. The frozen source can be read independently.
for table in ['decision','decision_candidate','decision_reading','owner_decision_history']:
 need(d.execute(f'select count(*) from catalog.{table}').fetchone()==d.execute(f'select count(*) from main.catalog_{table}').fetchone(),'prior table size '+table)
 need(d.execute(f'select * from catalog.{table} except select * from main.catalog_{table}').fetchone() is None,'prior loss '+table)
need(d.execute('select count(*) from effective_decision').fetchone()[0]==219-3+16,'effective decisions')
need(d.execute('select count(*) from owner_confirmed_membership').fetchone()[0]==10,'owner included')
# Reopen every archived role and model. Keep archive identity and evaluation separate from corrected worklist.
archive={};models={};reps={};families={};byrole=C.Counter();owner_by_id={e['archive_membership_id']:e for e in o['entries'] if e['archive_membership_id']};target_words=set()
with zipfile.ZipFile(ref) as z:
 for sp in ('development','internal_validation','archive_quarantine'):
  p='projections/'+sp+'/';lock=json.loads(z.read(p+'SHA256SUMS.json'))
  def rr(n):
   raw=z.read(p+n+'.jsonl');need(hashlib.sha256(raw).hexdigest()==lock[n+'.jsonl'],'ref entry '+sp+' '+n);return [json.loads(b) for b in raw.splitlines()]
  ls={x['id']:x for x in rr('lexemes')};ss={x['id']:x for x in rr('senses')};families.update({x['id']:x for x in rr('families')});models.update({x['id']:x for x in rr('models')});reps.update({x['model_id']:x for x in rr('representatives')})
  for m in rr('memberships'):
   lx=ls[m['lexeme_id']];s=ss[m['sense_id']];l,w=lx['language'],nfc(lx['lemma_candidate']);i=m['id'];need(i not in archive,'duplicate membership');e=owner_by_id.get(i);route=d.execute('select route from owner_role_routing where id=?',(i,)).fetchone();need(route is not None,'role route');status='archive_only'
   if e:status='owner_scope_retained' if e['to_family']==e['from_family'] else 'owner_scope_excluded_or_transferred'
   elif m['role']=='base':status='base_classification_only'
   elif m['role'] in ('member','representative'):status='derivative_working_only'
   else:status='role_unresolved'
   if m['role']=='base':need(m['model_id'] is None,'base model contamination')
   byrole[status]+=1;target_words.add((l,w));archive[i]=dict(m,language=l,word=w,gloss=s['gloss'],split=sp,effective_state=status,role_route=route[0]);
 with d:d.executemany('insert into archival_diagnostic values (?,?,?,?,?,?,?,?,?,?,?)',((i,m['family_id'],m['language'],m['word'],m['lexeme_id'],m['sense_id'],m['role'],m['model_id'],m['split'],m['effective_state'],js(m)) for i,m in sorted(archive.items())))
need(len(archive)==13240 and len(models)==4362 and len(reps)==4362,'archival census')
# Audit existing 42 evidence-replayed pools and all 4362 archival groups. No automatic pool closure.
pools=C.defaultdict(list)
for i,m in archive.items():
 if m['model_id']:pools[m['model_id']].append(m)
need(set(pools)==set(models),'model assignments')
model_states=C.Counter();poolrows=[];prior_pools=json.loads((HERE/'64_resume/result/recorded-model-audit.json').read_text())
for i,m in sorted(models.items()):
 rows=pools[i];need(all(r['family_id']==m['family_id'] and r['language']==m['language'] and r['role']!='base' for r in rows),'model scope')
 rep=reps[i];oldrep=rep['membership_id'];need(oldrep in {r['id'] for r in rows},'representative identity')
 active=[r['id'] for r in rows if r['effective_state']!='owner_scope_excluded_or_transferred'];reason='archival_model_unvalidated'
 if oldrep not in active:reason='prior_representative_removed_requires_reselection'
 if not active:reason='archival_pool_empty_after_owner_scope'
 model_states[reason]+=1;poolrows.append(dict(id=i,family=m['family_id'],language=m['language'],model=m,old_representative=rep,active_archive_ids=active,excluded_or_transferred_ids=[r['id'] for r in rows if r['id'] not in active],status=reason,selected_membership=None,pool_closed=False))
with d:
 d.executemany('insert into archival_model_audit values (?,?,?,?,?)',((r['id'],r['family'],r['language'],r['status'],js(r)) for r in poolrows))
 for p in prior_pools:
  need(not p['archived_model_pool_closed'] and p['status']=='open_pool','prior model status');d.execute('insert into prior_model_audit values (?,?,?)',(p['id'],p['status'],js(p)))
# Evidence proposals for new owner memberships, separately from canonical model assignments.
mp=json.loads((HERE/'model-proposals.json').read_text());modelprop=[]
for mid,f,l,w,li,si,p in d.execute('select id,family_id,language,word,lexeme_id,sense_id,payload from owner_confirmed_membership order by id'):
 r=mp[w];key=stable('stage64:model-proposal',f,l,r['role'],r['component']) if r['status']=='documentary_proposal' else None;modelprop.append(dict(r,membership_id=mid,family=f,language=l,word=w,model_key=key,canonical_model_id=None,selected_representative=None,pool_closed=False,source_reading=json.loads(p)['source_reading']))
with d:d.executemany('insert into owner_model_proposal values (?,?,?,?,?,?,?)',((stable('stage64:owner-model-review',r['membership_id']),r['membership_id'],r['family'],r['language'],r['status'],r['model_key'],js(r)) for r in modelprop))
# Frequency pass over all approved lists, target all archived and effective decision words.
for l,w in d.execute('select distinct language,word from effective_decision'):target_words.add((l,nfc(w)))
for l,w in d.execute('select distinct language,word from owner_confirmed_membership'):target_words.add((l,nfc(w)))
# No rank or word-list cutoff besides locked source's own coverage.
want=C.defaultdict(lambda:C.defaultdict(list))
for l,w in sorted(target_words):want[l][fold(w)].append(w)
byword=C.defaultdict(list);counts={};freq=ROOT/'Interal_locked_frequency.zip';need(sha(freq)==FPIN,'frequency pin')
with zipfile.ZipFile(freq) as z:
 sources=json.loads(z.read('source-lock.json'))['sources'];need(len(sources)==23,'frequency sources')
 for s in sources:
  raw=z.read(s['id']);need(hashlib.sha256(raw).hexdigest()==s['sha256'] and len(raw)==s['bytes'],'frequency source lock');data=json.loads(raw);del raw;need(len(data)==s['records'],'frequency count');l=s['language'];hits=C.defaultdict(list)
  for rank,item in data.items():
   need(rank.isascii() and rank.isdigit() and isinstance(item,dict) and len(item)==1,'frequency row');w,v=next(iter(item.items()));need(isinstance(w,str) and w.strip() and isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and v>=0,'IPM');f=fold(w)
   for q in want[l].get(f,[]):hits[q].append(dict(rank=rank,spelling=w,ipm=v,match='exact' if nfc(w)==q else 'case_or_diacritic_variant'))
  for wlist in want[l].values():
   for q in wlist:
    h=sorted(hits[q],key=lambda x:x['rank']);ex=[x['ipm'] for x in h if x['match']=='exact'];upper=sum(ex) if ex else 0 if s['coverage']=='full' else s['cutoffIpm'] if s['coverage']=='truncated' else None;byword[l,q].append(dict(source=s['id'],coverage=s['coverage'],cutoffIpm=s['cutoffIpm'],upper_IPM=upper,hits=h))
  counts[s['id']]=len(data);del data;print('frequency',s['id'],counts[s['id']],flush=True)
need(sum(counts.values())==8250110,'frequency census')
fs=C.defaultdict(list)
for s in sources:fs[s['language']].append(s)
maxerr=0;freq_rows=[]
for (l,w),records in sorted(byword.items()):
 obs={x['source']:x['upper_IPM'] for x in records};need(set(obs)=={s['id'] for s in fs[l]},'observation completeness');r=calculate(fs[l],obs)
 # Independent high-precision formula replay; no change to sense bounds.
 with localcontext() as ctx:
  ctx.prec=50;cats=C.defaultdict(list)
  for s in fs[l]:cats[s['category']].append(obs[s['id']]);weight=sum(D(str(W[c])) for c in cats);F=D(0)
  for c,v in cats.items():
   f=D(100) if None in v else min(D(100),(D(1)+sum(D(str(x)) for x in v)/len(v)).ln()/D(301).ln()*100);F+=f*D(str(W[c]))/weight
  maxerr=max(maxerr,abs(float(F)-r['F'][1]))
 freq_rows.append((l,w,'exact',js(dict(language=l,word=w,mode='exact',observations=records,**r))))
need(len(freq_rows)==len(target_words) and maxerr<1e-10,'frequency validation')
with d:d.executemany('insert into spelling_frequency values (?,?,?,?)',freq_rows)
# Preserve frozen candidate namespace and verify exact old rows (database logically unchanged by additive tables).
oldc=sqlite3.connect(ro(old),uri=True);oldcount=oldc.execute('select count(*) from proposal').fetchone()[0];oldc.close();need(oldcount==frz['total_candidate_pairs'],'frozen candidate census');need(d.execute('select count(*) from effective_proposal').fetchone()[0]==oldcount+sr['pairs'],'combined candidate census');need(d.execute('select count(*) from effective_query').fetchone()[0]==192,'all queries')
with d:d.executemany('insert into closure_meta values (?,?)',[(k,js(v)) for k,v in {'source_frozen_sha256':frz['database_sha256'],'owner_overlay_sha256':receipt['db_sha256'],'new_scope_sha256':sr['database_sha256'],'reference_sha256':PIN['reference'],'policy':'etymological relation plus nondeformation; source word variants not derivative models','scientific_acceptance':False,'production_changed':False}.items()])
need(d.execute('pragma integrity_check').fetchone()==('ok',) and not d.execute('pragma foreign_key_check').fetchall(),'sqlite integrity');eff=dict(d.execute('select status,count(*) from effective_decision group by status'));d.close();part.rename(target)
# Check original input hashes after all work.
need(sha(old)==frz['database_sha256'] and sha(cat)==PIN['catalog'] and sha(ref)==PIN['reference'],'frozen input preservation')
report=dict(schema='stage64-effective-owner-audit/1',queries=192,original_pairs=oldcount,new_scope_pairs=sr['pairs'],effective_pairs=oldcount+sr['pairs'],effective_decisions=eff,prior_decisions_preserved=219,superseded=3,owner_confirmed_memberships=10,owner_exclusions=6,base_forms=492,archival_rows=len(archive),archival_models=len(models),archive_role_states=dict(byrole),archival_model_states=dict(model_states),old_verified_component_open_pools=len(prior_pools),owner_model_proposal_counts=dict(C.Counter(r['status'] for r in modelprop)),frequency_profiles=len(freq_rows),frequency_sources=len(sources),frequency_source_rows=sum(counts.values()),frequency_formula_max_abs_error=maxerr,frequency_sense_certified=False,sqlite_integrity=True,database_sha256=sha(target),database_bytes=target.stat().st_size,reference_changed=False,production_changed=False,independent_test_available=False,stage64_complete=False,blockers=['Unresolved documentary membership evidence; no complete normative register.','Archival model assignments and frequency leaders are not independently validated; all pools remain open.','No independent sealed labeled test and no validated negative frame; cannot compute membership precision/recall/F1.'])
save('effective-receipt.json',report);save('owner-model-review.json',modelprop);save('archival-model-audit-summary.json',dict(states=dict(model_states),affected=[r for r in poolrows if r['excluded_or_transferred_ids']],old_model_pools=len(prior_pools)));print(js(report),flush=True)
