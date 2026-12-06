import json,gzip,base64,collections,sqlite3,pathlib,unicodedata,hashlib,sys
from pathlib import Path
from full_scan import sha,canon,broad,gzread,gzwrite
from original_caps import rounded
import argparse
a=argparse.ArgumentParser()
for k in ('base','preimages','approved','out'):a.add_argument('--'+k,type=Path,required=True)
args=a.parse_args();P=args.base;B=args.preimages;RAW=args.approved;O=args.out;O.mkdir(parents=True,exist_ok=True)
c=sqlite3.connect(P/'index.sqlite'); cfg={s:json.loads(p)['lock'] for s,p in c.execute('select id,payload from ipm_source')}; rec=json.loads((B/'receipt.json').read_text()); proofs={s['source']:s for s in rec['sources']}
ids=set()
for x in gzread(P/'model-dispositions.jsonl.gz'):
 if x['status']!='unique_in_documented_and_current_recorded_pool':ids.update(x['possible_documented_representatives'])
lex={i:(l,w) for i,l,w in c.execute('select id,language,word from ipm_lexeme') if i in ids}; targets=collections.defaultdict(set); jobs=[]; stats=collections.Counter();
for sid,proof in proofs.items():
 l=cfg[sid]['language']; d=proof['proof']['normalizer']; path=B/proof['proof']['preimages_file']; assert sha(path)==proof['proof']['preimages_sha256']; p=RAW/sid;assert sha(p)==cfg[sid]['sha256'];ap={w:v for group in json.loads(p.read_bytes()).values() for w,v in group.items()}; wanted=collections.defaultdict(list)
 for i,(l0,w) in lex.items():
  if l0==l:
   lo,hi=c.execute('select ipm_lower,ipm_upper from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,sid)).fetchone(); k=w.lower();
   if hi==lo or k not in ap or ap[k]<=lo:continue
   wanted[k].append((i,w,lo,hi))
 rows=collections.defaultdict(dict)
 for x in gzread(path):
  for n,s,k,cnt in x['rows']:
   if k in wanted:rows[k][n]=[n,s,k,cnt]
 for k,ls in wanted.items():
  rs=list(rows[k].values()); sm=sum(z[3] for z in rs)
  if rounded(sm,d)!=ap[k]:stats['not_exact_cleaned_reconciliation']+=len(ls);continue
  for i,w,lo,hi in ls:
   # All observed lowercase-normalized preimages included. Exact case retained for gate.
   jobs.append(dict(lexeme=i,word=w,language=l,source=sid,prior_IPM=[lo,hi],approved_IPM=ap[k],den=d,preimage_file=path.name,preimage_sha256=sha(path),rows=sorted(rs)))
   targets[l].add(w.lower());targets[l].update(s.lower() for n,s,k,cnt in rs)
   stats['jobs']+=1
   stats['rows']+=len(rs)
# Include existing targeted native head words for coverage if needed, not unrelated words.
js=canon({l:sorted(ws) for l,ws in sorted(targets.items())}).encode();(O/'targets.json.gz.b64.txt').write_text(base64.b64encode(gzip.compress(js,mtime=0)).decode()+'\n');gzwrite(O/'jobs.jsonl.gz',jobs);print(dict(stats),{l:len(ws) for l,ws in targets.items()},'targets hash',hashlib.sha256(js).hexdigest(),'jobs',sha(O/'jobs.jsonl.gz'))
