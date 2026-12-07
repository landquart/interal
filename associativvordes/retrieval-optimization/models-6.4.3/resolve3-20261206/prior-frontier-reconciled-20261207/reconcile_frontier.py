#!/usr/bin/env python3
"""Recover literal prior-competitor bounds from the original frozen frontier.
Each legacy row is bounded against all compatible original rows, not an arbitrary
one. Unmatched rows and absent/unknown frequencies stay open. No IPM changes.
"""
import argparse,collections as C,itertools,json,os,sqlite3,tempfile
from pathlib import Path
from full_scan import sha,check,canon,gzread,gzwrite,recalc,MODEL_ALIASES
from recorded_pool import classify,cap
from resolve_head_ipm import require
PINS={'less':('f7b1d5453dc5a726c24245c85dfda4105d92de7495c5f7daf47e79d46c196f33','21620a9c20b389422f940f77cd0feffaf11dc045306d42fcbfcbe33f93adfb79'),'cond':('318712645e26935d3af69ccb0f81ba800a71036bb4dcb732e8fccdd3ac1ce365','3ad7fe583787ef64b1f74d292a15efd47b1edf3f03205e83b40c137302d011d9')}
TABLES=('stage643_model_rank','stage643_working_rank')
KINDS=('archive_open','newer_open','outside_open')
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
def load(c,external):
 cfg={s:json.loads(p)['lock'] for s,p in c.execute('select id,payload from ipm_source')};bylang={l:{s:v for s,v in cfg.items() if v['language']==l} for l in {v['language'] for v in cfg.values()}};models=C.defaultdict(list);wanted=set()
 for mid,f,l,p in c.execute('select id,family,language,payload from model order by id'):
  v=json.loads(p);require(v['family']==f and v['language']==l,'original model identity')
  for k in KINDS:
   for r in (v.get('prior_frontier') or {}).get(k,[]):
    if isinstance(r.get('word'),str) and r['word']:wanted.add((l,r['word']))
  models[MODEL_ALIASES.get(mid,mid)].append((mid,f,l,v.get('prior_frontier') or {}))
 ex={(x['language'],x['word']):x for x in gzread(external)};require(len(ex)==5897,'external roster');caps={k:dict(F_upper=v['F_upper'],basis='locked_external_spelling_ledger',IPM=v['IPM']) for k,v in ex.items() if k in wanted};raw=C.defaultdict(dict)
 for l,w,s,p in c.execute('select language,word,source_id,payload from stage643_spelling_rescan order by 1,2,3'):
  if (l,w) not in wanted:continue
  q=json.loads(p);require(q['source_sha256']==cfg[s]['sha256'] and cfg[s]['language']==l,'rescan source identity');raw[l,w][s]=q
 for k,obs in sorted(raw.items()):
  if set(obs)!=set(bylang[k[0]]):continue
  iv={s:[0,cap(k[1],o)] for s,o in obs.items()};hi=recalc(bylang[k[0]],iv)[0][1]
  if k not in caps or hi<caps[k]['F_upper']:caps[k]=dict(F_upper=hi,basis='locked_literal_spelling_rescan',IPM=iv)
 admitted={s:(i,f,l,w,hi) for s,i,f,l,w,hi in c.execute('select m.id,m.lexeme_id,m.family,m.language,l.word,l.F_upper from membership m join ipm_lexeme l on l.id=m.lexeme_id')}
 return models,ex,caps,admitted,wanted

def reconcile_row(r,originals,caps,admitted):
 k,ref,u=r
 if k not in KINDS:return u,[],'unknown_kind'
 opts=[]
 for mid,f,l,frontier in originals:
  for n,x in enumerate(frontier.get(k,[])):
   if x.get('scope')!=ref or x.get('upper_F',100)<u:continue
   word=x.get('word');p=caps.get((l,word));h=x.get('upper_F',100);why=[]
   if p is not None:h=min(h,p['F_upper']);why.append(dict(p))
   a=admitted.get(ref)
   if a and a[1:4]==(f,l,word):h=min(h,a[4]);why.append(dict(basis='current_admitted_exact_scope',lexeme=a[0],F_upper=a[4]))
   opts.append(dict(origin_model=mid,ordinal=n,original=x,word=word,upper=h,evidence=why))
 if not opts:return u,[],'no_exact_origin'
 return min(u,max(x['upper'] for x in opts)),opts,'compatible_origin_envelope'

def run(base,external,out,lane):
 pin,ext=PINS[lane];check(base,pin);check(external,ext);require(not out.exists(),'output exists');out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  d=Path(tmp)/'result';d.mkdir();a=ro(base);c=sqlite3.connect(d/'index.sqlite');a.backup(c);c.execute('pragma foreign_keys=on');models,ex,caps,admitted,wanted=load(a,external);internal={s:x[4] for s,x in admitted.items()};proofs=[];ledger=[];gains=[];counts={}
  c.execute('create table stage643_prior_frontier_bound(rank_table text,model text,ordinal integer,payload text not null,primary key(rank_table,model,ordinal)) without rowid')
  for tab in TABLES:
   cnt=C.Counter();rows=[]
   for mid,p in a.execute('select model,payload from '+tab+' order by model'):
    r=json.loads(p);orig=r['open_prior_competitors'];new=[];changed=0
    for n,z in enumerate(orig):
     h,opts,reason=reconcile_row(z,models.get(mid,[]),caps,admitted);require(h<=z[2],'prior bound increased');new.append([z[0],z[1],h]);cnt['prior_rows']+=1;cnt['prior_rows_recovered']+=bool(opts);cnt['prior_bounds_tightened']+=h<z[2]
     if h<z[2]:
      q=dict(rank_table=tab,model=mid,ordinal=n,prior=z,reconciled=new[-1],origin_candidates=opts,reason=reason);proofs.append(q);c.execute('insert into stage643_prior_frontier_bound values(?,?,?,?)',(tab,mid,n,canon(q)));changed+=1
    if changed:r.update(prior_frontier_original_competitors=orig,open_prior_competitors=new,prior_frontier_replay_proof_table='stage643_prior_frontier_bound')
    q=classify(r,ex,internal);old=r['strict_representative_within_documented_and_recorded_residual_pool'];newwin=q['strict_recorded_representative'];require(not old or old==newwin,'strict regression');r.update(strict_representative_within_documented_and_recorded_residual_pool=newwin,current_recorded_pool_status=q['status']);cnt[q['status']]+=1;cnt['new_strict_recorded']+=bool(newwin and not old)
    if newwin and not old:gains.append(dict(rank_table=tab,model=mid,representative=newwin,word=next(x['word'] for x in r['documented_candidates'] if x['lexeme']==newwin),lower=q['representative_F_lower'],prior_bounds_tightened=changed))
    c.execute('update '+tab+' set payload=? where model=?',(canon(r),mid));c.execute('update stage643_current_recorded_pool set payload=? where rank_table=? and model=?',(canon(q),tab,mid));rows.append(r);ledger.append(dict(rank_table=tab,**q))
   gzwrite(d/(tab+'.jsonl.gz'),rows);counts[tab]=dict(cnt)
  gzwrite(d/'prior-frontier-proofs.jsonl.gz',proofs);gzwrite(d/'model-dispositions.jsonl.gz',ledger);gzwrite(d/'new-representatives.jsonl.gz',gains)
  c.commit();require(c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite integrity');frozen=0
  for t, in a.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'"):
   if t in (*TABLES,'stage643_current_recorded_pool'):continue
   n=len(a.execute('pragma table_info('+t+')').fetchall());q='select * from '+t+' order by '+','.join(map(str,range(1,n+1)));require(all(x==y for x,y in itertools.zip_longest(a.execute(q),c.execute(q),fillvalue=object())),'frozen table changed '+t);frozen+=1
  a.close();c.close();check(base,pin);res=dict(schema='stage643-prior-frontier-replay/1',lane=lane,input_sha256=pin,external_sha256=ext,counts=counts,proofs=len(proofs),frozen_tables=frozen,source_IPM_changes=0,membership_changes=0,binding_changes=0,production_changed=False,global_certified=False,stage_completed=False,missing_literal_words=sorted([list(x) for x in wanted if x not in caps]),outputs={p.name:sha(p) for p in sorted(d.iterdir())});(d/'receipt.json').write_text(canon(res)+'\n');os.replace(d,out);return res
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--index',type=Path,required=True);p.add_argument('--external',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--lane',choices=PINS,required=True);a=p.parse_args();print(canon(run(a.index,a.external,a.out,a.lane)))
