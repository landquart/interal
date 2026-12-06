"""Final corpus rank, historical alternatives, and non-mutating NAV impact."""
import collections,gzip,json,sys,sqlite3,tempfile
from pathlib import Path
from automatic_frequency import canon,digest,dbread
from rank_closeout_frequency import compute,rows,dump
from heritage_adjudication import load,adjudicate,MODELS,SCOPE
BASE='66f7befd45ad1d22f3879a4a3b6d2a5a150a08d3ebc6ad6d18f767611556f037'
FINAL='a30d438c8be92559da8ca79dfee143c9cc0f3b0074d2223fb1079d52bfef53f9'
def run(current,base,freq,pack,fr,reuse,updated,prior_rank,nav,out):
    previous=current/'index.sqlite';index=updated/'index.sqlite';queue=current/'remaining.jsonl.gz';before=json.loads((current/'rank/receipt.json').read_text()); caps=json.loads(gzip.decompress((current/'caps.json.gz').read_bytes()));frproof=json.loads(gzip.decompress((fr/'proof.json.gz').read_bytes()));rproof=json.loads(gzip.decompress((reuse/'proof.json.gz').read_bytes()));old_receipt=json.loads((reuse/'receipt.json').read_text())
    assert digest(previous)==BASE==before['inputs']['index']==caps['input_index_sha256']==frproof['source_index_sha256']==rproof['source_index_sha256'];assert digest(index)==FINAL
    assert digest(queue)==before['inputs']['queue'] and digest(freq)==before['inputs']['frequency'] and digest(reuse/'proof.json.gz')==old_receipt['proof_sha256'] and digest(reuse/'model-audit.jsonl.gz')==old_receipt['rank_sha256']
    assert digest(fr/'model-audit.jsonl.gz')==rproof['prior_rank_sha256'] and digest(fr/'proof.json.gz')==rproof['prior_fr_proof_sha256']
    extra={(e['model'],e['key']):e['new_upper_F'] for e in frproof['edges']}
    for e in rproof['edges']:
        k=(e['model'],e['key']);extra[k]=min(extra.get(k,100),e['new_upper_F'])
    literal={(x['language'],x['word']):x['exact_approved_spelling_upper_F'] for x in caps['acted_on_source_spellings']}
    kwargs=dict(protected_aliases=json.loads((pack/'protected-aliases-1.json').read_text())['matched_protected_aliases'],ordinary_aliases=list(rows(pack/'exact-owner-archive-aliases.jsonl.gz')),model_aliases=json.loads((pack/'reviewed-latin-model-aliases-1.json').read_text())['canonical_model_aliases'],documentary_outside=base/'documentary-outside.jsonl.gz',documentary_ceilings=pack/'documentary-exact-spelling-ceilings.jsonl.gz',extended_outside=base/'extended-outside.jsonl.gz',extended_ceilings=base/'extended-ceilings.jsonl.gz',inherited_gate=pack/'exact-inherited-role-methodology-review-v6.json.gz',prior_literal_bounds=literal,outside_grammatical_alias=pack/'fr-two-outside-noun-canonical-aliases.jsonl.gz',late_outside_source_ceiling=pack/'fr-puritaine-exact-approved-book-upper.jsonl.gz',additional_outside_bounds=extra)
    def calc(path=index,**kw):return compute(path,queue,freq,pack.parent/'cross-source-model-frontier-ranking.jsonl.gz',**kwargs,**kw)
    counts,result,pending=calc();prior=json.loads((prior_rank/'receipt.json').read_text());assert digest(prior_rank/'model-audit.jsonl.gz')==prior['rank_sha256'];old=list(rows(prior_rank/'model-audit.jsonl.gz'));assert old==result
    out.mkdir(exist_ok=False);dump(out/'model-audit.jsonl.gz',result);dump(out/'pending-ranking-impact.jsonl.gz',pending)
    src=load(pack.parent/'owner-model-review.jsonl.gz');compare={}
    for name in (*MODELS,'thll_verbal_route'):
        normalized='alternative' if name=='thll_verbal_route' else name
        scenario=next(x for x in adjudicate(src,normalized) if x['scope']==SCOPE)
        if name=='thll_verbal_route':scenario.update(heritage_scenario=name,chain='heres/heredis → hereditas → hereditare → hériter → héritage')
        _,sc,_=calc(scenario=scenario)
        compare[name]=[x for x in sc if (x['family'],x['language'])==(scenario['family'],scenario['language'])]
    (out/'heritage-rank-scenarios.json').write_text(canon(compare)+'\n')
    # Do not change the original index. A sensitivity case withdraws only the
    # contested earlier bindings from the documented pool; no actual membership changes.
    held=json.loads(nav.read_text())['earlier_same_model_bindings_needing_boundary_audit'];assert len(held)==22
    db=dbread(index); audit=[]
    for r in held:
        row=db.execute('select m.lexeme_id,m.sense_id,m.family,m.language,b.model_id,b.F_lower,b.F_upper from membership m join binding b on m.id=b.membership_id where m.id=?',(r['scope'],)).fetchone();assert row and row[3:5]==(r['language'],r['model']);audit.append({**r,'lexeme':row[0],'sense':row[1],'F':list(row[5:]),'family':row[2]})
    db.close();mids={r['model'] for r in audit}
    # Exact per-model withdrawal sensitivity in the documented pool; outside and
    # pending scopes are deliberately not reclassified or declared excluded.
    by=collections.defaultdict(list)
    for r in audit:by[r['model']].append(r)
    scenario=[]
    for r in result:
        if r['model'] not in mids:continue
        drop={e['lexeme'] for e in by[r['model']]};retained=sorted(set(r['documented_lexemes'])-drop)
        scenario.append({'model':r['model'],'earlier_scopes':by[r['model']],'current_documented_winner':r['documented_winner'],'current_admitted_winner':r['admitted_finite_winner'],'current_captured_winner':r['captured_finite_winner'],'counterfactual_retained_documented_lexemes':retained,'current_winner_depends_on_flagged_members':r['documented_winner'] in drop,'counterfactual_no_documented_candidate':not retained,'decision':'owner_boundary_review_required','membership_changes':0})
    (out/'nav-boundary-sensitivity.json').write_text(canon(scenario)+'\n')
    groups=collections.defaultdict(list)
    for r in result:
        if r['finite_top_five'] is not None:groups[r['family'],r['language']].append(r)
    top=[]
    for (f,l),g in sorted(groups.items()):
        possible=[r['model'] for r in g if r['finite_top_five']['possible_top5']];certain=[r['model'] for r in g if r['finite_top_five']['certain_in_finite_top5']];
        top.append({'family':f,'language':l,'finite_model_count':len(g),'certain_in_finite_top5':certain,'possible_top5':possible,'unique_finite_top5':set(certain)==set(possible),'unbounded_horizon':True,'models':[{'id':r['model'],'F':r['finite_F'],'A':r['A'],'P':r['finite_P'],'captured_finite_winner':r['captured_finite_winner']} for r in g]})
    dump(out/'family-language-top5.jsonl.gz',top)
    receipt={'schema':'stage643-corpus-final-rank-and-sensitivity/1','input_index_sha256':FINAL,'rank_sha256':digest(out/'model-audit.jsonl.gz'),'counts':counts,'heritage_scenarios_sha256':digest(out/'heritage-rank-scenarios.json'),'nav_sensitivity_sha256':digest(out/'nav-boundary-sensitivity.json'),'top5_sha256':digest(out/'family-language-top5.jsonl.gz'),'top5_cases':len(top),'ambiguous_finite_top5':sum(not r['unique_finite_top5'] for r in top),'global_certified':0,'stage_completed':False}
    (out/'receipt.json').write_text(canon(receipt)+'\n');print(canon(receipt),flush=True)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
