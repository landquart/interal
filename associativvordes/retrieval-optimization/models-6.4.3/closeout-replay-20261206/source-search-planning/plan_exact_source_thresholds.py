"""Plan minimum additional source-IPM evidence for strict model dominance; performs no claims."""
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_FLOOR
import gzip, json, sys
from pathlib import Path
from automatic_frequency import canon, digest, dbread, recalc
SCALE=Decimal(1000000)
KNOWN_STATES={'spelling_aggregate_not_lexeme','normalization_or_alias_not_closed'}
# Case-specific source ambiguity already diagnosed. This list is a search-priority
# hold, not an exclusion of any active index member or a statement of irrelevance.
LANE_HOLDS={
    'ru':{'проспект'},
    'en':{'motion','mental','nation'},
    'it':{'facsimile','settore','locazione','reflusso','mercenario'},
}

def compile_plan(replay):
    rdir=replay/'rank';ix=replay/'index.sqlite'
    rank=json.loads((rdir/'receipt.json').read_text())
    if rank['inputs']['index']!=digest(ix) or rank['output_sha256']['model-audit.jsonl.gz']!=digest(rdir/'model-audit.jsonl.gz'):
        raise ValueError('mixed catalogue/score snapshots')
    db=dbread(ix)
    by_lang=defaultdict(dict)
    for i,lang,raw in db.execute('select id,language,payload from ipm_source'):
        by_lang[lang][i]=json.loads(raw)['lock']
    spell=defaultdict(dict)
    for src,w,x,state in db.execute('select source_id,word,observed_ipm,state from ipm_spelling'):
        if state in KNOWN_STATES and x and x>0:spell[(src,w)]=(x,state)
    profiles={i:(lo,hi,json.loads(p)) for i,lo,hi,p in db.execute('select id,F_lower,F_upper,payload from ipm_lexeme')}
    unique={(lang,w) for lang,w,n in db.execute('select language,lower(word),count(*) from ipm_lexeme group by language,lower(word)') if n==1}
    protected={i for i, in db.execute("""
        select m.lexeme_id from membership m join residual r on r.id=m.id where r.protected=1
        union
        select m.lexeme_id from membership m join owner_model_resolution o on o.scope=m.id""")}
    task_rows=[]; counters=Counter()
    for model in map(json.loads,gzip.open(rdir/'model-audit.jsonl.gz','rt')):
        if model['captured_finite_winner']:continue
        family,lang,mid=(model[k] for k in ('family','language','model'))
        srcs=by_lang[lang]
        for lex in model['documented_lexemes']:
            if model['admitted_finite_winner'] and model['admitted_finite_winner']!=lex:continue
            if lex not in profiles or lex in protected:continue
            lo,hi,p=profiles[lex]
            if p['word'].lower() in LANE_HOLDS.get(lang,()) or p['conflicts'] or (lang,p['word'].lower()) not in unique:
                counters['identity_or_legacy_rate_hold']+=1;continue
            admitted=max([profiles.get(i,(0,100,None))[1] for i in model['documented_lexemes'] if i!=lex]+[x[1] for x in model['residual']],default=0)
            captured=max([admitted]+[x[1] for x in model['outside_open']+model['outside_bounded']]+[x[-1] for x in model['prior_open']])
            goals={'admitted':admitted,'captured_observed_envelopes':captured} if not model['admitted_finite_winner'] else {'captured_observed_envelopes':captured}
            goals={g:f for g,f in goals.items() if f<hi}
            if not goals:
                counters['F_upper_cannot_win_with_any_proof']+=1;continue
            for src,(l0,h0) in p['IPM'].items():
                observed,state=spell.get((src,p['word']),(None,None))
                if not observed:continue
                safe_ceiling=min(observed,h0) if h0 is not None else observed
                start=int((Decimal(str(l0))*SCALE).to_integral_value(rounding=ROUND_FLOOR))+1
                end=int((Decimal(str(safe_ceiling))*SCALE).to_integral_value(rounding=ROUND_FLOOR))
                if start>end: continue
                floor_cache={}
                def lower(n):
                    if n not in floor_cache:
                        v=float(Decimal(n)/SCALE)
                        f,_=recalc(srcs,p['IPM']|{src:[v,h0]})
                        floor_cache[n]=max([lo,f[0]]+[z[0] for _,z in p['legacy_F_constraints']])
                    return floor_cache[n]
                cert={}
                for goal,other in goals.items():
                    if lower(end)<=other:continue
                    a,b=start,end
                    while a<b:
                        m=(a+b)//2
                        if lower(m)>other:b=m
                        else:a=m+1
                    if lower(a)>hi:continue
                    assert lower(a)>other and (a==start or lower(a-1)<=other)
                    cert[goal]={'competing_upper_F':other,'minimum_source_IPM_lower':float(Decimal(a)/SCALE),'nominal_F_lower':lower(a)}
                if cert:
                    task_rows.append({'family':family,'language':lang,'model':mid,'lexeme':lex,'word':p['word'],
                      'source':src,'current_ipm':[l0,h0],'spelling_ceiling_is_optimistic_only':safe_ceiling,
                      'state':state,'requirements':cert})
    def key(r):
        goals=r['requirements']; ratio=min(o['minimum_source_IPM_lower']/r['spelling_ceiling_is_optimistic_only'] for o in goals.values())
        return (r['language'],ratio,r['lexeme'],r['model'],r['source'])
    task_rows.sort(key=key)
    counts={}
    for lang in sorted(by_lang):
        sub=[x for x in task_rows if x['language']==lang]
        counts[lang]={'source_actions':len(sub),'models':len({r['model'] for r in sub}),'lexemes':len({r['lexeme'] for r in sub}),
                      'admitted_potential_models':len({r['model'] for r in sub if 'admitted' in r['requirements']})}
    return {'schema':'stage643-exact-source-threshold-worklist/1','index_sha256':rank['inputs']['index'],'counts':counts,
            'omissions':dict(sorted(counters.items())),'plan_only':True,'can_change_index_or_issue_certificates':False,'actions':task_rows}

if __name__=='__main__':
    replay,out=map(Path,sys.argv[1:])
    report=compile_plan(replay)
    out.write_bytes(gzip.compress((canon(report)+"\n").encode(),mtime=0))
    print(report['counts'])
