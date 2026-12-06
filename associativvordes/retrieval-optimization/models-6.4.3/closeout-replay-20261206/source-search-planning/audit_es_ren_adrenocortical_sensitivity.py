"""Read-only pinned counterfactual for two Spanish recipient senses sharing historical sensatio."""
from pathlib import Path
import gzip
import json
import sys
import tempfile

from rank_closeout_frequency import compute, read, rows, dump, digest

ROWS = {"et11:membership:13219": ("adrenocortical","et11:lexeme:13219","et11:sense:13219","archival_diagnostic")}
PATHS = {"adreno_from_adrenal_earlier_renalis": "stage643:model:ren:es:latin-pivot:renalis", "direct_renal_prefix": "counterfactual:es:ren:direct-learned-prefix:ad-ren"}
FAMILY="et11:family:ren"; LANG="es"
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
            'adreno_from_adrenal': ["https://fadavispt.mhmedical.com/content.aspx?bookid=3587&sectionid=299190247",
              "https://spellingbee.com/sites/default/files/inline-files/Merriam-Webster%27s%20Dictionary%20of%20Prefixes%2C%20Suffixes%20and%20Combining%20Forms.pdf#page=4",
              "https://www.cun.es/diccionario-medico/terminos/adenoma-adrenal"],
            'direct_learned_segmentation_and_recipient': ["https://www.cun.es/diccionario-medico/terminos/carcinoma-adrenocortical",
              "https://www.cancer.gov/espanol/publicaciones/diccionarios/diccionario-cancer/def/adrenocortical",
              "https://www.aeped.es/sites/default/files/anales/50-6-2.pdf#page=2"]},
            'claim':'All hypotheses conditional; modern Spanish exact sense confirmed, but an English donor morphological statement is not a Spanish loan-direction proof. No membership, binding, or frequency change; no A, final top five, or canonical writes claimed.'}

if __name__=="__main__":
    root,owner,freq,pack,out=map(Path,sys.argv[1:])
    x=run(root,owner,freq,pack)
    out.write_bytes(gzip.compress((json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode(),mtime=0))
