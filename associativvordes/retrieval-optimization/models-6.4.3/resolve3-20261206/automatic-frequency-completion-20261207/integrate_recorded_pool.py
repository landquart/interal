#!/usr/bin/env python3
"""Integrate freshly audited recorded-pool certificates; freeze all non-rank data."""
import argparse,collections,gzip,itertools,json,math,sqlite3,tempfile,os
from pathlib import Path
from full_scan import sha,canon,gzread,gzwrite
from resolve_head_ipm import require
from recorded_pool import TABLES,PIN
NAMES=dict(stage643_model_rank='F-only-representatives.jsonl.gz',stage643_working_rank='working-F-only-representatives.jsonl.gz')
def run(base,recorded,out):
 require(sha(base)==PIN,'index pin');r=json.loads((recorded/'receipt.json').read_text());require(r['input_index_sha256']==PIN,'receipt pin')
 for n,h in r['output_hashes'].items():require(sha(recorded/n)==h,'output pin '+n)
 require(not out.exists(),'output exists');a=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True);stats={}
 locks={s:json.loads(p)['lock'] for s,p in a.execute('select id,payload from ipm_source')};weights={'web':.30,'normative':.30,'subtitles':.30,'mixed':.10};ex={}
 # Independent check of source lock and aggregate upper, category weights and F.
 for x in gzread(recorded/'external-spelling-bounds.jsonl.gz'):
  cats=collections.defaultdict(list);l=x['language'];w=x['word'];require(set(x['IPM'])=={s for s,v in locks.items() if v['language']==l},'roster');
  for s,v in x['IPM'].items():
   o=x['observations'][s];require(o['source_sha256']==locks[s]['sha256'],'source pin');rows=o['exact_rows']+o['variant_rows'];expected=o['IPM'][1]
   import unicodedata
   norm=lambda w:unicodedata.normalize('NFC',w.strip().lower())
   if any(norm(z[1])==norm(w) for z in rows):expected=math.fsum(z[2] for z in rows)
   require(v==[0,expected],'IPM ceiling');cats[locks[s]['category']].append(expected)
  total=sum(weights[k] for k in cats);f=sum(weights[k]/total*(100 if None in vs else min(100,100*math.log10(1+sum(vs)/len(vs))/math.log10(301))) for k,vs in cats.items());require(abs(f-x['F_upper'])<1e-10,'F ceiling');ex[l,w]=x['F_upper']
 internal={scope:u for scope,u in a.execute('select m.id,l.F_upper from membership m join ipm_lexeme l on m.lexeme_id=l.id')}
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  d=Path(tmp)/'result';d.mkdir();c=sqlite3.connect(d/'index.sqlite');a.backup(c);c.execute('pragma foreign_keys=on');c.execute('create table stage643_current_recorded_pool(rank_table text,model text,payload text not null,primary key(rank_table,model)) without rowid')
  for tab in TABLES:
   old={i:json.loads(p) for i,p in a.execute('select model,payload from '+tab)};rows=list(gzread(recorded/(tab+'.jsonl.gz')));require(set(old)=={x['model'] for x in rows},'rank roster');final=[];cnt=collections.Counter()
   for x in rows:
    m=x['model'];v=old[m];pool={c['lexeme']:c['F'] for c in v['documented_candidates']};floor=max((f[0] for f in pool.values()),default=0);poss=sorted(i for i,f in pool.items() if f[1]>=floor);win=poss[0] if len(poss)==1 else None;require(win==v['documented_representative']==x['documented_representative'] and poss==x['possible_documented_representatives'],'independent documented rank');q=[['external',w,u,min(u,ex[v['language'],w.split('\t',1)[0]])] for w,u in v['open_external_competitors']]+[['internal',s,u,min(u,internal.get(s,u))] for s,u in v['open_internal_competitors']]+[['prior:'+k,ref,u,u] for k,ref,u in v['open_prior_competitors']];require(q==x['recorded_competitors'],'competing ledger');bounded=bool(win) and not v['new_or_changed_model_competitor_coverage_requires_recheck'] and all(z[-1]<floor for z in q);require(x['strict_recorded_representative']==(win if bounded else None),'independent residual rank');require(not x['global_certified'] and not x['coverage_complete'],'false closure');oldstrict=v['strict_representative_within_documented_and_recorded_residual_pool'];require(oldstrict==x['prior_strict_representative'],'prior certificate drift');v['historical_strict_representative_before_recorded_pool_recheck']=oldstrict;v['strict_representative_within_documented_and_recorded_residual_pool']=x['strict_recorded_representative'];v['current_recorded_pool_status']=x['status'];v['recorded_pool_proof_table']='stage643_current_recorded_pool';v['coverage_complete']=False;v['global_certified']=False;c.execute('update '+tab+' set payload=? where model=?',(canon(v),m));c.execute('insert into stage643_current_recorded_pool values(?,?,?)',(tab,m,canon(x)));final.append(v);cnt[x['status']]+=1;cnt['prior_not_reproduced']+=bool(oldstrict and not bounded);cnt['new_current_certificate']+=bool(not oldstrict and bounded)
   gzwrite(d/NAMES[tab],final);stats[tab]=dict(cnt)
  c.commit();require(c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite integrity');tables=0
  for t, in a.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'"):
   if t in TABLES:continue
   n=len(a.execute('pragma table_info('+t+')').fetchall());q='select * from '+t+' order by '+','.join(map(str,range(1,n+1)));require(all(x==y for x,y in itertools.zip_longest(a.execute(q),c.execute(q),fillvalue=object())),'frozen table '+t);tables+=1
  c.close();a.close();require(sha(base)==PIN,'input changed');report={'schema':'stage643-integrated-current-recorded-pool/1','status':'passed','input_index_sha256':PIN,'recorded_receipt_sha256':sha(recorded/'receipt.json'),'frozen_tables_verified':tables,'external_spellings_independently_recomputed':len(ex),'statuses':stats,'owner_decisions_changed':0,'global_certified':0,'stage_completed':False,'production_changed':False,'output_hashes':{p.name:sha(p) for p in sorted(d.iterdir())}};(d/'receipt.json').write_text(canon(report)+'\n');os.replace(d,out);return report
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--index',type=Path,required=True);p.add_argument('--recorded',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(canon(run(a.index,a.recorded,a.out)))
