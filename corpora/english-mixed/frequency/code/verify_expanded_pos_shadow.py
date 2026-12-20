#!/usr/bin/env python3
"""Independent exact-patch replay and optional blind grader repeat audit on the same dev frames."""
import argparse,collections,json
from pathlib import Path
import stage1_build as base
from audit_stage5_final import key, NONREAL

def run(w,out):
 c=collections.Counter();f=collections.Counter();m=json.loads((w/'selection-lock.json').read_bytes());p=w/'positions-private.json'
 if base.strong(p)!=m['bound_private_locator_sha256']:raise ValueError('frame SHA changed')
 v=json.loads(p.read_bytes());r=json.loads((w/'candidate-private.json').read_bytes());assert set(r['cases'])==set(v)
 visited=set();exact=[]
 for identity,case in sorted(r['cases'].items()):
    info=v[identity];sent=list(info['base_sentence']);j=info['target_index'];old=sent[j];assert [old[1],old[2]]==case['base'];p=identity,info['doc_id'],info['sentence_index'],j
    assert p not in visited;visited.add(p)
    if case['action']!='candidate_guarded_exact':
        assert case['base']==case['candidate'];c['unchanged_controls' if info['stratum']=='controls' else 'unchanged_risk']+=1;continue
    ref=case['expected_old_token'];after=case['replacement_token'];assert old==ref and old[5:]==after[5:] and old[0]==after[0] and old[2] not in NONREAL and after[2] not in NONREAL
    assert tuple(after[1:3])==tuple(case['candidate']) and info['stratum']!='controls'
    prior=base.HASH(base.dump(sent).encode());sent[j]=after;assert sent[:j]==info['base_sentence'][:j] and sent[j+1:]==info['base_sentence'][j+1:]
    assert base.HASH(base.dump(sent).encode())!=prior
    sent[j]=old;assert base.HASH(base.dump(sent).encode())==prior
    exact.append([p,ref,after]);c['exact_reversible_patches']+=1
 if c['exact_reversible_patches']!=r['receipt']['gate_totals'].get('exact_candidate_patches',0):raise ValueError('wrong patch count')
 d={'verifier_full_dev_patterns':dict(c),'unique_frozen_dev_document_addresses':len(visited),'corpus_write_applied':False,'candidate_private_plan_sha256':base.HASH(base.dump(exact).encode()),'nonword_denominator_class_preserved':True,'ambiguity_review_used_for_acceptance':False}
 L=w/'cross-audit-lock.json';f=collections.Counter();ref=[]
 if all((w/f'cross-audit-{i}-review.json').exists() for i in (1,2)):
  for n,h,original,length in json.loads(L.read_bytes())['packets']:
     p=w/n;q=w/(p.stem+'-review.json');o=w/(Path(original).stem+'-review.json');rs=json.loads(p.read_bytes());a=json.loads(q.read_bytes());z={j['case']:j for j in json.loads(o.read_bytes())}
     if base.strong(p)!=h or length!=len(a) or {i['case'] for i in a}!={i['case'] for i in rs}:raise ValueError('repeat judgment frame failed')
     for t in a:
       j=z[t['case']];f['both_judged']+=1
       if t.get('abstain') or j.get('abstain'):f['abstained_any']+=1;continue
       f['comparable']+=1;k=(key(t['lemma']),t['upos']);v=(key(j['lemma']),j['upos']);f['same_lemma']+=int(k[0]==v[0]);f['same_UPOS']+=int(k[1]==v[1]);f['same_joint']+=int(k==v)
     ref.append([n,length,base.strong(q)])
  d['repeat_blind_model_judgment']={'counts':f,'repeat_packet_sha256_by_file':ref,'primary_labels_not_modified':True,'not_inter_annotator_human_agreement':True}
 base.put_json(out,d);print(base.dump(d),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('work',type=Path);p.add_argument('out',type=Path);x=p.parse_args();run(x.work,x.out)
