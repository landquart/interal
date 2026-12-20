#!/usr/bin/env python3
"""Measure interval/rank sensitivity to leaving each actual corpus genre out."""
import argparse,collections,csv,json,math
from pathlib import Path
import zstandard as zstd
import stage1_build as base

def order(counts):
    res={};pos=collections.defaultdict(set)
    for (lemma,upos),n in counts.items():
        if n>res.get(lemma,0):res[lemma]=n;pos[lemma]={upos}
        elif n and n==res.get(lemma):pos[lemma].add(upos)
    ranks=sorted(res,key=lambda l:(-res[l],l))
    return res,pos,ranks

def main():
    a=argparse.ArgumentParser();a.add_argument('stage6',type=Path);a.add_argument('out',type=Path);q=a.parse_args();d=q.stage6
    m=json.loads((d/'stage6-receipt.json').read_text());den=m['denominator'];sub=json.loads((d/'subcorpus-statistics.json').read_text())
    total={};by=collections.defaultdict(dict)
    with (d/'accepted-lemma-pos.tsv').open() as f:
        for x in csv.DictReader(f,delimiter='\t'):total[x['lemma'],x['upos']]=int(x['count'])
    with zstd.open(d/'profiles-by-genre-source.tsv.zst','rt',encoding='utf-8') as f:
        for x in csv.DictReader(f,delimiter='\t'):
            if x['scope']!='genre':continue
            val=int(x['count']);key=x['lemma'],x['upos'];d0=int(x['D'])
            if d0!=sub['denominators']['genre'][x['subcorpus']] or val>total[key]:raise ValueError('Genre arithmetic drift')
            by[x['subcorpus']][key]=val
    summed=collections.Counter()
    for v in by.values():summed.update(v)
    if dict(summed)!=total or sum(sub['denominators']['genre'].values())!=den:raise ValueError('Genre sums do not match combined corpus')
    pre,pos0,original=order(total);kthrs=(100,1000,5000);w={}
    for g,data in sorted(by.items()):
        n1=den-sub['denominators']['genre'][g];after={p:n-data.get(p,0) for p,n in total.items() if n>data.get(p,0)}
        post,pos,rank=order(after)
        diffs={k0:abs(pre[k0]*1e6/den-post.get(k0,0)*1e6/n1) for k0 in original}
        it=[]
        for k in kthrs:
            l=set(original[:k]);r=set(rank[:k]);z=l&r;u=l|r
            it.append({'top':k,'common':len(z),'jaccard':round(len(z)/len(u),6),
                       'mean_abs_IPM_shift_on_baseline_top':round(math.fsum(diffs[i] for i in l)/len(l),6),
                       'lost_headwords_on_baseline_top':sum(i not in post for i in l),
                       'dominant_POS_tie_set_changed_on_baseline_top':sum(pos.get(i,set())!=pos0[i] for i in l)})
        w[g]={'removed_denominator':den-n1,'retained_denominator':n1,'remaining_eligible_headwords':len(post),'top_k':it}
    report={'source_stage6_receipt_sha256':base.strong(d/'stage6-receipt.json'),'source_corpus_denominator':den,'sensitivity_method':'Remove exactly one original genre; re-evaluate dominant observed UPOS and IPM with the corresponding retained denominator. No change to release counts or approved weights.',
       'removed_one_genre_results':w,'document_fold_stability':m['fold_stability'],'all_eight_genres_checked':len(w)==8}
    base.put_json(q.out,report);print(base.dump({'genres_checked':len(w),'release_denominator':den}),flush=True)
if __name__=='__main__':main()

