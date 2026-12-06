"""Nonmutating exact archived Spanish heterónimo two route assessment."""
from pathlib import Path
import gzip
import json
import sys
import tempfile

from rank_closeout_frequency import compute, read, rows, dump, digest

SCOPE = 'et11:membership:5350'
FAMILY = 'et11:family:hetero'
LANGUAGE = 'es'
ENGLISH = 'et11:membership:5323'
HYPOTHESES = {
    'english_form_or_formation_calque': 'counterfactual:es:hetero:english-pivot:heteronym',
    'english_sense_on_preexisting_spanish_form': 'counterfactual:es:hetero:semantic-calque-on-native-onym',
}


def run(current, original, owner, freq, pack):
    rank=json.loads((current/'rank/receipt.json').read_text())
    path={'index':current/'index.sqlite','queue':current/'remaining.jsonl.gz','frequency':freq,
          'outside':pack.parent/'cross-source-model-frontier-ranking.jsonl.gz',
          'protected_aliases':pack/'protected-aliases-1.json',
          'ordinary_aliases':pack/'exact-owner-archive-aliases.jsonl.gz',
          'model_aliases':pack/'reviewed-latin-model-aliases-1.json',
          'inherited_role_gate':pack/'exact-inherited-role-methodology-review.json.gz',
          'documentary_outside':original/'documentary-outside.jsonl.gz',
          'documentary_ceilings':pack/'documentary-exact-spelling-ceilings.jsonl.gz',
          'extended_outside':original/'extended-outside.jsonl.gz',
          'extended_ceilings':original/'extended-ceilings.jsonl.gz'}
    assert all(rank['inputs'][k]==digest(v) for k,v in path.items())
    db=read(path['index']); a=read(owner)
    archive=json.loads(a.execute('select payload from archival_diagnostic where id=?',(SCOPE,)).fetchone()[0])
    assert archive['family_id']==FAMILY and archive['language']==LANGUAGE and archive['word']=='heterónimo'
    assert archive['gloss']=='heteronym (word having the same spelling but different pronunciation)'
    eng=db.execute('''select m.language,m.family,b.model_id,json_extract(m.payload,'$.documented_first_component')
                      from membership m join binding b on m.id=b.membership_id where m.id=?''',(ENGLISH,)).fetchone()
    assert eng==('en',FAMILY,'stage643:model:hetero:en:native-compound:onym','onoma:lexical_compound')
    q=list(rows(path['queue'])); target,=[z for z in q if z['id']==SCOPE]
    assert not target['protected'] and target['lexeme']==archive['lexeme_id']
    assert not db.execute('select 1 from binding where membership_id=?',(SCOPE,)).fetchone()
    def summary(data):
        fields=('finite_F','finite_P','admitted_finite_winner','finite_top_five','global_certified')
        return {x['model']:{k:x[k] for k in fields} for x in data if (x['family'],x['language'])==(FAMILY,LANGUAGE)}
    out={'held':summary(rows(current/'rank/model-audit.jsonl.gz'))}
    for label,model in HYPOTHESES.items():
        with tempfile.TemporaryDirectory() as t:
            tmp=Path(t)/'scenario.jsonl.gz'
            dump(tmp,[x|{'alternative_models':[{'model':model}]} if x['id']==SCOPE else x for x in q])
            _, result,_=compute(path['index'],tmp,freq,path['outside'],
                scenario={'scope':SCOPE,'word':archive['word'],'lexeme':archive['lexeme_id'],
                          'sense':archive['sense_id'],'family':FAMILY,'language':LANGUAGE,
                          'documented_model':model,'archive_membership_id':SCOPE},
                protected_aliases=json.loads(path['protected_aliases'].read_text())['matched_protected_aliases'],
                ordinary_aliases=list(rows(path['ordinary_aliases'])),
                model_aliases=json.loads(path['model_aliases'].read_text())['canonical_model_aliases'],
                documentary_outside=path['documentary_outside'],documentary_ceilings=path['documentary_ceilings'],
                extended_outside=path['extended_outside'],extended_ceilings=path['extended_ceilings'],
                inherited_gate=path['inherited_role_gate'])
            out[label]=summary(result)
    return {'schema':'stage643-exact-recipient-route-hold/1','claim':'Spanish exact linguistic meaning is attested. The cited Spanish work adapts an identified English source in 2020, not proof of first Spanish form or general transfer. Neither donor form nor semantic extension is conclusively selected. No membership, binding, frequency, or production mutation.',
            'identity':{k:archive[k] for k in ('id','word','gloss','family_id','language','lexeme_id','sense_id','locator')},
            'replay_inputs':rank['inputs'],'historical_english_witness_scope':ENGLISH,'hypotheses':HYPOTHESES,'scenarios':out,
            'sources':{
             'exact_reading_in_spanish_and_documented_adaptation':'https://www.dspace.uce.edu.ec/bitstreams/a5d13cd9-66b3-4b92-9a6a-09ef62e7a701/download#page=48',
             'readings_distinguished_in_academic_spanish':'https://dle.rae.es/heter%C3%B3nimo',
             'original_english_dictionary_comparison':'https://upload.wikimedia.org/wikipedia/commons/5/58/The_Century_dictionary_-_an_encyclopedic_lexicon_of_the_English_language-_prepared_under_the_superintendence_of_William_Dwight_Whitney_%28IA_centurydictiopt100whituoft%29.pdf#page=126'}}
if __name__=='__main__':
    root,original,owner,freq,pack,out=map(Path,sys.argv[1:])
    x=run(root,original,owner,freq,pack)
    out.write_bytes(gzip.compress((json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode(),mtime=0))
