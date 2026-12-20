#!/usr/bin/env python3
"""Same private, in-domain dev stress slices scored pairwise; neither set may overlap the Stage7 fold."""
import argparse,collections,resource,time,json
from pathlib import Path
import annotate_stage4 as a
import stage1_build as base
from audit_stage5 import key
def pair(t):return key(t[0]),t[1]
def main():
    q=argparse.ArgumentParser();q.add_argument('dev',type=Path);q.add_argument('out',type=Path);q.add_argument('--models',type=Path,required=True);q.add_argument('--engines',nargs='+',default=['stanza-fast','stanza-char']);x=q.parse_args()
    basecases={};gold={};refs={}
    for i in range(1,4):
        raw=x.dev/f'dev-{i}.json';ans=x.dev/f'dev-{i}-gold.json'
        refs[ans.name]=base.strong(ans)
        for z in json.loads(raw.read_text()):basecases[z['case']]=z
        for z in json.loads(ans.read_text()):gold[z['case']]=z
    if len(basecases)!=len(gold) or basecases.keys()!=gold.keys():raise ValueError('incomplete independent labels')
    docs=[dict(id=k,text=d['text'],words=base.wordcount(d['text']),sha256=base.HASH(d['text'].encode()),genre=d['genre'],source='dev-only',license='private-context') for k,d in sorted(basecases.items())]
    stats={};preds={}
    for k in x.engines:
        t=time.monotonic();a.init(k,x.models);passed=set();ck=collections.defaultdict(collections.Counter)
        predictions={}
        for d in a.generated(docs,batch_cap=6000):
            ident=d['id'];r=basecases[ident];cats=(r['stress'],'ALL')
            g=gold[ident]
            rr={(w[6],w[7]):[w[1],w[2]] for sent in d['sentences'] for w in sent}
            for w in g['annotations']:
                pos=(w['a'],w['b']);old=rr.get(pos);allowed={pair(z) for z in w.get('alt',[])}
                target=pair([w['lemma'],w['upos']]);prd=pair(old) if old else None;predictions[(ident,pos)]=(target,allowed,prd,cats[0])
                for c in cats:
                    track=ck[c];track['words']+=1;track['aligned']+=old is not None
                    track['lemma']+=bool(prd) and prd[0]==target[0];track['upos']+=bool(prd) and prd[1]==target[1]
                    track['joint_strict']+=prd==target;track['joint_tolerant']+=prd==target or prd in allowed
        preds[k]=predictions
        stats[k]={'stats':ck,'seconds_including_load':time.monotonic()-t,'max_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
        a.NLP=None
        import gc;gc.collect()
        print(base.dump({'done':k,'metrics':ck}),flush=True)
    paired={}
    for k in x.engines[1:]:
        cc=collections.defaultdict(collections.Counter)
        for ident,(target,allowed,p0,cat) in preds[x.engines[0]].items():
            p1=preds[k][ident][2]
            for group in (cat,'ALL'):
                c=cc[group];c['n']+=1;c['different']+=p0!=p1
                c['gain']+=p0!=target and p1==target;c['regression']+=p0==target and p1!=target
                c['different_neither_correct']+=p0!=p1 and p0!=target and p1!=target
        paired[k]=cc
    d={'locked_development_packet_sha256':base.strong(x.dev/'selection-lock.json'),'judges':'separate model reviewers not humans; no stage7 reads or hidden reranking','gold_packet_hashes':refs,'paired':paired,'test_reports':stats,'count_positions':len(gold),'unscorable_contexts':sum(not z['annotations'] for z in gold.values())}
    base.put_json(x.out,d)
if __name__=='__main__':main()

