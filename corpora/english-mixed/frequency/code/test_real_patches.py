#!/usr/bin/env python3
"""Replay proposed high-precision edits on aligned real UD data, using exactly the stage-4 pipeline."""
import argparse,collections,hashlib,io,json,re,zipfile
from pathlib import Path
import annotate_stage4 as a
import audit_stage5 as au
import english_context_patches as en
import stage1_build as base
from benchmark_ud import conllu,group,spans,norm

APOST=re.compile("(?:n['’]t|['’](?:s|d|ve|m|re|ll)\\b|\\bby (?:all|no|any) means\\b)",re.I)
def norm_pair(x,y):return au.key(x),y
def cases(paths):
    for p in paths:
        for j,(doc,i,s,r) in enumerate(conllu(p.read_text(encoding='UTF-8')),1):
            if not s or not APOST.search(s):continue
            u=spans(s,group(r))
            if u is None:continue
            yield {'id':p.stem+':'+str(j),'text':s,'source':p.stem,'genre':'ud-calibration','sha256':base.HASH(s.encode()),'words':base.wordcount(s),'license':'local-only'}, u[1]
def main():
    x=argparse.ArgumentParser()
    x.add_argument('--models',type=Path,required=True);x.add_argument('--engine',type=str,default='stanza-fast');x.add_argument('--output',type=Path,required=True);x.add_argument('paths',nargs='+',type=Path);z=x.parse_args()
    a.init(z.engine,z.models);stats=collections.defaultdict(collections.Counter);ncase=0
    data=list(cases(z.paths)); raw=[row for row,g in data]
    for ar,(_, gold) in zip(a.generated(raw),data,strict=True):
        ncase+=1
        for js,ss in enumerate(ar['sentences'],1):
            for h in en.proposals(ss,doc_id=ar['id'],sentence_id=js,enabled=au.AUX_OVERRIDE_RULES,include_confirmations=True):
                rule=h['rule'];c=stats[rule];c['triggered']+=1;old=h['expected_old'];target=h['replace'];expected=gold.get((h['start'],h['end']))
                change=old!=target
                c['would_change']+=change
                if not expected:c['unmapped_changed']+=change;continue
                k=norm_pair(expected[2],expected[3]);p=norm_pair(old['lemma'],old['upos']);v=norm_pair(target['lemma'],target['upos'])
                c['joint_expected_target']+=k==v
                if p!=v:
                    c['fixed']+=p!=k and v==k
                    c['regressed']+=p==k and v!=k
                    c['changed_still_incorrect']+=p!=k and v!=k
    good=sorted(k for k,c in stats.items() if c['would_change'] and c['fixed']>=1 and not (c['regressed'] or c['changed_still_incorrect'] or c['unmapped_changed']) and c['triggered']>=4)
    d=dict(engine=z.engine,judged_sentences=ncase,rules=dict(stats),approved=good,limits='development of precision rules; measured on public human treebank conventions; English corpus blind holdout withheld; no assertion of causal accuracy from selected successes')
    base.put_json(z.output,d);print(base.dump({'tested':ncase,'approved':good}),flush=True)
if __name__=='__main__':main()
