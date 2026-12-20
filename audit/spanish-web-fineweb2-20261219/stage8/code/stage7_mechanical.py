"""Independent mechanical checks; deliberately cannot certify linguistic accuracy."""
from collections import defaultdict, Counter
from decimal import Decimal, ROUND_HALF_EVEN
from pathlib import Path
import hashlib,io,json,sys
import zstandard as z
def hashfile(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def compare(folder):
    folder=Path(folder); s=json.loads((folder/'receipt.json').read_text())
    tc=folder/'accepted-headwords.tsv'
    assert s['tsv_sha256']==hashfile(tc)
    fs=sorted(Path('counts').glob('*.jsonl.zst'))
    if s['provisional']:
        fs=[p for p in fs if int(p.name.split('-',1)[1][:5])<s['blocks']]
    assert [hashfile(p) for p in fs]==s['count_inputs']
    terms=defaultdict(int);typed=defaultdict(int);d0=d1=units=0;blocks=[]; dispositions=Counter()
    for p in reversed(fs):
        with z.open(p,'rb') as zf:
            f=io.BufferedReader(zf); h=json.loads(next(f));d0+=h['denominator'][0];d1+=h['denominator'][1]
            units+=h['units'];blocks.extend(range(h['first'],h['last']+1)); dispositions.update(h['dispositions'])
            for ln in f:
                _,lemma,upos,status,n=json.loads(ln)
                if status=='observed-dictionary-head':
                    terms[lemma]+=n;typed[lemma,upos]+=n
    assert len(set(blocks))==len(blocks) and sorted(blocks)==list(range(s['blocks']))
    d=d0+d1;assert d==s['denominator'] and (d0,d1)==tuple(s['fold_denominators'])
    assert units==s['units']==d+dispositions['nonword'] and dict(dispositions)==s['dispositions']
    nums=0;rows=0; p0=None
    with tc.open(encoding='utf-8') as f:
        assert next(f)=='lemma\tcount\tipm\n'
        for ln in f:
            lemma,n,val=ln.rstrip('\n').split('\t');n=int(n)
            assert terms.pop(lemma)==n and n>0
            rank_key=(-n,lemma);assert p0 is None or rank_key>p0;p0=rank_key
            assert (Decimal(10**6*n)/Decimal(d)).quantize(Decimal('.000001'),rounding=ROUND_HALF_EVEN)==Decimal(val)
            assert len(val.rsplit('.',1)[1])==6
            nums+=n;rows+=1
    assert not terms and nums==s['accepted_occurrences'] and rows==s['accepted_headwords']
    posfile=folder/'accepted-lemma-pos.tsv'
    assert hashfile(posfile)==s['lemma_pos_tsv_sha256']
    seen=0
    with posfile.open(encoding='utf-8') as f:
        assert next(f)=='lemma\tupos\tcount\tipm\n'
        for ln in f:
            l,p,n,v=ln.rstrip('\n').split('\t');n=int(n)
            assert typed.pop((l,p))==n and (Decimal(10**6*n)/Decimal(d)).quantize(Decimal('.000001'),rounding=ROUND_HALF_EVEN)==Decimal(v)
            seen+=1
    assert not typed and seen==s['lemma_pos_pairs']
    result=dict(stage=7,lemma_pos_pairs_verified=seen,mechanical_state='pass',linguistic_acceptance='not-assessed-by-this-program',blocks=s['blocks'],distinct_blocks=len(set(blocks)),headwords=rows,absolute_count_agreement=True,ipm_decimal_agreement=True,fold_coverage=[d0,d1],fold_stability=s['fold_stability'],validated_tsv_sha256=s['tsv_sha256'])
    (folder/'mechanical-qc.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
if __name__=='__main__':compare(sys.argv[1] if len(sys.argv)>1 else 'stage6')
