#!/usr/bin/env python3
"""Build a finite, non-blind diagnostic overlay and probability review queue."""
import argparse, collections as C, hashlib, json, math, re, unicodedata as U
from pathlib import Path
from urllib.parse import unquote
HERE=Path(__file__).parent
REPO=HERE.parent.parent
P31=REPO/'audit/associative-index-stage-3.1'
LANG=('en','de','fr','es','it','ru')
STAT={'confirmed','rejected','insufficient_evidence','conflicting_information','not_reviewed'}
SEED='interal-stage-3.2-probability-frame-v1'
def read(p): return json.loads(p.read_text(encoding='utf-8'))
def rows(p):
    with p.open(encoding='utf-8') as f:
        return [json.loads(x) for x in f if x.strip()]
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def key(*xs): return hashlib.sha256(json.dumps(xs,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def uid(k,*xs): return 'et32:'+k+':'+key(*xs)
def norm(s): return U.normalize('NFC',s).casefold().strip()
def fold(s): return ''.join(c for c in U.normalize('NFD',norm(s)) if not U.combining(c))
def write(p,x):
    p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8')
def jl(p,x):
    with p.open('w',encoding='utf-8') as f:
        for v in x: f.write(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
def idx(xs):
    d={x['id']:x for x in xs}
    assert len(d)==len(xs),'duplicate IDs'
    return d
def near_prefix(w,s):
    if len(s)<4: return False
    # Levenshtein <=1, at word start, with insertion/deletion as well as substitution.
    for n in (len(s)-1,len(s),len(s)+1):
        a=w[:n]
        if len(a)==len(s) and sum(x!=y for x,y in zip(a,s))<=1: return True
        if abs(len(a)-len(s))==1:
            b,c=sorted((a,s),key=len)
            if any(c[:i]+c[i+1:]==b for i in range(len(c))): return True
    return False
def count(xs): return dict(sorted(C.Counter(xs).items()))
def build(src,out):
    lock=read(P31/'input-lock.json')
    for n,h in lock['files'].items(): assert sha(src/n)==h,n
    db=src/'rebuilt'
    for n,h in read(db/'SHA256SUMS.json').items(): assert sha(db/n)==h,n
    assert sha(src/'etymdb-evidence/etymdb_reachable_candidates.jsonl')=='8a5b9e36c1df74b0f7ae20072cc9d8a157566e26e9a4d882f19a1ef324d1e578'
    raw=(P31/'results/manifest.json').read_bytes()
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()=='c2438de875212b45b2409eab1defbcc353985c06'
    manifest=json.loads(raw)
    alloc={x['family_id']:x for x in manifest['allocation']}
    fam=idx(rows(db/'families.jsonl')); elem=idx(rows(db/'elements.jsonl'))
    lex=idx(rows(db/'lexemes.jsonl')); senses=idx(rows(db/'senses.jsonl'))
    orig=idx(rows(db/'memberships.jsonl')); eff=idx(rows(src/'independent-decisions/effective_memberships.jsonl'))
    arc={x['id']:x['mapped_current_family_id'] for x in rows(db/'archived_family_labels.jsonl')}
    fr={x['membership_id']:x for x in rows(src/'frequency-overlay/conditional_frequency_aggregates.jsonl')}
    assert len(orig)==13240 and set(orig)==set(eff) and len(fam)==140 and set(alloc)==set(fam)
    def owner(m): return m['family_id'] or arc.get(m['family_label_id']) or (m['family_label_id'] if m['family_label_id'] in fam else None)
    def split(f): return alloc[f]['split'] if f else 'archive_quarantine'
    def lkeys(l): return {(l['language'],fold(w)) for w in [l['lemma_candidate'],l['original_spelling'],*l.get('lookup_forms',[])] if w}
    valkeys=set(); byword=C.defaultdict(list); devwords=C.defaultdict(set)
    ledger=[]
    for mid,m in sorted(eff.items()):
        f=owner(m); l=lex[m['lexeme_id']]; k=(l['language'],norm(l['lemma_candidate']))
        assert m['sense_id'] in senses
        if split(f)=='internal_validation': valkeys.update(lkeys(l))
        if f: byword[(f,*k)].append(mid)
        if split(f)=='development': devwords[l['language']].add(l['lemma_candidate'])
        ledger.append({'membership_id':mid,'family_id':f,'split':split(f),'original_working_status':orig[mid]['status'],'effective_status':m['status'],'scientific_status':'confirmed' if m.get('scientific_label')=='confirmed' else 'not_reviewed','source_evidence_ids':m['evidence_ids'],'independent_evidence':m.get('independent_evidence',[])})
    assert count(x['scientific_status'] for x in ledger)=={'confirmed':2,'not_reviewed':13238}
    # Explicit graph identities shared with validation are withheld, not treated as negatives.
    graph=rows(src/'etymdb-evidence/etymdb_reachable_candidates.jsonl')
    def gnodes(r): return {r['source_lexeme_id'],r['anchor_id']}|{e[k] for e in r['discovery_path'] for k in ('child','parent')}
    valnodes=set()
    for r in graph:
        if split('et11:family:'+r['family'])=='internal_validation': valnodes.update(gnodes(r))
    # Read prior review assertions for overlap checks, never promote legacy decisions.
    ev=rows(db/'evidence.jsonl')
    valurls=set()
    for e in ev:
        if split(owner(eff[e['membership_id']]))=='internal_validation':
            for ref in e.get('references',[]):
                for v in ref.values():
                    if isinstance(v,str) and v.startswith(('http://','https://')): valurls.add(unquote(v).rstrip('/'))
    data=read(HERE/'reviewed-cases.json'); sources=data['sources']; cases=idx(data['rows'])
    for s in sources.values():
        assert all(s.get(k) for k in ['publisher','url','article','locator','fact','edition','consulted','dependency_group','receipt_status'])
        assert s['url'].startswith('https://')
    out.mkdir(parents=True,exist_ok=False)
    reviews=[]; ids=set(); withheld=[]; link_issues=[]
    for cid,r0 in sorted(cases.items()):
        r=dict(r0); f=r['family_id']; lang=r['language']; assert split(f)=='development' and lang in LANG
        assert r['membership_status'] in STAT and r['correspondence_status'] in {'admissible','inadmissible','unresolved'}
        assert r['membership_status']!='confirmed' or r['correspondence_status']=='admissible'
        assert r['membership_status']!='rejected' or r['reason']
        assert r['evidence'] and set(r['evidence'])<=sources.keys()
        assert r['classes'] and set(r['classes'])<=set(range(1,22))
        assert all(r.get(k) for k in ('lemma','pos','sense','sense_key','lexical_head_scope','morphological_analysis','etymological_path','origin','reason'))
        ident=(f,lang,r['sense_key'])
        assert ident not in ids,ident
        ids.add(ident)
        r['element_id']=fam[f]['element_id'];r['normative_element']=elem[r['element_id']]['form'];r['target_meaning']=fam[f]['meaning'];r['element_kind']=elem[r['element_id']]['kind']
        r['lexeme_id']=uid('lexeme',lang,r['lemma'],r['pos'],r['lexical_head_scope'])
        r['sense_id']=uid('sense',r['lexeme_id'],r['sense_key'])
        r['lexical_head_id']=uid('head',lang,r['lexical_head_scope'])
        r['lexical_head_status']='dictionary_scoped_provisional_identity_not_production_mapping'
        match=byword.get((f,lang,norm(r['lemma'])),[])
        r['related_source_membership_ids']=sorted(match)
        r['source_link_status']='spelling_candidate_only_not_sense_identity'
        old=r.get('source_membership_id')
        if old is not None and old not in match:
            link_issues.append({'case_id':cid,'asserted_source_membership_id':old,'matching_candidates':sorted(match)})
            r['source_membership_id']=None
        r['working_spelling_present']=any(eff[m]['family_id']==f and eff[m]['status']=='working_included' for m in match)
        r['source_role_candidates']=sorted({eff[m]['role'] for m in match if eff[m]['role']})
        r['literal_frequency_observations']=[{'membership_id':m,'F_min':fr[m]['conditional_F_min'],'F_max':fr[m]['conditional_F_max'],'scope':fr[m]['scope']} for m in match if m in fr]
        r['sense_IPM']=None;r['A']=None;r['P']=None
        reasons=[]
        if any((lang,fold(w)) in valkeys for w in [r['lemma'],r.get('surface_form',r['lemma'])]): reasons.append('validation_spelling_overlap')
        if any(unquote(sources[s]['url']).rstrip('/') in valurls for s in r['evidence']): reasons.append('validation_source_url_overlap')
        r['split']='quarantine' if reasons else 'development';r['group_id']=alloc[f]['group_id'];r['overlap_reasons']=reasons
        r['error_classes']=r['classes'] if r['membership_status']=='rejected' else []
        r['contrast_classes']=r['classes'] if r['membership_status']=='confirmed' else []
        r['gold_release']=False
        if reasons: withheld.append(cid)
        reviews.append(r)
    rr=idx(reviews)
    # Explicit separate membership partitions, excluding any quarantined case.
    jl(out/'membership-positive.jsonl',[x for x in reviews if x['split']=='development' and x['membership_status']=='confirmed'])
    jl(out/'membership-negative.jsonl',[x for x in reviews if x['split']=='development' and x['membership_status']=='rejected'])
    jl(out/'membership-unresolved.jsonl',[x for x in reviews if x['split']=='development' and x['membership_status'] not in {'confirmed','rejected'}])
    jl(out/'membership-quarantine.jsonl',[x for x in reviews if x['split']=='quarantine'])
    # Opposite outcomes in different dimensions are not contradictory membership labels.
    rels=[]; seen=set()
    for r0 in read(HERE/'relation-cases.json')['rows']:
        r=dict(r0);assert r['status'] in STAT and set(r['case_ids'])<=rr.keys()
        assert r['evidence'] and set(r['evidence'])<=sources.keys()
        k=(r['dimension'],tuple(r['case_ids']),r['hypothesis']);assert k not in seen;seen.add(k)
        assert set(r['classes'])<=set(range(1,22))
        r['split']='quarantine' if any(rr[c]['split']!='development' for c in r['case_ids']) else 'development'
        r['gold_release']=False;rels.append(r)
    idx(rels)
    for dimension in sorted({r['dimension'] for r in rels}):
        jl(out/('relations-'+dimension+'.jsonl'),[r for r in rels if r['dimension']==dimension and r['split']=='development'])
    # Candidate frame: finite family-language-spelling units, NOT sense labels.
    # Three discovery channels independent of production predictions.
    frame={}; excluded=C.Counter()
    def add(f,l,w,origin,locator):
        if split(f)!='development' or l not in LANG or not w: return
        if (l,fold(w)) in valkeys: excluded['validation_spelling_hits']+=1;return
        k=(f,l,norm(w))
        if k not in frame:
            frame[k]={'id':uid('candidate',*k),'family_id':f,'language':l,'normalized_spelling':k[2],'spellings':set(),'origins':set(),'locators':set(),'status':'not_reviewed','sense_status':'unresolved','split':'development'}
        x=frame[k];x['spellings'].add(w);x['origins'].add(origin);x['locators'].add(locator)
    for (f,l,w),mids in sorted(byword.items()):
        for m in mids:
            add(f,l,lex[eff[m]['lexeme_id']]['lemma_candidate'],'source_register',m)
    for r in graph:
        f='et11:family:'+r['family']
        if split(f)!='development': continue
        if gnodes(r)&valnodes: excluded['validation_graph_hits']+=1;continue
        add(f,r['language'],r['word'],'etymdb_graph','etymdb:value:'+str(r['source_lexeme_id'])+':line:'+str(r['value_line']))
    # Only use development-owned dictionary spellings for discovery; no arbitrary stem truncation.
    # Latin-script exact substring and prefix distance; Russian uses explicit Cyrillic correspondences.
    forms=C.defaultdict(set)
    for f,a in alloc.items():
        if a['split']!='development': continue
        for l in LANG:
            if l!='ru': forms[f,l].add(norm(a['form']))
    for c in rows(db/'correspondences.jsonl'):
        f=c['family_label_id'] if c['family_label_id'] in fam else arc.get(c['family_label_id'])
        if split(f)!='development': continue
        l=lex[c['lexeme_id']]['language']
        s=norm(c['form'])
        if s and len(s)>=2 and s.isalpha():forms[f,l].add(s)
    for (f,l),ss in sorted(forms.items()):
        for w in sorted(devwords[l]):
            n=norm(w)
            exact=[s for s in sorted(ss) if s in n]
            if exact:
                add(f,l,w,'formal_substring','forms:'+','.join(exact))
            elif any(near_prefix(n,s) for s in ss):
                add(f,l,w,'approximate_prefix','edit_distance_le_1')
    for r in reviews:
        if r['split']=='development': add(r['family_id'],r['language'],r['lemma'],'dictionary_diagnostic',r['id'])
    frame_rows=[]
    for k,x in sorted(frame.items()):
        for t in ('spellings','origins','locators'):x[t]=sorted(x[t])
        frame_rows.append(x)
    # Probability frame separate from deliberate diagnostic examples and their discovery origin.
    # 97 per language: simple independent binomial Wilson 95% halfwidth < .10 at p=.5.
    # This is a review queue, not a population-wide prevalence estimate or independence guarantee.
    n_req=math.ceil(1.96**2*.25/.1**2)
    samples=[]; strata={}
    for l in LANG:
        population=[x for x in frame_rows if x['language']==l and any(o!='dictionary_diagnostic' for o in x['origins'])]
        N=len(population);n=min(n_req,N); assert N
        strata[l]={'N':N,'n':n,'inclusion_probability':n/N}
        for x in sorted(population,key=lambda x:key(SEED,l,x['id']))[:n]:
            samples.append({'candidate_id':x['id'],'language':l,'family_id':x['family_id'],'stratum_N':N,'stratum_n':n,'inclusion_probability':n/N,'selection_seed':SEED,'status':'not_reviewed'})
    assert len({x['candidate_id'] for x in samples})==len(samples)
    # Finite literal-F ranking demonstration, not adjudicated representative.
    pair=['et11:membership:10166','et11:membership:10175']
    ranking=[{'membership_id':m,'F_min':fr[m]['conditional_F_min'],'F_max':fr[m]['conditional_F_max'],'scope':fr[m]['scope']} for m in pair]
    assert ranking[0]['F_min']>ranking[1]['F_max']
    # Previous case inventory retained as assertions only.
    old=rows(REPO/'audit/associative-index-stage-2.2/reviewed-cases.jsonl')
    jl(out/'prior-diagnostic-assertions.jsonl',[{'original':x,'status':'not_reviewed_in_stage32','scope':'prior_audit_assertion_not_gold'} for x in old])
    jl(out/'source-status-ledger.jsonl',ledger);jl(out/'reviewed.jsonl',reviews);jl(out/'relations.jsonl',rels)
    write(out/'evidence-registry.json',sources);jl(out/'candidate-frame.jsonl',frame_rows);jl(out/'probability-review-queue.jsonl',samples)
    write(out/'conditional-ranking.json',{'pair':ranking,'literal_order_certified':True,'sense_specific_representative_status':'insufficient_evidence','conditional_hypotheses':[{'hypothesis':'salare has greater literal F than salatura in locked source overlay','status':'confirmed','dimension':'literal_frequency_order'},{'hypothesis':'salatura has greater literal F than salare in locked source overlay','status':'rejected','dimension':'literal_frequency_order'}],'not_gold':True})
    write(out/'source-link-issues.json',link_issues)
    active=[r for r in reviews if r['split']=='development']; ar=[r for r in rels if r['split']=='development']
    coverage={}
    for c in range(1,22):
        coverage[str(c)]={'membership_positive':sum(c in r['classes'] and r['membership_status']=='confirmed' for r in active),'membership_negative':sum(c in r['classes'] and r['membership_status']=='rejected' for r in active),'relation_positive':sum(c in r['classes'] and r['status']=='confirmed' for r in ar),'relation_negative':sum(c in r['classes'] and r['status']=='rejected' for r in ar),'unresolved':sum(c in r['classes'] and r['membership_status'] not in {'confirmed','rejected'} for r in active)+sum(c in r['classes'] and r['status'] not in {'confirmed','rejected'} for r in ar)}
    report={'version':'3.2-diagnostic-v1','source_stage31_sha':'cc6eb7e846034bc5277ea33dc61232d9c5b1b280','source_rows':len(orig),'source_scientific_status':count(x['scientific_status'] for x in ledger),'source_etalon_preserved':True,'reviewed_total':len(reviews),'reviewed_status':count(r['membership_status'] for r in reviews),'development_status':count(r['membership_status'] for r in active),'development_by_language':{l:count(r['membership_status'] for r in active if r['language']==l) for l in LANG},'development_families':len({r['family_id'] for r in active}),'development_by_family':{f:count(r['membership_status'] for r in active if r['family_id']==f) for f in sorted({r['family_id'] for r in active})},'difficulty_negative':count(r['difficulty'] for r in active if r['membership_status']=='rejected'),'correspondence_status':count(r['correspondence_status'] for r in active),'origins':count(r['origin'] for r in active),'positive_spelling_not_in_working_etalon':[r['id'] for r in active if r['membership_status']=='confirmed' and not r['working_spelling_present']],'positive_nonrepresentative_source_candidates':[r['id'] for r in active if r['membership_status']=='confirmed' and 'member' in r['source_role_candidates']],'source_receipts':len(sources),'quarantined_case_ids':withheld,'quarantined_relations':len(rels)-len(ar),'relation_status':count(r['status'] for r in ar),'source_link_issues':len(link_issues),'classes':coverage,'candidate_frame':len(frame_rows),'frame_by_language':count(x['language'] for x in frame_rows),'frame_by_origin':count(o for x in frame_rows for o in x['origins']),'frame_excluded_hits':dict(excluded),'sample_strata':strata,'sample_n':len(samples),'sample_status':'all pending; no estimate','prior_diagnostic_assertions':len(old),'independent_test':{'families':0,'nominal_missing_groups':28,'planning_scenario_missing_groups':49,'status':'blocked_no_independent_custodian_or_sealed_storage'},'all_normative_kinds_verified':False,'gold_release':False}
    write(out/'report.json',report)
    write(out/'SHA256SUMS.json',{p.name:sha(p) for p in sorted(out.iterdir()) if p.is_file()})
    for n,h in read(db/'SHA256SUMS.json').items(): assert sha(db/n)==h,n
    return report
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('source',type=Path);a.add_argument('output',type=Path);args=a.parse_args()
    print(json.dumps(build(args.source,args.output),ensure_ascii=False,sort_keys=True))
