"""Find strict one-source dominance opportunities on the verified outside frontier."""
import argparse
from collections import Counter,defaultdict
import gzip
import json
import math
from pathlib import Path
from automatic_frequency import recalc
from restore_stage643_locked_projection import canon,require,ro,sha

CEILINGS='11c64eb56d44ba238729d54afd960704805e2f20504e7e130fcefb536ca0885d'

def rows(path):
    with gzip.open(path,'rt') as f:return list(map(json.loads,f))

def limit(src,prior,missing,floor):
    # Search integer micro-IPM. Do not mark equality or vanishing numerical
    # slack as dominance. The result is a search target, never a proof itself.
    def f(n):
        obs=dict(prior)
        obs[missing]=[prior[missing][0],n/1_000_000]
        return recalc(src,obs)[0][1]
    lo=math.ceil(prior[missing][0]*1_000_000)
    if f(lo)>=floor-1e-10:return None
    hi=1_000_000_000_000
    if f(hi)<floor-1e-10:return None
    while lo+1<hi:
        m=(lo+hi)//2
        if f(m)<floor-1e-10:lo=m
        else:hi=m
    return lo,f(lo),f(hi)

def plan(current,ceiling):
    rdir=current/'rank'; receipt=json.loads((rdir/'receipt.json').read_text())
    require(sha(current/'index.sqlite')==receipt['inputs']['index']
        and sha(rdir/'model-audit.jsonl.gz')==receipt['output_sha256']['model-audit.jsonl.gz']
        and sha(ceiling)==receipt['inputs']['extended_ceilings']==CEILINGS,'mixed or unapproved current inputs')
    ranks={q['model']:q for q in rows(rdir/'model-audit.jsonl.gz')}
    db=ro(current/'index.sqlite')
    cfg=defaultdict(dict)
    for sid,language,body in db.execute('select id,language,payload from ipm_source'):
        cfg[language][sid]=json.loads(body)['lock']
    profiles={i:(lo,hi,json.loads(p)['typed_frequency']) for i,lo,hi,p in db.execute('select id,F_lower,F_upper,payload from ipm_lexeme')}
    exact_sources=defaultdict(list);counts=Counter()
    for q in rows(ceiling):
        counts['reviewed_original_outside_edges']+=1
        model=ranks[q['model']]
        current_upper=dict(model['outside_open']).get(q['key'])
        chosen=model['admitted_finite_winner']
        if current_upper is None or chosen is None:continue
        counts['currently_open_with_admitted_pool_incumbent']+=1
        lo,_,typed=profiles[chosen]
        require(typed and lo>0 and current_upper+1e-10>=lo,'not a still-open outside edge')
        v=q['recomputed_source_bounds']; src=cfg[q['language']]
        original=recalc(src,v)[0][1]
        require(math.isclose(min(q['before_upper_F'],original),q['after_upper_F'],rel_tol=1e-13)
                and current_upper <= q['after_upper_F']+1e-10,'old conditional source ceiling no longer reconciles')
        missing=[s for s,z in v.items() if z[1] is None]
        if len(missing)!=1:continue
        counts['exactly_one_source_upper_missing']+=1
        s,=missing
        ans=limit(src,v,s,lo)
        if ans is None:
            counts['not_proven_by_one_source_even_under_best_lower_endpoint']+=1
            continue
        cap,F_limit,F_next=ans
        key=(q['language'],s,q['word'],q['POS'])
        exact_sources[key].append(dict(model=q['model'],outside_key=q['key'],incumbent=chosen,
            incumbent_F_lower=lo,current_open_F_upper=current_upper,
            sufficient_max_IPM_micro=cap,F_upper_at_limit=F_limit,F_upper_one_micro_higher=F_next))
    result=[]
    for (language,s,word,pos),edges in exact_sources.items():
        edges.sort(key=lambda t:(t['sufficient_max_IPM_micro'],t['model']))
        result.append(dict(language=language,source=s,word=word,POS=pos,required_exact_source_hash=cfg[language][s]['sha256'],
            conservative_max_IPM_micro_for_all=edges[0]['sufficient_max_IPM_micro'],edges=edges))
    result.sort(key=lambda q:(-len(q['edges']),q['language'],q['source'],q['word'],q['POS']))
    counts['strict_conditional_edges']=sum(len(q['edges']) for q in result)
    counts['unique_exact_source_head_requests']=len(result)
    counts['shared_queries_avoided']=counts['strict_conditional_edges']-len(result)
    return dict(schema='stage643-one-missing-outside-source-thresholds/1',index_sha256=receipt['inputs']['index'],
        rank_receipt_sha256=sha(rdir/'receipt.json'),original_ceiling_packet_sha256=sha(ceiling),
        counts=dict(counts),status='recorded_thresholds_not_new_frequency_evidence',requests=result,
        new_dominance_proofs=0,catalogue_or_membership_mutations=0,stage_completed=False)

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    for n in ('checkpoint','ceiling','out'):a.add_argument('--'+n,type=Path,required=True)
    opt=a.parse_args()
    result=plan(opt.checkpoint,opt.ceiling)
    opt.out.write_bytes(gzip.compress((canon(result)+'\n').encode(),mtime=0))
    print(canon(result['counts']))
