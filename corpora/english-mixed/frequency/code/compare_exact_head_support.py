#!/usr/bin/env python3
"""Compare acceptance dispositions on the same frozen annotations, away from locked holdout documents."""
import argparse,collections,hashlib,json
from pathlib import Path
import audit_stage5_final as r,english_context_patches as en,stage1_build as base
from draw_holdout import use as locked

def main():
 a=argparse.ArgumentParser()
 for k in ('checkpoint','baseline','effective','out'):a.add_argument('--'+k,type=Path,required=True)
 q=a.parse_args();d=q.checkpoint
 B=r.Evidence(q.baseline); E=r.Evidence(q.effective)
 state=json.loads((d/'LATEST.json').read_text())
 ordered=sorted(state['blocks'],key=lambda x:hashlib.sha256(('kaikki-baseline-ab-v1:'+x).encode()).hexdigest())[:8]
 st=collections.Counter(); reason=collections.Counter(); ge=collections.Counter(); by=collections.Counter();n=0
 for key in ordered:
  id=int(key);r0=state['blocks'][key];an=d/'annotations'/f'annotations-{id:04d}.jsonl.zst';pa=d/'patches'/f'patches-{id:04d}.jsonl.zst'
  if base.strong(an)!=r0['annotation'] or base.strong(pa)!=r0['patch']:raise ValueError('recovered cache signature changed')
  rules=collections.defaultdict(list)
  for v in base.zlines(pa):rules[v['doc_id'],v['sentence_id']].append(v)
  for doc in base.zlines(an):
   if locked(doc['id']):continue
   st['documents']+=1;genre=doc['genre']
   for j,seq in enumerate(doc['sentences'],1):
    for t in en.apply_exact_patches(seq,rules.get((doc['id'],j),[]),doc_id=doc['id'],sentence_id=j):
     st['tokens']+=1
     if t[2] not in r.NONREAL:st['denominator']+=1
     pn=r.classification(t,B);ne=r.classification(t,E)
     st['baseline_accepted']+=pn[2]=='observed_dictionary_head'
     st['new_accepted']+=ne[2]=='observed_dictionary_head'
     if pn==ne:continue
     if pn[:2]!=ne[:2] or pn[2]!='unconfirmed_head_or_pos' or ne[2]!='observed_dictionary_head':raise ValueError(('dictionary supplement altered incompatible previously resolved case',pn[2],ne[2]))
     n+=1;reason[pn[2]+'→'+ne[2]]+=1;by[ne[1]]+=1;ge[genre]+=1
 ans={'scope':'real durable block A/B; protected evaluation documents excluded; only dictionary support changed', 'measured_blocks':len(ordered),
      'baseline_lexicon_sha256':base.strong(q.baseline),'effective_lexicon_sha256':base.strong(q.effective),'counts':dict(st),'added_eligible_occurrences':n,
      'unmodified_lemmas_POS_and_actual_denominator':True,'previously_accepted_occurrences_lost':0,'status_differences':dict(reason),'new_support_by_genre':dict(ge),'new_support_by_UPOS':dict(by)}
 assert st['new_accepted']-st['baseline_accepted']==n
 base.put_json(q.out,ans);print(base.dump(ans),flush=True)
if __name__=='__main__':main()

