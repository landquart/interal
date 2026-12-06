"""Retain source-specific failed proof paths without deleting any model or membership."""
from argparse import ArgumentParser
from pathlib import Path
import collections, gzip, hashlib, json
from automatic_frequency import canon, digest, dbread

LIFCACH='es/lifcach_1.1_all.lemma.cleaned_ipm6.json'
LIFCACH_RAW='552d7503593f077397defa2114f1f3898a07ee76e86b2d54d7471014dc5c7ee2'
BNC='en/bnc-clean2.lemmatized_spacy_ipm6.json'
ITWAC='it/sorted.it.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
FRWAC='fr/sorted.fr.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
UKWAC='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'

def read(path):
    if path.suffix=='.gz':
        with gzip.open(path,'rt') as f:return json.load(f)
    return json.loads(path.read_text())

def lines(path):
    with gzip.open(path,'rt') as f:return list(map(json.loads,f))

def compile_holds(a):
    context=read(a.worklist);d=read(a.de);e=read(a.bnc);i=read(a.it)
    with dbread(a.index) as db:
        source={x:json.loads(p)['lock']['sha256'] for x,p in db.execute('select id,payload from ipm_source')}
    if context['index_sha256']!=digest(a.index):
        raise ValueError('worklist differs from the frozen index')
    dr={}
    for w,rows in d['points'].items():
        for r in rows:
            s=r['source']; k=r['lexeme'],s
            if source[s]!=d['approved_pins'][s]['approved_sha256'] or k in dr:
                raise ValueError('German source changed or duplicate hold')
            dr[k]={'word':w,'lexeme':k[0],'source':s,'source_sha256':source[s],'reason':r['hold']}
    assert len(dr)==d['focus_admitted_actions']==33
    provisional={}
    for p in a.es:
        for r in lines(p):
            k=r['lexeme'],r['source']
            if (k in provisional or k[1]!=LIFCACH or r['source_sha256']!=source[LIFCACH]
                or r['raw_sha256']!=LIFCACH_RAW or r['sense_IPM_certified']):
                raise ValueError('Spanish type-row hold identity drift')
            provisional[k]={'lexeme':k[0],'source':k[1],'word':r['word'],'verified_original_type_row':r['raw_line']}
    assert len(provisional)==53
    en={w:x['reason'] for w,x in e['cases'].items() if x['reason'] in {
        'exact_literal_subset_cannot_raise_current_floor','held_motion','literal_count_not_matched_and_whole_diff',
        'no_admitted_model_lexeme','raw_approved_mismatch_or_missing'}}
    quotes=[]
    for r in i['examined']:
        if r['strict_horizon_crossing'] or r['source_frequency_mutation'] or i['exact_source_additions']:
            raise ValueError('not an unchanged source inquiry')
        c=r['completed_context']
        quotes.append({'lexeme':r['lexeme'],'word':r['word'],'source':ITWAC,'context_query':c['q'],
            'completed_count_upper_on_strict_reading':c['count'],'required_count':r['count_target'],
            'response_sha256':c['response_sha256'],'only_that_exact_query_is_exhausted':True})
    availability={}
    if a.frwac:
        fr=read(a.frwac)
        if (fr['typed_lexeme_points_added'] or fr['frequency_changes'] or
            fr['original_approval']['approved_sha256']!=source[FRWAC] or fr['bologna_full']['sizes']):
            raise ValueError('French contextual route changed; no longer a matching hold')
        availability[FRWAC]={'approved_sha256':source[FRWAC],'source_check_sha256':digest(a.frwac),
            'official_full_corpus_unavailable':True,'hold':'public_frwac_lookup_not_reconciled_to_original',
            'alternative_context_routes':['unproven subset','retagged or differently sized corpus']}
    if a.ukwac:
        enuk=read(a.ukwac)
        controls=[r for r in enuk['checks'] if r['service_count']!=10000000]
        if (enuk['approved_sha256']!=source[UKWAC] or len(controls)!=6 or
            any(r['original_count']==r['service_count'] for r in controls)):
            raise ValueError('UK contextual route changed; no longer a matching hold')
        availability[UKWAC]={'approved_sha256':source[UKWAC],'source_check_sha256':digest(a.ukwac),
            'all_uncapped_original_lemma_controls_disagree':True,'control_count':len(controls),
            'hold':'public_ukwac_counts_do_not_match_pinned_original'}
    actions=context['actions'];retained=[];deferred=[]
    for r in actions:
        k=r['lexeme'],r['source']
        if r['source']==LIFCACH:
            deferred.append(r|{'hold':'original_lexical_allocation_unproven_type_tags_without_context'})
        elif r['source'] in availability:
            deferred.append(r|{'hold':availability[r['source']]['hold']})
        elif k in dr:
            deferred.append(r|{'hold':dr[k]['reason']})
        elif r['source']==BNC and r['word'] in en:
            deferred.append(r|{'hold':'do_not_repeat_same_frozen_bnc_join_'+en[r['word']]})
        else:retained.append(r)
    assert len(retained)+len(deferred)==len(actions)
    src={'de':digest(a.de),'bnc':digest(a.bnc),'it':digest(a.it),'es_packets':sorted(map(digest,a.es)),
            'planning_worklist':digest(a.worklist)}
    return {'schema':'stage643-exact-source-investigation-hold-register/1','index_sha256':context['index_sha256'],
            'proof_inputs':src,'all_original_actions_preserved':True,'retained_ready_for_further_investigation':len(retained),
            'deferred_without_claiming_absence':len(deferred),
            'deferred_counts':dict(sorted(collections.Counter((r['language']+' - '+r['source']) for r in deferred).items())),
            'german_exact_scope_guards':sorted(dr.values(),key=lambda x:(x['word'],x['lexeme'],x['source'])),
            'english_frozen_literal_join_guards':en,'original_italian_negative_queries':quotes,
            'spanish_quarantined_valid_published_type_rows':sorted(provisional.values(),key=lambda x:(x['word'],x['lexeme'])),
            'spanish_original_methodology':'https://sadowsky.cl/lifcach.html#creation',
            'spanish_original_type_tag_archive_sha256':LIFCACH_RAW,
            'release_condition':'Source correction, independent original token-context or contributor proof, or a stronger distinct exact matching extract. A source-action hold never removes any lexeme or changes approved interval values.',
            'unavailable_contextual_routes':availability,
            'membership_changes':0,'model_changes':0,'global_certifications':0,'actions':retained,'deferred_actions':deferred}

if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for n in ('index','worklist','de','bnc','it','out'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--es',type=Path,action='append',required=True)
    p.add_argument('--frwac',type=Path)
    p.add_argument('--ukwac',type=Path)
    a=p.parse_args();d=compile_holds(a)
    a.out.write_bytes(gzip.compress((canon(d)+'\n').encode(),mtime=0))
    print({k:d[k] for k in ('retained_ready_for_further_investigation','deferred_without_claiming_absence','deferred_counts')})
