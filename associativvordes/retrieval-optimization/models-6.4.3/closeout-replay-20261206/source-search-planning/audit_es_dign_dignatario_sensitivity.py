"""Read-only pinned counterfactual for two Spanish recipient senses sharing historical sensatio."""
from pathlib import Path
import gzip
import json
import sys
import tempfile

from rank_closeout_frequency import compute, read, rows, dump, digest

ROWS = {"et11:membership:3788": ("dignatario","et11:lexeme:3788","et11:sense:3788","archival_diagnostic")}
PATHS = {"learned_dignitas": "stage643:model:dign:es:latin-pivot:dignitas", "alemany_dignarse": "counterfactual:es:dign:latin-pivot:dignari", "frozen_direct_digno": "counterfactual:es:dign:native-suffix:-atario"}
FAMILY="et11:family:dign"; LANG="es"
def run(root,owner,freq,pack):
    rank=json.loads((root/"rank/receipt.json").read_text())
    idx=root/"index.sqlite"; queue=root/"remaining.jsonl.gz"
    paths={"index":idx,"queue":queue,"frequency":freq,"extended_outside":root/"extended-outside.jsonl.gz",
           "extended_ceilings":root/"extended-ceilings.jsonl.gz","documentary_outside":root/"documentary-outside.jsonl.gz",
           "documentary_ceilings":pack/"documentary-exact-spelling-ceilings.jsonl.gz",
           "inherited_role_gate":pack/"exact-inherited-role-methodology-review.json.gz"}
    paths |= {'outside':pack.parent/'cross-source-model-frontier-ranking.jsonl.gz',
              'protected_aliases':pack/'protected-aliases-1.json',
              'ordinary_aliases':pack/'exact-owner-archive-aliases.jsonl.gz',
              'model_aliases':pack/'reviewed-latin-model-aliases-1.json'}
    assert all(rank["inputs"][k]==digest(v) for k,v in paths.items())
    idx_db=read(idx); old=read(owner)
    q={x['id']:x for x in rows(queue)}
    locked=[]
    for scope,(word,lexeme,sense_id,key) in ROWS.items():
        v=q[scope]
        assert not v["protected"] and (v['family'],v['language'],v['word'],v['lexeme'])==(FAMILY,LANG,word,lexeme)
        t=old if key=='archival_diagnostic' else idx_db
        d=json.loads(t.execute("select payload from "+key+" where id=?",(scope,)).fetchone()[0])
        assert (d['word'],d['lexeme_id'],d['sense_id'])==(word,lexeme,sense_id) and (d.get('family') or d.get('family_id'))==FAMILY
        assert not idx_db.execute('select 1 from binding where membership_id=?',(scope,)).fetchone()
        locked.append(dict(scope=scope,word=word,lexeme=lexeme,sense=d['sense_id'], family=FAMILY,language=LANG))
    def summarize(z):
        return {r['model']:{k:r[k] for k in ('finite_F','A','finite_P','admitted_finite_winner','finite_top_five','global_certified')}
                for r in z if (r['family'],r['language'])==(FAMILY,LANG)}
    out={'held':summarize(rows(root/'rank/model-audit.jsonl.gz'))}
    for hypothesis,model in PATHS.items():
        with tempfile.TemporaryDirectory() as work:
            filtered=Path(work)/'queue.jsonl.gz'
            dump(filtered,[x | {'alternative_models':[{'model':model}]} if key in ROWS else x for key,x in q.items()])
            treatment=[x | {'documented_model':model,'archive_membership_id':x['scope'] if x['scope'].startswith('et11:') else ''} for x in locked]
            _, result, _=compute(idx,filtered,freq,pack.parent/'cross-source-model-frontier-ranking.jsonl.gz',
                    scenario=treatment,protected_aliases=json.loads((pack/'protected-aliases-1.json').read_text())['matched_protected_aliases'],
                    ordinary_aliases=list(rows(pack/'exact-owner-archive-aliases.jsonl.gz')),
                    model_aliases=json.loads((pack/'reviewed-latin-model-aliases-1.json').read_text())['canonical_model_aliases'],
                    documentary_outside=paths['documentary_outside'],documentary_ceilings=paths['documentary_ceilings'],
                    extended_outside=paths['extended_outside'],extended_ceilings=paths['extended_ceilings'],
                    inherited_gate=paths['inherited_role_gate'])
            out[hypothesis]=summarize(result)
    def ranking(z):
        return {'winners':{m:r['admitted_finite_winner'] for m,r in z.items() if r['admitted_finite_winner'] is not None},
                'possible_top5':sorted(m for m,r in z.items() if r['finite_top_five']['possible_top5']),
                'certain_top5':sorted(m for m,r in z.items() if r['finite_top_five']['certain_in_finite_top5']),
                'global_certified':sorted(m for m,r in z.items() if r['global_certified'])}
    return {'schema':'stage643-exact-counterfactual/1','current_ranking':rank['inputs'],'identity':locked,'scenario_outcomes':out,
            'ranking_sets':{k:ranking(z) for k,z in out.items()},'model_targets':PATHS,
              'historical_primary_references': {
            'learned_dignitas': ["https://bibliamedieval.es/bibliateca.es/corominas/DATA/HTML/digno.html",
              "https://lalengua.es/palabra/dignatario"],
            'alemany_dignarse': ["https://apps2.rae.es/BRAE_DB_PDF/TOMO_IV/XX/Alemany_564_597.pdf#page=31"],
            'exact_recipient': ["https://dle.rae.es/dignatario"]},
            'frozen_editorial_scope':{'edition_sha256':'206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1','source_line':143498,'sense_slot':0,'raw_sha256':'413fe65267400dbc12cea1c18a94215ceb911d9d699d005cd2a371af928eb5f5','trimmed_sha256':'0ebcdbe2c49891d653d7fb90ba07f0fb0672b25da091838ca4496d5364a8b64f','qualification':'head/sense matches; native direct digno + -atario field does not cite historical attestation, do not claim independent competing source of chronology'},
            'claim':'All hypotheses conditional; strongest diachronic Corominas assigns dignitas, but Alemany explicitly assigns dignarse as actual source, so no binding. No writes or A/final top-five claim.'}

if __name__=="__main__":
    root,owner,freq,pack,out=map(Path,sys.argv[1:])
    x=run(root,owner,freq,pack)
    out.write_bytes(gzip.compress((json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode(),mtime=0))
