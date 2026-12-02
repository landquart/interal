#!/usr/bin/env python3
"""Read-only acceptance audit. Archived labels and candidate retrieval are not membership gold."""
import argparse,collections as C,gzip,hashlib,json,pathlib as P,resource,sqlite3,time

def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def need(ok,what):
    if not ok: raise ValueError(what)
def main(a):
    t=time.monotonic(); receipt=json.loads(a.receipt.read_text()); freeze=json.loads(a.freeze.read_text()); pin=sha(a.db); need(pin==receipt['database_sha256'],'database lock')
    c=sqlite3.connect(a.db.resolve().as_uri()+'?mode=ro&immutable=1',uri=True); c.execute('pragma query_only=ON')
    def scalar(q): return c.execute(q).fetchone()[0]
    need(c.execute('pragma integrity_check').fetchone()==('ok',),'SQLite integrity'); need(not c.execute('pragma foreign_key_check').fetchall(),'foreign keys')
    decisions=dict(c.execute('select status,count(*) from effective_decision group by status')); need(decisions==receipt['effective_decisions_after'],'decision census')
    confirmed=scalar('select count(*) from owner_confirmed_membership'); need(confirmed==receipt['experimental_memberships_after'],'confirmed census')
    need(not scalar("select count(*) from owner_confirmed_membership m join owner_decision d on m.decision_id=d.id join owner_entry e on e.id=d.entry_id where d.status<>'eligible' or m.family_id<>d.family_id or m.language<>e.language or m.lexeme_id<>e.lexeme_id or m.sense_id<>e.sense_id"),'scope bindings')
    ledger={r['scope_id']:r for r in map(json.loads,a.ledger.open())}; need(sha(a.ledger)==receipt['original_ledger_sha256'],'ledger lock')
    states={i:(s,json.loads(p)) for i,s,p in c.execute('select * from batch_review_state')}; need(set(states)==set(ledger),'review scope coverage')
    evidence={r['evidence_id']:r for r in map(json.loads,gzip.open(a.evidence,'rt'))}; counts=C.Counter(); bindings=C.Counter(); missing_refs=[]; remaining=0
    for i,(s,p) in states.items():
        counts[s]+=1
        if s in ('owner_eligible','owner_excluded'): continue
        row=ledger[i]; need(s==row['status'],'unexpected decision '+i); remaining+=1
        bindings[s]+=bool(row.get('exact_reading_refs') or row.get('additional_reading_binding'))
        for k in ('exact_reading_refs','historical_witness_refs','morphology_refs','native_typed_edge_refs','other_reading_refs'):
            for e in row.get(k,[]):
                if e not in evidence: missing_refs.append((i,k,e))
    need(dict(counts)==receipt['review_state'] and remaining==receipt['other_review_records'],'review census')
    archive={r[0]:r[1:] for r in c.execute('select id,family,language,role,model_id,status from archival_diagnostic')}; models=C.Counter(); issues=[]; closed=selected=0
    for mid,f,l,s,p in c.execute('select * from archival_model_audit'):
        m=json.loads(p); models[s]+=1; closed+=bool(m.get('pool_closed')); selected+=bool(m.get('selected_membership'))
        for i in m.get('active_archive_ids',[])+m.get('excluded_or_transferred_ids',[]):
            if i not in archive or archive[i][:2]!=(f,l) or archive[i][2]=='base' or archive[i][3]!=mid: issues.append((mid,i))
    need(sum(models.values())==4362 and len(archive)==13240,'archive census'); need(not issues,'model scope integrity')
    coverage=C.defaultdict(lambda:[0,0]); langs=C.defaultdict(lambda:[0,0]); sym=C.defaultdict(lambda:[0,0]); misses=[]; labels=C.Counter()
    for r in map(json.loads,gzip.open(a.frozen,'rt')):
        if not r['registered']: continue
        v=c.execute('select mask from proposal where query=? and language=? and word=?',(r['query'],r['language'],r['word'])).fetchone(); mask=v[0] if v else 0
        hit=bool(mask if r['split']=='development' else mask&freeze['symmetric_mask']); sy=bool(mask&freeze['symmetric_mask']); need(hit==r['retrieved'],'frozen regression '+r['id'])
        for stat in (coverage[r['split']],langs[r['language']]): stat[0]+=int(hit); stat[1]+=1
        sym[r['split']][0]+=int(sy);sym[r['split']][1]+=1; labels[str(r.get('scientific_label'))]+=1
        if not hit: misses.append({k:r[k] for k in ('id','family','language','word','split')})
    need(dict(coverage)=={'development':[6292,7108],'internal_validation':[1552,1736]},'frozen totals')
    frequencies=C.Counter(); n=0
    for (p,) in c.execute('select payload from spelling_frequency'):
        x=json.loads(p); lo,hi=x['F']; need(0<=lo<=hi<=100,'F interval'); n+=1; frequencies[str(x.get('sense_IPM_certified'))]+=1
    pairs=scalar('select count(*) from effective_proposal'); queries=scalar('select count(*) from effective_query'); need(pairs==receipt['candidate_pairs_unchanged'] and queries==192,'candidate census'); c.close(); need(sha(a.db)==pin,'read-only invariant')
    result=dict(schema='stage64-acceptance-audit/1',database_sha256=pin,source_receipt_sha256=sha(a.receipt),frozen_rows_sha256=sha(a.frozen),evidence_sha256=sha(a.evidence),integrity=True,foreign_keys=True,read_only=True,queries=queries,candidate_pairs=pairs,decision_counts=decisions,experimental_memberships=confirmed,review_counts=dict(counts),remaining_scopes=remaining,existing_reading_bindings_in_remaining_scopes=dict(bindings),unresolved_evidence_references=missing_refs,archival_rows=len(archive),archival_models=sum(models.values()),model_states=dict(models),closed_models=closed,selected_representatives=selected,frequency_profiles=n,frequency_sense_certified_counts=dict(frequencies),retrieval_by_split=dict(coverage),retrieval_by_language=dict(langs),symmetric_retrieval_by_split=dict(sym),retrieval_misses=len(misses),archival_scientific_labels=dict(labels),independent_test_available=False,membership_precision=None,membership_recall=None,membership_f1=None,blockers=['no independent sealed labeled membership test','normative registry completeness unproved','model pools and representatives not validated','sense-specific frequency not certified','post-batch additional audit described by owner absent from recovered snapshot'],stage64_complete=False,production_changed=False,seconds=time.monotonic()-t,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    a.out.mkdir(parents=True,exist_ok=True); (a.out/'acceptance-receipt.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+'\n'); (a.out/'retrieval-misses.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in misses)); print(json.dumps({k:v for k,v in result.items() if k!='unresolved_evidence_references'},ensure_ascii=False,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('db','receipt','frozen','freeze','ledger','evidence','out'): p.add_argument(name,type=P.Path)
    main(p.parse_args())
