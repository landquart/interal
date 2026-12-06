#!/usr/bin/env python3
"""Conditional BNC lower bounds for locally reconciled historical lookup buckets."""
import argparse,collections as C,gzip,json,sqlite3
from pathlib import Path
from full_scan import sha,canon,gzwrite,check
from surface_floors import read_artifacts,head_for,unambiguous,key
from resolve_head_ipm import require
from original_caps import rounded
from ru_target import PIN,alpha
SID='en/bnc-clean2.lemmatized_spacy_ipm6.json';RAW='5d6e12ca8cb5c298cc2c9fcb20348a3b626b65c3e7f20f5b45d2fb74a40de28e';APP='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f';LOOKUP='8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05';DEN=95796123
def run(base,raw,approved,lookup,dict_folder,targets,out):
 check(base,PIN);check(raw,RAW);check(approved,APP);check(lookup,LOOKUP);out.mkdir(exist_ok=False,parents=True)
 c=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True);h,locks=read_artifacts(dict_folder,targets);a={w:v for group in json.loads(approved.read_bytes()).values() for w,v in group.items()};require(len(a)==79804,'approved count');cnt={w:round(v*DEN/1e6) for w,v in a.items()};require(sum(cnt.values())==DEN,'historical denominator');m=json.loads(gzip.decompress(lookup.read_bytes()));target=set()
 for p, in c.execute('select payload from stage643_model_rank union all select payload from stage643_working_rank'):
  r=json.loads(p)
  if r['language']=='en' and r['current_recorded_pool_status']!='unique_in_documented_and_current_recorded_pool':target.update(r['possible_documented_representatives'])
 lex={i:(w,lo,hi,pt) for i,w,lo,hi,pt in c.execute('select lexeme_id,word,ipm_lower,ipm_upper,lexical_point_ipm from ipm_lexeme_source where source_id=?',(SID,))};groups=C.defaultdict(set);ms=C.defaultdict(list)
 for i,(w,*_) in lex.items():groups[key(w)].add(i)
 for i,p in c.execute('select distinct m.lexeme_id,m.payload from membership m join binding b on m.id=b.membership_id'):
  if i in lex:ms[i].append(json.loads(p))
 stats=C.Counter();jobs={};wanted=set();rows=C.defaultdict(list)
 for i in sorted(target):
  w,lo,hi,pt=lex[i];stats['target_lexemes']+=1
  if pt is not None or lo==hi or key(w) not in a or not alpha(w):stats['not_eligible']+=1;continue
  if len(groups[key(w)])!=1:stats['competing_index_id']+=1;continue
  head=head_for('en',w,ms[i],h)
  if head is None:stats['unresolved_head']+=1;continue
  jobs[i]=head;wanted.add(key(w))
 n=mass=0
 for n,line in enumerate(raw.open(encoding='utf8'),1):
  surf,n0,*_=line.rstrip('\n').split('\t');k=key(surf);count=int(n0);mass+=count
  if not alpha(k):continue
  v=m.get(k) or k
  if isinstance(v,(list,tuple)):v=v[0] if v else k
  lem=key(str(v));lem=lem if alpha(lem) else k
  if lem in wanted:rows[lem].append([n,surf,lem,count])
 require((n,mass)==(109083,104104424),'source census');proposals=[];held=[]
 for i,(pos,heads) in sorted(jobs.items()):
  w,lo,hi,pt=lex[i];k=key(w);r=rows[k];sm=sum(x[3] for x in r);point=a[k];reconciliation=[]
  if rounded(sm,DEN)==point:reconciliation.append('aggregate_rounding')
  if abs(sum(round(x[3]*1e12/DEN) for x in r)/1e6-point)<1e-10:reconciliation.append('per_form_rounding')
  if not reconciliation:stats['mass_not_reconciled']+=1;continue
  stats['mass_reconciled']+=1;proof=[];count=0
  for x in r:
   q=unambiguous('en',w,x[1],pos,heads,h)
   if q is not None:proof.append(dict(row=x,readings=q));count+=x[3]
  # Conservative minimum of the two historical rounding possibilities.
  lower=min(count*10**12//DEN/1e6,sum(x['row'][3]*10**12//DEN for x in proof)/1e6)
  if lower<=lo:stats['no_new_lower']+=1;continue
  if hi is not None and lower>hi:held.append(dict(lexeme=i,prior_IPM=[lo,hi],proposed=lower));stats['prior_conflict']+=1;continue
  proposals.append(dict(lexeme=i,word=w,language='en',source=SID,source_sha256=APP,raw_sha256=RAW,lookup_sha256=LOOKUP,prior_IPM=[lo,hi],IPM=[lower,hi],approved_IPM=point,normalizer=DEN,reconciliation=reconciliation,all_locally_reconciled_contributors=r,unambiguous_contributors=proof,head={ed:{'raw_sha256':v['sha'],'line':v['line'],'source_sha256':v['source_sha256'],'word':w,'pos':pos} for ed,v in heads.items()},scope='conditional local historical BNC lookup mass reconciliation and dictionary surface inventory; no global transformation equality or contextual POS/sense',sense_IPM_certified=False));stats['new_lower']+=1
 gzwrite(out/'proposals.jsonl.gz',proposals);gzwrite(out/'held.jsonl.gz',held);r=dict(schema='stage643-bnc-targeted-local-reconciliation/1',input_index_sha256=sha(base),raw_sha256=RAW,approved_sha256=APP,lookup_sha256=LOOKUP,raw_rows=n,raw_mass=mass,normalizer=DEN,counts=dict(stats),outputs={p.name:sha(p) for p in sorted(out.iterdir())},conditional_only=True,production_changed=False);(out/'receipt.json').write_text(canon(r)+'\n');print(canon(r),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();
 for k in ('index','raw','approved','lookup','dictionary-artifacts','targets','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();run(a.index,a.raw,a.approved,a.lookup,a.dictionary_artifacts,a.targets,a.out)
