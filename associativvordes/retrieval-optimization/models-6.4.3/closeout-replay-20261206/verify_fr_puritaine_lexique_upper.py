"""Verify one source-exact conservative exterior book-corpus ceiling."""
from collections import defaultdict
import gzip
import hashlib
import json
from decimal import Decimal
from pathlib import Path
import sys
from restore_stage643_locked_projection import require,sha

PIN='bc0a6422b5300a87ccc08f361c39fabee4b07cbd2afb3d84559c9a8fe4caf218'
SOURCE='fr/lexique383.livres.lemma.cleaned_ipm6.json'

def packet_row(packet):
    require(sha(packet)==PIN,'unreviewed late exterior corpus ceiling')
    q,=map(json.loads,gzip.decompress(packet.read_bytes()).splitlines())
    require(q['word']=='puritaine' and q['POS']=='noun' and q['key']=='puritaine\tnoun'
            and q['preserves_original_frontier'] and not q['transfer_to_lexeme'],
            'outside book ceiling exceeded exact scope')
    return q

def verify(raw,wiki,packet):
    original=packet_row(packet)
    proof=original['category_ceiling_evidence'][SOURCE]
    require(sha(raw)==proof['raw_sha256'] and sha(wiki)==proof['raw_dictionary_edition_sha256'],
            'original publisher bytes differ')
    all_rows=[]; totals=defaultdict(set)
    with raw.open('rb') as f:
        header=next(f).decode().rstrip('\r\n').split('\t')
        for i,line in enumerate(f,2):
            row=dict(zip(header,line.decode().rstrip('\r\n').split('\t')))
            if row['lemme']!='puritain':
                continue
            totals[row['cgram']].add(Decimal(row['freqlemlivres']))
            all_rows.append(dict(line=i,spelling=row['ortho'],pos=row['cgram'],
                raw_sha256=hashlib.sha256(line).hexdigest(),
                aggregate_IPM=row['freqlemlivres'],graphic_IPM=row['freqlivres']))
    require(all_rows==proof['raw_full_same_lemma_rows'] and totals=={'ADJ':{Decimal('2.03')},'NOM':{Decimal('0.81')}}
            and {r['pos'] for r in all_rows if r['spelling']=='puritaine'}=={'ADJ','NOM'},
            'incomplete same-lemma book aggregate')
    cap=sum(next(iter(v))+Decimal('.01') for v in totals.values())
    require(cap==Decimal(str(proof['raw_ceiling_IPM']))==Decimal('2.86'),'unsafe or changed conservative sum')
    with gzip.open(wiki,'rb') as f:
        for i,line in enumerate(f,1):
            if i==proof['raw_dictionary_line']:
                q=json.loads(line)
                require(hashlib.sha256(line).hexdigest()==proof['raw_dictionary_sha256']
                       and (q['word'],q['pos'],q['lang_code'])==('puritaine','noun','fr')
                       and list(range(len(q['senses'])))==proof['raw_dictionary_exact_slots']
                       and any(x['form']=='puritain' and 'masculine' in x['tags'] for x in q['forms']),
                       'outside exact fossilized reading changed')
                return
    raise ValueError('missing frozen French lexical entry')

if __name__=='__main__':
    verify(*map(Path,sys.argv[1:]))
