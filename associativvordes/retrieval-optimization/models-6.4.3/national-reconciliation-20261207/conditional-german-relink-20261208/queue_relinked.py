"""Subtract only newly applied proof scopes, never words or primary V181 rows."""
import argparse,collections,gzip,hashlib,json
from pathlib import Path
from apply_exact_suffix import H,J,req,sha
INITIAL_GZ='90db7b7e7241311337906f9fd693f446e9d6381a1e3d50d08062a8d10e87eb32'
INITIAL_RAW='92984b75eb4fb6bf627be153f775ae800d5a2553fff66d5b4b0b008a707d224b'
def key(row):
 return H([row['language'],row['family'],row['reference'],row['source']])
def apply(lines,proofs):
 seen=set(); removed=set(); keep=[]; langs=collections.Counter()
 for line in lines:
  row=json.loads(line); k=key(row)
  req(k not in seen,'duplicate input scope');seen.add(k)
  if k not in proofs:
   keep.append(line);langs[row['language']]+=1;continue
  p=proofs[k]
  req(all(p[q]==row[q] for q in ('language','family','reference','source','census_key','source_kind')),'proof scope mismatch')
  req(row['slot']['status']=='undecided' and not row['slot']['holds'] and row['prior_roles']==[p.get('old_documentary_record')] and p.get('kind')=='relinked_prior_documentary_proof_not_new_evidence','not this exact protected-checked existing proof')
  req(p['status']=='documented_formation_admission_separate' and not p['membership_admitted'] and not p['frequency_changed'],'admission and frequency must be separate')
  removed.add(k)
 req(removed==set(proofs),'applied proof not in exact queue')
 return keep,langs
def main():
 p=argparse.ArgumentParser()
 for arg in ('initial','audit','output'):p.add_argument(arg,type=Path)
 a=p.parse_args()
 req(sha(a.initial)==INITIAL_GZ,'wrong compressed starting queue')
 initial=gzip.decompress(a.initial.read_bytes())
 req(hashlib.sha256(initial).hexdigest()==INITIAL_RAW,'wrong raw starting queue')
 lines=initial.splitlines(keepends=True)
 req(len(lines)==359,'wrong starting population')
 proofs=json.loads(a.audit.read_text())['proofs']
 req(proofs,'no applied proofs')
 left,langs=apply(lines,proofs)
 out=b''.join(left)
 with a.output.open('xb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as g:g.write(out)
 print(J(dict(baseline=359,remaining=len(left),relinked_prior_proofs=len(proofs),new_documentary_proofs=0,remaining_by_language=dict(langs),remaining_jsonl_sha256=hashlib.sha256(out).hexdigest(),remaining_gz_sha256=sha(a.output),main_queue_updated=False)))
if __name__=='__main__':main()
