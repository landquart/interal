"""One reviewed, source-local negative rank edge: not membership or frequency."""
import gzip
import hashlib
import json
from pathlib import Path
import sys
from restore_stage643_locked_projection import require,sha

ALIAS_PIN='6a4295025566bebe1bff1786809c0fdf3c2bc72a81f9eef10420a93bd41c36c0'

def evidence_rows(packet):
    counts={ALIAS_PIN:1, '401a49ff3faac7134789e438909eded57dabda047a318245f9593c727316401c':2}
    pin=sha(packet)
    require(pin in counts,'unreviewed outside grammatical alias')
    rows=list(map(json.loads,gzip.decompress(packet.read_bytes()).splitlines()))
    require(len(rows)==len({(v['model'],v['key']) for v in rows})==counts[pin],'alias inventory drift')
    for row in rows:
        require(row['schema']=='stage643-fr-external-noun-canonical-alias/1'
                and row['exact_relation']=='feminine_of_same_admitted_noun'
                and not any(row[k] for k in ('admission_added','changes_coverage_claims','frequency_transferred','raw_frontier_rows_changed')),
                'alias exceeds scope')
    return rows

def evidence(packet):
    row,=evidence_rows(packet)
    return row

def verify_original(raw,packet):
    rows=evidence_rows(packet)
    require(all(sha(raw)==q['exact_frozen_native_sha256'] for q in rows),'native edition changed')
    remain={q['exact_frozen_native_line']:q for q in rows}
    require(len(remain)==len(rows),'unreviewed original line overlap')
    with gzip.open(raw,'rb') as f:
        for i,b in enumerate(f,1):
            if i not in remain: continue
            q=remain.pop(i)
            h=json.loads(b)
            require(hashlib.sha256(b).hexdigest()==q['exact_raw_sha256']
                    and (h['word'],h['lang_code'],h['pos'])==(q['outside_exact_word'],q['language'],q['outside_exact_pos']),
                    'exact outside grammatical scope changed')
            slots=q['exact_frozen_native_slots']
            if 'exact_selected_gloss_sha256' not in q:
                require(h['senses'][0]['glosses']==['Celle qui habite dans un lieu donné.']
                        and slots==[0],'exact habitante noun reading changed')
            else:
                from restore_stage643_locked_projection import canon
                g=canon([h['senses'][j]['glosses'] for j in slots]).encode()
                require(hashlib.sha256(g).hexdigest()==q['exact_selected_gloss_sha256']
                        and any(x['form']==q['canonical_word'] and 'masculine' in x['tags'] for x in h['forms']),
                        'exact same-head masculine evidence changed')
            if not remain:return
    raise ValueError('missing native grammatical scope')

def remove_rank_edges(db,outside,extended,ext_seen,packet):
    return {_remove_one(db,outside,extended,ext_seen,q) for q in evidence_rows(packet)}

def _remove_one(db,outside,extended,ext_seen,q):
    m,k=q['model'],q['key']
    require(sha(extended)==q['locked_base_extended_sha256'] and (m,k) in ext_seen
            and k==q['outside_exact_word']+'\t'+q['outside_exact_pos'],
            'alias must address precisely the frozen exterior candidate')
    row,=db.execute('''select m.lexeme_id,m.sense_id,m.family,m.language,l.word,b.model_id,
        coalesce(json_extract(m.payload,'$.gloss'),json_extract(m.payload,'$.proof.archive_gloss'))
        from membership m join binding b on b.membership_id=m.id
        join lexical_identity l on l.id=m.lexeme_id where m.id=?''',(q['canonical_scope'],)).fetchall()
    require(row==(q['canonical_lexeme'],q['canonical_sense'],q['family'],q['language'],q.get('canonical_word','habitant'),m,q['archive_exact_gloss'])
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
