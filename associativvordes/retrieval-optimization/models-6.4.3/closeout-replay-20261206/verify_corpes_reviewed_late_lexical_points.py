"""Reopen the original POS ledger and both exact Spanish dictionary carrier lines."""
from collections import defaultdict
from decimal import Decimal
import gzip
import hashlib
import json
from pathlib import Path
import sys
from restore_stage643_locked_projection import require, ro, sha
from apply_es_corpus_ipm import RAW_SHA, SOURCE, rows

LEDGER='91166ccb68bafe84e21d080d0d0e408781c69fb773f2ef389ca09299dc401ecc'


def run(index, ledger, native, global_es, packet, owner=None):
    bodies=list(rows(packet))
    from verify_exact_pending_es_lexical_scope import PACKET_PIN,verify_pending
    expected_points = {PACKET_PIN:1,'c25074577ace8e9c18cecaa8173a22a91eb743caa3e1061186ac855a922f2fcd':1,'347baa38a50732f19ded21c796115afb70312df69e72f2e695af4276377d51b5':9,'7bad5e6612145114b68c17ebf82abb16d4d13ecb842a595830e60eb9cfafb031':11,'6c4357e29e6ef4f9ace83fca65208ecfc05ae50706f6510bb01a702269830233':25,'9b2af80661055b5ff5765714a1090df00b1124346d37216dafcf42c7a9b31238':40,'1de9549c4ab96912da142cfe39a13e98c11efb601021f434051dbcd69460bfac':40,'f5cfcc87f8cdc6f3cd2c3c57fb0ca3523cb6c639488db4db98111a93fedfaae2':16,'f491b9929c927ff3c2a9c7531136a1c77c6865ab890791ba732c6dd82afb98c4':1,'6609e6910ce8dcdba8f955c4e87b6f632a880c0fedd529104835966c3233f0e7':2}.get(sha(packet),8)
    require(len(bodies)==len({r['lexeme'] for r in bodies})==expected_points,'unexpected exact identities')
    archive=gzip.decompress(ledger.read_bytes())
    require(hashlib.sha256(archive).hexdigest()==LEDGER,'reviewed original POS ledger changed')
    census={r['lexeme_id']:r for r in map(json.loads,archive.splitlines())}
    wanted=defaultdict(dict)
    for r in bodies:
        i=r['lexeme']
        expected=census[i]
        require(r['raw_original_reviewed_via_receipted_ledger_sha256']==LEDGER and r['raw_sha256']==RAW_SHA,
                'wrong raw source provenance')
        require(expected['approved_source_id']==r['source']==SOURCE and expected['exact_POS_loci']==r['raw_loci'] and
                expected['grammatical_code']==r['raw_pos'] and expected['word']==r['word'] and
                Decimal(expected['positive_lemma_POS_ipm'])==Decimal(str(r['IPM'][0]))==Decimal(str(r['IPM'][1])),
                'corpus source point drift '+i)
        require(not r['sense_IPM_certified'] and len(r['dictionary_heads'])==2 and
                {h['edition'] for h in r['dictionary_heads']}=={'es','en'} and r['editorial_head']['articleUrl'],
                'incomplete exact lexical evidence '+i)
        for h in r['dictionary_heads']:
            d=wanted[h['edition']]
            require(h['line'] not in d,'duplicate dictionary proof')
            d[h['line']]=h
        with ro(index) as db:
            x,=r['archived_bindings']
            if r.get('pending_morphology_not_changed'):
                verify_pending(db,owner,packet,r)
                require((expected['sense_id'],expected['family'])==(x['sense_locator'],x['family']),
                        'unbound corpus locus does not match the retained sense')
            else:
                result=db.execute('''select m.id,m.sense_id,m.family,b.model_id
                    from membership m join binding b on m.id=b.membership_id where m.lexeme_id=?''',(i,)).fetchall()
                require(result==[(x['scope'],x['sense_locator'],x['family'],x['model'])] and
                        (expected['sense_id'],expected['family'])==(x['sense_locator'],x['family']) and
                        not db.execute('select 1 from owner_model_resolution where scope=?',(x['scope'],)).fetchall(),
                        'archive lexeme/sense/model or owner state changed '+i)
    for ed,path in (('es',native),('en',global_es)):
        d=wanted[ed]; h=sha(path); seen=set()
        with gzip.open(path,'rb') as f:
            for i,raw in enumerate(f,1):
                if i>max(d):break
                if i not in d:continue
                q=d[i];v=json.loads(raw)
                require(h==q['source_sha256'] and hashlib.sha256(raw).hexdigest()==q['raw_sha256'],
                        'frozen dictionary locus changed')
                require((v['word'],v['pos'],v['lang_code'])==(q['word'],q['pos'],'es'),'lexical source head changed')
                slots=[{'slot':i,'gloss':s['glosses']} for i,s in enumerate(v['senses'])
                       if s.get('glosses') and not s.get('form_of') and not s.get('alt_of')]
                require(slots==q['exact_slots'],'source sense layout changed')
                seen.add(i)
        require(set(d)==seen,'missing source line')
    print(json.dumps({'exact_dictionary_heads_reopened':2*len(bodies),'exact_corpus_source_points_checked':len(bodies),
        'original_corpus_raw_reopened':False,'original_pos_ledger_sha256':LEDGER,
        'no_sense_frequency_claim':True},sort_keys=True))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
