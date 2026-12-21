"""Reproduce the two-reviewer disagreement table; inputs remain in the private research package."""
import argparse,collections,hashlib,json,unicodedata as U
from pathlib import Path
def data(path):return [json.loads(x) for x in Path(path).read_text().splitlines() if x.strip()]
def label(p):return (U.normalize('NFC',p[0]),p[1])
def vote(a):
 if a['abstain']:assert a['lemma'] is None and a['upos'] is None;return None
 return label((a['lemma'],a['upos']))
def aggregate(a,b,k):
 assert len(a)==len(b)==len(k)==127 and len(set(x['uid'] for x in k))==len(k)
 state=collections.Counter();model=collections.Counter();comp=collections.Counter()
 for A,B,I in zip(a,b,k,strict=True):
  assert A['uid']==B['uid']==I['uid']
  ref,other=vote(A),vote(B);F,C=label(I['fast']),label(I['char']);assert F!=C
  if ref is None or other is None:state['at_least_one_abstention']+=1;continue
  if ref!=other:state['different_reviewer_labels']+=1;continue
  state['joint_exact_two_model_labels']+=1
  model['fast_only' if F==ref else 'char_only' if C==ref else 'neither']+=1
  for s,P in [('fast',F),('char',C)]:
   comp[s+'_lemma_correct']+=int(P[0]==ref[0]);comp[s+'_POS_correct']+=int(P[1]==ref[1])
 return dict(exact_label_status=dict(state),among_exact_reviewer_agreement=dict(model),component_agreement=dict(comp))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('seat_a','seat_b','private_key','published_aggregate'):p.add_argument(n,type=Path)
 a=p.parse_args();d=aggregate(data(a.seat_a),data(a.seat_b),data(a.private_key));target=json.loads(a.published_aggregate.read_bytes())
 for k in d:assert d[k]==target[k]
 print(json.dumps(d,sort_keys=True,ensure_ascii=False,indent=2))
