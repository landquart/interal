"""Convert verified subtitle floors to the replay envelope without changing the observation."""
import json,sqlite3,sys
from pathlib import Path
from full_scan import sha,check,canon,gzread,gzwrite,meet
from resolve_head_ipm import require
from apply_surface import PINS,PROOFS

def run(base,proof,out):
 check(base,PINS['cond'][0]);r=json.loads((proof/'receipt.json').read_text());require(r['input_index_sha256']==sha(base),'input');check(proof/'surface-floors.jsonl.gz',r['output_sha256']);c=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True);rows=[]
 for x in gzread(proof/'surface-floors.jsonl.gz'):
  i,s=x['lexeme'],x['source'];pos=next(iter(x['head'].values()))['pos'];scopes=[(m,dict(pos=pos,source='verified_surface_floor')) for m, in c.execute('select id from membership where lexeme_id=? order by id',(i,))];z=meet(x['prior_IPM'],[x['IPM_lower'],None]);rows.append(dict(x,IPM=z,lexical_point=False,scope_proofs=scopes,evidence_id=f'stage643-archive-surface:{i}:{s}'))
 c.close();out.mkdir(exist_ok=False,parents=True);gzwrite(out/'proofs.jsonl.gz',rows);check(out/'proofs.jsonl.gz',PROOFS['cond']);(out/'receipt.json').write_text(canon(dict(input_sha256=sha(base),points=0,projection='cond',proof_sha256=sha(out/'proofs.jsonl.gz'),proofs=len(rows),surface_proof_sha256=r['output_sha256']))+'\n')
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
