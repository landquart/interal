#!/usr/bin/env python3
"""Replay explicit source-text adjudications on the frozen probability queue.

Archived quotations are evidence receipts, not newly reopened original
dictionaries. No decision is inferred from old membership status, graph
reachability, substring match, frequency, or the absence of a word.
The public queue remains development-only and has no blind labels.
"""
import argparse, collections as C, hashlib, json
from pathlib import Path
from build import HERE, P31, read, rows, write, jl, sha, key, uid, norm, fold, count, idx
QUEUE_HASH='32824cb89a7905c14285d5202b4b54a60791c44fe8fd51cc222078bff7b33ecf'
ARCHIVE_HASH='280d35066a8e2f0f227f6f99575a54a225fea2cc9fe1244b42ff3a08cc6f5442'
STATUS={'P':'confirmed','N':'rejected','U':'insufficient_evidence'}
# A positive historical word relation is insufficient for a positive national
# correspondence when this review did not establish the exact realization.
# Do not invent a root boundary from the spelling.
BOUNDARY_HOLDS={
282:'apertus > ouvert is established, but the precise modern realization boundary is not established by this excerpt.',
341:'iniectio/inicio/iacio path is documented, but proposed yecc boundary may contain a suffix reflex.',
503:'proiectio/projicere/iacere path is documented, but the proposed Russian екц boundary includes possible suffix material.',
544:'intentio/intendere/tendere is documented, but тенц may incorporate the -tio suffix reflex.',
548:'vivisectio gives the historical cutting component; precise секц boundary in modern Russian needs analysis.',
559:'positio/ponere is documented, but позиц may incorporate the nominal suffix reflex.'
}
def run(src,out):
    queue=rows(out/'probability-review-queue.jsonl')
    frame=idx(rows(out/'candidate-frame.jsonl'))
    assert len(queue)==582 and len({r['candidate_id'] for r in queue})==582
    h=hashlib.sha256(json.dumps([r['candidate_id'] for r in queue],separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
    assert h==QUEUE_HASH,'frozen queue drift'
    assert sha(src/'archive-evidence/archive_evidence_review.jsonl')==ARCHIVE_HASH
    db=src/'rebuilt'; lock=read(P31/'input-lock.json')
    for n,h in lock['files'].items():assert sha(src/n)==h,n
    for n,h in read(db/'SHA256SUMS.json').items():assert sha(db/n)==h,n
    M=idx(rows(src/'independent-decisions/effective_memberships.jsonl'))
    L=idx(rows(db/'lexemes.jsonl')); S=idx(rows(db/'senses.jsonl')); F=idx(rows(db/'families.jsonl')); E=idx(rows(db/'elements.jsonl'))
    A={r['id']:r['mapped_current_family_id'] for r in rows(db/'archived_family_labels.jsonl')}
    alloc={r['family_id']:r for r in read(P31/'results/manifest.json')['allocation']}
    def owner(m):return m['family_id'] or A.get(m['family_label_id']) or (m['family_label_id'] if m['family_label_id'] in F else None)
    def isdev(m):return owner(m) in alloc and alloc[owner(m)]['split']=='development'
    def qkey(m):
        l=L[m['lexeme_id']];return l['language'],norm(l['lemma_candidate'])
    quotes=C.defaultdict(list); hist={}
    for ar in rows(src/'archive-evidence/archive_evidence_review.jsonl'):
        mid=ar['membership_id'];m=M[mid];hist[mid]=ar
        if not isdev(m):continue
        for t in ar['archived_dictionary_quotations']:
            if all(t.get(k) for k in ('current_citation_exact','exact_archive_link','identity_exact','selected_gloss_exact','quoted_etymology','quoted_gloss')):
                quotes[qkey(m)].append((mid,t))
    # Count actual coverage in the frozen queue, independent of review choices.
    expected={i for i,q in enumerate(queue) if quotes[(q['language'],frame[q['candidate_id']]['normalized_spelling'])]}
    assert len(expected)==200
    manual={}
    for line in (HERE/'probability-archive-decisions.tsv').read_text(encoding='utf-8').splitlines():
        if not line or line.startswith('#'):continue
        i,mid,r,st,form,reason=line.split('|',5);i=int(i);mid='et11:membership:'+mid
        assert i not in manual and st in STATUS and reason
        manual[i]=(mid,int(r),st,form,reason)
    assert set(manual)==expected,'every exactly linked archive-quote candidate must have explicit review'
    old=rows(out/'reviewed.jsonl'); olds=C.defaultdict(list)
    for r in old:olds[(r['family_id'],r['language'],norm(r['lemma']))].append(r['id'])
    valwords=set()
    for m in M.values():
        f=owner(m)
        if f in alloc and alloc[f]['split']=='internal_validation':
            l=L[m['lexeme_id']]
            valwords.update((l['language'],fold(w)) for w in [l['lemma_candidate'],l['original_spelling'],*l.get('lookup_forms',[])] if w)
    data=read(HERE/'probability-reopened-decisions.json')
    reopened={r['index']:r for r in data['rows']}
    assert len(reopened)==len(data['rows']) and not set(reopened)&expected
    receipts=data['sources'];assert all(s['url'].startswith('https://') and s['locator'] and s['fact'] for s in receipts.values())
    decision_rows=[]; status_rows=[]
    def common(i,q,fr):
        f=q['family_id']; assert alloc[f]['split']=='development'
        return {'candidate_id':q['candidate_id'],'queue_index':i,'family_id':f,'element_id':F[f]['element_id'],'normative_element':E[F[f]['element_id']]['form'],'target_meaning':F[f]['meaning'],'element_kind':E[F[f]['element_id']]['kind'],'language':q['language'],'split':'development','group_id':alloc[f]['group_id'],'origins':fr['origins'],'inclusion_probability':q['inclusion_probability'],'selection_seed':q['selection_seed'],'candidate_scope':'one family-language-spelling unit; not exhaustive sense inventory','gold_release':False,'independent_test':False}
    for i,q in enumerate(queue):
        fr=frame[q['candidate_id']];c=common(i,q,fr);f=q['family_id'];lang=q['language'];w=fr['normalized_spelling']
        assert (lang,fold(w)) not in valwords
        opt=quotes[(lang,w)]; row=None
        if i in manual:
            mid,n,st,form,reason=manual[i];m=M[mid];l=L[m['lexeme_id']]
            assert isdev(m) and qkey(m)==(lang,w)
            candidates=[t for k,t in opt if k==mid and t['row']==n]
            assert len(candidates)==1,(i,mid,n)
            t=candidates[0]; oldst=STATUS[st]
            st=oldst
            if i in BOUNDARY_HOLDS:
                st='insufficient_evidence';reason=reason+' '+BOUNDARY_HOLDS[i];form='-'
            if st=='confirmed':
                assert form!='-' and norm(form) in norm(l['lemma_candidate']),(i,form,l['lemma_candidate'])
            else:form=None
            loc={'source_membership_id':mid,'source_lexeme_id':m['lexeme_id'],'source_sense_id':m['sense_id'],'source_family_id':owner(m),'table':t['table'],'row':t['row'],'article':t['article'],'article_id':t['article_id'],'sense_index':t['sense_index'],'source_edition':t['source_edition'],'source_version':t['source_version'],'dependency_group':t['dependency_group'],'archive_file_sha256':ARCHIVE_HASH,'quotation_sha256':key(t['quoted_etymology'],t['quoted_gloss']),'raw_source_reopened':False}
            # Reuse a source lexeme and sense record as an exact archive locator,
            # never imply that the provisional ID is a production lexical head.
            row={**c,'id':uid('probability-sense-decision',q['candidate_id'],mid,t['article'],t['sense_index']),'lemma':l['lemma_candidate'],'pos':l['pos'],'sense':t['quoted_gloss'],'lexeme_id':m['lexeme_id'],'sense_id':m['sense_id'],'lexical_head_id':None,'lexical_head_status':'not_independently_resolved','source_lexeme_scope':m['lexeme_id'],'proposed_correspondence':form,'correspondence_status':'admissible' if st=='confirmed' else 'unresolved','membership_status':st,'reason':reason,'morphological_etymological_analysis':reason,'model_id':None,'model_status':'not_reviewed','A':None,'F':None,'P':None,'evidence':[loc],'evidence_tier':'archived_exact_quote_single_agent_review','source_text_reopened':False,'source_receipt_verified':True,'evaluation_eligibility':'documentary_diagnostic_only_pending_original_source_reopen_and_independent_review','error_classes':[10] if st=='rejected' else [],'old_label_not_used_as_evidence':True}
        elif i in reopened:
            d=reopened[i];assert (d['family_id'],d['language'],norm(d['lemma']))==(f,lang,w)
            assert d['status'] in {'confirmed','rejected','insufficient_evidence'}
            assert d['evidence'] and set(d['evidence'])<=receipts.keys()
            st=d['status'];assert d['reason'] and d['sense'] and d['morphological_analysis'] and d['etymological_path']
            if st=='confirmed':assert norm(d['form']) in w,(i,d['form'],w)
            lid=uid('lexeme',lang,d['lemma'],d['pos'],d['sense'])
            row={**c,'id':uid('probability-sense-decision',q['candidate_id'],lid),'lemma':d['lemma'],'pos':d['pos'],'sense':d['sense'],'lexeme_id':lid,'sense_id':uid('sense',lid,d['sense']),'lexical_head_id':uid('head',lang,d['lemma'],d['pos'],d['sense']),'lexical_head_status':'provisional_dictionary_scope','source_lexeme_scope':None,'proposed_correspondence':d['form'],'correspondence_status':{'confirmed':'admissible','rejected':'inadmissible','insufficient_evidence':'unresolved'}[st],'membership_status':st,'reason':d['reason'],'morphological_analysis':d['morphological_analysis'],'etymological_path':d['etymological_path'],'model_id':None,'model_status':'not_reviewed','A':None,'F':None,'P':None,'evidence':[{'source_id':k,**receipts[k]} for k in d['evidence']],'evidence_tier':'reopened_public_source_single_agent_review','source_text_reopened':True,'source_receipt_verified':True,'evaluation_eligibility':'development_diagnostic_not_independent_gold','error_classes':d['classes'] if st=='rejected' else [],'contrast_classes':d['classes'] if st=='confirmed' else [],'old_label_not_used_as_evidence':True}
        if row:
            row['existing_diagnostic_spelling_overlap_ids']=olds[(f,lang,w)]
            decision_rows.append(row);status=row['membership_status'];reason=row['reason'];tier=row['evidence_tier']
        else:
            status='not_reviewed';tier=None
            if 'etymdb_graph' in fr['origins']:reason='graph candidate available but no exact reviewed sense quotation or reopened dictionary; no inference from graph'
            elif 'source_register' in fr['origins']:reason='source registry candidate available but no exact reviewed sense quotation or reopened dictionary'
            else:reason='formal/approximate retrieval only; specific dictionary meaning and historical branch not reviewed'
        status_rows.append({**c,'normalized_spelling':w,'spellings':fr['spellings'],'review_status':status,'evidence_tier':tier,'decision_id':row['id'] if row else None,'exact_archive_quote_options':len(opt),'reason':reason,'all_senses_adjudicated':False,'population_estimate_eligible':False})
    idx(decision_rows);assert len(status_rows)==582 and len(decision_rows)==212
    assert all(r['membership_status'] in {'confirmed','rejected','insufficient_evidence'} for r in decision_rows)
    # Pairwise representative check; not a claim about a complete candidate set.
    mcase=data['conditional_model_case'];a,b=mcase['membership_ids']
    assert all(M[k]['family_id']==mcase['family_id'] for k in (a,b))
    assert M[a]['model_id']==M[b]['model_id'] and M[a]['model_id']
    freq={r['membership_id']:r for r in rows(src/'frequency-overlay/conditional_frequency_aggregates.jsonl')}
    assert freq[a]['conditional_F_min']>freq[b]['conditional_F_max']
    # Preserve exact literal observations from re-run of the 23 source lists.
    fobs=rows(out/'reviewed-frequency-observations.jsonl')
    caseobs={c:[r for r in fobs if r['case_id']==c] for c in ('et32:case:050','et32:case:071')}
    assert all(len(v)==3 for v in caseobs.values())
    literal=rows(out/'reviewed-conditional-F.jsonl'); lf={r['case_id']:r for r in literal}
    assert abs(lf['et32:case:050']['F_min']-freq[a]['conditional_F_min'])<1e-8
    assert abs(lf['et32:case:071']['F_max']-freq[b]['conditional_F_max'])<1e-8
    rep={'id':'et32:relation:representative-bounded-salare-salatura','family_id':mcase['family_id'],'language':'it','dimension':'representative_pairwise','class_id':20,'split':'development','source_model_id':M[a]['model_id'],'model_derivation':mcase['derivation'],'model_equivalence_status':'confirmed_by_reopened_dictionary','members':[{'membership_id':k,'lemma':L[M[k]['lexeme_id']]['lemma_candidate'],'F_min':freq[k]['conditional_F_min'],'F_max':freq[k]['conditional_F_max']} for k in (a,b)],'hypotheses':[{'selected':a,'status':'confirmed','condition':'comparison limited to these two documented same-model lexemes and locked literal-frequency inputs'},{'selected':b,'status':'rejected','condition':'lower literal-F derivative cannot displace higher one in this finite pair'}],'evidence':[{'source_id':k,**receipts[k]} for k in mcase['evidence']],'per_source_literal_observations':caseobs,'representative_global_status':'insufficient_evidence','certified_sense_IPM':False,'scope':mcase['scope'],'gold_release':False}
    jl(out/'probability-review-status.jsonl',status_rows);jl(out/'probability-source-decisions.jsonl',decision_rows)
    for k in ('confirmed','rejected','insufficient_evidence'):
        jl(out/('probability-'+k+'.jsonl'),[r for r in decision_rows if r['membership_status']==k])
    write(out/'probability-reopened-evidence.json',receipts);write(out/'representative-pairwise-review.json',rep)
    report={'version':'3.2-probability-review-v2','queue_sha256':QUEUE_HASH,'queue_size':len(queue),'exact_archive_quote_candidates':len(expected),'new_reopened_cases':len(reopened),'archived_boundary_holds':len(BOUNDARY_HOLDS),'reviewed_sense_observations':len(decision_rows),'review_status':count(r['review_status'] for r in status_rows),'by_language':{l:count(r['review_status'] for r in status_rows if r['language']==l) for l in ('en','de','fr','es','it','ru')},'by_evidence_tier':{t:count(r['membership_status'] for r in decision_rows if r['evidence_tier']==t) for t in sorted({r['evidence_tier'] for r in decision_rows})},'reviewed_families':len({r['family_id'] for r in decision_rows}),'reviewed_groups':len({r['group_id'] for r in decision_rows}),'reviewed_family_ids':sorted({r['family_id'] for r in decision_rows}),'possible_duplicate_spelling_observations':sum(bool(r['existing_diagnostic_spelling_overlap_ids']) for r in decision_rows),'unreviewed_reason_counts':count(r['reason'] for r in status_rows if r['review_status']=='not_reviewed'),'independent_gold':False,'population_estimate_allowed':False,'reason':'One sense per reviewed candidate; source coverage missing non-randomly; no exhaustive senses and no independent adjudication. Archive evidence and reopened sources have separate quality tiers. Do not combine counts as unique lexemes or independent observations.','representative_class_20':'bounded pairwise comparator checked; full model representative remains unresolved'}
    write(out/'probability-review-report.json',report)
    write(out/'SHA256SUMS.json',{p.name:sha(p) for p in sorted(out.iterdir()) if p.is_file() and p.name!='SHA256SUMS.json'})
    for n,h in read(db/'SHA256SUMS.json').items():assert sha(db/n)==h,n
    print(json.dumps(report,ensure_ascii=False,sort_keys=True))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('source',type=Path);a.add_argument('output',type=Path);x=a.parse_args();run(x.source,x.output)
