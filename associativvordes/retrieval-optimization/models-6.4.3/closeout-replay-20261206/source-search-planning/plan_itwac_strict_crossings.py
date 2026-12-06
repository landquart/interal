"""Plan minimum useful certified context counts. No external query, writes only the plan."""
from __future__ import annotations
from collections import Counter
from decimal import Decimal, ROUND_CEILING, ROUND_DOWN
from pathlib import Path
import gzip
import json
import sys
from automatic_frequency import canon, digest, dbread, recalc

SOURCE='it/sorted.it.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
DEN=Decimal(1559249022)
PER_MILLION=Decimal(1000000)
QUANTUM=Decimal('.000001')

def report(replay):
    index=replay/'index.sqlite';rank=replay/'rank'
    receipt=json.loads((rank/'receipt.json').read_text())
    if receipt['inputs']['index']!=digest(index) or receipt['output_sha256']['model-audit.jsonl.gz']!=digest(rank/'model-audit.jsonl.gz'):
        raise ValueError('replay ranks not tied to exact source table')
    db=dbread(index)
    locks={i:json.loads(p)['lock'] for i,p in db.execute("select id,payload from ipm_source where language='it'")}
    profiles={i:(lo,hi,json.loads(p)) for i,lo,hi,p in db.execute("""
        select i.id,i.F_lower,i.F_upper,i.payload from ipm_lexeme i where i.language='it'""")}
    observations={w:(v,s) for w,v,s in db.execute("select word,observed_ipm,state from ipm_spelling where source_id=?",(SOURCE,))}
    lexemes={i for i,n in db.execute("select lower(word),count(*) from ipm_lexeme where language='it' group by lower(word)") if n==1}
    guard={i for i, in db.execute("select lexeme_id from owner_model_resolution where lexeme_id is not null")} if 'lexeme_id' in {x[1] for x in db.execute('pragma table_info(owner_model_resolution)')} else set()
    guard|={i for i, in db.execute("""
        select m.lexeme_id from membership m join residual r on r.id=m.id where r.protected=1
        union
        select m.lexeme_id from membership m join owner_model_resolution o on o.scope=m.id""")}
    drops=Counter(); tasks=[]
    with gzip.open(rank/'model-audit.jsonl.gz','rt') as stream:
      for model in map(json.loads,stream):
        if model['language']!='it' or model['admitted_finite_winner']:continue
        model_id=model['model']
        for le in model['documented_lexemes']:
            if le in guard or le not in profiles: drops['protected_or_no_profile']+=1; continue
            lo,hi,p=profiles[le];w=p['word']
            if w.lower() not in lexemes or p['conflicts'] or w in {'facsimile','settore','locazione'}:
                drops['same_spelling_or_explicit_guard']+=1;continue
            under,upper=p['IPM'][SOURCE]; observed,state=observations.get(w,(None,None))
            if observed is None or not observed or state not in ('spelling_aggregate_not_lexeme','normalization_or_alias_not_closed'):
                drops['no_approved_spelling_envelope']+=1;continue
            other=[profiles[x][1] if x in profiles else 100 for x in model['documented_lexemes'] if x!=le]
            residual=[q[1] for q in model['residual']]
            highest_admitted=max(other+residual,default=0)
            highest_observed=max([highest_admitted]+[q[1] for q in model['outside_open']]+[q[1] for q in model['outside_bounded']]+[q[-1] for q in model['prior_open']])
            if hi<=highest_admitted: drops['lexical_F_upper_not_strictly_over_admitted']+=1;continue
            raw_max=int((Decimal(str(observed))*DEN/PER_MILLION).to_integral_value(rounding=ROUND_CEILING))
            # The rounded spelling total is only an optimistic ceiling for planning.
            # A real count still needs original token/POS/context confirmation.
            def floor_f(n):
                raised=float((Decimal(n)*PER_MILLION/DEN).quantize(QUANTUM,rounding=ROUND_DOWN))
                if raised<=under:return lo
                if upper is not None and raised>upper: raised=upper
                obs=p['IPM']|{SOURCE:[raised,upper]}
                f,_=recalc(locks,obs)
                return max([f[0],lo]+[prev[0] for _,prev in p['legacy_F_constraints']])
            thresholds={}
            for name,target in (('admitted_pool',highest_admitted),('captured_rank_envelopes',highest_observed)):
                if not target<hi or not floor_f(raw_max)>target:continue
                a,b=0,raw_max
                while a<b:
                    m=(a+b)//2
                    if floor_f(m)>target:b=m
                    else:a=m+1
                assert floor_f(a)>target and (a==0 or floor_f(a-1)<=target)
                # Reject a computed threshold that would contradict an existing upper.
                # Even a preexisting sufficient bound requires a new typed positive context.
                a=max(1,a)
                if a>raw_max or floor_f(a)>hi:continue
                thresholds[name]={'maximum_rival_F':target,'minimum_context_count_for_strict_lower_F':a,'lower_F_at_minimum_count':floor_f(a)}
            if not thresholds: drops['this_source_alone_cannot_cross']+=1;continue
            tasks.append({'family':model['family'],'model':model_id,'lexeme':le,'word':w,
                          'F_current':[lo,hi],'normalization_attention':state=='normalization_or_alias_not_closed',
                          'highest_approved_spelling_context_count_optimistic':raw_max,'strict_crossing_targets':thresholds})
    tasks.sort(key=lambda t:(t['strict_crossing_targets'].get('admitted_pool',{}).get('minimum_context_count_for_strict_lower_F',1e15)/t['highest_approved_spelling_context_count_optimistic'],t['lexeme'],t['model']))
    return {'schema':'stage643-itwac-minimum-context-action-plan/1','index_sha256':receipt['inputs']['index'],
            'source':SOURCE,'normalization_denominator':int(DEN),'task_edges':len(tasks),
            'distinct_lexemes':len({t['lexeme'] for t in tasks}),'models':len({t['model'] for t in tasks}),
            'omissions':dict(sorted(drops.items())),'plan_only':True,'global_certifications':0,'tasks':tasks}

if __name__=='__main__':
    replay,out=map(Path,sys.argv[1:])
    doc=report(replay)
    out.write_bytes(gzip.compress((canon(doc)+"\n").encode(),mtime=0))
    print({k:v for k,v in doc.items() if k!='tasks'})
