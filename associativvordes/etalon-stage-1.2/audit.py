#!/usr/bin/env python3
"""Independent structural/frequency audit. No automatic scientific labels.
Inputs: immutable stage 1.1 snapshot and original extracted rows, locked corpus bytes.
Outputs: audit findings, review ledger, family/language counts. Never edits the snapshot.
"""
import argparse, collections as C, csv, hashlib, json, math, os, re, sys, tempfile, unicodedata
from decimal import Decimal
from pathlib import Path
LANG=('en','de','fr','es','it','ru')
WEIGHTS={'subtitles':.30,'normative':.30,'web':.30,'mixed':.10}
BASE='f31c799cc43341cc7f977df8677549de8db79504'
def digest(b):return hashlib.sha256(b).hexdigest()
def emit(path,obj,lines=False):
    path.parent.mkdir(parents=True,exist_ok=True)
    b=(''.join(json.dumps(x,ensure_ascii=False,sort_keys=True,allow_nan=False)+'\n' for x in obj) if lines else json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_bytes(b);os.replace(tmp,path)
def read(db,n):return [json.loads(x) for x in (db/(n+'.jsonl')).open(encoding='utf-8')]
def dec(x):
    if x is None:return None
    d=Decimal(str(x))
    if not d.is_finite() or d<0:raise ValueError('invalid IPM: '+str(x))
    return d
def interval(row):
    if row.get('identity_conflict') or row['status']=='unavailable':return Decimal(0),None
    lo,hi=dec(row['ipm_min']),dec(row['ipm_max'])
    if lo is not None and hi is not None and lo>hi:raise ValueError('reversed IPM')
    return lo or Decimal(0),hi
def freq_score(x):return min(100.,100.*math.log1p(float(x))/math.log(301))
def score(rows,expected):
    by=C.defaultdict(list)
    for r in rows:by[r['category']].append(interval(r))
    if C.Counter({k:len(v) for k,v in by.items()})!=expected:raise ValueError('source coverage mismatch')
    denom=sum(WEIGHTS[k] for k in expected)
    lower=upper=0.
    for k in sorted(by):
        rr=by[k];l=sum(x[0] for x in rr)/len(rr)
        u=None if any(x[1] is None for x in rr) else sum(x[1] for x in rr)/len(rr)
        w=WEIGHTS[k]/denom
        lower+=w*freq_score(l);upper+=w*(100. if u is None else freq_score(u))
    return lower,upper
def possible(scores):
    boundary=max(x[0] for x in scores.values())
    return sorted(k for k,v in scores.items() if v[1]>=boundary)
def norm(s):return unicodedata.normalize('NFC',str(s).strip())
def folded(s):return norm(s).casefold()
def corpus_pairs(payload):
    """Known flat mappings, grouped mappings, explicit word/IPM records.
    Reject unknown shapes rather than silently dropping them."""
    def explicit(r):
        if not isinstance(r,dict):return None,None
        w=next((r[k] for k in ('word','lemma','form') if k in r and r[k] is not None),None)
        v=next((r[k] for k in ('ipm','IPM','frequency','freq') if k in r and r[k] is not None),None)
        return w,v
    if isinstance(payload,list):
        for r in payload:
            w,v=explicit(r)
            if w is None or v is None:raise ValueError('unknown list record')
            yield str(w),dec(v)
    elif isinstance(payload,dict):
        for k,r in payload.items():
            if not isinstance(r,dict):
                yield k,dec(r);continue
            w,v=explicit(r)
            if v is not None:
                yield str(w or k),dec(v);continue
            for w,v in r.items():
                if isinstance(v,dict):_,v=explicit(v)
                if v is None:raise ValueError('unknown nested record')
                yield w,dec(v)
    else:raise ValueError('unsupported corpus shape')
def match_index(exact,fold,word):
    k=norm(word); variants=fold.get(folded(k),{})
    if not variants:return 'absent',[]
    # Even exact matches retain case variants; identity is not inferred.
    values=sorted({v for vv in variants.values() for v in vv})
    if len(variants)>1 or len(values)>1:return 'ambiguous_case_or_duplicate',values
    return ('exact' if k in exact else 'case_variant_only'),values
def corpus_audit(repo,sources,frequency,lexemes,out):
    by=C.defaultdict(list)
    for r in frequency:by[r['source_id']].append(r)
    results=[];findings=[];new=[];observations=[]
    for sid,s in sorted(sources.items()):
        if s['kind']!='frequency_list':continue
        p=repo/s['repository_path'];report={'source_id':sid,'name':s['name'],'category':s['category'],'language':s['language'],'expected_blob':s['git_blob_sha'],'missing_policy':s['missing_policy']}
        try:
            b=p.read_bytes()
            git=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
            report.update(actual_blob=git,sha256=digest(b),bytes=len(b))
            if git!=s['git_blob_sha']:raise ValueError('locked Git blob mismatch')
            # Keep only candidate spellings in memory, but inspect the entire source.
            wanted={folded(r['lookup_form'] or lexemes[r['lexeme_id']]['lemma_candidate']) for r in by[sid]}
            exact=C.defaultdict(set);fold=C.defaultdict(lambda:C.defaultdict(set));count=0;zero=0
            def reject_duplicate_keys(pairs):
                result={}
                for k,v in pairs:
                    if k in result:raise ValueError('duplicate raw JSON key: '+str(k))
                    result[k]=v
                return result
            payload=json.loads(b,parse_float=Decimal,object_pairs_hook=reject_duplicate_keys)
            for w,v in corpus_pairs(payload):
                if v is None:raise ValueError('null frequency')
                count+=1;zero+=v==0
                k=norm(w);f=folded(k)
                if f in wanted:exact[k].add(v);fold[f][k].add(v)
            report.update(parsed_records=count,explicit_zero_rows=zero,reported_records=s['record_count'],top_level_count=len(payload),status='parsed')
            if count!=s['record_count']:raise ValueError('parsed record count mismatch')
            stats=C.Counter()
            for r in by[sid]:
                word=r['lookup_form'] or lexemes[r['lexeme_id']]['lemma_candidate']
                state,values=match_index(exact,fold,word);stats['lookup:'+state]+=1
                variants={k:[str(v) for v in sorted(vv)] for k,vv in sorted(fold.get(folded(word),{}).items())}
                # Independent observations concern the spelling query only.
                # Preserve old values; archive matches are candidates pending lemma identity.
                full=s['missing_policy'].startswith('observed zero in full')
                lo=hi=ipm=None;ostatus='ambiguous_or_unverified_identity'
                if r.get('identity_conflict'):ostatus='identity_conflict'
                elif state=='exact':
                    ipm=lo=hi=str(values[0]);ostatus='observed_spelling'
                elif state=='absent' and full:
                    ipm=lo=hi='0';ostatus='observed_zero_spelling'
                elif state=='absent':
                    lo='0';ostatus='truncated_or_unknown_absence'
                observations.append({'frequency_id':r['id'],'membership_id':r['membership_id'],'source_id':sid,'source_sha256':report['sha256'],'source_git_blob_sha':git,'lookup':word,'lookup_state':state,'matched_spellings':variants,'observed_spelling_ipm':ipm,'ipm_min':lo,'ipm_max':hi,'status':ostatus,'prior_status':r['status'],'prior_ipm':r['ipm'],'prior_ipm_min':r['ipm_min'],'prior_ipm_max':r['ipm_max'],'scope':'literal_spelling_query_not_sense_or_certified_lemma','lemma_identity_status':'requires_independent_review','membership_change':False})
                expected=dec(r['ipm'])
                issue=None
                if r.get('identity_conflict'):issue='source_identity_conflict'
                elif state=='ambiguous_case_or_duplicate':issue=state
                elif state=='case_variant_only':issue=state
                elif r['status']=='unavailable':
                    if state=='exact':issue='previously_unavailable_exact_candidate'
                elif state=='exact' and r['status']=='observed' and expected!=values[0]:issue='observed_ipm_mismatch'
                elif state=='exact' and r['status'] in ('observed_zero','truncated_absence') and values[0]>0:issue='positive_exact_value_vs_absence'
                elif state=='absent' and r['status']=='observed' and expected is not None and expected>0:issue='reported_positive_not_found'
                if issue:
                    stats['finding:'+issue]+=1
                    record={'frequency_id':r['id'],'membership_id':r['membership_id'],'source_id':sid,'lookup':word,'finding':issue,'prior_status':r['status'],'prior_ipm':r['ipm'],'candidate_ipm':[str(x) for x in values],'proposed_action':'review_identity_and_source_policy_before_correction'}
                    findings.append(record)
                    if r['status']=='unavailable' and values and any(x>0 for x in values):new.append(record)
            report['lookup_counts']=dict(stats)
            report['checked_pairs']=len(by[sid])
            # No inferred missing-list zeros, no sense-specific IPM or automatic corrections.
        except (OSError,ValueError,TypeError,ArithmeticError) as e:
            report.update(status='blocked',reason=str(e),checked_pairs=0)
        results.append(report)
    emit(out/'frequency_observations.jsonl',observations,True)
    emit(out/'corpus_findings.jsonl',findings,True)
    emit(out/'restoration_candidates.jsonl',new,True)
    emit(out/'corpus_report.json',results)
    return results,findings,observations
def audit(db,work,out,repo=None):
    names=('families','elements','archived_family_labels','lexemes','senses','memberships','models','representatives','correspondences','evidence','sources','frequency_records','frequency_aggregates','source_rows','decisions','issues','visible_entries','form_assertions','identifier_registry')
    tables={n:read(db,n) for n in names}
    idx={n:{r['id']:r for r in rr} for n,rr in tables.items()}
    errors=[];notes=[]
    def check(ok,code,**kw):
        if not ok:errors.append({'code':code,**kw})
    for n in names:check(len(idx[n])==len(tables[n]),'duplicate_id',table=n)
    sums=json.loads((db/'SHA256SUMS.json').read_text())
    check(set(sums)=={p.name for p in db.iterdir() if p.is_file()}-{'SHA256SUMS.json'},'manifest_file_set')
    for f,h in sums.items():check(digest((db/f).read_bytes())==h,'checksum',file=f)
    source=idx['sources'];fam=idx['families'];lex=idx['lexemes'];mem=idx['memberships'];models=idx['models'];sense=idx['senses']
    check(len(fam)==140,'family_count',actual=len(fam))
    check({x['ordinal'] for x in fam.values()}==set(range(1,141)),'family_ordinals')
    labels=set(fam)|set(idx['archived_family_labels'])
    targets={'element_id':'elements','lexeme_id':'lexemes','sense_id':'senses','model_id':'models','membership_id':'memberships','correspondence_id':'correspondences','source_id':'sources','frequency_id':'frequency_records','family_id':'families','mapped_current_family_id':'families','evidence_ids':'evidence','candidate_membership_ids':'memberships','example_membership_ids':'memberships','lexeme_ids':'lexemes','membership_ids':'memberships'}
    def walk(v,owner):
        if isinstance(v,dict):
            for k,x in v.items():
                if k in ('raw','raw_text'):continue
                if x is not None and (k in targets or k=='family_label_id'):
                    allowed=labels if k=='family_label_id' else idx[targets[k]]
                    for y in (x if isinstance(x,list) else [x]):check(y in allowed,'dangling_reference',owner=owner,field=k,target=y)
                elif isinstance(x,(dict,list)):walk(x,owner)
        elif isinstance(v,list):
            for x in v:walk(x,owner)
    for n,rr in tables.items():
        for r in rr:walk(r,r['id'])
    # Independent byte-preserving comparison with current embedded TSVs.
    raw={}
    for file in ('registry_ipm_updated.tsv','removed_ipm_updated.tsv'):
        with (work/'raw'/file).open(encoding='utf-8-sig',newline='') as f:
            for i,r in enumerate(csv.DictReader(f,delimiter='\t'),1):
                check(r['id'] not in raw,'duplicate_source_row',row=r['id'])
                raw[r['id']]=(file,i,r)
    imported={}
    for r in tables['source_rows']:
        key=r['raw']['id'];check(key not in imported,'duplicate_imported_row',row=key);imported[key]=r
        check(key in raw and raw[key]==(r['locator']['file'],r['locator']['row'],r['raw']),'source_row_changed',row=key)
    check(set(imported)==set(raw),'source_rows_missing_or_added')
    current={x['id'] for x in mem.values() if x['status']=='working_included'}
    check(len(current)==8842 and len(mem)-len(current)==4398,'source_count')
    # Every language must have exactly the declared corpus list set.
    sources_by_lang=C.defaultdict(set);expected=C.defaultdict(C.Counter)
    for sid,s in source.items():
        if s['kind']=='frequency_list':
            check(s['language'] in LANG and s['category'] in WEIGHTS,'source_language_category',source=sid)
            sources_by_lang[s['language']].add(sid);expected[s['language']][s['category']]+=1
    check(sum(map(len,sources_by_lang.values()))==23,'corpus_count')
    byfreq=C.defaultdict(list);pairs=set()
    for r in tables['frequency_records']:
        key=(r['membership_id'],r['source_id'])
        check(key not in pairs,'duplicate_frequency_pair',frequency=r['id']);pairs.add(key);byfreq[key[0]].append(r)
        s=source.get(key[1],{});m=mem.get(key[0],{})
        check(r['lexeme_id']==m.get('lexeme_id') and r['category']==s.get('category') and lex.get(r['lexeme_id'],{}).get('language')==s.get('language'),'frequency_context_mismatch',frequency=r['id'])
        try:
            lo,hi,ipm=map(dec,(r['ipm_min'],r['ipm_max'],r['ipm']))
            check(lo is None or hi is None or lo<=hi,'frequency_interval',frequency=r['id'])
            if r['status']=='unavailable':check(ipm is None and lo is None and hi is None,'unavailable_as_number',frequency=r['id'])
            if r['status']=='observed_zero':check(lo==hi==0,'zero_interval',frequency=r['id'])
            if r['status']=='observed':check(ipm==lo==hi and ipm is not None,'observed_interval',frequency=r['id'])
            if r['status']=='truncated_absence':
                # Unknown cutoff has no justified finite bound. Retain the null upper bound.
                check(lo in (None,Decimal(0)),'truncation_lower_bound',frequency=r['id'])
                if hi is None:
                    check('cutoff unknown' in s.get('missing_policy',''),'unexplained_unknown_truncation_bound',frequency=r['id'])
                    notes.append({'code':'truncation_cutoff_unknown','frequency_id':r['id'],'source_id':r['source_id'],'prior_ipm_min':r['ipm_min'],'prior_ipm_max':r['ipm_max'],'policy':s.get('missing_policy')})
        except (ValueError,ArithmeticError):check(False,'invalid_frequency_number',frequency=r['id'])
    agg={r['membership_id']:r for r in tables['frequency_aggregates']}
    decisions={r['membership_id']:r for r in tables['decisions']}
    check(len(agg)==len(tables['frequency_aggregates'])==len(mem),'aggregate_cardinality')
    check(len(decisions)==len(tables['decisions'])==len(mem),'decision_cardinality')
    scores={};groups=C.defaultdict(list);ledger=[];stats=C.defaultdict(C.Counter)
    issues=C.defaultdict(list)
    for r in tables['issues']:
        if r.get('membership_id'):issues[r['membership_id']].append(r['code'])
    for mid,m in sorted(mem.items()):
        l=lex.get(m['lexeme_id'],{});lang=l.get('language');s=sense.get(m['sense_id'],{})
        check(lang in LANG,'invalid_language',membership=mid)
        check(s.get('lexeme_id')==m['lexeme_id'],'sense_lexeme_mismatch',membership=mid)
        check(m['scientific_label'] is None and decisions.get(mid,{}).get('gold_label') is None,'unexpected_gold_label',membership=mid)
        f=m['family_label_id'];on=mid in current
        check(not on or m['family_id']==f,'family_context_mismatch',membership=mid)
        c=m.get('correspondence_id')
        if c:
            r=idx['correspondences'].get(c,{})
            check((r.get('lexeme_id'),r.get('sense_id'),r.get('family_label_id'))==(m['lexeme_id'],m['sense_id'],f),'correspondence_context_mismatch',membership=mid)
        if m['model_id']:
            mm=models.get(m['model_id'],{})
            check(on and (mm.get('family_id'),mm.get('language'))==(f,lang),'model_context_mismatch',membership=mid)
            groups[m['model_id']].append(mid)
        check(not on or (m['role'] in ('base','unassigned'))==(m['model_id'] is None),'role_model_mismatch',membership=mid)
        rr=byfreq[mid]
        check({x['source_id'] for x in rr}==sources_by_lang[lang],'missing_or_extra_corpus',membership=mid)
        try:
            lo,hi=score(rr,expected[lang]);scores[mid]=(lo,hi)
            old=agg[mid]['recomputed']
            check(abs(lo-old['F_min'])<1e-8 and abs(hi-old['F_max'])<1e-8,'F_recalculation_disagrees',membership=mid,old=[old['F_min'],old['F_max']],new=[lo,hi])
            check(agg[mid]['sense_frequency'] is None,'unsupported_sense_frequency',membership=mid)
        except (ValueError,KeyError,ArithmeticError):check(False,'cannot_recompute_F',membership=mid)
        ev=[idx['evidence'].get(e,{}) for e in m['evidence_ids']]
        for e in ev:check(e.get('membership_id')==mid,'evidence_context_mismatch',membership=mid)
        why=list(issues[mid])
        if not s.get('gloss'):why.append('source_gloss_missing')
        if not c:why.append('source_correspondence_missing')
        if not any(e.get('formal_chain') for e in ev):why.append('formal_chain_missing')
        if not any(e.get('semantic_chain') for e in ev):why.append('semantic_chain_missing')
        if not any(e.get('references') for e in ev):why.append('citation_missing')
        if m['role']=='unassigned':why.append('model_unassigned')
        if any(x['status']=='unavailable' or x.get('identity_conflict') for x in rr):why.append('frequency_incomplete_or_conflicted')
        # Historical source assertions remain unreviewed, not adjudicated disputed.
        ledger.append({'membership_id':mid,'family_label_id':f,'language':lang,'lexeme_id':m['lexeme_id'],'sense_id':m['sense_id'],'lemma_candidate':l.get('lemma_candidate'),'source_working_status':m['status'],'independent_status':'not_reviewed','reason_codes':sorted(set(why+['independent_dictionary_and_derivation_review_required'])),'source_evidence_ids':m['evidence_ids'],'source_model_id':m['model_id'],'association_A':None,'association_P':None})
        st=stats[f,lang];st['source_memberships']+=1;st['source_active' if on else 'source_excluded']+=1;st['independent_not_reviewed']+=1
        st['source_lexeme_records']+=1;st['source_sense_records']+=1
        if on:st['active_'+str(m['role'])]+=1
        st['frequency_expected_pairs']+=len(sources_by_lang[lang]);st['frequency_observed_pairs']+=sum(x['status'] in ('observed','observed_zero') for x in rr)
        st['frequency_truncated_pairs']+=sum(x['status']=='truncated_absence' for x in rr)
        st['frequency_unavailable_pairs']+=sum(x['status']=='unavailable' for x in rr)
        st['frequency_identity_conflicts']+=sum(bool(x.get('identity_conflict')) for x in rr)
        st['source_evidence_records']+=len(ev);st['source_citation_present']+=any(bool(e.get('references')) for e in ev)
        st['source_formal_chain_present']+=any(bool(e.get('formal_chain')) for e in ev)
        st['source_semantic_chain_present']+=any(bool(e.get('semantic_chain')) for e in ev)
    reps=C.defaultdict(list)
    for r in tables['representatives']:reps[r['model_id']].append(r)
    candidates=[]
    for model,mm in sorted(models.items()):
        st=stats[mm['family_id'],mm['language']];st['source_models']+=1
        rr=reps[model];check(len(rr)==1,'representative_cardinality',model=model)
        if len(rr)!=1:continue
        r=rr[0];mid=r['membership_id'];members=groups[model]
        check(mid in members and mem.get(mid,{}).get('role')=='representative','representative_context_mismatch',model=model)
        check(sum(mem[x]['role']=='representative' for x in members)==1,'repeated_model_role',model=model)
        st['source_representatives']+=1
        if members and all(x in scores for x in members):
            poss=possible({x:scores[x] for x in members})
            state='unique_source_frequency_leader' if len(poss)==1 else 'interval_overlap_or_tie'
            if mid not in poss:state='source_representative_not_possible'
            st[state]+=1
            if poss!=[mid]:candidates.append({'model_id':model,'old_representative':mid,'possible_leaders':poss,'status':state,'scores':{x:list(scores[x]) for x in sorted(members)},'correction_status':'pending_independent_model_membership_and_frequency_review'})
    coverage=json.loads((db/'coverage.json').read_text())
    check(len(coverage)==140*6 and {(r['family_id'],r['language']) for r in coverage}=={(f,l) for f in fam for l in LANG},'family_language_coverage')
    for r in coverage:
        st=stats[r['family_id'],r['language']]
        check(r['active_count']==st['source_active'],'coverage_count_mismatch',family=r['family_id'],language=r['language'])
        check(r['visible_count']==st['active_representative']+st['active_base'],'visible_count_mismatch',family=r['family_id'],language=r['language'])
    for r in read(db,'spelling_index'):
        walk(r,'spelling_index')
    emit(out/'structural_errors.jsonl',errors,True);emit(out/'audit_notes.jsonl',notes,True);emit(out/'review_ledger.jsonl',ledger,True)
    emit(out/'representative_review.jsonl',candidates,True)
    reportrows=[]
    for f in sorted(labels):
        for l in LANG:
            if f not in fam and (f,l) not in stats:continue
            st=stats[f,l]
            reportrows.append({'family_label_id':f,'language':l,'current_family':f in fam,**{k:st[k] for k in ('source_memberships','source_active','source_excluded','source_lexeme_records','source_sense_records','source_models','source_representatives','active_base','active_unassigned','active_member','independent_not_reviewed','frequency_expected_pairs','frequency_observed_pairs','frequency_truncated_pairs','frequency_unavailable_pairs','frequency_identity_conflicts','source_evidence_records','source_citation_present','source_formal_chain_present','source_semantic_chain_present','unique_source_frequency_leader','interval_overlap_or_tie','source_representative_not_possible')},'independently_confirmed':0,'independently_excluded':0,'independently_disputed':0,'unique_real_lexemes':None,'independently_verified_evidence':0})
    emit(out/'family_language_report.jsonl',reportrows,True)
    corp,findings,observations=corpus_audit(repo,source,tables['frequency_records'],lex,out) if repo else ([],[],[])
    report={'base_commit':BASE,'stage':'1.2-audit-checkpoint','release_status':'blocked_pending_independent_linguistic_review','source_families':len(fam),'source_rows':len(raw),'source_active':len(current),'source_excluded':len(mem)-len(current),'source_models':len(models),'family_language_rows':sum(x['current_family'] for x in reportrows),'structural_errors':len(errors),'error_classes':dict(C.Counter(x['code'] for x in errors)),'audit_note_classes':dict(C.Counter(x['code'] for x in notes)),'review_ledger_rows':len(ledger),'independently_reviewed':0,'independently_confirmed':0,'independently_excluded':0,'review_reason_counts':dict(C.Counter(k for x in ledger for k in x['reason_codes'])),'representative_review_rows':len(candidates),'corpora_parsed':sum(x['status']=='parsed' for x in corp),'corpora_blocked':sum(x['status']=='blocked' for x in corp),'corpus_checked_pairs':sum(x['checked_pairs'] for x in corp),'corpus_findings':len(findings),'spelling_observation_rows':len(observations),'spelling_observation_statuses':dict(C.Counter(x['status'] for x in observations)),'corpus_finding_classes':dict(C.Counter(x['finding'] for x in findings)),'scientific_coverage':None,'source_coverage_scope':'locked document current TSV rows and stated corpus lists; no open-world completeness claim','calculation_selection_certified':False,'data_corrections_applied':0,'production_changed':False}
    emit(out/'report.json',report);emit(out/'SHA256SUMS.json',{p.name:digest(p.read_bytes()) for p in sorted(out.iterdir()) if p.is_file() and p.name!='SHA256SUMS.json'})
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return int(bool(errors or any(x['status']=='blocked' for x in corp) or not repo))
def main():
    p=argparse.ArgumentParser();p.add_argument('--database',type=Path,required=True);p.add_argument('--work',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--repo',type=Path);a=p.parse_args()
    if a.output.exists():raise SystemExit('output must not exist; preserve previous audit')
    a.output.parent.mkdir(parents=True,exist_ok=True)
    import shutil
    tmp=Path(tempfile.mkdtemp(prefix='.audit-',dir=a.output.parent))
    try:
        rc=audit(a.database,a.work,tmp,a.repo);os.replace(tmp,a.output);return rc
    finally:
        if tmp.exists():shutil.rmtree(tmp)
if __name__=='__main__':raise SystemExit(main())
