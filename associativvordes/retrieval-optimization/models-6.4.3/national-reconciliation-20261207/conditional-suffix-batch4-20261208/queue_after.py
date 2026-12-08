"""Subtract only newly applied proof scopes, never words or primary V181 rows."""
import argparse,collections,gzip,hashlib,json
from pathlib import Path
from apply_batch4 import H,J,req,sha
INITIAL_GZ='9b0bfce03350add005ed24b2ad3589cedd121bdb35250cb272f5cdbad45fb4a3'
INITIAL_RAW='81a362c2ecdc0be7ffcf749af75471a15ed73428721209aa0eb03e4a4392a37b'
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
  req(row['slot']['status']=='undecided' and not row['slot']['holds'] and not row['prior_roles'],'protected, decided or previous scope')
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
 req(len(lines)==368,'wrong starting population')
 proofs=json.loads(a.audit.read_text())['proofs']
 req(proofs,'no applied proofs')
 left,langs=apply(lines,proofs)
 out=b''.join(left)
 with a.output.open('xb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as g:g.write(out)
 print(J(dict(baseline=368,remaining=len(left),resolved=len(proofs),remaining_by_language=dict(langs),remaining_jsonl_sha256=hashlib.sha256(out).hexdigest(),remaining_gz_sha256=sha(a.output),main_queue_updated=False)))
if __name__=='__main__':main()
