#!/usr/bin/env python3
"""Stage 3.1: conservative grouped work split of the pinned, NON-gold checkpoint.
No historical answers are a blind holdout. Outputs deterministic; no engine predictions.
"""
import argparse, collections as C, hashlib, itertools, json, math, statistics, unicodedata as U
from pathlib import Path
from urllib.parse import urldefrag

HERE=Path(__file__).resolve().parent
LANG=('en','de','fr','es','it','ru')
LG=dict(en='Germanic',de='Germanic',fr='Romance',es='Romance',it='Romance',ru='Slavic')
SEED='interal-stage-3.1-work-split-20261130-v1'
def J(p): return json.loads(p.read_text(encoding='utf-8'))
def R(p):
    with p.open(encoding='utf-8') as f: return [json.loads(x) for x in f if x.strip()]
def H(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()
def dump(p,x): p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8')
def lines(p,rows):
    with p.open('w',encoding='utf-8') as f:
        for row in rows:f.write(json.dumps(row,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
def norm(s):return U.normalize('NFC',str(s or '')).casefold().strip()
def folded(s):return ''.join(c for c in U.normalize('NFD',norm(s)) if U.category(c)!='Mn')
def count(xs):return dict(sorted(C.Counter(xs).items()))
def band(x,limits):
    return next((str(i) for i,l in enumerate(limits) if x<=l),str(len(limits)))
def groups(families,buckets):
    parent={x:x for x in families}
    def find(x):
        while parent[x]!=x:x=parent[x]
        return x
    def union(a,b):
        a,b=find(a),find(b)
        if a!=b:parent[max(a,b)]=min(a,b)
    pairs=C.defaultdict(C.Counter); overlap=[]
    for k,v in sorted(buckets.items()):
        if len(v)<2:continue
        vs=sorted(v)
        overlap.append({'channel':k[0],'key':list(k[1:]),'families':vs})
        for a,b in itertools.combinations(vs,2):
            union(a,b);pairs[a,b][k[0]]+=1
    comp=C.defaultdict(list)
    for f in sorted(families):comp[find(f)].append(f)
    gs=sorted(comp.values())
    return gs,[{'families':[a,b],'channels':dict(c)} for (a,b),c in sorted(pairs.items())],overlap
def stable_rank(group):return hashlib.sha256((SEED+'\0'+'\0'.join(group)).encode()).hexdigest()
def assign(gs,features,forced,target):
    # Deterministic greedy group-stratification, followed by exhaustive improving
    # one-group moves/swaps. Never cross a forced group; objective only metadata,
    # never algorithm accuracy. Internal validation, not a held-out test.
    candidates=[g for g in gs if not set(g)&forced]
    total=C.Counter()
    for f in features:total.update(features[f])
    def vec(g):
        c=C.Counter()
        for f in g:c.update(features[f])
        return c
    candidates=sorted(candidates,key=stable_rank);vv=[vec(g) for g in candidates]
    ratio=target/len(features)
    # Equal contribution per feature block, rather than high-count feature domination.
    blocks=count(k.split(':')[0] for k in total)
    weights={k:1/(blocks[k.split(':')[0]]*max(1,v)**2) for k,v in total.items()}
    def loss(c,n):
        return ((n-target)/max(1,target))**2*4+sum(weights[k]*(c[k]-ratio*v)**2 for k,v in total.items())
    chosen=set();c=C.Counter();n=0
    while True:
        old=loss(c,n);best=None
        for i,g in enumerate(candidates):
            if i in chosen:continue
            if n+len(g)>target:continue
            nn=n+len(g);cc=c+vv[i];score=loss(cc,nn)
            if best is None or (score,i)<(best[0],best[1]):best=(score,i,cc,nn)
        if best is None or (n>=target and best[0]>=old):break
        _,i,c,n=best;chosen.add(i)
    # One-for-one swaps with equal group size, strictly improving objective.
    while True:
        old=loss(c,n);best=None
        for i in sorted(chosen):
            for j,g in enumerate(candidates):
                if j in chosen or len(g)!=len(candidates[i]):continue
                cc=c.copy();cc.subtract(vv[i]);cc.update(vv[j]);score=loss(cc,n)
                if score<old-1e-14 and (best is None or (score,i,j)<best[:3]):best=(score,i,j,cc)
        if best is None:break
        _,i,j,c=best;chosen.remove(i);chosen.add(j)
    val={f for i in chosen for f in candidates[i]}
    return val,{'target_families':target,'actual_families':len(val),'eligible_groups':len(candidates),'objective':loss(c,n),'seed':SEED,'method':'greedy additive group feature balancing then strict improving equal-size swaps; target internal validation only'}
def build(root,out,history_extra=None):
    lock=J(HERE/'input-lock.json')
    for p,h in lock['files'].items():assert H(root/p)==h,p
    db=root/'rebuilt'
    for p,h in J(db/'SHA256SUMS.json').items():assert H(db/p)==h,p
    for p,h in J(root/'independent-decisions/SHA256SUMS.json').items():assert H(root/'independent-decisions'/p)==h,p
    D={p.stem:R(p) for p in sorted(db.glob('*.jsonl'))}
    F={x['id']:x for x in D['families']}; E={x['id']:x for x in D['elements']}
    L={x['id']:x for x in D['lexemes']}; S={x['id']:x for x in D['senses']}
    M={x['id']:x for x in R(root/'independent-decisions/effective_memberships.jsonl')}
    original={x['id']:x for x in D['memberships']}
    assert len(F)==140 and len(M)==len(original)==13240 and set(M)==set(original)
    assert sum(x['scientific_label']=='confirmed' for x in M.values())==2
    assert all(x['scientific_label'] in (None,'confirmed') for x in M.values())
    assert J(db/'report.json')['scientifically_validated'] is False
    A={x['id']:x['mapped_current_family_id'] for x in D['archived_family_labels']}
    def label_owner(x):return x if x in F else A.get(x)
    def owner(m):return m['family_id'] or label_owner(m['family_label_id'])
    MO={k:owner(x) for k,x in M.items()}
    aliases=C.defaultdict(set)
    for f,r in F.items():
        e=E[r['element_id']]
        for x in [e['form'],*e['previous_labels']]:aliases[norm(x)].add(f)
        if r['repository_family_alias_candidate']:aliases[norm(r['repository_family_alias_candidate'].split(':')[-1])].add(f)
    for r in D['archived_family_labels']:
        if r['mapped_current_family_id']:aliases[norm(r['source_family_id'])].add(r['mapped_current_family_id'])
    buckets=C.defaultdict(set)
    words=C.defaultdict(set); active=C.defaultdict(list); archive=C.defaultdict(list)
    for mid,m in M.items():
        f=MO[mid]
        if not f:continue
        l=L[m['lexeme_id']]
        (active if m['family_id'] else archive)[f].append(mid)
        for s in {l['lemma_candidate'],*l['lookup_forms']}:
            if not norm(s):continue
            words[l['language'],norm(s)].add(f)
            buckets['word',l['language'],norm(s)].add(f)
            buckets['accent_word',l['language'],folded(s)].add(f)
    for k,vs in aliases.items():buckets['alias',k].update(vs)
    # Exact dictionary entry IDs and source-resolved paths (not source independence).
    for r in D['evidence']:
        f=MO[r['membership_id']]
        if not f:continue
        for ref in r.get('references',[]):
            if ref.get('article_id'):
                ed=ref['raw'].split('@')[0].split(':')[0]
                buckets['article',ed,ref['article_id']].add(f)
            elif ref.get('raw','').startswith(('https://','http://')):
                # shared exact cited page is a risk, even if it is an affix entry;
                # no inference of linguistic equivalence.
                buckets['cited_url',urldefrag(ref['raw'])[0]].add(f)
    paths=R(root/'etymdb-evidence/etymdb_archived_path_recheck.jsonl')
    hist=R(root/'archive-evidence/archive_evidence_review.jsonl')
    path_count=C.Counter(); path_depth=C.defaultdict(list)
    for r in paths:
        f=MO[r['membership_id']]
        if not f:continue
        if M[r['membership_id']]['family_id']:
            path_count[f]+=1;path_depth[f].append(len(r['edges']))
        for e in r['edges']:
            if e['exact_record_match']:
                for k in [e['actual_child_id'],*e['actual_compatible_parent_ids']]:buckets['etymdb_node',k].add(f)
    anchor_report=J(root/'etymdb-evidence/etymdb_source_report.json')
    for form,ids in anchor_report['anchor_ids_by_family'].items():
        for f in aliases[norm(form)]:
            for k in ids:buckets['etymdb_node',str(k)].add(f)
    hist_by_mid={r['membership_id']:r for r in hist}
    for r in hist:
        f=MO[r['membership_id']]
        if not f:continue
        for e in r['archived_historical_paths']:
            if e['directional_chain_candidate'] and e['scope']=='original_anchor':
                buckets['historical_anchor',e['anchor_language'],norm(e['anchor'])].add(f)
    corr={r['id']:r for r in D['correspondences']}
    for mid,m in M.items():
        f=MO[mid]
        if f and m['family_id'] and m['correspondence_id']:
            r=corr[m['correspondence_id']]
            buckets['asserted_realization',L[r['lexeme_id']]['language'],norm(r['form'])].add(f)
    for r in D['form_assertions']:
        f=label_owner(r['family_label_id'])
        if f:
            for mid in r['example_membership_ids']:
                g=MO[mid]
                if g:buckets['explicit_form_example',r['id']].update([f,g])
    # Explicit model/representative ties are ownership constraints even if future
    # schemas permit cross-family links.
    modelowners={r['id']:r['family_id'] for r in D['models']}
    for r in D['representatives']:
        f=modelowners[r['model_id']]
        for mid in [r['membership_id'],*r['candidate_membership_ids']]:
            g=MO[mid]
            if g:buckets['representative_reference',r['id']].update([f,g])
    gs,pairs,overlap=groups(F,buckets)
    # Prior use: exact family/alias matches and lexical control overlaps.
    # These are conservative development exclusions, not evidence of false labels.
    exposure=C.defaultdict(list)
    def expose(form,reason,origin):
        for f in sorted(aliases.get(norm(form),())):
            exposure[f].append({'reason':reason,'locator':origin,'matched_form':form})
    H0=J(HERE/'history-evidence.json')
    for r in H0['sources']:
        for form in r['forms']:expose(form,r['classification'],r['sha']+':'+r['path'])
    audits=HERE.parent
    prev=J(audits/'associative-index-stage-2.3/exposure.json')
    actual={(E[r['element_id']]['id'],E[r['element_id']]['form']) for r in F.values()}
    old={(r['id'],r['form']) for r in prev['rows']}
    for r in prev['rows']:
        if r['status']!='pending_exposure_audit':expose(r['form'],'prior_exposure_quarantine','stage2.3/exposure.json')
    for r in R(audits/'associative-index-stage-2.2/reviewed-cases.jsonl'):
        for f in sorted(words.get((r['language'],norm(r['word'])),())):
            exposure[f].append({'reason':'potential_overlap_with_reviewed_lexical_case','locator':'stage2.2/'+r['case'],'matched_form':r['word']})
    for r in J(audits/'associative-index-stage-2.1/runtime.json')['cases']:
        expose(r['alias'],'prior_runtime_query','stage2.1/runtime.json:'+r['language'])
    for l in LANG:
        for g in J(audits/('associative-index-stage-2.2/models-'+l+'.json'))['results']:
            expose(g['root'],'prior_model_control','stage2.2/models-'+l+'.json')
            for r in g['rows']:
                for f in sorted(words.get((l,norm(r['word'])),())):
                    exposure[f].append({'reason':'potential_overlap_with_model_control','locator':'stage2.2/models-'+l+'.json','matched_form':r['word']})
    # Optional historical scanner result records structured family key hits only,
    # with locators. Each is a conservative development quarantine, not a claim
    # that the known correct answer was used.
    if history_extra:
        for r in J(history_extra)['hits']:expose(r['form'],'historical_structured_reference',r['locator'])
    forced=set(exposure)
    # Source-level profiles. Measured proxies explicitly not semantic A,
    # independent allomorph/sense/lexical-head identity or linguistic quality.
    fr={r['membership_id']:r for r in R(root/'frequency-overlay/conditional_frequency_aggregates.jsonl')}
    rep=C.Counter(modelowners[r['model_id']] for r in D['representatives'])
    evidence=C.Counter(); evidence_kinds=C.defaultdict(C.Counter)
    for r in D['evidence']:
        f=MO[r['membership_id']]
        if f and M[r['membership_id']]['family_id']:
            evidence[f]+=1;evidence_kinds[f][r['kind']]+=1
    src_by_mid={r['membership_id']:r['raw'] for r in D['source_rows']}
    profiles={};features={}
    for f in sorted(F):
        e=E[F[f]['element_id']];ids=active[f];ar=archive[f]
        lc=C.Counter(L[M[mid]['lexeme_id']]['language'] for mid in ids)
        mc=C.Counter(r['language'] for r in D['models'] if r['family_id']==f)
        forms=C.defaultdict(set);literal=0;unknown=0
        freq=[]; rare=0; uncertain=0;multi_gloss=C.defaultdict(set)
        quoted=0;hist_members=0;source_refs=0;weak=0;nonliteral=0
        for mid in ids:
            m=M[mid];l=L[m['lexeme_id']];c=corr.get(m['correspondence_id'])
            multi_gloss[l['language'],norm(l['lemma_candidate'])].add(norm(S[m['sense_id']]['gloss']))
            if not c:unknown+=1
            else:
                x=norm(c['form']);forms[l['language']].add(x)
                if x==norm(e['form']):literal+=1
                else:nonliteral+=1
            a=fr[mid];lo=a['conditional_F_min'];hi=a['conditional_F_max']
            if lo is not None and hi is not None:
                freq.append((lo,hi));rare+=hi<=25;uncertain+=lo!=hi
            else:uncertain+=1
            h=hist_by_mid[mid]
            quoted+=bool(h['archived_dictionary_quotations'])
            hist_members+=bool(h['archived_historical_paths'])
            weak+=any(x['weak_or_nondirectional_edge'] for x in h['archived_historical_paths'])
            source_refs+=bool(src_by_mid[mid].get('sources'))
        freq_mid=statistics.median((a+b)/2 for a,b in freq) if freq else None
        variants=sum(len(v) for v in forms.values())
        p={'family_id':f,'element_id':e['id'],'form':e['form'],'meaning':e['meaning'],'normative_kind':e['kind'],'reported_kind':e['reported_kind'],'length':len(e['form']),'languages':dict(sorted(lc.items())),'language_groups':sorted({LG[l] for l in lc}),
           'active_membership_rows':len(ids),'archive_scoped_rows':len(ar),'lexeme_records':len({M[mid]['lexeme_id'] for mid in ids}),'sense_records':len({M[mid]['sense_id'] for mid in ids}),
           'distinct_graphical_keys':len(multi_gloss),'models':sum(mc.values()),'models_by_language':dict(sorted(mc.items())),'representatives':rep[f],
           'conditional_literal_F_midpoint_median':freq_mid,'F_bounded_rows':len(freq),'F_interval_or_unknown_rows':uncertain,'F_upper_le_25_rows':rare,
           'asserted_realizations_by_language':{k:sorted(v) for k,v in sorted(forms.items())},'asserted_realization_language_keys':variants,'literal_target_form_rows':literal,'nonliteral_asserted_form_rows':nonliteral,'no_form_assertion_rows':unknown,
           'multiple_gloss_graphical_keys':sum(len(v)>1 for v in multi_gloss.values()),'evidence_assertions':evidence[f],'evidence_kinds':dict(evidence_kinds[f]),
           'archived_quotation_member_rows':quoted,'archived_path_member_rows':hist_members,'archived_weak_path_member_rows':weak,'rows_with_reported_sources':source_refs,'etymdb_rechecked_paths':path_count[f],'max_rechecked_path_edges':max(path_depth[f],default=0),
           'confirmed_scoped_memberships':sum(M[mid]['scientific_label']=='confirmed' for mid in ids),
           'normative_allomorph_count':None,'morphological_transparency':None,'semantic_transparency':None,'verified_homonymy_polysemy':None,'verified_historical_complexity':None,'independent_evidence_quality':None}
        profiles[f]=p
        # Coarse descriptive bins for balancing, not normative thresholds.
        features[f]=C.Counter({'families:all':1,'length:'+band(p['length'],[3,5]):1,'size:'+band(len(ids),[30,60,100]):1,'models:'+band(p['models'],[15,30,50]):1,
            'languages:'+str(len(lc)):1,'groups:'+str(len(p['language_groups'])):1,'kind:'+str(e['kind']):1,'F:'+('unknown' if freq_mid is None else band(freq_mid,[25,50,75])):1,
            'variant:'+band(variants,[6,12,24]):1,'nonliteral_share:'+band(nonliteral/max(1,len(ids)),[0,.25,.5]):1,'history:'+band(p['max_rechecked_path_edges'],[0,1,3]):1,
            'uncertainty:'+band(uncertain/max(1,len(ids)),[0,.25,.5]):1,'gloss:'+band(p['multiple_gloss_graphical_keys'],[0,1,3]):1,'evidence:'+band(quoted/max(1,len(ids)),[0,.25,.5]):1})
        for l in LANG:
            features[f]['lang_rows:'+l]=lc[l];features[f]['lang_models:'+l]=mc[l];features[f]['lang_presence:'+l]=int(l in lc)
    # 28 validation families (20% initial design) while all remaining families
    # are development. No historical family is eligible for independent test.
    val,algo=assign(gs,features,forced,28)
    split={f:'internal_validation' if f in val else 'development' for f in F}
    groupid={f:'g:'+hashlib.sha256('\0'.join(g).encode()).hexdigest()[:16] for g in gs for f in g}
    for g in gs:assert len({split[f] for f in g})==1
    assert not (val&forced)
    # All family-associated records keep original IDs. Unknown historical labels
    # are quarantined. Shared source descriptors are input metadata, not labels.
    own={}
    for f in F:own[f]=split[f];own[F[f]['element_id']]=split[f]
    for k,f in A.items():own[k]=split[f] if f else 'archive_quarantine'
    for mid,m in M.items():
        s=split[MO[mid]] if MO[mid] else 'archive_quarantine'
        for k in [mid,m['lexeme_id'],m['sense_id'],m['correspondence_id'],*m['evidence_ids']]:
            if k:
                assert k not in own or own[k]==s,k
                own[k]=s
    for k,f in modelowners.items():own[k]=split[f]
    for table in ('representatives','frequency_records','frequency_aggregates','decisions','source_rows','identifier_registry','visible_entries','form_assertions','issues'):
        for r in D[table]:
            keys=[r.get('membership_id'),r.get('model_id'),r.get('family_label_id')]
            os={own[k] for k in keys if k in own}
            # Unmapped archived label and an active model may not be joined.
            assert len(os)<=1,(table,r['id'],os)
            own[r['id']]=next(iter(os),'archive_quarantine')
    for r in D['sources']:own[r['id']]='shared_source_metadata'
    # Foreign key edges for record-level entities. A quarantine form assertion
    # can cite working membership IDs but must not be delivered to developers.
    quarantine_cross_refs=[]
    for table,rows in D.items():
        if table=='spelling_index':continue
        for r in rows:
            s=own[r['id']]
            for field in ('element_id','lexeme_id','sense_id','membership_id','model_id','correspondence_id','family_id','family_label_id','mapped_current_family_id','source_id','frequency_id','evidence_ids','candidate_membership_ids','example_membership_ids'):
                v=r.get(field)
                for k in (v if isinstance(v,list) else [v]):
                    if not k:continue
                    assert k in own,(table,r['id'],field,k)
                    if own[k] not in (s,'shared_source_metadata'):
                        if s=='archive_quarantine':quarantine_cross_refs.append([table,r['id'],field,k]);continue
                        if field=='example_membership_ids' and own[k]=='archive_quarantine':
                            # Retain form assertion with its owning family but quarantine
                            # the cross-reference from working exports (no label use).
                            quarantine_cross_refs.append([table,r['id'],field,k]);continue
                        raise AssertionError((table,r['id'],field,k,s,own[k]))
    # Preserve the data by reference; projection copies only owned rows; no test
    # label file exists. All current answers remain historically accessible.
    out.mkdir(parents=True,exist_ok=False)
    allocation=[{'family_id':f,'element_id':F[f]['element_id'],'form':profiles[f]['form'],'group_id':groupid[f],'split':split[f],'blind_test_eligible':False,'prior_specific_use_or_overlap':bool(exposure[f])} for f in sorted(F)]
    membership_sets={s:sorted(mid for mid in M if own[mid]==s) for s in ['development','internal_validation','archive_quarantine']}
    assert sum(map(len,membership_sets.values()))==len(M)
    own_rows=[{'id':k,'split':v} for k,v in sorted(own.items())]
    for table in D:
        if table!='spelling_index':assert all(r['id'] in own for r in D[table])
    def aggregate(fs):
        pr=[profiles[f] for f in fs];n=len(pr)
        return {'families':n,'groups':len({groupid[f] for f in fs}),'group_sizes':count(sum(groupid[f]==g for f in fs) for g in {groupid[f] for f in fs}),
          'languages_present_in_families':{l:sum(l in x['languages'] for x in pr) for l in LANG},'member_rows_by_language':{l:sum(x['languages'].get(l,0) for x in pr) for l in LANG},'models_by_language':{l:sum(x['models_by_language'].get(l,0) for x in pr) for l in LANG},
          'lengths':count(x['length'] for x in pr),'normative_kinds':count(str(x['normative_kind']) for x in pr),'reported_kinds':count(x['reported_kind'] for x in pr),'language_counts':count(len(x['languages']) for x in pr),'group_counts':count(len(x['language_groups']) for x in pr),
          'active_membership_rows':sum(x['active_membership_rows'] for x in pr),'scoped_archive_rows':sum(x['archive_scoped_rows'] for x in pr),'models':sum(x['models'] for x in pr),'confirmed':sum(x['confirmed_scoped_memberships'] for x in pr),
          'median_members_per_family':statistics.median(x['active_membership_rows'] for x in pr) if n else None,'max_members_per_family':max((x['active_membership_rows'] for x in pr),default=0),
          'feature_histogram':dict(sum((features[f] for f in fs),C.Counter())),
          'largest_group_share':max((sum(groupid[f]==g for f in fs) for g in {groupid[f] for f in fs}),default=0)/n if n else None}
    dev=sorted(set(F)-val); vv=sorted(val)
    stats={'all':aggregate(sorted(F)),'development':aggregate(dev),'internal_validation':aggregate(vv),'independent_test':aggregate([])}
    # Wilson worst-case half width for a binary group-level outcome, exact
    # sign-test power planning under independent nonzero paired differences.
    def wilson(n):
        z=1.959963984540054
        return z*math.sqrt(.25/n)/(1+z*z/n)**.5
    def sign_power(n,p):
        tail=lambda k,q:sum(math.comb(n,i)*q**i*(1-q)**(n-i) for i in range(k,n+1))
        k=next((k for k in range(n//2+1,n+1) if 2*tail(k,.5)<=.05),n+1)
        return tail(k,p)+sum(math.comb(n,i)*p**i*(1-p)**(n-i) for i in range(0,n-k+1))
    scenarios=[]
    for n in [28,43,97]:
        scenarios.append({'independent_groups':n,'worst_case_wilson_95_half_width':wilson(n),'paired_sign_power_if_win_probability_0.7':sign_power(n,.7),'paired_sign_power_if_win_probability_0.75':sign_power(n,.75)})
    power_required={str(p):next(n for n in itertools.count(1) if sign_power(n,p)>=.8) for p in [.7,.75,.8]}
    plan={'existing_blind_groups':0,'nominal_20_percent_new_test_groups_required':28,'nominal_new_test_families_at_least':28,'precision_scenarios':scenarios,'sign_test_n_for_80_percent_power_assumptions':power_required,
          'notes':'Planning scenarios, not acceptance thresholds. One group is one independent unit. Actual required N depends on pre-registered effect, family-level variance, ties and overlap. New groups may require multiple families. No independent validation of gold itself at present.'}
    manifest={'schema':1,'version':'3.1-work-split-v1','seed':SEED,'source_lock_sha256':H(HERE/'input-lock.json'),'history_evidence_sha256':H(HERE/'history-evidence.json'),'history_extra_sha256':H(history_extra) if history_extra else None,
              'scientific_gold':False,'independent_test_status':'deficit_no_certified_or_sealed_labels','independent_test_families':[],'algorithm':algo,'allocation':allocation,'group_count':len(gs),'prior_explicit_or_potential_families':len(forced),'forced_groups':len({groupid[f] for f in forced}),
              'archive_quarantine_membership_count':len(membership_sets['archive_quarantine']),'source_record_count':len(M),'source_family_count':len(F),'family_ledger_2_3_match':{'actual_only':sorted(actual-old),'prior_only':sorted(old-actual)},
              'disclaimer':'Internal validation only: historical labels accessible, historical use not exhaustively resolvable, no scientific gold release. No independently eligible existing family.'}
    dump(out/'manifest.json',manifest);dump(out/'profiles.json',profiles)
    dump(out/'overlaps.json',{'groups':[{'id':groupid[g[0]],'family_ids':g} for g in gs],'pairs':pairs,'keys':overlap,'channel_counts':count(x['channel'] for x in overlap),'unknown_head_identity':True,'scope':'potential leakage; no linguistic merges; literal forms, source records, historical path IDs, explicit cross-references, candidate realization and aliases'})
    dump(out/'exposure-audit.json',{'rows':[{'family_id':f,'status':'specific_or_potential_use' if exposure[f] else 'historical_use_unresolved','blind_eligible':False,'source_answers_previously_accessible':True,'evidence':exposure[f]} for f in sorted(F)],'unresolved_aliases':[{'form':form,'locator':r['sha']+':'+r['path']} for r in H0['sources'] for form in r['forms'] if not aliases.get(norm(form))],'limitations':H0['other_history']})
    dump(out/'statistics.json',{'stats':stats,'planning':plan,'profile_limits':'Lexeme/sense records provisional; model/source claims not validated. F is conditional literal observation. Morphological/semantic transparency, historical complexity, homonymy and actual allomorph counts unlabelled; no A/P or gold performance inferred. Language representation does not establish representativeness of vocabulary.'})
    dump(out/'ownership-summary.json',{'counts_by_split':count(own.values()),'membership_counts_by_split':{k:len(v) for k,v in membership_sets.items()},'quarantine_cross_references':quarantine_cross_refs,'shared_sources':len(D['sources']),'unmapped_archive_labels':sum(v is None for v in A.values()),'per_table_counts':{k:count(own[r['id']] for r in rows) for k,rows in D.items() if k!='spelling_index'}})
    lines(out/'ownership.jsonl',own_rows)
    for s, mids in membership_sets.items():
        dump(out/(s+'-membership-ids.json'),mids)
    dump(out/'SHA256SUMS.json',{p.name:H(p) for p in sorted(out.iterdir()) if p.is_file()})
    return manifest,stats
def main():
    a=argparse.ArgumentParser();a.add_argument('--checkpoint',required=True,type=Path);a.add_argument('--output',required=True,type=Path);a.add_argument('--history-extra',type=Path);x=a.parse_args()
    m,s=build(x.checkpoint,x.output,x.history_extra)
    print(json.dumps({'manifest':{k:v for k,v in m.items() if k!='allocation'},'split_counts':{k:{'families':v['families'],'groups':v['groups'],'memberships':v['active_membership_rows']} for k,v in s.items()}},ensure_ascii=False,sort_keys=True))
if __name__=='__main__':main()
