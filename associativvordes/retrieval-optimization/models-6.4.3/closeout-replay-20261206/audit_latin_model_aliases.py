#!/usr/bin/env python3
"""Find Latin orthographic candidate collisions; emit only manually proven model aliases."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sqlite3
import unicodedata

SCOPE_A='et11:membership:12419'
SCOPE_B='et11:membership:12420'
CANON='stage643:model:ver:en:latin-pivot:verax'
ALIAS='stage643:model:ver:en:latin-pivot:uerax'
FAMILY='et11:family:ver'
LANG='en'

def digest(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def latin_fold(form):
    return ''.join(c for c in unicodedata.normalize('NFD',form.lower())
                   if not unicodedata.combining(c)).translate(str.maketrans('vj','ui'))
def query_member(c,id):
    row=c.execute('''select m.lexeme_id,m.sense_id,m.family,m.language,l.word,b.model_id,b.F_lower,b.F_upper,
              b.typed_frequency,m.payload from membership m join lexical_identity l on l.id=m.lexeme_id
              join binding b on b.membership_id=m.id where m.id=?''',(id,)).fetchone()
    return row[:-1],json.loads(row[-1])

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('index','out'):parser.add_argument('--'+key,type=Path,required=True)
    p=parser.parse_args()
    c=sqlite3.connect(p.index.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
    candidates=defaultdict(list)
    nlatin=0
    for id,fam,lang in c.execute('select id,family,language from model order by id'):
        if ':latin-pivot:' not in id:continue
        nlatin+=1
        tail=id.split(':latin-pivot:',1)[1]
        candidates[(fam,lang,latin_fold(tail))].append(id)
    collision_groups=[{'family':f,'language':l,'orthographic_probe':v,'models':ids}
                      for (f,l,v),ids in sorted(candidates.items()) if len(ids)>1]
    a,x=query_member(c,SCOPE_A)
    b,y=query_member(c,SCOPE_B)
    if a[:6]!=('et11:lexeme:12419','et11:sense:12419',FAMILY,LANG,'veracity',CANON):
        raise ValueError('canonical model witness drift')
    if b[:6]!=('et11:lexeme:12420','et11:sense:12420',FAMILY,LANG,'veracious',ALIAS):
        raise ValueError('alias model witness drift')
    assert x['documented_model']==CANON and 'prior independent Latin adjective verax from verus' in x['decision_reason']
    assert [(z['head'],z['node']) for z in x['source']['earlier']]==[('vērax','n50496'),('vērus','n50667')]
    assert y['documented_model']==ALIAS and y['documented_first_component']=='-ax' and 'uerax uerus' in y['evidence_locators'][0]['explanation']
    assert {CANON,ALIAS} in [set(r['models']) for r in collision_groups]
    r={'schema':'stage643-reviewed-model-aliases/1','index_sha256':digest(p.index),
        'index_models':c.execute('select count(*) from model').fetchone()[0],'latin_pivot_models_tested':nlatin,
        'orthographic_collision_groups':collision_groups,'canonical_model_aliases':[
            {'canonical_model':CANON,'alias_model':ALIAS,'family':FAMILY,'language':LANG,
             'reason':'Both documented lineages have the same earliest independent formation Latin vērus → vērāx (-ax); uerax and verax differ only in consonantal Latin u/v rendering. Later -itas (veracity) and English derivation (veracious) are not separate first components.',
             'evidence':{'archive_scope_1':SCOPE_A,'lexeme_1':a[0],'word_1':a[4],
                         'archive_scope_2':SCOPE_B,'lexeme_2':b[0],'word_2':b[4],
                         'first_component_1':x['documented_first_component'],'first_component_2':y['documented_first_component'],
                         'witness_1':x['source'],'witness_2':y['evidence_locators'][0]},
             'observed_candidate_F':{a[0]:list(a[6:8]),b[0]:list(b[6:8])},
             'typed_frequency_qualified':{a[0]:bool(a[8]),b[0]:bool(b[8])},
             'classify_existing_witnesses_once':True,'preserve_original_records':True}],
        'protected_evidence_not_applied':[{'archive_scope':'et11:membership:12425','word':'very','gloss':'Conforming to fact, reality or rule; true.',
              'supported_same_earliest_formation':CANON,
              'sources':['https://www.ahdictionary.com/word/search.html?q=very','https://www.merriam-webster.com/dictionary/very'],
              'unchanged':True,
              'note':'Both etymologies derive Anglo-French verai from reconstructed *veracus from Latin verax. Exact adjective only; never transfer any frequency of the adverb.'}],
        'orthography_alone_is_not_binding':True,'input_mutated':False,'protected_membership_changed':False}
    with p.out.open('x') as out:
        json.dump(r,out,sort_keys=True,indent=2,ensure_ascii=False)
        out.write('\n')
if __name__=='__main__':main()
