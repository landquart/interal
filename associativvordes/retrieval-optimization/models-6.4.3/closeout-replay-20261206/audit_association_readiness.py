#!/usr/bin/env python3
"""Read-only replay of score readiness. Does not build live requests or use APIs."""
import argparse,collections as C,gzip,hashlib,json,math,sqlite3
from pathlib import Path
M='2026-10-21-directness-evidence-v1'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def db(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for name in ('index','rank','owner-base','out'):ap.add_argument('--'+name,type=Path,required=True)
 p=ap.parse_args(); mp=p.rank/'model-audit.jsonl.gz'
 rec=json.loads((p.rank/'receipt.json').read_text()); idx=sha(p.index); ranksha=sha(mp)
 assert rec['inputs']['index']==idx and rec['output_sha256'][mp.name]==ranksha
 c,b=db(p.index),db(p.owner_base)
 with gzip.open(mp,'rt') as f: rows=list(map(json.loads,f))
 groups=C.defaultdict(list); active=[r for r in rows if r['documented_lexemes']]
 cell=lambda r:(r['family'],r['language'])
 for r in active:groups[cell(r)].append(r)
 stats=lambda d:dict(cells=len(d),greater_than_five=sum(n>5 for n in d.values()),cap_five_seed_slots=sum(min(n,5) for n in d.values()))
 out=dict(schema='stage643-association-readiness-review/1',method=M,index_sha256=idx,rank_sha256=ranksha,base_sha256=sha(p.owner_base),
   active_models=len(active),active_cells=stats({k:len(v) for k,v in groups.items()}),verified_A_intervals=rec['counts']['models_with_A_evidence'],
   deterministic_P_zero=sum(r['finite_F'][1]==0 for r in active),globally_certified=sum(bool(r['global_certified']) for r in rows),
   already_excluded_from_top5=rec['counts']['finite_models_excluded_from_top5'],proof_levels={},optimistic_first_pruning_wave=[],
   provider_calls_performed=0,
   scoring_contract=dict(method=M,primary='Qwen',independent_review='DeepSeek',reviewer_sees_primary=False,
   same_inputs=['exact candidate form','exact target meaning','exact derivative reading','language','same bidirectional SWOW evidence or explicit absent/unavailable'],
   expected_response={'Di':'integer 0–100','Pr':'integer 0–100','Sh':'integer 0–100','reason':'nonempty'},
   save=['both raw replies','model names and versions','generation parameters','one input digest','preregistered request transcript'],
   unpaired='A=[0,100]; do not replace failed or absent score with zero',A='nominal Di_Qwen, interval min/max paired Di',
   P='[F_lower*A_lower/100,F_upper*A_upper/100]'))
 for col in ('documented_winner','admitted_finite_winner','captured_finite_winner'):
  existing=[r for r in active if r[col]]; count=C.Counter(cell(r) for r in existing); whole=sorted(k for k,g in groups.items() if count[k]==len(g)); keys=[(*cell(r),r[col]) for r in existing]
  out['proof_levels'][col]={**stats(count),'pairs_at_most':len(existing),'distinct_family_language_lexeme_keys':len(set(keys)),
     'whole_active_cells':len(whole),'pairs_in_whole_active_cells':sum(count[k] for k in whole),
     'whole_cells':[{'family':k[0],'language':k[1],'models':[r['model'] for r in groups[k]]} for k in whole]}
 for (fam,lang),g in sorted(groups.items()):
  possible=[r for r in g if r['admitted_finite_winner'] and r['finite_F'][0]>0]
  if len(g)<=5 or len(possible)<5:continue
  seeds=sorted(possible,key=lambda r:(-r['finite_F'][0],r['model']))[:5]; fifth=seeds[-1]['finite_F'][0]
  prunes=[r for r in g if r not in seeds and r['finite_F'][1]<fifth]
  if not prunes:continue
  el=fam.replace(':family:',':element:')
  form,meaning,kind=b.execute('select form,meaning,kind from query_metadata where id=?',(el,)).fetchone()
  base=[{'scope':i,'word':w,'status':s,'gloss':json.loads(q).get('gloss')}
   for i,w,s,q in b.execute("select id,word,status,payload from archival_diagnostic where family=? and language=? and role='base' order by id",(fam,lang))]
  plan=dict(family=fam,language=lang,archive_kind_label=kind,archive_target_meaning=meaning,fifth_F_lower=fifth,
    direct_base_candidates=base,direct_correspondence_gate='unverified; if direct accepted for exact target, bypass derivative scoring',
    seed_candidates=[],potential_cutoffs=[])
  for r in seeds:
   lex=r['admitted_finite_winner']; model=r['model']
   readings=[dict(scope=i,sense=s,word=w,F=[lo,hi],typed=bool(t),gloss=json.loads(q).get('gloss') or (json.loads(q).get('proof') or {}).get('archive_gloss'))
     for i,s,w,lo,hi,t,q in c.execute('''select m.id,m.sense_id,l.word,b.F_lower,b.F_upper,b.typed_frequency,m.payload
       from membership m join binding b on m.id=b.membership_id join lexical_identity l on l.id=m.lexeme_id
       where m.family=? and m.language=? and m.lexeme_id=? and b.model_id=? order by m.id''',(fam,lang,lex,model))]
   assert readings and all(x['typed'] for x in readings)
   senses=sorted({x['sense'] for x in readings})
   id='interal-assoc:'+hashlib.sha256('|'.join((M,el,lang,lex,','.join(senses))).encode()).hexdigest()
   plan['seed_candidates'].append(dict(pair_id=id,model=model,winner_lexeme=lex,F=r['finite_F'],readings=readings,
     ready_to_submit=False,request_template=dict(candidate_form=form,archive_target_meaning=meaning,final_exact_target_meaning=None,
     language=lang,derivative=readings[0]['word'],lexeme_id=lex,sense_ids=senses,finalized_bidirectional_SWOW=None)))
  for r in prunes:
   cap=r['finite_F'][1]
   plan['potential_cutoffs'].append(dict(model=r['model'],F_upper=cap,
     sufficient_A_lower_per_seed={s['pair_id']:math.floor(100*cap/s['F'][0])+1 for s in plan['seed_candidates']},proven_now=False))
  out['optimistic_first_pruning_wave'].append(plan)
 cells=out['optimistic_first_pruning_wave']; pairs=sum(len(x['seed_candidates']) for x in cells)
 out['first_wave_summary']=dict(cells=len(cells),conditional_pairs=pairs,conditional_calls=2*pairs,
  optimistic_maximum_current_models_pruned=sum(len(x['potential_cutoffs']) for x in cells),proven_prunes_now=0)
 with p.out.open('x') as f:
  json.dump(out,f,sort_keys=True,indent=2,ensure_ascii=False);f.write('\n')
if __name__=='__main__':main()
