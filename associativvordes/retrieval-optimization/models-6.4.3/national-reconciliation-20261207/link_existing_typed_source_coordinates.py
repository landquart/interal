#!/usr/bin/env python3
"""Join only physical lineage across already reviewed typed evidence ledgers."""
import argparse,collections, gzip,hashlib,json, re,sqlite3
from pathlib import Path
from national_model_frequency_handoff import TABLES
C=collections.Counter
sha=lambda b:hashlib.sha256(b).hexdigest()
def canon(o):return json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def read(p):return map(json.loads,gzip.open(p,'rb'))
def structured_anchors(v):
 # Existing lead support is permitted only with exact edition, physical
 # row bytes and slot or stable sense identifier on the same JSON record.
 stack=[v]
 while stack:
  a=stack.pop()
  if isinstance(a,list):stack.extend(a);continue
  if not isinstance(a,dict):continue
  stack.extend(q for q in a.values() if isinstance(q,(dict,list)))
  hashes=('raw_sha256','source_hash','source_row_sha256','physical_hash','physical_row_sha256')
  editions=('source_edition','edition','source_sha256','original_dictionary_sha256','full_source_sha256')
  lines=('physical_line','source_line','line')
  slots=('source_slot','slot','original_source_slot','raw_sense_slot')
  senses=('source_sense','sense_id','source_sense_id')
  d=lambda names:{a[k] for k in names if k in a and isinstance(a[k],str) and re.fullmatch('[a-f0-9]{64}',a[k])}
  n=lambda names:{a[k]for k in names if k in a and isinstance(a[k],int) and not isinstance(a[k],bool)}
  e=d(editions);r=d(hashes);l=n(lines);s=n(slots);i={a[k] for k in senses if isinstance(a.get(k),str)}
  if len(e)==len(r)==len(l)==1 and (len(s)==1 or len(i)==1):
   yield next(iter(e)),next(iter(r)),next(iter(l)),next(iter(s),None),next(iter(i),None)
def run(input,dbs,out):
 stats=collections.defaultdict(C); source={}
 for l,p in dbs.items():
  with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:
   ledgers=set(TABLES)&{t[0] for t in db.execute('select name from sqlite_schema')}
   for t in sorted(ledgers):
    assert re.fullmatch('[a-z0-9_]+',t)
    for m,ref,_,r in db.execute('select * from '+t+' order by 1,2,3'):
     if not ref or '\t' not in ref:continue
     v=json.loads(r)
     for e,h,n,s,i in structured_anchors(v):
      z=l,m,ref,e,h,n
      wit=dict(physical_slot=s,stable_source_sense=i,table=t,payload_sha256=sha(r.encode()))
      source.setdefault(z,{})[canon(wit)]=wit
 rows=[]
 for a in read(input):
  # Diagnostic reader of proofs. Nothing here changes the comparison pool.
  l=a['lane'];lang=a['language'];m=a['model'];r=a['reference'];k=stats[l,lang]
  for x in a['source_readings']:
   if x['existing_proof_links']:continue
   j=l,m,r,x['source_edition'],x['raw_sha256'],x['physical_line']
   s=x['slot'];possible=source.get(j,{})
   exact=[t for t in possible.values() if (t['physical_slot']==s['slot'] or t['stable_source_sense'] and t['stable_source_sense']==s['id']) and
      (not t['stable_source_sense'] or t['stable_source_sense']==s['id']) and (t['physical_slot'] is None or t['physical_slot']==s['slot'])]
   k['source_slots_without_direct_rank_key']+=1
   if exact:
    k['reused_existing_physical_proof_elsewhere_in_same_model_and_typed_reference']+=1
    rows.append(dict(lane=l,model=m,language=lang,reference=r,physical_line=x['physical_line'],source_sha256=x['source_edition'],
        raw_sha256=x['raw_sha256'],slot=s['slot'],source_sense=s['id'],previous_exact_provenance=exact,do_not_repeat_same_review=True,
        no_rank_membership_frequency_or_identification_change=True))
   else:k['no_exact_existing_coordinate_join_found_review_separately']+=1
 d=gzip.compress(''.join(canon(x)+'\n'for x in rows).encode(),mtime=0);out.mkdir(parents=True,exist_ok=True)
 (out/'reused-existing-physical-typed-scope-joins.jsonl.gz').write_bytes(d)
 a=dict(source_rank_coverage_sha256=sha(input.read_bytes()),counts=[[list(k),dict(v)]for k,v in sorted(stats.items())],
        output_sha256=sha(d),would_not_infer_membership_or_certification=True)
 (out/'reused-existing-physical-typed-scope-receipt.json').write_text(canon(a)+'\n');print(canon(a))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('input','less','cond','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();run(a.input,{'less':a.less,'cond':a.cond},a.out)
