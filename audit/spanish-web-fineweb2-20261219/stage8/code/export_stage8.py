"""Export a Stage 7 approved Spanish list in the Interal ranked runtime schema."""
import json,re,sys
from pathlib import Path
from decimal import Decimal
from stage6_stats import half_even_micro_ipm, formatted_micro,checksum
root=Path(sys.argv[1] if len(sys.argv)>1 else 'stage6')
s=json.loads((root/'receipt.json').read_text());q=json.loads((root/'quality-gate.json').read_text())
p=root/'accepted-headwords.tsv'; sha=checksum(p)
assert s['blocks']==12216 and not s['provisional'] and s['tsv_sha256']==sha
assert q['status']=='accepted' and q['validated_tsv_sha256']==sha and q['blocks']==s['blocks']
out=root/'fineweb2_es.lemma.cleaned_ipm6.json'
seen=set(); n0=0; rank=0;prev=None
with p.open(encoding='utf-8') as f,out.with_suffix('.tmp').open('w',encoding='utf-8',newline='\n') as g:
    assert next(f).rstrip('\n')=='lemma\tcount\tipm'
    g.write('{\n')
    for line in f:
        l,n,ipm=line.rstrip('\n').split('\t');n=int(n)
        assert l not in seen and n>0 and ipm==formatted_micro(half_even_micro_ipm(n,s['denominator']))
        key=(-n,l);assert prev is None or key>prev;prev=key
        if rank:g.write(',\n')
        rank+=1;seen.add(l);n0+=n
        g.write(f'  "{rank}": {{ {json.dumps(l,ensure_ascii=False)}: {ipm} }}')
    g.write('\n}\n')
assert n0==s['accepted_occurrences'] and rank==s['accepted_headwords']
out.with_suffix('.tmp').replace(out)
assert len(json.loads(out.read_text(),parse_float=Decimal))==rank
print('STAGE8_VALIDATED',rank,checksum(out))
