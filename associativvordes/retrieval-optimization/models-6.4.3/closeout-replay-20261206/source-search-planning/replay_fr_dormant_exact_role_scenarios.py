"""Read-only envelope for exact sleeping adjective, no assumed lexical formative."""
from pathlib import Path
import gzip
import json
import sys
import tempfile
import audit_es_asimil_compound_history_sensitivity as engine

def replay(root,owner,freq,pack):
    c=engine.read(owner)
    scope="et11:membership:3877"; row=json.loads(c.execute("select payload from archival_diagnostic where id=?",(scope,)).fetchone()[0])
    if (row['word'],row['gloss'],row['sense_id'])!=("dormant","Qui dort.","et11:sense:3877"):
        raise ValueError('archival reading drift')
    engine.LANG="fr"
    engine.FAMILY="et11:family:dorm"
    engine.ROWS={scope:("dormant","et11:lexeme:3877","et11:sense:3877")}
    engine.PATHS={"Counterfactual independent lexicalized -ant adjective":"counterfactual:fr:dorm:lexicalized-participle:-ant"}
    result=engine.run(root,owner,freq,pack)
    result.pop('historical_primary_references',None)
    with tempfile.TemporaryDirectory() as work:
        queue=Path(work)/'hypothetical.jsonl.gz'
        orig=list(engine.rows(root/'remaining.jsonl.gz'))
        assert sum(x['id']==scope for x in orig)==1
        engine.dump(queue,[x for x in orig if x['id']!=scope])
        _,rr,_=engine.compute(root/'index.sqlite',queue,freq,pack.parent/'cross-source-model-frontier-ranking.jsonl.gz',
            protected_aliases=json.loads((pack/'protected-aliases-1.json').read_text())['matched_protected_aliases'],
            ordinary_aliases=list(engine.rows(pack/'exact-owner-archive-aliases.jsonl.gz')),
            model_aliases=json.loads((pack/'reviewed-latin-model-aliases-1.json').read_text())['canonical_model_aliases'],
            documentary_outside=root/'documentary-outside.jsonl.gz',documentary_ceilings=pack/'documentary-exact-spelling-ceilings.jsonl.gz',
            extended_outside=root/'extended-outside.jsonl.gz',extended_ceilings=root/'extended-ceilings.jsonl.gz',
            inherited_gate=pack/'exact-inherited-role-methodology-review.json.gz')
    assert all(not x['global_certified'] for x in rr)
    result['scenario_outcomes']['Counterfactual no independent derivative competitor']={
        r['model']:{k:r[k] for k in ('finite_F','A','finite_P','admitted_finite_winner','finite_top_five','global_certified')}
        for r in rr if r['family']==engine.FAMILY and r['language']=='fr'}

    result['identity'][0].update(frozen_gloss=row['gloss'],frozen_locator=row['locator'])
    result['sources']={"TLFi_distinct_grammatical_and_lexical_readings":"https://www.cnrtl.fr/definition/dormant/adjectif",
                       "Academie_exact_literal_adjective":"https://www.dictionnaire-academie.fr/article/A9D3069"}
    result['claim']='Archives and both dictionary descriptions isolate a lexical adjectival literal sense distinct from simple present-participle usage. They do not show whether an independent first significant lexical formative exists under project rules. The held observation stays in rank competition. No related architectural noun, different passive or figurative use, fabricated in- prefix, or passive-frequency point is implied.'
    return result

if __name__=="__main__":
    root,owner,freq,pack,out=map(Path,sys.argv[1:])
    out.write_bytes(gzip.compress((json.dumps(replay(root,owner,freq,pack),ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode(),mtime=0))
