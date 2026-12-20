#!/usr/bin/env python3
"""Score alternative patch sets on separate preregistered dev; never open Stage7 holdout."""
import argparse,collections,json
from pathlib import Path
import annotate_stage4 as engine
import stage1_build as base
import english_context_patches as rules
from audit_stage5_final import key

EXISTING=frozenset(('contract_negation','contract_modal_stem','fixed_aux_clitic','s_been','s_being','d_distinct_participle','d_have_infinitive','possessive_clitic','by_all_no_means'))

def run(dev,models,out):
 packets={}; gold={}; hashes={}
 for i in range(1,4):
    p=dev/f'dev-{i}.json';a=dev/f'dev-{i}-gold.json'; hashes[p.name]=base.strong(p);hashes[a.name]=base.strong(a)
    for r in json.loads(p.read_bytes()):packets[r['case']]=r
    for r in json.loads(a.read_bytes()):gold[r['case']]=r
 assert set(packets)==set(gold) and len(gold)==120
 docs=[dict(id=k,text=d['text'],words=base.wordcount(d['text']),sha256=base.HASH(d['text'].encode()),genre=d['genre'],source='dev-only',license='private-context') for k,d in sorted(packets.items())]
 engine.init('stanza-fast',models);counts=collections.defaultdict(collections.Counter);rules_summary=collections.defaultdict(collections.Counter)
 def v(t):return key(t[1]),t[2]
 for doc in engine.generated(docs,batch_cap=6000):
    k=doc['id']; focus=packets[k]['stress'];pred={}
    for uid,toks in enumerate(doc['sentences'],1):
      px0=list(rules.proposals(toks,doc_id=k,sentence_id=uid,enabled=EXISTING));px1=list(rules.proposals(toks,doc_id=k,sentence_id=uid,enabled=rules.RULES));details={x['token_index']:x['rule'] for x in px1}
      e0=rules.apply_exact_patches(toks,px0,doc_id=k,sentence_id=uid);e1=rules.apply_exact_patches(toks,px1,doc_id=k,sentence_id=uid)
      for count,t in enumerate(toks):pred[t[6],t[7]]=(v(t),v(e0[count]),v(e1[count]),details.get(count+1))
      for patch in px1:rules_summary[patch['rule']]['all_exact_proposals']+=1
    for g in gold[k]['annotations']:
      position=(g['a'],g['b']);target=(key(g['lemma']),g['upos']);b,e,a,rule=pred.get(position,(None,None,None,None))
      if rule:
        s=rules_summary[rule];s['scored_real_dev_labels']+=1;s['strict_gain']+=int(b!=target and a==target);s['strict_loss']+=int(b==target and a!=target);s['still_wrong']+=int(b!=a and a!=target)
      for name,values in [('fast',b),('fast+approved',e),('fast+all_already_proposed',a)]:
        for group in ('ALL',focus):
          r=counts[(name,group)];r['positions']+=1;r['matching_lemma']+=int(bool(values) and values[0]==target[0]);r['matching_upos']+=int(bool(values) and values[1]==target[1]);r['matching_joint']+=int(values==target)
 receipt={'independent_development_not_acceptance':True,'holdout_800_read_for_this_test':False,'contexts':len(packets),'locked_packet_file_sha256':hashes,
          'conditional_metrics':{a+':'+b:v for (a,b),v in sorted(counts.items())},'triggers_diagnostic_only':dict(rules_summary),
          'additional_rules_checked':sorted(rules.RULES-EXISTING),'warning':'Stress slices are intentionally oversampled and model-reviewed; do not generalize to corpus or adjust thresholds.'}
 base.put_json(out,receipt);print(base.dump({k:v for k,v in receipt.items() if k not in ('conditional_metrics','locked_packet_file_sha256')}),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('dev',type=Path);p.add_argument('models',type=Path);p.add_argument('out',type=Path);q=p.parse_args();run(q.dev,q.models,q.out)
