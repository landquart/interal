"""Certify alternative maxima under the stored continuous IPM and F constraints.
Not a claim of joint corpus realizability; repeated spelling allocations held separately.
"""
import collections as C,json,sqlite3,sys
from pathlib import Path
from audit_extended import vector,same
from full_scan import gzwrite,sha,canon
from resolve_head_ipm import require

def run(index,out):
 c=sqlite3.connect(index.resolve().as_uri()+'?mode=ro',uri=True);src={s:json.loads(p)['lock'] for s,p in c.execute('select id,payload from ipm_source')};lex={i:json.loads(p) for i,p in c.execute('select id,payload from ipm_lexeme')};rows=[];reason=C.Counter();lang=C.Counter()
 for mid,p in c.execute('select model,payload from stage643_model_rank order by model'):
  r=json.loads(p);poss=r['possible_documented_representatives'];pool={x['lexeme']:lex[x['lexeme']] for x in r['documented_candidates']}
  if len(poss)<2:continue
  q=dict(model=mid,language=r['language'],possible_candidates=[dict(lexeme=i,word=pool[i]['word'],F=pool[i]['F']) for i in poss],diagnostic_only=True,not_corpus_frequency=True);words=[x['word'].casefold() for x in pool.values()];lang[r['language']]+=1
  if len(set(words))!=len(words):q['status']='repeated_spelling_joint_allocation_unresolved'
  else:
   order=sorted(poss,key=lambda i:(-pool[i]['F'][1],i));low={i:vector(src,v,False) for i,v in pool.items()};scenarios=[]
   for i in order[:2]:
    high=vector(src,pool[i],True);assign={j:high if j==i else x for j,x in low.items()};mx=max(f for _,f in assign.values());w=[j for j,(_,f) in assign.items() if same(f,mx)];require(i in w,'counterexample winner');scenarios.append(dict(favored_lexeme=i,maximizers=sorted(w),F=mx,frequency_vectors={j:dict(IPM=ipm,F=f) for j,(ipm,f) in sorted(assign.items())}))
   q.update(status='two_distinct_unique_maxima' if all(len(x['maximizers'])==1 for x in scenarios) else 'possible_tied_maximum',scenarios=scenarios)
  reason[q['status']]+=1;rows.append(q)
 c.close();gzwrite(out/'ambiguity-witnesses.jsonl.gz',rows);r=dict(index_sha256=sha(index),counts=dict(reason),language_counts=dict(lang),witness_sha256=sha(out/'ambiguity-witnesses.jsonl.gz'),scope='continuous stored intervals; not original corpus observations or joint realizability');(out/'ambiguity.json').write_text(canon(r)+'\n');print(canon(r))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
