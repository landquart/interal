#!/usr/bin/env python3
"""Conservative native-lemma cleaning envelope, verified against locked integer mass.
This is a conditional raw spelling ceiling, not token/sense frequencies. It does
not require reconstructing an ambiguous punctuation-cleaning subset.
"""
import collections as C, hashlib, json, math, sqlite3, unicodedata as U, argparse
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from original_caps import WAC,load_approved,rounded,upper,need,valid,emit
from full_scan import sha,check,canon,broad,gzread,gzwrite
from read_public_7z import member_bytes
from recover_caps import BASE
DEN={'en':1774340186,'de':1146309487}
def nkey(w):
 return broad(''.join(x for x in U.normalize('NFKC',w) if x.isalpha()))
def run_job(job):
 cfg,words,out,approved_root,extra=job;l=cfg['language'];name,pin,body,_,_,nrows,total=WAC[l];p=extra/(name+'.7z');check(p,pin);approved=load_approved(cfg,approved_root);den=DEN[l];nums={w:round(v*den/1e6) for w,v in approved.items()};need(sum(nums.values())==den and min(nums.values())==100 and all(rounded(n,den)==approved[w] for w,n in nums.items()),'exact integer denominator and min100 verification');targets={nkey(w) for w in words if valid(w)};test={nkey(w) for w in nums if valid(w)};sums=C.Counter();buckets=C.defaultdict(list);h=hashlib.sha256();rem=b'';n=mass=0;mincnt=None
 for chunk in member_bytes(p):
  h.update(chunk);lines=(rem+chunk).split(b'\n');rem=lines.pop()
  for b in lines:
   n+=1;x,sep,w=b.removesuffix(b'\r').partition(b'\t');need(sep and x.isdigit(),'raw row');cnt=int(x);mass+=cnt;mincnt=cnt if mincnt is None else min(mincnt,cnt);keys={}
   for e in ('latin1','utf8'):
    try:q=w.decode(e)
    except UnicodeDecodeError:continue
    k=nkey(q)
    if k in targets or k in test:keys[k]=q
   for k,q in keys.items():
    if k in test:sums[k]+=cnt
    if k in targets:buckets[k].append([n,q,cnt,upper(cnt,den)])
 need(not rem.strip() and (n,mass,h.hexdigest())==(nrows,total,body),'original body lock')
 bykey=C.Counter();approved_rows=C.defaultdict(list)
 for w,v in approved.items():
  k=nkey(w)
  if valid(w):bykey[k]+=nums[w]
  if k in targets:approved_rows[k].append([w,v])
 # Sum the approved alpha spelling frequencies in each broad envelope, not each
 # separately (avoid giving the same raw preimage to multiple approved rows).
 bad={k:[v,sums[k]] for k,v in bykey.items() if sums[k]<v};matched=len(bykey)-len(bad)
 print(l,'broad envelope validation',matched,len(bykey),'bad',list(bad.items())[:20],flush=True)
 if matched/len(bykey)<.995:return dict(source=cfg['id'],held=True,reason='native lemma cleaning envelope fails 99.5% observed bucket coverage',matches=matched,buckets=len(bykey),held_keys=bad,denominator=den)
 rows=[];cut=upper(100,den)
 for w in sorted(words):
  if not valid(w):continue
  k=nkey(w)
  if k in bad:continue
  raw=buckets[k];app=sorted(approved_rows[k]);v=max(cut,math.fsum(x[-1] for x in raw),math.fsum(x[1] for x in app))
  rows.append(dict(language=l,word=w,source=cfg['id'],approved_sha256=cfg['sha256'],raw_buckets=raw,approved_broad_rows=app,IPM_upper=v,original_absent=not raw,scope='conditional native lemma alpha normalization envelope; min100 floor on upper bound; not a token-level lexical point',cutoff_floor_on_upper=cut,normalization_key=k))
 f=out/(cfg['id'].replace('/','--')+'.jsonl.gz');gzwrite(f,rows)
 return dict(source=cfg['id'],file=f.name,sha256=sha(f),rows=len(rows),raw_absent=sum(x['original_absent'] for x in rows),proof=dict(original_sha256=pin,original_body_sha256=body,normalizer=den,original_rows=n,original_total=mass,minimum_raw_count=mincnt,approved_integer_rows=len(nums),approved_integer_total=sum(nums.values()),approved_minimum_count=min(nums.values()),approved_alpha_buckets=len(bykey),approved_alpha_buckets_dominated=matched,held_keys=bad,source_url='https://wacky.sslmit.unibo.it/doku.php?id=frequency_lists',coverage='conditional native lemma normalization envelope; original locked unigram file, not exact historic cleaning',cutoff_floor_on_upper=cut))
def run(a):
 check(a.index,BASE);a.out.mkdir(exist_ok=False);target=C.defaultdict(set)
 with sqlite3.connect(a.index.resolve().as_uri()+'?mode=ro',uri=True) as db:
  cfg={s:json.loads(p)['lock'] for s,p in db.execute('select id,payload from ipm_source')}
  for l,w in db.execute('select distinct language,word from ipm_lexeme'):target[l].add(w)
 for x in gzread(a.external):target[x['language']].add(x['word'])
 jobs=[(v,target[v['language']],a.out,a.approved,a.extra) for v in cfg.values() if v['language'] in DEN and v['id'].split('/')[1].startswith('sorted.')]
 with ProcessPoolExecutor(max_workers=2) as pool:r=list(pool.map(run_job,jobs))
 receipt=dict(schema='stage643-conditional-native-lemma-envelope/1',input_index_sha256=BASE,sources=sorted(r,key=lambda x:x['source']),approved_values_changed=False,sense_IPM_assigned=False,production_changed=False);(a.out/'receipt.json').write_text(canon(receipt)+'\n');print(canon(receipt),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('index','external','out','approved','extra'):p.add_argument('--'+k,type=Path,required=True)
 run(p.parse_args())
