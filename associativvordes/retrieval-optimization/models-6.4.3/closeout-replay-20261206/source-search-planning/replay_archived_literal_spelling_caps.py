"""Reapply approved spelling envelopes to literal unresolved legacy competitors."""
import gzip
import json
from collections import defaultdict, Counter
from pathlib import Path
import sys

from automatic_frequency import recalc
from rank_closeout_frequency import compute, read, rows, digest, dump

TAGS = ('newer_open','outside_open')


def execute(current, original, freq, pack, outfile, role_gate=None, alias_packet=None, late_ceiling=None):
    rank=json.loads((current/'rank/receipt.json').read_text())
    path={'index':current/'index.sqlite','queue':current/'remaining.jsonl.gz','frequency':freq,
          'outside':pack.parent/'cross-source-model-frontier-ranking.jsonl.gz',
          'protected_aliases':pack/'protected-aliases-1.json',
          'ordinary_aliases':pack/'exact-owner-archive-aliases.jsonl.gz',
          'model_aliases':pack/'reviewed-latin-model-aliases-1.json',
          'inherited_role_gate':role_gate or pack/'exact-inherited-role-methodology-review.json.gz',
          'documentary_outside':original/'documentary-outside.jsonl.gz',
          'documentary_ceilings':pack/'documentary-exact-spelling-ceilings.jsonl.gz',
          'extended_outside':original/'extended-outside.jsonl.gz',
          'extended_ceilings':original/'extended-ceilings.jsonl.gz'}
    if alias_packet: path['outside_grammatical_alias']=alias_packet
    if late_ceiling: path['late_outside_source_ceiling']=late_ceiling
    assert all(rank['inputs'][k]==digest(v) for k,v in path.items())
    assert rank['output_sha256']['model-audit.jsonl.gz']==digest(current/'rank/model-audit.jsonl.gz')
    db=read(path['index']); fdb=read(freq)
    cfg=defaultdict(dict)
    for sid,language,body in db.execute('select id,language,payload from ipm_source'):
        assert fdb.execute('select payload from source where id=?',(sid,)).fetchone()==(body,)
        cfg[language][sid]=json.loads(body)['lock']
    wanted=set()
    for lang,raw in db.execute('select language,payload from model'):
        prior=json.loads(raw).get('prior_frontier') or {}
        for tag in TAGS:
            for row in prior.get(tag,[]):
                if row.get('scope') is None and isinstance(row.get('word'),str) and row['word']:
                    wanted.add((lang,row['word']))
    caps={}; proofs={}
    for lang,word in sorted(wanted):
        q=fdb.execute('select payload from spelling where language=? and word=?',(lang,word)).fetchone()
        if not q: continue
        data=json.loads(q[0]); mapping=data['sources']
        assert set(mapping)==set(cfg[lang])
        result,_=recalc(cfg[lang],{sid:value['IPM'] for sid,value in mapping.items()})
        assert result==data['F_spelling_bound']
        if result[1]>=100:continue
        records=dict((sid,[lower,upper]) for sid,lower,upper in db.execute(
            'select source_id,lower_ipm,upper_ipm from ipm_spelling where language=? and word=?',(lang,word)))
        assert records=={sid:v['IPM'] for sid,v in mapping.items()}
        caps[lang,word]=result[1]
        proofs[lang,word]={'language':lang,'word':word,
            'exact_approved_spelling_upper_F':result[1],
            'source_IPM_bounds':{sid:mapping[sid]['IPM'] for sid in sorted(mapping)},
            'corpus_pins':{sid:cfg[lang][sid]['sha256'] for sid in sorted(mapping)}}
    diag=[]
    counts, result, _=compute(path['index'],path['queue'],freq,path['outside'],
        protected_aliases=json.loads(path['protected_aliases'].read_text())['matched_protected_aliases'],
        ordinary_aliases=list(rows(path['ordinary_aliases'])),
        model_aliases=json.loads(path['model_aliases'].read_text())['canonical_model_aliases'],
        documentary_outside=path['documentary_outside'],documentary_ceilings=path['documentary_ceilings'],
        extended_outside=path['extended_outside'],extended_ceilings=path['extended_ceilings'],
        inherited_gate=path['inherited_role_gate'],prior_literal_bounds=caps,prior_literal_diagnostics=diag,outside_grammatical_alias=alias_packet,late_outside_source_ceiling=late_ceiling)
    old={x['model']:x for x in rows(current/'rank/model-audit.jsonl.gz')}
    assert set(old)=={r['model'] for r in result}
    changes=[]
    for r in result:
        was=old[r['model']]
        assert r['admitted_finite_winner']==was['admitted_finite_winner'] and r['global_certified']==was['global_certified']
        if r['finite_F']!=was['finite_F'] or len(r['prior_open'])!=len(was['prior_open']) or r['captured_finite_winner']!=was['captured_finite_winner']:
            changes.append({'model':r['model'],'old_F':was['finite_F'],'new_F':r['finite_F'],
                            'prior_open_before':len(was['prior_open']),'prior_open_after':len(r['prior_open']),
                            'captured_before':was['captured_finite_winner'],'captured_after':r['captured_finite_winner']})
    seen={(x['language'],x['word']) for x in diag}
    proof_rows=[proofs[k] for k in sorted(seen)]
    # Keep a reusable rank overlay; never replace the locked catalogue or claim a full frontier.
    model_ranks=outfile.with_name(outfile.name.removesuffix('.json.gz')+'-model-audit.jsonl.gz')
    dump(model_ranks,result)
    return dict(schema='stage643-reused-approved-literal-spelling-ceilings/1',input_index_sha256=rank['inputs']['index'],
        input_frequency_sha256=rank['inputs']['frequency'],overlay_model_audit_sha256=digest(model_ranks),narrowing_edges=len(diag),strictly_dominated_edges=sum(x['strictly_dominated'] for x in diag),
        unique_proof_requests=len(proof_rows),duplicate_research_avoided=len(diag)-len(proof_rows),
        acted_on_source_spellings=proof_rows,proof_edges=diag,changed_rank_models=changes,
        visible_changes_before_after={k:[rank['counts'][k],counts[k]] for k in ('admitted_finite_winners','captured_finite_winners','globally_certified')},
        membership_changes=0,model_binding_changes=0,frequency_changes=0,stage_completed=False)


if __name__=='__main__':
    args=tuple(map(Path,sys.argv[1:]))
    outfile=args[4]
    report=execute(*args)
    outfile.write_bytes(gzip.compress((json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode(),mtime=0))
    print({k:v for k,v in report.items() if not isinstance(v,list)})
