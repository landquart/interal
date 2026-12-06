"""Both coherent historical models of exactly three admitted Spanish senses, read-only."""
from pathlib import Path
import gzip
import json
import sys
import tempfile

from rank_closeout_frequency import compute, read, rows, dump, digest

ROWS = {
    "et11:membership:10741": ("asimilar", "et11:lexeme:10741", "et11:sense:10741"),
    "et11:membership:10742": ("asimilación", "et11:lexeme:10742", "et11:sense:10742"),
    "s642:membership:6ddbafcd969beb900c09d36e4e11d27d0b9bba8c1ecc6fd1b6ed756620017533":
      ("asimilable", "s642:lexeme:346bf9ae58270d8bbc0e1bf87fc73ff679db3074018b37335135e13fad44d894", None),
}
PATHS = {
    "Latin ad and similis with simultaneous lexical formation": "counterfactual:es:simil:prefix:direction:ad",
    "Simple simulo followed by later prefix": "stage643:model:simil:es:latin-pivot:simulo",
}
FAMILY="et11:family:simil"; LANG="es"
def run(root,owner,freq,pack):
    rank=json.loads((root/"rank/receipt.json").read_text())
    idx=root/"index.sqlite"; queue=root/"remaining.jsonl.gz"
    paths={"index":idx,"queue":queue,"frequency":freq,"extended_outside":root/"extended-outside.jsonl.gz",
           "extended_ceilings":root/"extended-ceilings.jsonl.gz","documentary_outside":root/"documentary-outside.jsonl.gz",
           "documentary_ceilings":pack/"documentary-exact-spelling-ceilings.jsonl.gz",
           "inherited_role_gate":pack/"exact-inherited-role-methodology-review.json.gz"}
    assert all(rank["inputs"][k]==digest(v) for k,v in paths.items())
    idx_db=read(idx); old=read(owner)
    q={x['id']:x for x in rows(queue)}
    locked=[]
    for scope,(word,lexeme,sense_id) in ROWS.items():
        v=q[scope]
        assert not v["protected"] and (v['family'],v['language'],v['word'],v['lexeme'])==(FAMILY,LANG,word,lexeme)
        t,key=(old,'archival_diagnostic') if sense_id else (idx_db,'intake_identity')
        d=json.loads(t.execute("select payload from "+key+" where id=?",(scope,)).fetchone()[0])
        assert (d['word'],d['lexeme_id'])==(word,lexeme) and (not sense_id or d['sense_id']==sense_id)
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
            treatment=[x | {'documented_model':model,'archive_membership_id':''} for x in locked]
            _, result, _=compute(idx,filtered,freq,pack.parent/'cross-source-model-frontier-ranking.jsonl.gz',
                    scenario=treatment,protected_aliases=json.loads((pack/'protected-aliases-1.json').read_text())['matched_protected_aliases'],
                    ordinary_aliases=list(rows(pack/'exact-owner-archive-aliases.jsonl.gz')),
                    model_aliases=json.loads((pack/'reviewed-latin-model-aliases-1.json').read_text())['canonical_model_aliases'],
                    documentary_outside=paths['documentary_outside'],documentary_ceilings=paths['documentary_ceilings'],
                    extended_outside=paths['extended_outside'],extended_ceilings=paths['extended_ceilings'],
                    inherited_gate=paths['inherited_role_gate'])
            out[hypothesis]=summarize(result)
    return {'schema':'stage643-exact-counterfactual/1','current_ranking':rank['inputs'],'identity':locked,'scenario_outcomes':out,
            'historical_primary_references':{'explicit_direct_ad_plus_similis':["https://bcs.fltr.ucl.ac.be/fe/33/Parasynthese1.pdf#page=10",
                   "https://www.treccani.it/vocabolario/assimilare/"],
                'older_distinct_prior_linguistic_analysis':["https://www.gaffiot.org/definition/assimilo"],
                'exact_recipient_lexemes':["https://dle.rae.es/asimilar","https://dle.rae.es/asimilaci%C3%B3n","https://dle.rae.es/asimilable"]},
            'claim':'Chronological priority supports formation directly from similis but cannot exclude an older unattested simple verb. No actual model, membership, association or protected decision is changed.'}
if __name__=="__main__":
    root,owner,freq,pack,out=map(Path,sys.argv[1:])
    x=run(root,owner,freq,pack)
    out.write_bytes(gzip.compress((json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode(),mtime=0))
