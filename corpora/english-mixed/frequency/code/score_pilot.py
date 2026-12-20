#!/usr/bin/env python3
"""Independent in-domain calibration scoring. Blind labels are created by separate reviewers before any outputs are inspected."""
import argparse,collections,hashlib,json,math,resource,time
from pathlib import Path
import stage1_build as base
import annotate_stage4 as a
def fold(s):
    return a.canon(s).lower()
def metric(c):
    return {k:{'numerator':c.get(k,0),'denominator':c['total'],'value':round(c.get(k,0)/c['total'],6)} for k in ('aligned','lemma','upos','joint','joint_convention_alternatives','joint_conditional_on_alignment') if c['total']}
def score(c):
    s=metric(c)
    if c['aligned']:s['joint_conditional_on_alignment']={'numerator':c['joint'],'denominator':c['aligned'],'value':c['joint']/c['aligned']}
    return s
def main():
    p=argparse.ArgumentParser();p.add_argument('blind',type=Path);p.add_argument('out',type=Path);p.add_argument('--engine',choices=sorted(a.U4),required=True);p.add_argument('--models',type=Path,required=True);x=p.parse_args()
    d=[];gold={};srcs={}
    for i in range(1,5):
        inf=x.blind/f'pilot-{i}.json';gf=x.blind/f'gold-{i}.json'
        cases=json.loads(inf.read_text());ids={z['case'] for z in cases};cs=json.loads(gf.read_text())
        if {z['case'] for z in cs}!=ids:raise ValueError('incomplete unseen labels')
        gold.update({z['case']:z for z in cs});srcs[gf.name]=base.strong(gf)
        for j in cases:
            d.append(dict(id=j['case'],text=j['text'],words=base.wordcount(j['text']),sha256=base.HASH(j['text'].encode()),genre=j['genre'],source='calibration-only',license='not-exported'))
    a.init(x.engine,x.models);started=time.monotonic();c=collections.Counter();by=collections.defaultdict(collections.Counter);errors=collections.Counter()
    for r,doc in zip(a.generated(d),d,strict=True):
        tokens={(t[6],t[7]):t for ss in r['sentences'] for t in ss}
        gg=gold[r['id']];g=doc['genre'];by[g]['reviewed']+=1;c['reviewed']+=1
        for anno in gg['annotations']:
            j=(anno['a'],anno['b']);e=(fold(anno['lemma']),anno['upos']);variants={(fold(s),p) for s,p in anno.get('alt',[])}
            for q in (c,by[g]):q['total']+=1
            w=tokens.get(j)
            if w is None:
                errors['word_alignment_missed']+=1;continue
            pp=(fold(w[1]),w[2])
            for q in (c,by[g]):
                q['aligned']+=1;q['lemma']+=pp[0]==e[0];q['upos']+=pp[1]==e[1];q['joint']+=pp==e;q['joint_convention_alternatives']+=pp==e or pp in variants
            if pp!=e:errors['different_lemma']+=pp[0]!=e[0];errors['different_pos']+=pp[1]!=e[1]
    result={'engine':x.engine,'review_method':'separate independent model readers, not human, locked before these predictions; calibrated, not Stage7','verifiable_gold_hashes':srcs,'reviewed_contexts':c['reviewed'],'scores':score(c),'by_genre':{k:score(v) for k,v in by.items()},'predictions_never_exported':True,'errors':errors,'elapsed_seconds_inference':round(time.monotonic()-started,3),'max_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    base.put_json(x.out,result);print(json.dumps({'engine':x.engine,'scores':result['scores'],'time':result['elapsed_seconds_inference']}),flush=True)
if __name__=='__main__':main()
