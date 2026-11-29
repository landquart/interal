#!/usr/bin/env python3
"""Real checkpoint records only; diagnostic proxies do not establish gold labels."""
import argparse,collections as C
from pathlib import Path
from split import J,R,norm,dump
def main():
    a=argparse.ArgumentParser()
    for k in ('checkpoint','partition','output'):a.add_argument('--'+k,type=Path,required=True)
    x=a.parse_args();db=x.checkpoint/'rebuilt'
    M={r['id']:r for r in R(x.checkpoint/'independent-decisions/effective_memberships.jsonl')}
    L={r['id']:r for r in R(db/'lexemes.jsonl')}
    S={r['id']:r for r in R(db/'senses.jsonl')}
    C0={r['id']:r for r in R(db/'correspondences.jsonl')}
    P=J(x.partition/'profiles.json')
    F={r['membership_id']:r for r in R(x.checkpoint/'frequency-overlay/conditional_frequency_aggregates.jsonl')}
    H={r['membership_id']:r for r in R(x.checkpoint/'archive-evidence/archive_evidence_review.jsonl')}
    ids=J(x.partition/'development-membership-ids.json')
    active=[M[i] for i in ids if M[i]['family_id']]
    models=C.Counter(r['model_id'] for r in active if r['model_id'])
    gloss=C.defaultdict(set)
    for r in active:
        l=L[r['lexeme_id']]
        gloss[l['language'],norm(l['lemma_candidate'])].add(norm(S[r['sense_id']]['gloss']))
    defs={
        'low_frequency':'conditional literal F upper bound <=25; descriptive, not normative',
        'short_element':'element length <=3; descriptive',
        'allomorph_review':'different asserted realization or multiple forms in language; not verified allomorph',
        'historical_change_review':'nonliteral asserted form plus archived path; not verified derivation',
        'homonymy_polysemy_review':'same language and graphical key with distinct recorded glosses; unresolved identity',
        'complex_model_review':'multiple members of a provisional model or no model assigned',
        'frequency_uncertainty':'conditional F interval non-point or missing',
        'source_coverage_review':'no archived dictionary quotation or historical path',
        'weak_etymology_review':'archived weak/non-directional edge, not automatic exclusion'
    }
    sets={k:[] for k in defs}
    for r in active:
        i=r['id'];p=P[r['family_id']];l=L[r['lexeme_id']];lang=l['language'];c=C0.get(r['correspondence_id']);h=H[i];f=F[i]
        nonliteral=bool(c and norm(c['form'])!=norm(p['form']))
        lo,hi=f['conditional_F_min'],f['conditional_F_max']
        flags={
            'low_frequency':hi is not None and hi<=25,
            'short_element':p['length']<=3,
            'allomorph_review':nonliteral or len(p['asserted_realizations_by_language'].get(lang,[]))>1,
            'historical_change_review':nonliteral and bool(h['archived_historical_paths']),
            'homonymy_polysemy_review':len(gloss[lang,norm(l['lemma_candidate'])])>1,
            'complex_model_review':not r['model_id'] or models[r['model_id']]>1,
            'frequency_uncertainty':lo is None or hi is None or lo!=hi,
            'source_coverage_review':not h['archived_dictionary_quotations'] or not h['archived_historical_paths'],
            'weak_etymology_review':any(e['weak_or_nondirectional_edge'] for e in h['archived_historical_paths'])
        }
        for k,b in flags.items():
            if b:sets[k].append({'membership_id':i,'family_id':r['family_id'],'language':lang})
    prior=R(Path(__file__).parent.parent/'associative-index-stage-2.2/reviewed-cases.jsonl')
    # Preserve the exact prior review decisions and their scope, without relabelling.
    x.output.mkdir(parents=True,exist_ok=False)
    for k,rows in sets.items():dump(x.output/(k+'.json'),{'scope':'development-only diagnostic proxy, not gold','definition':defs[k],'rows':rows})
    dump(x.output/'prior-reviewed-cases.json',{'scope':'previous stage 2.2 reviewed cases; historical diagnostic only, never holdout','rows':prior})
    summary={k:{'rows':len(v),'families':len({r['family_id'] for r in v}),'languages':dict(sorted(C.Counter(r['language'] for r in v).items())),'definition':defs[k]} for k,v in sets.items()}
    summary['prior_reviewed_cases']={'rows':len(prior),'purpose':'false link and other scoped diagnostic decisions; not benchmark gold'}
    dump(x.output/'diagnostic-summary.json',summary)
if __name__=='__main__':main()
