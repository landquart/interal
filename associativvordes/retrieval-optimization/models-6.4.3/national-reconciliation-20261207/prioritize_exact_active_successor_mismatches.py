#!/usr/bin/env python3
"""Prioritize proved active bindings colliding with older named envelopes; no rank edits."""
import argparse,collections,gzip,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
from integrate_national_competitor_evidence import load
from attach_v12_documentary_evidence import sha
def one(root,lane,dbfile):
 queue=root/'pos'/f'queue-{lane}'/'remaining-recorded-competitors.jsonl.gz'
 stats=collections.Counter()
 result=[]; rejected=[]
 with sqlite3.connect(dbfile.resolve().as_uri()+'?mode=ro',uri=True) as db:
  active=collections.defaultdict(list); pool={}
  for m,f,l,w,s,p,b in db.execute("""select m.id,m.family,m.language,l.word,m.sense_id,m.payload,b.model_id
    from membership m join lexical_identity l on l.id=m.lexeme_id left join binding b on b.membership_id=m.id
    where m.language in ('de','en','ru')"""):
   q=json.loads(p); active[l,f,w].append((m,s,sha(p.encode()),b,q))
  for m,p in db.execute("select model,payload from stage643_current_recorded_pool where rank_table='stage643_model_rank'"):
   pool[m]=(sha(p.encode()),json.loads(p))
  for q in load(queue):
   if q['language'] not in {'en','de','ru'} or q['kind']=='internal':continue
   ref=q['reference']; l=q['language'];family=q['family']
   origins=q['possible_origins'];names={o['word'] for o in origins if o.get('word')}
   if ref is not None and '\t' in ref:continue
   if len(names)!=1 or any(not o.get('word') for o in origins):
    stats[(l,'no_unique_literal_origin')]+=1;continue
   name,=names
   if not (a:=active[l,family,name]):
    stats[(l,'no_active_exact_spelling_in_family')]+=1;continue
   ph,cur=pool[q['model']]
   slots=[(i,r)for i,r in enumerate(cur['recorded_competitors']) if r[:2]==[q['kind'],ref] and r[3]==q['F_upper']]
   if not slots:
    stats[(l,'old_exact_envelope_no_longer_current')]+=1;continue
   if q['model'] in {v[3] for v in a}:
    stats[(l,'old_model_among_active_bindings')]+=1;continue
   if len(a)!=1 or not a[0][3]:
    stats[(l,'multiple_or_unbound_active_readings_no_join')]+=1;continue
   mid,sid,pp,model,k=a[0]
   if k.get('protected') or k.get('role') in {'unresolved','excluded'}:
    stats[(l,'protected_or_excluded_active_record')]+=1;continue
   slots_containing_origin=[]
   for ix,p in db.execute("select ordinal,payload from stage643_prior_frontier_bound where rank_table='stage643_model_rank' and model=? order by ordinal",(q['model'],)):
    x=json.loads(p);os={a.get('word') for a in x['origin_candidates']}
    if name in os:slots_containing_origin.append(dict(ordinal=ix,only_literal_origin=os=={name},raw_sha256=sha(p.encode())))
   # Rank neutrality here is intentional; the lexical source and any relevant
   # protected records must undergo a separate whole-reading audit later.
   source=k.get('source') or {}; b=source.get('published_binding') or {}
   result.append(dict(language=l,lane=lane,family=family,old_model=q['model'],reference=ref,kind=q['kind'],word=name,
     active=dict(membership=mid,sense=sid,model=model,first_component=k.get('documented_first_component'),
       source_line=b.get('source_line'),source_slot=b.get('source_sense_slot'),membership_sha256=pp,
       frozen_locators=(source.get('initial_review') or {}).get('frozen_exact_head_pos_locators',[])),
     matched_numeric_envelope_slots=slots,original_queue_row_sha256=sha(canon(q).encode()),original_named_origins=origins,
     receipt_pool_sha256=ph,stored_prior_origin_receipts=slots_containing_origin,
     can_affect_rank=cur['representative_F_lower'] is None or any(v[-1]>=cur['representative_F_lower'] for _,v in slots),
     candidate_only=True,no_identity_or_rank_decision=True))
   stats[(l,'potential_candidate_different_active_model')]+=1
 return result,{l:{k:n for (c,k),n in sorted(stats.items()) if c==l} for l in ['de','en','ru']}
def main():
 p=argparse.ArgumentParser()
 for k in ('root','less','cond','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 rows=[];stats={}
 for l in ['less','cond']:
  r,s=one(a.root,l,getattr(a,l));rows+=r;stats[l]=s
 rows.sort(key=lambda x:(not x['can_affect_rank'],not bool(x['active']['frozen_locators']),-len(x['matched_numeric_envelope_slots']),
                         x['language'],x['word'],x['old_model'],x['lane']))
 z=gzip.compress(''.join(canon(x)+'\n' for x in rows).encode(),mtime=0); file=a.out/'exact-active-successor-retrieval.jsonl.gz'; file.write_bytes(z)
 recap=dict(candidates=len(rows),same_language_word_model_candidates=len({(x['language'],x['word'],x['old_model'])for x in rows}),
            by_status=stats,sha256=digest(file),all_rows_are_retrieval_not_application=True)
 (a.out/'receipt.json').write_text(canon(recap)+'\n');print(canon(recap))
if __name__=='__main__':main()
