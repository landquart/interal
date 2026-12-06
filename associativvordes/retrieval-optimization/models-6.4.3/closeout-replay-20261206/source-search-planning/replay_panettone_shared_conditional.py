"""Nonmutating three-language exact archived panettone shared-route assessment."""
from pathlib import Path
import gzip
import json
import sys
import tempfile

from rank_closeout_frequency import compute, read, rows, dump, digest

expect={'it':'13060','fr':'13019','es':'13045'}
FAMILY='et11:family:pan'
routes=('milanese_direct_augmentative','milanese_diminutive_then_augmentative','standard_diminutive_reformation')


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
    q=list(rows(path['queue']))
    entries={}
    for lang,number in expect.items():
        key='et11:membership:'+number
        row=json.loads(a.execute('select payload from archival_diagnostic where id=?',(key,)).fetchone()[0])
        assert (row['family_id'], row['language'], row['word'])==(FAMILY,lang,'panettone')
        assert row['gloss']==('сдобный хлеб' if lang=='it' else 'итальянский сдобный хлеб')
        target,=[x for x in q if x['id']==key]
        assert not target['protected'] and target['lexeme']==row['lexeme_id']
        assert not db.execute('select 1 from binding where membership_id=?',(key,)).fetchone()
        entries[key]={'scope':key,'word':row['word'],'lexeme':row['lexeme_id'],'sense':row['sense_id'],'family':FAMILY,'language':lang,
                      'archive_membership_id':key}
    def summary(data):
        fields=('finite_F','finite_P','admitted_finite_winner','finite_top_five','global_certified')
        return {r['language']:{x['model']:{k:x[k] for k in fields}
                for x in data if x['family']==FAMILY and x['language']==r['language']} for r in entries.values()}
    out={'held':summary(list(rows(current/'rank/model-audit.jsonl.gz')))}
    for label in routes:
        edits={k:v|{'documented_model':(
            'stage643:model:pan:it:italian-pivot:panetto'
            if label == 'standard_diminutive_reformation' and v['language'] == 'it'
            else f"counterfactual:{v['language']}:pan:{label}")} for k,v in entries.items()}
        if label == 'standard_diminutive_reformation':
            assert db.execute("select 1 from binding where membership_id='et11:membership:13059' and model_id='stage643:model:pan:it:italian-pivot:panetto'").fetchone()

        with tempfile.TemporaryDirectory() as t:
            tmp=Path(t)/'scenario.jsonl.gz'
            dump(tmp,[x|{'alternative_models':[{'model':edits[x['id']]['documented_model']}]} if x['id'] in edits else x for x in q])
            _, result,_=compute(path['index'],tmp,freq,path['outside'],
                scenario=list(edits.values()),
                protected_aliases=json.loads(path['protected_aliases'].read_text())['matched_protected_aliases'],
                ordinary_aliases=list(rows(path['ordinary_aliases'])),
                model_aliases=json.loads((path['model_aliases']).read_text())['canonical_model_aliases'],
                documentary_outside=path['documentary_outside'],documentary_ceilings=path['documentary_ceilings'],
                extended_outside=path['extended_outside'],extended_ceilings=path['extended_ceilings'],
                inherited_gate=path['inherited_role_gate'])
            out[label]=summary(result)
    return {'schema':'stage643-panettone-shared-donor-conditional/1',
            'claim':'All three archive identities correspond to the same named baked product. Three shared conditional histories are compared; no binding, membership, frequency or confirmed derivation changes. Standard linguistic adaptation is well documented but earliest Milanese split is not safely established; standard reformation is a distinct hypothesis, not a stronger attestation.',
            'identity':entries,'replay_inputs':rank['inputs'],'scenarios':out,
            'route_sources':{'shared_adaptation':'https://www.academia.edu/165171486/Intorno_al_pane_spigolature_di_nomi_e_verbi_dal_cantiere_AtLiTeG',
                             'direct_dialect_augmentative':'https://vocabolario.atliteg.org/lemmario/panettone/10725',
                             'both_dialect_analyses':'https://www.casedellamemoria.it/en/events/4531-italianismi-a-morsi-il-panettone-uno-dei-dolci-pi%C3%B9-caratteristici-della-cucina-italiana.html',
                             'standard_diminutive_proposal':'https://www.rae.es/dhle/panettone',
                             'french_uncertain_recipient_path':'https://wuw.pl/data/include/cms/Au_croisement_tom2_Izert_M_Kostro_M_Sujecka_Zajc_J_Szymankiewicz_K_red_2021.pdf#page=45'}}

if __name__=='__main__':
    root,original,owner,freq,pack,out=map(Path,sys.argv[1:])
    x=run(root,original,owner,freq,pack)
    out.write_bytes(gzip.compress((json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode(),mtime=0))
