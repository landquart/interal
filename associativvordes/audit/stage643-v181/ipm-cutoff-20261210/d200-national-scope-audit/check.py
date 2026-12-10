"""Audit the difference between admitted membership and national intake scopes."""
from collections import Counter
import json,sqlite3,sys,unicodedata
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,need,sha,logical_hash,RANKS
PIN='b69f404f1654ba6546c42507e1fa65c6e17c3fc26e10e2dbdbdcd913b45f7015'
LOCK='e4a6664f0724bb63296490dfbf2b5c25576db664a4a3c4c0b499ba78907a166c'
T='stage643_en_stade_textile_primary_d199'
P='stage643_current_recorded_pool'
C='stage643_v181_reconciled_census'
LANES=('en','de','ru')
SOLVED={(551377,0):'D155', (11264,0):'D156'}
def compile(db,work):
 need(sha(work)==PIN,'wrong authoritative V181 worklist')
 need(logical_hash(db,{*RANKS,P,T})==LOCK,'D199 checkpoint lock')
 normalized=lambda x:unicodedata.normalize('NFC',x)
 national={c:{} for c in LANES}
 for lang,id,f,word,model in db.execute('''SELECT m.language,m.id,m.family,l.word,b.model_id FROM membership m
           JOIN lexical_identity l ON l.id=m.lexeme_id LEFT JOIN binding b ON b.membership_id=m.id
           WHERE m.language IN ('en','de','ru') ORDER BY m.language,m.id'''):
  national[lang][id]=[f,word,model]
 live={}
 for lang in LANES:
  p=Counter()
  for f,w,m in national[lang].values():
   p[f,normalized(w)]+=1
  live[lang]=p
 totals={}; protected={}
 for lang,z in national.items():
  n=sum(1 for f,w,m in z.values() if m is not None)
  ids=[id for id,(f,w,m) in z.items() if m is None]
  for id in ids:
   q=db.execute('SELECT payload FROM residual WHERE id=?',(id,)).fetchall()
   need(len(q)==1,'unbound active membership not explained')
   r=json.loads(q[0][0])
   need(r['disposition']=='protected_owner_exclusion_applied_to_experiment'
        and not r['automatic_reopening'] and r['keep_archived_membership_and_frequency'],
        'unbound national membership is not explained by a protected owner rule')
   protected[id]=dict(language=lang,word=z[id][1],disposition=r['disposition'],automatic_reopening=False)
  totals[lang]=dict(registry_memberships=len(z),model_bound=n,without_model_by_protected_owner_decision=ids)
 d=[json.loads(l) for l in work.read_text().splitlines()]
 need(len(d)==46 and len({J(x['scope_key']) for x in d})==46,'nonunique original audit worklist')
 still=[]; bypassed={}
 for x in d:
  f,id,src=x['scope_key']; line,slot=src[1:3]
  if (line,slot) in SOLVED:
   bypassed[f'{line}:{slot}']=SOLVED[line,slot];continue
  lang=x['language']
  p=db.execute(f'SELECT payload FROM {C} WHERE id=?',(id,)).fetchall()
  need(len(p)==1 and lang in LANES and not x['counted_as_resolved'],'unexpected residual identity')
  row=json.loads(p[0][0])
  need((row['family'],row['language'],row['reference'])==(f,lang,x['reference']),'residual row identity drift')
  nslots=len([t for t in row['slots']+row['supplementary_slots'] if t['source']==src])
  supplemental={(6536627,0):'D128',(9402983,0):'D121'}
  if (line,slot) in supplemental:
   need(lang=='de' and nslots==0 and not row['source_articles'] and x['evidence']==[supplemental[line,slot]],
        'exact supplementary audit authority drift')
   basis='pinned_worklist_supplement:'+supplemental[line,slot]
  else:
   need(nslots==1,'residual source slot drift')
   basis='exact_census_slot'
  w=normalized(x['reference'].split(chr(9),1)[0])
  count=live[lang][f,w]
  still.append(dict(scope_key=x['scope_key'],language=lang,word=w,family=f,
                    exact_surface_registry_memberships=count,canonical_scope_inferred=False,source_basis=basis,
                    next_gate=x['next_gate'],named_dependency=x['pending_registry_dependency']))
 need(len(still)==44 and len(bypassed)==2,'residual-worklist arithmetic')
 counts={}
 for lang in LANES:
  h=[r for r in still if r['language']==lang]
  counts[lang]=dict(intake_readings=len(h),exact_surface_member_hits=sum(bool(r['exact_surface_registry_memberships']) for r in h),
                    gates=dict(Counter(r['next_gate'] for r in h)))
 return dict(registry=totals,protected_unbound=protected,unresolved_intake=counts,skipped_existing_decisions=bypassed,
             worklist_scope_details=still,exact_language_family_NFC_surface_join=True,
             no_claim_about_aliases_or_admission=True,global_certified=False,production_changed=False,complete=False)
if __name__=='__main__':
 p,work,out=map(Path,sys.argv[1:])
 with sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:q=compile(db,work)
 out.write_text(J(q)+'\n')
 print(q['registry']);print(q['unresolved_intake'])
