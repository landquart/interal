"""Small audited extensions from the regenerated exact direct-parent graph."""
import argparse, base64, gzip, hashlib, json, sqlite3
from zipfile import ZipFile
from pathlib import Path
from restore_stage643_locked_projection import LOCK,require,ro,sha
from propagate_confirmed_suffix_models import write

LEADS='4723ad9ad15fb74f0bb4849f70eb328e5a53bb7c5040282c862de60b62b0e09e'
# Parent, historical first component, and explicitly lexical noun senses.
RULES={
 ('tend','tender','tendido','-ido'):('deverbal_lexical_noun','https://dle.rae.es/tendido',{0:'1.a',1:'2',2:'3 (graderío)',3:'3 (tauromaquia)',4:'5',5:'1.c',6:'6',7:'7'}),
 ('sent','sentir','sentido','-ido'):('deverbal_lexical_noun','https://dle.rae.es/sentido',{0:'1',1:'3.b',2:'5.a',3:'6.a',4:'3.a',5:'4'}),
 ('cresc','crecer','crecida','-ida'):('deverbal_lexical_noun','https://dle.rae.es/crecida',{0:'1'}),
}

def run(index, owner, leads, supplement, out):
    require(sha(leads)==LEADS and sha(owner)==LOCK['owner_base'],'source lock')
    require(sha(supplement)=='2cde76cea79613b2560f0a121c1b5ea042fe211a534861bb318df06e8e2c6e63','supplement byte lock')
    stripped={}
    with ZipFile(supplement) as z:
        for x in map(json.loads,gzip.decompress(z.read('records.jsonl.gz')).splitlines()):
            if x['word'] not in {'sentido','tendido','crecida'}:continue
            raw=base64.b64decode(x['raw_base64'],validate=True)
            require(hashlib.sha256(raw).hexdigest()==x['raw_sha256'],'source raw lock')
            stripped[x['raw_sha256']]=hashlib.sha256(raw.rstrip(b'\r\n')).hexdigest()
    db=ro(index);base=ro(owner); result=[]
    with gzip.open(leads,'rt',encoding='utf-8') as file:
        for a in map(json.loads,file):
            r=a['scope']; p=a['base']
            key=(r['family'].split(':')[-1],p['word'],r['word'],a['edges'][0]['suffix'])
            if key not in RULES: continue
            definition=RULES[key][-1]
            if not all(x['article']['pos']=='noun' and x['slot'] in definition for e in a['edges'] for x in e['source']):continue
            require(r['language']==p['language']=='es' and p['family']==r['family'] and a['id']==r['id'] and not r['protected'],'scope identity')
            require(not db.execute('select 1 from binding where membership_id=?',(r['id'],)).fetchone(),'scope already bound')
            require(not db.execute('select 1 from residual where id=?',(r['id'],)).fetchone(),'special scope')
            x=db.execute('select payload from intake_identity where id=?',(r['id'],)).fetchone()
            require(x is not None,'missing intake identity')
            y=json.loads(x[0]); require(y['lexeme_id']==r['lexeme'] and y['family']==r['family'] and y['word']==r['word'] and y['pos']=='noun','exact intake reading')
            q=base.execute('select lexeme_id,sense_id,family,language,word,status,role from archival_diagnostic where id=?',(p['id'],)).fetchone()
            require(q==(p['lexeme'],p['sense'],p['family'],p['language'],p['word'],'base_classification_only','base'),'base proof drift')
            for e in a['edges']:
                require(e['parent']==p['id'] and e['suffix']==key[-1] and e['source'],'direct edge drift')
                for s in e['source']:
                    article=s['article'];slot=article['slots'][s['slot']]
                    require(not slot['form_of'] and article['word']==r['word'] and article['pos']=='noun' and bool(slot['glosses']) and any(x[0]=='es' and (article['raw_sha256'] in (x[1],x[3]) or (stripped.get(article['raw_sha256']) in (x[1],x[3]))) and x[4]==s['slot'] for x in y['source_loci']),'sense/source mismatch')
            typ,url,senses=RULES[key]
            mid=f'stage643:model:{key[0]}:es:native-suffix:{typ}:{key[3]}'
            component=f'{typ}:{key[3]}'
            result.append(dict(r,scope=r['id'],sense=y['sense_id'],authority='reviewed_direct_base_lexical_suffix',
                               documented_model=mid,documented_first_component=component,first_component_proven=True,
                               development_only=True,membership_changed=False,frequency_transferred=False,
                               documented_base=p,documented_suffix=key[-1],proof_edges=a['edges'],
                               editorial_crosscheck={'reference':url,'senses':senses,'same_word_not_sense_frequency':True}))
    require(len(result)==15,'reviewed scope count drift')
    require(not out.exists(),'refusing to overwrite packet')
    write(out,sorted(result,key=lambda r:r['id']))
    print(sha(out))
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    for key in ('index','owner','leads','supplement','out'):a.add_argument('--'+key,type=Path,required=True)
    run(**vars(a.parse_args()))
