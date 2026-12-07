#!/usr/bin/env python3
"""Index retained anonymous comparison slots by uniquely recoverable original lexical identity.

A finite frequency, same spelling, or matching cap does not imply equality of lexical scope.
Historical or runtime row multiplicity remains intact. Return locator packets, not mutations.
"""
import argparse,collections,gzip,json,hashlib,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
sha=lambda b:hashlib.sha256(b).hexdigest()
LANG={'en','de','ru'}
RANKS=('stage643_model_rank','stage643_working_rank')
def run(dbp,lane,out):
 rows=[];stats=collections.Counter()
 with sqlite3.connect(dbp.resolve().as_uri()+'?mode=ro',uri=True)as db:
  cs=collections.defaultdict(list)
  for t,m,i,p in db.execute('select rank_table,model,ordinal,payload from stage643_prior_frontier_bound'):
   require(t in RANKS,'unrecognized comparison mirror')
   if m.split(':')[3] not in LANG:continue
   g=json.loads(p)
   require((t,m,i)==(g['rank_table'],g['model'],g['ordinal']),'prior proof coordinate drift')
   cs[t,m].append((i,p,g))
  # Scan the live mirrors even when no historical ledger row survived.
  selected=[(t,m) for t,m in db.execute('select rank_table,model from stage643_current_recorded_pool order by rank_table,model')
            if t in RANKS and m.split(':')[3] in LANG]
  for t,m in selected:
   l=m.split(':')[3];old=cs.get((t,m),())
   p0,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()
   r0,=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()
   p,r=json.loads(p0),json.loads(r0)
   floor=p['representative_F_lower']
   cap_scores=collections.Counter(tuple(z) for z in r['open_prior_competitors'])
   for j,cur in enumerate(p['recorded_competitors']):
    if cur[0] not in {'prior:outside_open','prior:archive_open'}:continue
    corr=(cur[0].removeprefix('prior:'),cur[1],cur[3])
    require(cap_scores[corr]>0,'pool prior does not mirror source prior')
    ev=[(i,x,g)for i,x,g in old if tuple(g['reconciled'])==corr]
    origins={}
    for i,x,g in ev:
     for o in g['origin_candidates']:
      q=o.get('original',{})
      # Preserve every upstream candidate coordinate including source lexical identifiers when present.
      ident=(o.get('origin_model'),o.get('ordinal'),o.get('word'),o.get('lexeme'),o.get('scope'),sha(canon(q).encode()))
      origins[ident]=o
    if not ev:status='no_retained_exact_upstream_proof_for_slot'
    elif len(ev)!=1 or cap_scores[corr]!=1:status='non_unique_current_or_upstream_prior_slot'
    elif len(origins)!=1:status='upstream_origin_not_unique'
    else:status='one_original_record_requires_lexical_and_model_boundaries'
    influences=floor is None or cur[3]>=floor
    stats[l,status,'influences'if influences else 'dominated']+=1
    rows.append(dict(lane=lane,language=l,mirror=t,model=m,pool_ordinal=j,row=cur,current_pool_sha256=sha(p0.encode()),
       current_rank_sha256=sha(r0.encode()),rank_floor=floor,rank_can_change=influences,
       exact_original_prior_locators=[dict(ordinal=i,payload_sha256=sha(x.encode()),reason=g['reason'])for i,x,g in ev],
       candidate_origins=[origins[k]for k in sorted(origins,key=repr)],prior_signature_multiplicity=cap_scores[corr],status=status,
       no_automatic_rank_membership_frequency_or_identity_change=True))
 with gzip.GzipFile(filename=str(out),mode='wb',mtime=0)as f:
  for x in rows:f.write((canon(x)+'\n').encode())
 return dict(lane=lane,input_sha256=digest(dbp),output_sha256=digest(out),rows=len(rows),
    counts=sorted([*k,v]for k,v in stats.items()),identical_caps_are_not_identities=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--index',type=Path,required=True);p.add_argument('--lane',choices=('less','cond'),required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();print(canon(run(a.index,a.lane,a.out)))
