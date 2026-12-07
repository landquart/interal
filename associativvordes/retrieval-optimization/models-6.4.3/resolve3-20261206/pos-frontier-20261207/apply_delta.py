#!/usr/bin/env python3
"""Apply previously audited changes without rescanning the original corpora.
Input/output hashes are mandatory; never mutate the original database.
"""
import argparse,json,sqlite3,tempfile,os
from pathlib import Path
from full_scan import sha,check,canon,gzread
from resolve_head_ipm import require
TABLES=('stage643_model_rank','stage643_working_rank')
def run(base,package,out):
 r=json.loads((package/'receipt.json').read_text());check(base,r['input_sha256']);require(not out.exists(),'output exists')
 for name in ('proofs.jsonl.gz','model-dispositions.jsonl.gz',*(t+'.jsonl.gz' for t in TABLES)):check(package/name,r['outputs'][name])
 out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  p=Path(tmp)/'index.sqlite';a=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True);c=sqlite3.connect(p);a.backup(c);a.close();c.execute('pragma foreign_keys=on');c.execute('create table stage643_external_POS_frontier_bound(rank_table text,model text,kind text,ordinal integer,payload text not null,primary key(rank_table,model,kind,ordinal)) without rowid')
  for t in TABLES:
   c.executemany('update '+t+' set payload=? where model=?',[(canon(v),v['model']) for v in gzread(package/(t+'.jsonl.gz'))])
  for q in gzread(package/'model-dispositions.jsonl.gz'):
   t=q.pop('rank_table');require(t in TABLES,'invalid rank table');c.execute('update stage643_current_recorded_pool set payload=? where rank_table=? and model=?',(canon(q),t,q['model']))
  for v in gzread(package/'proofs.jsonl.gz'):c.execute('insert into stage643_external_POS_frontier_bound values(?,?,?,?,?)',(v['table'],v['model'],v['kind'],v['ordinal'],canon(v)))
  c.commit();c.close();check(p,r['outputs']['index.sqlite']);check(base,r['input_sha256']);os.replace(p,out)
 print(canon(dict(output=str(out),sha256=sha(out),source_replayed_without_rescan=True)))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('package',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.base,a.package,a.out)
