#!/usr/bin/env python3
"""Audit preserved tables, source proofs, exact changes and model ranking."""
import collections as C, itertools, json, math, sqlite3, sys, zipfile
from pathlib import Path
from full_scan import sha,canon,gzread,MODEL_ALIASES,WEIGHTS
from pos_frontier import PINS,TABLES,inputs,tighten
from resolve_head_ipm import require

def run(base,external,approved,raw,output,archive,lane):
 p=output/'index.sqlite';receipt=json.loads((output/'receipt.json').read_text());require(sha(p)==receipt['outputs']['index.sqlite'],'output lock')
 ex,typed,missing,models,census,book=inputs(base,external,approved,raw,lane)
 a=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True);b=sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
 cfg={s:json.loads(v)['lock'] for s,v in a.execute('select id,payload from ipm_source')};bylang={l:{s:v for s,v in cfg.items() if v['language']==l} for l in {v['language'] for v in cfg.values()}}
 def upper(l,ipm):
  cats=C.defaultdict(list);require(set(ipm)==set(bylang[l]),'source roster')
  for s,z in ipm.items():cats[cfg[s]['category']].append(z[1])
  return sum(WEIGHTS[k]*(100 if None in vs else min(100,100*math.log10(1+math.fsum(vs)/len(vs))/math.log10(301))) for k,vs in cats.items())/sum(WEIGHTS[k] for k in cats)
 for obj in [*typed.values(),*book.values(),*missing.values()]:require(obj['F_upper']<=upper(obj['language'],obj['IPM'])+1e-8,'F cap')
 internal={s:u for s,u in a.execute('select m.id,l.F_upper from membership m join ipm_lexeme l on l.id=m.lexeme_id')}
 proofs={(t,m,k,n):json.loads(v) for t,m,k,n,v in b.execute('select * from stage643_external_POS_frontier_bound')};checked=set();stats={};mut={'open_prior_competitors','open_external_competitors','strict_representative_within_documented_and_recorded_residual_pool','current_recorded_pool_status'}
 for t in TABLES:
  count=C.Counter()
  for (m,x),(m2,y) in itertools.zip_longest(a.execute('select model,payload from '+t+' order by model'),b.execute('select model,payload from '+t+' order by model')):
   require(m==m2,'model identity');x=json.loads(x);y=json.loads(y);require({k:v for k,v in x.items() if k not in mut}=={k:v for k,v in y.items() if k not in mut},'rank candidate drift')
   ext,prior,changes=tighten(x,typed,missing,models,book);require(ext==y['open_external_competitors'] and prior==y['open_prior_competitors'],'cap replay mismatch')
   for e in changes:
    key=t,m,e['kind'],e['ordinal'];require(proofs[key]==dict(table=t,model=m,**e),'proof mismatch');checked.add(key)
   q=[u for _,_,u in prior]+[min(u,ex[y['language'],name.split('\t',1)[0]]['F_upper']) for name,u in ext]+[min(u,internal.get(ref,u)) for ref,u in y['open_internal_competitors']]
   w=y['documented_representative'];pool={v['lexeme']:v['F'] for v in y['documented_candidates']};floor=pool[w][0] if w else max((v[0] for v in pool.values()),default=0)
   status='no_confirmed_candidate' if not y['possible_documented_representatives'] else 'documented_intervals_overlap' if not w else 'coverage_recheck_required' if y['new_or_changed_model_competitor_coverage_requires_recheck'] else 'recorded_competitor_not_strictly_bounded' if any(u>=floor for u in q) else 'unique_in_documented_and_current_recorded_pool'
   new=w if status=='unique_in_documented_and_current_recorded_pool' else None;old=x['strict_representative_within_documented_and_recorded_residual_pool'];require(not old or old==new,'regression');require(y['strict_representative_within_documented_and_recorded_residual_pool']==new and y['current_recorded_pool_status']==status,'rank mismatch');count[status]+=1;count['new_strict']+=bool(new and not old)
  stats[t]=dict(count)
 require(checked==set(proofs),'proof census');frozen=0
 for t, in a.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'"):
  if t in (*TABLES,'stage643_current_recorded_pool'):continue
  q='select * from '+t+' order by '+','.join(map(str,range(1,len(a.execute('pragma table_info('+t+')').fetchall())+1)));require(all(x==y for x,y in itertools.zip_longest(a.execute(q),b.execute(q),fillvalue=object())),'frozen table changed '+t);frozen+=1
 require(b.execute('pragma integrity_check').fetchall()==[('ok',)] and not b.execute('pragma foreign_key_check').fetchall(),'sqlite integrity');require(sha(archive)=='8bac5bd17fe1ad3e8d7fd7fc6c0b63c99605c871ca771651a1280d2b2f00e5b1','partition lock')
 with zipfile.ZipFile(archive) as z:split={s:{json.loads(x)['id'] for x in z.open('projections/'+s+'/families.jsonl')} for s in ('development','internal_validation')}
 require(not split['development']&split['internal_validation'],'split overlap');counts=C.Counter(f for f, in b.execute('select family from membership'));require(not set(counts)&split['internal_validation'],'validation admitted');held=[dict(model=m,family=f,language=l,disposition='validation_family_archive_only_not_development_candidate') for m,f,l in b.execute('select id,family,language from model order by id') if f in split['internal_validation']];require(len(held)==1,'held roster drift')
 r=dict(lane=lane,input_sha256=sha(base),output_sha256=sha(p),source_pairs=b.execute('select count(*) from ipm_lexeme_source').fetchone()[0],frozen_tables=frozen,proofs=len(checked),stats=stats,partition={'development_families':len(split['development']),'validation_families':len(split['internal_validation']),'validation_memberships_admitted':0,'archive_only_models':held,'validation_blind':False},stage_completed=False,global_certified=False);a.close();b.close();print(canon(r));return r
if __name__=='__main__':run(*map(Path,sys.argv[1:7]),sys.argv[7])
