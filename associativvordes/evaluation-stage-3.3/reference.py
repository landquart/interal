#!/usr/bin/env python3
"""Independent reference calculations for stage 3.3 specification.

Only pure metric/oracle kernels; stage 3.4 will connect the actual index.
No production imports, no automatically generated linguistic labels.
"""
from collections import Counter, defaultdict
from decimal import Decimal, localcontext
from itertools import product
from math import comb, fsum, isfinite, sqrt, ulp, ceil
from random import Random
from statistics import mean, variance
from typing import Optional

KNOWN = {'confirmed', 'rejected'}
UNKNOWN = {'insufficient_evidence','conflicting_information','not_reviewed','unassessed','partial'}
PRED = {'confirmed','rejected','unresolved','not_emitted','technical_failure','not_reviewed','conflicting_information'}
WEIGHTS = {'subtitles':Decimal('.30'),'normative':Decimal('.30'),'web':Decimal('.30'),'mixed':Decimal('.10')}

def div(n,d):
    if n < 0 or d < 0: raise ValueError('negative count')
    return n/d if d else None

def binary(tp,fp,fn,tn):
    if any(not isinstance(x,int) or x<0 for x in (tp,fp,fn,tn)):raise ValueError('nonnegative integers required')
    p,r,s = div(tp,tp+fp),div(tp,tp+fn),div(tn,tn+fp)
    return {'TP':tp,'FP':fp,'FN':fn,'TN':tn,'precision':p,'recall':r,
            'F1':div(2*tp,2*tp+fp+fn),'jaccard':div(tp,tp+fp+fn),
            'specificity':s,'FPR':div(fp,tn+fp),
            'balanced_accuracy':(r+s)/2 if r is not None and s is not None else None}

def finite_bounds(tp,fp,fn,tn,u_plus,u_minus):
    """Sharp marginal bounds over all binary completions of a fixed finite frame.
    Unknowns outside the frame are NOT included. Not statistical confidence intervals.
    Denominator-undefined completions are reported; bounds on defined completions only.
    """
    if any(not isinstance(x,int) or x<0 for x in (tp,fp,fn,tn,u_plus,u_minus)):raise ValueError('bad counts')
    completions=[binary(tp+x,fp+u_plus-x,fn+y,tn+u_minus-y)
                 for x,y in product({0,u_plus},{0,u_minus})]
    result={}
    for k in ('precision','recall','F1','jaccard','specificity','FPR','balanced_accuracy'):
        v=[x[k] for x in completions if x[k] is not None]
        # All listed metrics except balanced_accuracy are coordinate-monotone
        # on nonempty denominators. Balanced accuracy can require interior values
        # when both known classes are empty, hence do not assert sharp corners.
        if k=='balanced_accuracy': continue
        result[k]={'lower':min(v) if v else None,'upper':max(v) if v else None,
                   'undefined_possible':len(v)<len(completions)}
    return result

def membership(rows, *, frame_closed=False):
    """One independently aligned family+sense membership proposition per row.
    Inclusion TN means non-inclusion only, not a substantive explicit rejection.
    Unknown rows do not enter the known matrix. Unemitted known positives are FN.
    A technical failure is a non-inclusion for end-to-end availability, but flagged.
    """
    ids=set();c=Counter();dec=Counter()
    for row in rows:
        k=row['id'];y=row['label'];p=row['prediction']
        if k in ids:raise ValueError('duplicate scoped proposition: '+k)
        if y not in KNOWN|UNKNOWN or p not in PRED:raise ValueError('invalid label')
        ids.add(k);dec[y,p]+=1
        if p=='technical_failure':c['technical_failure']+=1
        if y=='confirmed':c['tp' if p=='confirmed' else 'fn']+=1
        elif y=='rejected':c['fp' if p=='confirmed' else 'tn']+=1
        else:c['u_plus' if p=='confirmed' else 'u_minus']+=1
        if y in KNOWN:
            if p=='rejected':c['explicit_correct_reject' if y=='rejected' else 'explicit_wrong_reject']+=1
            elif p!='confirmed':c['abstain_known']+=1
    n=len(ids);known=sum(c[k] for k in ('tp','fp','fn','tn'));predpos=c['tp']+c['fp']+c['u_plus']
    result={'known_inclusion':binary(*(c[k] for k in ('tp','fp','fn','tn'))),
            'frame_size':n,'known_label_count':known,'known_label_coverage':div(known,n),
            'confirmed_output_count':predpos,'unjudged_confirmed':c['u_plus'],'unjudged_nonconfirmed':c['u_minus'],
            'prediction_judgment_coverage':div(c['tp']+c['fp'],predpos),
            'explicit_reject_TN':c['explicit_correct_reject'],'explicit_wrong_reject':c['explicit_wrong_reject'],
            'explicit_negative_rejection_rate':div(c['explicit_correct_reject'],c['tn']+c['fp']),
            'abstain_known':c['abstain_known'],'decisive_coverage_known':div(known-c['abstain_known'],known),
            'technical_failures':c['technical_failure'],'decision_table':[{'label':k[0],'prediction':k[1],'count':v} for k,v in sorted(dec.items())],
            'finite_frame_bounds':finite_bounds(*(c[k] for k in ('tp','fp','fn','tn','u_plus','u_minus'))) if frame_closed else None,
            'absolute_open_recall':None}
    return result

def set_scores(reference, predicted, *, adjudicated_closed=False):
    """Closed set comparison only. For partial frames use membership()."""
    if not adjudicated_closed:raise ValueError('set difference is not proven error in open space')
    g,s=set(reference),set(predicted)
    return binary(len(g&s),len(s-g),len(g-s),0)|{'specificity':None,'FPR':None,'balanced_accuracy':None,'TN':None}

def alternative_analysis(predicted, alternatives, *, exhaustive=False):
    if not alternatives:return {'status':'unassessed','exact':None,'partial':None}
    if predicted is None:return {'status':'missing','exact':False,'partial':None}
    p=set(predicted)
    ranked=[]
    for a in alternatives:
        g=set(a['atoms'])
        score=set_scores(g,p,adjudicated_closed=True)
        if g==p:return {'status':'exact','exact':True,'reference_id':a['id'],'partial':score}
        ranked.append((score['jaccard'] if score['jaccard'] is not None else -1,a['id'],score))
    ranked.sort(key=lambda t:(-t[0],t[1]))
    _,aid,score=ranked[0]
    return {'status':('different_from_exhaustive_reference' if exhaustive else 'unassessed_alternative'),
            'exact':False if exhaustive else None,'reference_id':aid,'partial':score}

def candidate_channels(known,channels):
    g=set(known);c={k:set(v) for k,v in channels.items()};u=set().union(*c.values()) if c else set()
    out={}
    for k,v in sorted(c.items()):
        rest=set().union(*(s for j,s in c.items() if j!=k))
        out[k]={'retrieved_known':len(g&v),'recall':div(len(g&v),len(g)),
                'unique_known':len(g&(v-rest)),'unique_recall':div(len(g&(v-rest)),len(g)),
                'candidate_count':len(v)}
    return {'channels':out,'union_recall':div(len(g&u),len(g)),'union_candidates':len(u),'missing_known':sorted(g-u),'known_count':len(g)}

def numeric_errors(pairs):
    errors=[];rels=[];zero_mismatch=0;missing=0;n=0
    for reference,predicted in pairs:
        n+=1
        if reference is None or predicted is None:missing+=1;continue
        if not isfinite(reference) or not isfinite(predicted):raise ValueError('invalid numeric value')
        e=predicted-reference;errors.append(e)
        if reference!=0:rels.append(abs(e)/abs(reference))
        elif e!=0:zero_mismatch+=1
    k=len(errors)
    return {'n':n,'comparable':k,'missing':missing,'coverage':div(k,n),'MAE':fsum(map(abs,errors))/k if k else None,
            'RMSE':sqrt(fsum(x*x for x in errors)/k) if k else None,'bias':fsum(errors)/k if k else None,
            'max_abs':max(map(abs,errors),default=None),'mean_absolute_relative_error':mean(rels) if rels else None,
            'relative_denominator':len(rels),'zero_mismatch':zero_mismatch}

def interval_comparison(reference,predicted):
    if reference is None or predicted is None:return {'status':'unavailable'}
    a,b=reference;c,d=predicted
    if None in (a,b,c,d):return {'status':'unbounded_or_unknown'}
    if a>b or c>d or not all(isfinite(x) for x in (a,b,c,d)):raise ValueError('invalid interval')
    return {'status':'comparable','covers_reference':c<=a and d>=b,'disjoint':d<a or c>b,'width':d-c,
            'lower_error':c-a,'upper_error':d-b,'excess_width':max(0,a-c)+max(0,d-b),
            'undercoverage_width':max(0,c-a)+max(0,b-d)}

def dec(x):
    d=Decimal(str(x))
    if not d.is_finite():raise ValueError('nonfinite')
    return d

def interval(a,b,*,maximum=None):
    a=dec(a);b=None if b is None else dec(b)
    if a<0 or (b is not None and b<a) or (maximum is not None and (a>maximum or b is None or b>maximum)):
        raise ValueError('invalid bounds')
    return a,b

def ipm_observation(state,lo=None,hi=None):
    """Status is part of the oracle, not inferred from missing key alone."""
    if state=='present':
        if lo is None or hi is None or dec(lo)!=dec(hi):raise ValueError('exact present requires point IPM')
        return interval(lo,hi)
    if state=='complete_absent':
        if lo not in (0,'0',None) or hi not in (0,'0',None):raise ValueError('full zero conflict')
        return Decimal(0),Decimal(0)
    if state=='truncated':
        if lo not in (0,'0',None):raise ValueError('truncated absence lower bound')
        return interval(0,hi)
    if state in ('unavailable','ambiguous'):
        # If independent bounds exist, preserve them; otherwise no finite IPM upper.
        return interval(0 if lo is None else lo,hi)
    raise ValueError('invalid frequency status')

def f_score(ipm):
    if ipm is None:raise ValueError('unknown IPM has no point F')
    x=dec(ipm)
    if x<0:raise ValueError('negative IPM')
    with localcontext() as ctx:
        ctx.prec=60
        return min(Decimal(100),Decimal(100)*(1+x).ln()/Decimal(301).ln())

def mean_bounds(xs):
    if not xs:raise ValueError('configured category lacks source entries')
    with localcontext() as ctx:
        ctx.prec=60
        return (sum(x[0] for x in xs)/len(xs),None if any(x[1] is None for x in xs) else sum(x[1] for x in xs)/len(xs))

def frequency(source_categories,observations):
    """Exact set of configured sources for a language. Missing source explicitly
    supplies unavailable bounds. Renormalization uses structural category absence."""
    if not source_categories or set(source_categories)!=set(observations):raise ValueError('source-lock mismatch')
    cats=defaultdict(list)
    for s,k in source_categories.items():
        if k not in WEIGHTS:raise ValueError('unapproved category')
        obs=observations[s];cats[k].append(ipm_observation(**obs))
    with localcontext() as ctx:
        ctx.prec=60
        w=sum(WEIGHTS[k] for k in cats)
        ms={k:mean_bounds(v) for k,v in sorted(cats.items())}
        fs={k:(f_score(lo),Decimal(100) if hi is None else f_score(hi)) for k,(lo,hi) in ms.items()}
        final=tuple(sum(WEIGHTS[k]*v[i] for k,v in fs.items())/w for i in (0,1))
        raw=(sum(WEIGHTS[k]*v[0] for k,v in ms.items())/w,
             None if any(v[1] is None for v in ms.values()) else sum(WEIGHTS[k]*v[1] for k,v in ms.items())/w)
        return {'category_mean_IPM':ms,'category_F':fs,'F':final,'weighted_IPM':raw,'weights':{k:WEIGHTS[k]/w for k in ms}}

def affix_frequency(source_categories, selected):
    """Each member is a distinct confirmed lemma in a distinct canonical model.
    The eligibility/function/model proof is supplied upstream; this is arithmetic."""
    if not selected or len(selected)>5:raise ValueError('affix calculation sample size')
    if len({r['lemma_id'] for r in selected})!=len(selected) or len({r['model_id'] for r in selected})!=len(selected):raise ValueError('duplicate affix lemma/model')
    if any(r['membership']!='confirmed' or r['correspondence']!='admissible' for r in selected):raise ValueError('ineligible affix derivative')
    with localcontext() as ctx:
        ctx.prec=60
        sums={}
        for s in source_categories:
            xs=[]
            for r in selected:
                if set(r['observations'])!=set(source_categories):raise ValueError('source-lock mismatch')
                xs.append(ipm_observation(**r['observations'][s]))
            lo=sum(x[0] for x in xs);hi=None if any(x[1] is None for x in xs) else sum(x[1] for x in xs)
            sums[s]={'state':'present' if hi is not None and lo==hi else 'ambiguous','lo':lo,'hi':hi}
        return frequency(source_categories,sums)

def association(primary,checking=None):
    """Valid 0..100 integer Di (no arithmetic Pr/Sh effect).
    Missing checking response never becomes an exact zero or a final result."""
    if primary is None:return {'A':None,'bounds':(Decimal(0),Decimal(100)),'preliminary':True}
    def d(x):
        if isinstance(x,bool) or not isinstance(x,int) or not 0<=x<=100:raise ValueError('invalid Di')
        return Decimal(x)
    a=d(primary)
    return {'A':a,'bounds':(Decimal(0),Decimal(100)) if checking is None else tuple(sorted((a,d(checking)))),'preliminary':checking is None}

def p_bounds(F,A):
    f=interval(*F,maximum=Decimal(100));a=interval(*A,maximum=Decimal(100))
    with localcontext() as ctx:
        ctx.prec=60
        return f[0]*a[0]/100,f[1]*a[1]/100

def approx_limit(length):
    if length<0:raise ValueError('bad length')
    if length<4:return None
    if length<=5:return 1
    if length<=8:return 2
    return max(2,length//4)

def levenshtein(a,b):
    v=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        nv=[i]
        for j,y in enumerate(b,1):nv.append(min(nv[-1]+1,v[j]+1,v[j-1]+(x!=y)))
        v=nv
    return v[-1]

def possible_representatives(members,*,complete):
    """Conservative possible highest-F winners under marginal intervals.
    Correlated constraints may narrow this set; no final winner if pool incomplete."""
    if len({x['id'] for x in members})!=len(members):raise ValueError('duplicate member')
    a={r['id']:interval(*r['F'],maximum=Decimal(100)) for r in members if r['membership']=='confirmed'}
    if not a:return {'possible':[],'certified':False,'status':'no_confirmed_eligible'}
    possible=sorted(k for k,(lo,hi) in a.items() if hi>=max(v[0] for v in a.values()))
    pool_certified=complete and all(r['membership'] in ('confirmed','rejected') for r in members)
    certified=pool_certified and len(possible)==1
    status=('pool_incomplete' if not pool_certified else 'unique' if certified else 'exact_tie' if all(a[k][0]==a[k][1] for k in possible) else 'interval_unresolved')
    return {'possible':possible,'certified':certified,'status':status}

def can_stop(*,remaining_complete,remaining_upper_F,retained_lower_P,exhausted=False):
    if exhausted:return bool(remaining_complete and not remaining_upper_F)
    if not remaining_complete or len(retained_lower_P)!=5 or not remaining_upper_F:return False
    if any(x is None for x in remaining_upper_F+retained_lower_P):return False
    r=[dec(x) for x in remaining_upper_F];p=[dec(x) for x in retained_lower_P]
    if any(not 0<=x<=100 for x in r+p):raise ValueError('invalid bound')
    return max(r)<min(p)

def choose_support(point_candidates):
    if not point_candidates:return None
    # Caller supplies a predeclared language-specific alphabetical order key;
    # no reliance on Unicode raw sort for language collation.
    def key(r):
        f,a=dec(r['F']),dec(r['A'])
        p=p_bounds((f,f),(a,a))[0]
        if r['membership']!='confirmed':raise ValueError('unconfirmed support')
        return (-p,-a,-f,r['alphabetical_key'])
    if len({r['model_id'] for r in point_candidates})!=len(point_candidates):raise ValueError('duplicate model')
    if len(point_candidates)>5:raise ValueError('too many models')
    r=min(point_candidates,key=key)
    return {'id':r['id'],'P':p_bounds((r['F'],r['F']),(r['A'],r['A']))[0],'A':dec(r['A'])}

def aggregate_support(speakers, support, *, complete=True):
    """One joint feasible scenario, not independent interval endpoints.
    R represented by validated positive F and A (or explicit route-specific input).
    Enumerate joint scenarios or safe outer bounds upstream; never impute unknown R."""
    if not complete:return {'FA':None,'Abar':None,'C':None,'status':'unknown_scenario'}
    if set(support)-set(speakers) or any(dec(x)<=0 for x in speakers.values()):raise ValueError('speaker lock')
    with localcontext() as ctx:
        ctx.prec=60
        den=sum(dec(speakers[l]) for l in support)
        total=sum(dec(v) for v in speakers.values())
        if not total:raise ValueError('empty speaker vector')
        if not den:return {'FA':None,'Abar':None,'C':Decimal(0),'status':'empty_R'}
        for l,v in support.items():
            if not (0<dec(v['P'])<=dec(v['A'])<=100):raise ValueError('invalid represented support')
        return {'FA':sum(dec(speakers[l])*dec(v['P']) for l,v in support.items())/den,
                'Abar':sum(dec(speakers[l])*dec(v['A']) for l,v in support.items())/den,
                'C':den/total,'status':'scenario'}

def machine_close(actual,reference,*,operations=64):
    """Binary64 comparison for stable algorithms; raw decimal IPM exact.
    Tolerance never used to change normative threshold decisions."""
    a=float(actual);b=float(reference)
    if not isfinite(a) or not isfinite(b):return False
    # machine rounding envelope on result scale, not a linguistic tolerance.
    # Default 64 units of roundoff at max(1,|reference|); larger operation budget
    # needs independent forward-error justification; no tolerance fitting.
    return abs(a-b)<=operations*ulp(max(1.,abs(b)))

def wilson(success,n,z=1.959963984540054):
    if not isinstance(n,int) or not isinstance(success,int) or n<0 or not 0<=success<=n:raise ValueError('bad count')
    if n==0:return None
    p=success/n;d=1+z*z/n
    center=(p+z*z/(2*n))/d
    half=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return max(0,center-half),min(1,center+half)

def exact_sign_test(differences):
    ds=list(differences)
    if any(not isfinite(d) for d in ds):raise ValueError('nonfinite pair')
    n=sum(d!=0 for d in ds);w=sum(d>0 for d in ds)
    return {'wins':w,'losses':n-w,'ties':len(ds)-n,'nonzero_groups':n,
            'p_two_sided':min(1.,2*sum(comb(n,k) for k in range(min(w,n-w)+1))/2**n) if n else None}

def paired_group_bootstrap(differences,*,replicates=10000,seed='interal-stage-3.3-eval-v1',design_eligible=False):
    """Equal-group mean of paired differences. Not an iid lexical bootstrap.
    Only appropriate if whole groups are representative independent draws.
    General micro-ratio bootstrap must recompute ratios on resampled group totals."""
    ds=[differences[k] for k in sorted(differences)]
    if not ds or any(not isfinite(x) for x in ds) or replicates<2:raise ValueError('bad bootstrap input')
    res={'mean_delta':mean(ds),'groups':len(ds),'CI':None,'reason':None}
    if not design_eligible or len(ds)<2 or len(set(ds))<2:
        res['reason']='no design-supported nondegenerate interval';return res
    r=Random(seed);n=len(ds)
    a=sorted(fsum(r.choice(ds) for _ in ds)/n for _ in range(replicates))
    res['CI']=(a[max(0,ceil(.025*replicates)-1)],a[min(replicates-1,ceil(.975*replicates)-1)])
    return res

def holm(pvalues,alpha=.05):
    if any(not isfinite(p) or not 0<=p<=1 for p in pvalues.values()):raise ValueError('bad p')
    ordered=sorted(pvalues.items(),key=lambda x:(x[1],x[0]));m=len(ordered);prev=0;out={}
    for i,(k,p) in enumerate(ordered):
        prev=max(prev,min(1,(m-i)*p))
        out[k]={'adjusted_p':prev,'reject':prev<=alpha}
    return out

def stratified_ht(strata):
    """Finite-population stratified SRSWOR total and design variance.
    Input contains ALL sampled units, with None for unresolved outcome.
    Endpoint estimators for unknown outcomes are not exact finite-population
    bounds on unsampled units; they require sampling uncertainty separately.
    No inference if sample design does not support SRSWOR."""
    totals=[0.,0.];var=[0.,0.];var_ok=True;Ntot=0;unknown=0
    for h,v in sorted(strata.items()):
        N=v['N'];ys=v['outcomes'];n=len(ys)
        if not isinstance(N,int) or not 0<n<=N or v.get('design')!='SRSWOR':raise ValueError('unsupported design')
        if any(y not in (0,1,None) for y in ys):raise ValueError('nonbinary sample')
        Ntot+=N;unknown+=ys.count(None)
        for side in (0,1):
            z=[side if y is None else y for y in ys]
            totals[side]+=N*mean(z)
            if n==N:continue
            if n<2 or len(set(z))<2:var_ok=False;continue
            var[side]+=N*N*(1-n/N)*variance(z)/n
    if not Ntot:raise ValueError('empty frame')
    return {'N':Ntot,'unknown_sample_units':unknown,'HT_total_endpoints':totals,
            'HT_proportion_endpoints':[v/Ntot for v in totals],
            'design_variance_endpoints':var if var_ok else None,
            'point_estimate':totals[0]/Ntot if unknown==0 else None,
            'note':'endpoint estimates; confidence bounds require valid design variance or exact finite-population interval; nonresponse not imputed as negative'}

def zero_failure_min_n(success_floor,alpha=.05):
    """Independent Bernoulli, one-sided exact bound if no failures.
    Not a sample size for clustered lexeme observations."""
    if not 0<success_floor<1 or not 0<alpha<1:raise ValueError('invalid planning input')
    from math import log
    return ceil(log(alpha)/log(success_floor))


def macro_scores(per_unit, keys=('precision','recall','F1','jaccard')):
    """Equal-unit macro. Undefined units counted, not assigned zero or silently
    omitted from the report. Compare only common eligible paired units."""
    result={}
    for k in keys:
        v=[x[k] for x in per_unit.values() if x.get(k) is not None]
        result[k]={'value':mean(v) if v else None,'defined_units':len(v),
                   'undefined_units':len(per_unit)-len(v),'total_units':len(per_unit),
                   'worst_defined':min(v) if v else None}
    return result

def pair_decisions(rows):
    """Explicit same/different pairs; unknown pairs never used as negatives.
    Use separate namespaces for identity, sense, head and first derivation model."""
    mapped=[]
    seen=set()
    for r in rows:
        a,b=sorted((r['left'],r['right']))
        k=(r['scope'],a,b)
        if a==b or k in seen:raise ValueError('invalid duplicate or self pair')
        seen.add(k)
        mp={'same':'confirmed','different':'rejected','unknown':'not_reviewed'}
        pp={'same':'confirmed','different':'rejected','unknown':'unresolved','missing':'not_emitted'}
        mapped.append({'id':repr(k),'label':mp[r['reference']],'prediction':pp[r['prediction']]})
    out=membership(mapped)
    out['known_false_merges']=out['known_inclusion']['FP']
    # Unresolved/missing same pairs are misses, not proved affirmative splits.
    out['known_explicit_false_splits']=out['explicit_wrong_reject']
    return out

def confidence_scores(rows, edges=(0,.1,.2,.3,.4,.5,.6,.7,.8,.9,1.)):
    """Fixed bins and known labels only, not A values or invented confidence.
    Infinite log loss is encoded explicitly, not nonstandard JSON Infinity."""
    from math import log, log1p
    if tuple(sorted(set(edges)))!=tuple(edges) or edges[0]!=0 or edges[-1]!=1:raise ValueError('bins')
    known=[];unknown=0;missing=0
    for r in rows:
        if r['label'] not in KNOWN:
            unknown+=1;continue
        p=r.get('probability')
        if p is None:missing+=1;continue
        if not isfinite(p) or not 0<=p<=1:raise ValueError('not a probability')
        known.append((p,int(r['label']=='confirmed')))
    bins=[]
    for i,(a,b) in enumerate(zip(edges,edges[1:])):
        t=[(p,y) for p,y in known if a<=p<b or (i==len(edges)-2 and p==1)]
        bins.append({'lower':a,'upper':b,'n':len(t),'mean_p':mean(p for p,y in t) if t else None,
                     'observed_positive_fraction':mean(y for p,y in t) if t else None})
    infinite=any((p==0 and y==1) or (p==1 and y==0) for p,y in known)
    ll=None if infinite or not known else mean((-log(p) if y else -log1p(-p)) for p,y in known)
    return {'known_probability_count':len(known),'unknown_label_count':unknown,'missing_probability_count':missing,
            'Brier':mean((p-y)**2 for p,y in known) if known else None,
            'log_loss':ll,'log_loss_infinite':infinite,'reliability':bins}

def top_models_point(candidates,*,route='root_or_preposition'):
    """Only point-valued confirmed representatives with proven model IDs.
    Equal cutoff scores admit multiple sets, but a root/preposition's
    normatively selected support must be present in any accepted set.
    Alphabetical collation key is supplied by the frozen language contract.
    """
    if route not in ('root_or_preposition','affix'):raise ValueError('route')
    if len({r['model_id'] for r in candidates})!=len(candidates):raise ValueError('duplicate model')
    if any(r['membership']!='confirmed' for r in candidates):raise ValueError('unconfirmed representative')
    scored=[]
    for r in candidates:
        f=dec(r['F'])
        if not 0<=f<=100:raise ValueError('F range')
        if route=='affix':
            score=f;a=Decimal(0);alpha=''
        else:
            a=dec(r['A']);score=p_bounds((f,f),(a,a))[0];alpha=r['alphabetical_key']
        scored.append((score,a,f,alpha,r['model_id']))
    scored.sort(key=lambda t:(-t[0],-t[1],-t[2],t[3],t[4]))
    k=min(5,len(scored))
    if not k:return {'size':0,'selected':[],'mandatory':[],'possible':[],'tie_slots':0,'support_model_id':None}
    boundary=scored[k-1][0]
    required={x[4] for x in scored if x[0]>boundary}
    support=scored[0][4] if route=='root_or_preposition' else None
    if support is not None:required.add(support)
    mandatory=sorted(required)
    possible=sorted(x[4] for x in scored if x[0]>=boundary)
    return {'size':k,'selected':[x[4] for x in scored[:k]],'mandatory':mandatory,
            'possible':possible,'tie_slots':k-len(mandatory),'support_model_id':support}

def valid_top_set(chosen,oracle):
    """Any equal-score tie completion, not arbitrary order; no repeated model."""
    s=set(chosen)
    return len(s)==len(chosen)==oracle['size'] and set(oracle['mandatory'])<=s<=set(oracle['possible'])

def quantile_nearest_rank(values,q):
    if not 0<q<=1 or any(not isfinite(x) or x<0 for x in values):raise ValueError('invalid values')
    if not values:return None
    v=sorted(values)
    return v[ceil(q*len(v))-1]

def sign_power(n,p,alpha=.05):
    if not isinstance(n,int) or n<1 or not .5<p<1 or not 0<alpha<1:raise ValueError('planning values')
    def upper(k,prob):
        return sum(comb(n,i)*prob**i*(1-prob)**(n-i) for i in range(k,n+1))
    k=next((k for k in range(n//2+1,n+1) if 2*upper(k,.5)<=alpha),n+1)
    return upper(k,p)+sum(comb(n,i)*p**i*(1-p)**(n-i) for i in range(n-k+1))

def acceptance_gate(*,estimate,lower_bound,minimum,eligible,hard_violations=0,approved=False):
    """Illustrative per-gate decision, not a global release decision.
    A failed or unresolved hard gate cannot be overridden by a metric."""
    if hard_violations:return 'fail_hard'
    if not approved:return 'proposed_not_approved'
    if not eligible or estimate is None or lower_bound is None:return 'not_assessable'
    if not 0<=lower_bound<=estimate<=1 or not 0<=minimum<=1:raise ValueError('invalid gate input')
    return 'pass' if lower_bound>=minimum else 'not_demonstrated'
