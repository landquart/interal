#!/usr/bin/env python3
"""Independently verify all frontier caps, all ranks and archive partition isolation."""
import collections as C, itertools, json, math, sqlite3, sys, zipfile, unicodedata
from pathlib import Path
from full_scan import sha,canon,gzread,MODEL_ALIASES,WEIGHTS
from reconcile_frontier import PINS
from resolve_head_ipm import require

def score(x):return 100 if x is None else min(100,100*math.log10(1+x)/math.log10(301))
def upper(cfg,ipm):
 cats=C.defaultdict(list)
 for k,v in ipm.items():cats[cfg[k]['category']].append(v[1])
 require(set(ipm)==set(cfg),'source coverage')
 return sum(WEIGHTS[k]*score(None if None in vs else math.fsum(vs)/len(vs)) for k,vs in cats.items())/sum(WEIGHTS[k] for k in cats)
def close(a,b):return abs(a-b)<1e-8
def key(s):return unicodedata.normalize('NFC',s.strip().lower())
def run(base,external,output,archive,lane):
 require((sha(base),sha(external))==PINS[lane],'input lock');p=output/'index.sqlite';receipt=json.loads((output/'receipt.json').read_text());require(sha(p)==receipt['outputs']['index.sqlite'],'output lock')
 a=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True);b=sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
 cfg={s:json.loads(v)['lock'] for s,v in a.execute('select id,payload from ipm_source')};bylang={l:{s:v for s,v in cfg.items() if v['language']==l} for l in {v['language'] for v in cfg.values()}};ext={(x['language'],x['word']):x for x in gzread(external)}
 for (l,w),x in ext.items():require(x['F_upper']<=upper(bylang[l],x['IPM'])+1e-8,'external cap outside frequency envelope')
 models=C.defaultdict(list)
 for m,f,l,v in a.execute('select id,family,language,payload from model'):
  models[MODEL_ALIASES.get(m,m)].append((m,f,l,json.loads(v).get('prior_frontier') or {}))
 internal={s:(i,f,l,w,u) for s,i,f,l,w,u in a.execute('select m.id,m.lexeme_id,m.family,m.language,l.word,l.F_upper from membership m join ipm_lexeme l on l.id=m.lexeme_id')}
 proofs={(t,m,n):json.loads(v) for t,m,n,v in b.execute('select * from stage643_prior_frontier_bound')};checked=set();stats={};caps={};mut={'open_prior_competitors','prior_frontier_original_competitors','prior_frontier_replay_proof_table','strict_representative_within_documented_and_recorded_residual_pool','current_recorded_pool_status'}
 def bound(l,w):
  k=l,w
  if k in caps:return caps[k]
  candidates=[]
  if k in ext:candidates.append(ext[k]['F_upper'])
  obs={s:json.loads(v) for s,v in a.execute('select source_id,payload from stage643_spelling_rescan where language=? and word=?',k)}
  if set(obs)==set(bylang[l]):
   ipm={}
   for s,v in obs.items():
    require(v['source_sha256']==cfg[s]['sha256'],'source hash');rs=v['exact_rows']+v['variant_rows'];hi=math.fsum(x[2] for x in rs) if any(key(x[1])==key(w) for x in rs) else v['IPM'][1];ipm[s]=[0,hi]
   candidates.append(upper(bylang[l],ipm))
  caps[k]=min(candidates,default=100);return caps[k]
 for t in ('stage643_model_rank','stage643_working_rank'):
  count=C.Counter()
  for (m,x),(m2,y) in itertools.zip_longest(a.execute('select model,payload from '+t+' order by model'),b.execute('select model,payload from '+t+' order by model')):
   require(m==m2,'model identity');x=json.loads(x);y=json.loads(y);require({k:v for k,v in x.items() if k not in mut}=={k:v for k,v in y.items() if k not in mut},'rank candidate drift')
   for n,(old,new) in enumerate(itertools.zip_longest(x['open_prior_competitors'],y['open_prior_competitors'])):
    require(old[:2]==new[:2] and new[2]<=old[2],'prior identity');k,ref,u=old;opts=[]
    for origin,f,l,frontier in models[m]:
     for j,v in enumerate(frontier.get(k,[])):
      if v.get('scope')!=ref or v.get('upper_F',100)<u:continue
      w=v.get('word');cap=min(v.get('upper_F',100),bound(l,w)) if isinstance(w,str) else v.get('upper_F',100);entry=internal.get(ref)
      if entry and entry[1:4]==(f,l,w):cap=min(cap,entry[4])
      opts.append((origin,j,cap))
    expect=min(u,max((z[2] for z in opts),default=u));require(close(expect,new[2]),'independent bound mismatch');count['prior_rows']+=1
    if new[2]<u:
     q=proofs[t,m,n];require(q['prior']==old and q['reconciled']==new,'proof bounds');require(len(opts)==len(q['origin_candidates']),'proof origin count');require(all(o==e['origin_model'] and j==e['ordinal'] and close(h,e['upper']) for (o,j,h),e in zip(opts,q['origin_candidates'])),'proof origin mismatch');checked.add((t,m,n));count['tightened']+=1
   cand=y['documented_candidates'];possible=y['possible_documented_representatives'];w=y['documented_representative'];floor=max((x['F'][0] for x in cand),default=0);q=[u for _,_,u in y['open_prior_competitors']]
   q.extend(min(u,ext[y['language'],name.split('\t',1)[0]]['F_upper']) for name,u in y['open_external_competitors']);q.extend(min(u,internal[ref][4]) if ref in internal else u for ref,u in y['open_internal_competitors'])
   status='no_confirmed_candidate' if not possible else 'documented_intervals_overlap' if not w else 'coverage_recheck_required' if y['new_or_changed_model_competitor_coverage_requires_recheck'] else 'recorded_competitor_not_strictly_bounded' if any(u>=floor for u in q) else 'unique_in_documented_and_current_recorded_pool'
   new=w if status=='unique_in_documented_and_current_recorded_pool' else None;old=x['strict_representative_within_documented_and_recorded_residual_pool'];require(not old or old==new,'regression');require(y['strict_representative_within_documented_and_recorded_residual_pool']==new and y['current_recorded_pool_status']==status,'rank mismatch');count[status]+=1;count['new_strict']+=bool(new and not old)
  stats[t]=dict(count)
 require(checked==set(proofs),'proof census');frozen=0
 for t, in a.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'"):
  if t in ('stage643_model_rank','stage643_working_rank','stage643_current_recorded_pool'):continue
  q='select * from '+t+' order by '+','.join(map(str,range(1,len(a.execute('pragma table_info('+t+')').fetchall())+1)));require(all(x==y for x,y in itertools.zip_longest(a.execute(q),b.execute(q),fillvalue=object())),'frozen table changed '+t);frozen+=1
 require(b.execute('pragma integrity_check').fetchall()==[('ok',)] and not b.execute('pragma foreign_key_check').fetchall(),'sqlite integrity')
 require(sha(archive)=='8bac5bd17fe1ad3e8d7fd7fc6c0b63c99605c871ca771651a1280d2b2f00e5b1','partition artifact lock')
 with zipfile.ZipFile(archive) as z:
  # Only family IDs, not semantic claims or validation labels, used for audit.
  split={s:{json.loads(x)['id'] for x in z.open('projections/'+s+'/families.jsonl')} for s in ('development','internal_validation')}
 require(not split['development']&split['internal_validation'],'split overlap');counts=C.Counter(f for f, in b.execute('select family from membership'));require(not set(counts)&split['internal_validation'],'validation membership admitted');extra={f:n for f,n in counts.items() if f not in split['development']};require(set(extra)=={'stage64:owner-family:don','stage64:owner-family:cit','stage64:owner-family:just'},'unrecognized non-etalon family');held=[dict(model=m,family=f,language=l,disposition='validation_family_archive_only_not_development_candidate') for m,f,l in b.execute('select id,family,language from model order by id') if f in split['internal_validation']];require(len(held)==1,'held roster drift')
 out=dict(lane=lane,source_pairs=b.execute('select count(*) from ipm_lexeme_source').fetchone()[0],frozen_tables=frozen,proofs=len(checked),stats=stats,partition={'development_families':len(split['development']),'validation_families':len(split['internal_validation']),'development_etalon_memberships':sum(n for f,n in counts.items() if f in split['development']),'additional_owner_family_memberships':extra,'validation_memberships_admitted':0,'archive_only_models':held,'validation_blind':False,'prior_targeted_review_requires_holdout_exclusion_for_this_case':True},stage_completed=False,global_certified=False)
 a.close();b.close();print(canon(out));return out
if __name__=='__main__':
 base,external,output,archive=map(Path,sys.argv[1:5]);run(base,external,output,archive,sys.argv[5])
