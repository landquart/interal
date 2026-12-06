"""Small audited extensions from the regenerated exact direct-parent graph."""
import argparse, gzip, json, sqlite3
from pathlib import Path
from restore_stage643_locked_projection import LOCK,require,ro,sha
from propagate_confirmed_suffix_models import write

LEADS='b9f2a88651000d8a287d8d4125063b21a9f0277558d9da8a413d55c945d49c6e'
RULES={
 ('dent','diente','dentudo','-udo'):('denominal_attribute','https://dle.rae.es/dentudo',[1]),
 ('dent','diente','dentón','-ón'):('denominal_attribute','https://dle.rae.es/dent%C3%B3n',[1]),
 ('labor','labor','laboroso','-oso'):('denominal_attribute','https://dle.rae.es/laboroso',[1,2]),
}

def run(index, owner, leads, out):
    require(sha(leads)==LEADS and sha(owner)==LOCK['owner_base'],'source lock')
    db=ro(index);base=ro(owner); result=[]
    with gzip.open(leads,'rt',encoding='utf-8') as file:
        for a in map(json.loads,file):
            r=a['scope']; p=a['base']
            key=(r['family'].split(':')[-1],p['word'],r['word'],a['edges'][0]['suffix'])
            if key not in RULES: continue
            require(r['language']==p['language']=='es' and p['family']==r['family'] and a['id']==r['id'] and not r['protected'],'scope identity')
            require(not db.execute('select 1 from binding where membership_id=?',(r['id'],)).fetchone(),'scope already bound')
            require(not db.execute('select 1 from residual where id=?',(r['id'],)).fetchone(),'special scope')
            x=db.execute('select payload from intake_identity where id=?',(r['id'],)).fetchone()
            require(x is not None,'missing intake identity')
            y=json.loads(x[0]); require(y['lexeme_id']==r['lexeme'] and y['family']==r['family'] and y['word']==r['word'] and y['pos']=='adj','exact intake reading')
            q=base.execute('select lexeme_id,sense_id,family,language,word,status,role from archival_diagnostic where id=?',(p['id'],)).fetchone()
            require(q==(p['lexeme'],p['sense'],p['family'],p['language'],p['word'],'base_classification_only','base'),'base proof drift')
            for e in a['edges']:
                require(e['parent']==p['id'] and e['suffix']==key[-1] and e['source'],'direct edge drift')
                for s in e['source']:
                    article=s['article'];slot=article['slots'][s['slot']]
                    require(not slot['form_of'] and article['word']==r['word'] and article['pos']=='adj' and bool(slot['glosses']) and any(x[0]=='es' and article['raw_sha256'] in (x[1],x[3]) and x[4]==s['slot'] for x in y['source_loci']),'sense/source mismatch')
            typ,url,senses=RULES[key]
            mid=f'stage643:model:{key[0]}:es:native-suffix:{typ}:{key[3]}'
            component=f'{typ}:{key[3]}'
            result.append(dict(r,scope=r['id'],sense=y['sense_id'],authority='reviewed_direct_base_lexical_suffix',
                               documented_model=mid,documented_first_component=component,first_component_proven=True,
                               development_only=True,membership_changed=False,frequency_transferred=False,
                               documented_base=p,documented_suffix=key[-1],proof_edges=a['edges'],
                               editorial_crosscheck={'reference':url,'senses':senses,'same_word_not_sense_frequency':True}))
    require(len(result)==4,'reviewed scope count drift')
    require(not out.exists(),'refusing to overwrite packet')
    write(out,sorted(result,key=lambda r:r['id']))
    print(sha(out))
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    for key in ('index','owner','leads','out'):a.add_argument('--'+key,type=Path,required=True)
    run(**vars(a.parse_args()))
