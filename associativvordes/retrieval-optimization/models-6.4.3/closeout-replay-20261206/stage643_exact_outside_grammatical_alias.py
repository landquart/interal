"""One reviewed, source-local negative rank edge: not membership or frequency."""
import gzip
import hashlib
import json
from pathlib import Path
import sys
from restore_stage643_locked_projection import require,sha

ALIAS_PIN='6a4295025566bebe1bff1786809c0fdf3c2bc72a81f9eef10420a93bd41c36c0'

def evidence(packet):
    require(sha(packet)==ALIAS_PIN,'unreviewed outside grammatical alias')
    row,=map(json.loads,gzip.decompress(packet.read_bytes()).splitlines())
    require(row['schema']=='stage643-fr-external-noun-canonical-alias/1'
            and row['exact_relation']=='feminine_of_same_admitted_noun'
            and not any(row[k] for k in ('admission_added','changes_coverage_claims','frequency_transferred','raw_frontier_rows_changed')),
            'alias exceeds scope')
    return row

def verify_original(raw,packet):
    q=evidence(packet)
    require(sha(raw)==q['exact_frozen_native_sha256'],'native edition changed')
    with gzip.open(raw,'rb') as f:
        for i,b in enumerate(f,1):
            if i==q['exact_frozen_native_line']:
                h=json.loads(b)
                require(hashlib.sha256(b).hexdigest()==q['exact_raw_sha256']
                        and (h['word'],h['lang_code'],h['pos'])==(q['outside_exact_word'],q['language'],q['outside_exact_pos'])
                        and h['senses'][0]['glosses']==['Celle qui habite dans un lieu donné.']
                        and q['exact_frozen_native_slots']==[0],'exact outside grammatical scope changed')
                return
    raise ValueError('missing native grammatical scope')

def remove_rank_edge(db,outside,extended,ext_seen,packet):
    q=evidence(packet);m,k=q['model'],q['key']
    require(sha(extended)==q['locked_base_extended_sha256'] and (m,k) in ext_seen
            and k==q['outside_exact_word']+'\t'+q['outside_exact_pos'],
            'alias must address precisely the frozen exterior candidate')
    row,=db.execute('''select m.lexeme_id,m.sense_id,m.family,m.language,l.word,b.model_id
        from membership m join binding b on b.membership_id=m.id
        join lexical_identity l on l.id=m.lexeme_id where m.id=?''',(q['canonical_scope'],)).fetchall()
    require(row==(q['canonical_lexeme'],q['canonical_sense'],q['family'],q['language'],'habitant',m)
            and not db.execute('select 1 from owner_model_resolution where scope=?',(q['canonical_scope'],)).fetchone(),
            'resident canonical rank identity changed')
    candidates=outside[m]['observed_outside_candidates']
    a,=[e for e in candidates if e['key']==k]
    obs,=a['observations']; locus,=obs['source_loci']
    require((obs['word'],obs['pos'],locus['line'],locus['raw_sha256'],locus['source_sha256'],locus['exact_slots'])==
            (q['outside_exact_word'],q['outside_exact_pos'],q['exact_frozen_native_line'],q['exact_raw_sha256'],
             q['exact_frozen_native_sha256'],q['exact_frozen_native_slots']), 'another outside article would be affected')
    candidates.remove(a)
    return (m,k)

if __name__=='__main__':
    verify_original(*map(Path,sys.argv[1:]))
