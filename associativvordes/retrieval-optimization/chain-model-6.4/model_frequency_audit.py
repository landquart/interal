#!/usr/bin/env python3
"""Read-only audit of all frozen archival model pools and exact accepted membership lookup.
F bounds are spelling-level diagnostics only. Model pools are open, not accepted assignments.
"""
import collections as C,json,pathlib as P,sqlite3,sys,time
from chain_search import sha,js
PIN='dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'
def possible_winners(bounds):
 if not bounds:return [],None
 largest_lower=max(v[0] for v in bounds.values());possible=sorted(k for k,v in bounds.items() if v[1]>=largest_lower)
 strict=[k for k,(lo,hi) in bounds.items() if all(lo>other[1] for j,other in bounds.items() if j!=k)]
 return possible,strict[0] if len(strict)==1 else None

def main(db,out):
 t=time.monotonic();out=P.Path(out);out.mkdir(parents=True,exist_ok=True);assert sha(db)==PIN
 c=sqlite3.connect(P.Path(db).resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
 archive={x[0]:x[1:] for x in c.execute('select id,family,language,word,lexeme_id,sense_id,role,model_id from archival_diagnostic')};assert len(archive)==13240
 freq={(l,w):json.loads(p) for l,w,p in c.execute('select language,word,payload from spelling_frequency where mode=\'exact\'')};assert len(freq)==12230
 counts=C.Counter();scope_count=0;counts['model_pools']=0
 with (out/'model-frequency-audit.jsonl').open('w',encoding='utf8') as f:
  for mid,fam,lang,status,payload in c.execute('select id,family,language,status,payload from archival_model_audit order by id'):
   m=json.loads(payload);active=m['active_archive_ids'];excluded=m.get('excluded_or_transferred_ids',[]);assert len(active)==len(set(active)) and not set(active)&set(excluded)
   counts['model_pools']+=1;rows=[];b={};scope_count+=len(active)
   for i in active:
    af,al,word,lexeme,sense,role,am=archive[i];assert (af,al,am)==(fam,lang,mid) and role!='base'
    p=freq.get((lang,word));bounds=p['F'] if p else [0,100];assert 0<=bounds[0]<=bounds[1]<=100
    certified=bool(p and p.get('sense_IPM_certified'));b[i]=bounds;counts['sense_certified_slots']+=certified;counts['missing_frequency_profile_slots']+=p is None
    rows.append(dict(archive_id=i,word=word,lexeme_id=lexeme,sense_id=sense,F=bounds,spelling_profile_present=p is not None,sense_IPM_certified=certified))
   possible,strict=possible_winners(b);old=(m.get('old_representative') or {}).get('membership_id');counts['empty_pools']+=not active;counts['single_slot_pools']+=len(active)==1;counts['multi_slot_strict_spelling_F_leader']+=len(active)>1 and strict is not None;counts['multi_slot_ambiguous']+=len(active)>1 and strict is None
   if old:
    counts['old_representative_present']+=1
    if old not in active:counts['old_representative_not_active']+=1
    elif old not in possible:counts['old_representative_dominated_by_spelling_F']+=1
    elif strict==old:counts['old_representative_unique_in_archive_by_spelling_F']+=1
    else:counts['old_representative_still_possible']+=1
   # No claim of frequency for a reading; never select a representative of an open pool.
   assert not m.get('pool_closed') and m.get('selected_membership') is None
   f.write(js(dict(model_id=mid,family=fam,language=lang,original_status=status,active=rows,excluded_or_transferred_ids=excluded,old_representative=old,possible_spelling_F_winners=possible,strict_spelling_F_leader=strict,selected_representative=None,pool_closed=False))+'\n')
 assert counts['model_pools']==4362
 lookup=[]
 for id,fam,l,w,s,p in c.execute("select id,family,language,word,sense,payload from effective_decision where status='eligible' and working_membership=1 order by id"):
  owner=c.execute('select id,lexeme_id,sense_id from owner_confirmed_membership where decision_id=?',(id,)).fetchone()
  if owner:mid,lexeme,sense=owner
  else:
   orig=json.loads(p)['original'];mid=None;lexeme=orig['lexemeId'];sense=orig['senseId']
  assert all((fam,l,w,lexeme,sense));lookup.append(dict(family=fam,language=l,word=w,decision_id=id,experimental_membership_id=mid,lexeme_id=lexeme,sense_id=sense,reading=s,source='existing_confirmed_decision'))
 assert len(lookup)==91 and len({(x['family'],x['language'],x['lexeme_id'],x['sense_id']) for x in lookup})==91
 # Only report explicit existing accepted scopes, not predicted links. Rejections are never
 # interpreted as a global spelling ban: same spelling may contain a different valid sense.
 (out/'confirmed-lookup.jsonl').write_text(''.join(js(r)+'\n' for r in lookup),encoding='utf8');c.close();assert sha(db)==PIN
 result=dict(schema='stage64-model-frequency-and-confirmed-lookup-audit/1',source_sha256=PIN,counts=dict(counts),active_archival_slots=scope_count,existing_confirmed_lookup_scopes=len(lookup),new_memberships=0,final_representatives_selected=0,model_assignments_validated_by_this_audit=0,production_changed=False,seconds=time.monotonic()-t,files={n:sha(out/n) for n in ('model-frequency-audit.jsonl','confirmed-lookup.jsonl')});(out/'receipt.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main(*sys.argv[1:])
