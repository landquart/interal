#!/usr/bin/env python3
"""Independent same-corpus test after honoring Frantext's explicit * uppercase
marker and % symbol marker. Compare simple words only, on a deliberately
generous spelling bucket. A failure is sufficient to reject source identity;
passing is not sufficient to establish it. No alternate source IPM is used."""
import argparse,collections as C,csv,decimal,hashlib,io,json,unicodedata
from pathlib import Path
D=decimal.Decimal
RAW='637ba37a767a66679c48371d673ece50cbf541b49a4e40e598963d4f3fbce52b'
FRA='8a90c8f6581c5059d64d3e0432eaf6e6b32255f90a38eb5f0b180ab782704c3b'
def need(x,msg):
    if not x:raise ValueError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def exact(w):return unicodedata.normalize('NFC',w).casefold()
def broad(w):return ''.join(c for c in unicodedata.normalize('NFKD',exact(w).replace('œ','oe').replace('æ','ae')) if c.isalpha())
def run(a):
    need(sha(a.lexique)==RAW and sha(a.frantext)==FRA,'same original source versions as D340')
    old=C.Counter();expanded=C.Counter();nrow=mass=bad=capital=symbol=0;aliases=C.defaultdict(list)
    with a.frantext.open(encoding='utf-8-sig',newline='') as f:
        for i,line in enumerate(f,1):
            r=line.rstrip('\r\n').split('\t')
            try:w=r[0];n=int(r[1].replace(' ',''))
            except (IndexError,ValueError):bad+=1;continue
            nrow+=1;mass+=n
            old[exact(w)]+=n
            if w.startswith('%'):symbol+=1;continue
            if w.startswith('*'):capital+=1;w=w[1:]
            k=broad(w)
            if k:expanded[k]+=n;aliases[k].append([i,w,n])
    need(nrow+bad==246125 and mass==31760706,'original Frantext parsed row and mass parity')
    # For each simple French surface form, maximum single grammatical
    # frequency is a lower bound (even if duplicate typed rows overlap).
    # In the broad bucket, take max across several spellings too, so no
    # conclusion rests on possible double counting of lexical variants.
    known={};skipped=0
    with a.lexique.open(encoding='utf-8-sig',newline='') as f:
        for i,r in enumerate(csv.DictReader(f,delimiter='\t'),2):
            w=r['ortho'];v=D(r['freqlivres'].replace(',','.'))
            if not w.isalpha() or v<=0:skipped+=1;continue
            k=broad(w)
            if not k:continue
            row=dict(line=i,word=w,lemma=r['lemme'],pos=r['cgram'],lexique_surface_IPM=str(v),lower_count=str(max(D(0),(v-D('.01'))*D('14.8'))))
            if k not in known or D(known[k]['lexique_surface_IPM'])<v:known[k]=row
    fails=[];parity=0;oldfails=0;den_min=D(0);den_max=None
    for k,z in sorted(known.items()):
        n=expanded[k];low=D(z['lower_count']);v=D(z['lexique_surface_IPM'])
        oldfails+=old[exact(z['word'])]<low
        if n<low:
            fails.append(dict(**z,normalized_key=k,frantext_broad_count=n,shortfall=str(low-D(n)),frantext_rows=aliases.get(k,[])))
        else:parity+=1
        # A nonzero common count ratio is another identity diagnostic, not
        # proof of same documents or same tokenization.
        if n and v>D('.01'):
            den_min=max(den_min,D(n)*1000000/(v+D('.01')))
            hi=D(n)*1000000/(v-D('.01'));den_max=hi if den_max is None else min(den_max,hi)
    a.out.mkdir(parents=True,exist_ok=False)
    report=dict(checkpoint='D343-frantext-normalization-audit',lexique_sha256=RAW,frantext_sha256=FRA,raw_rows=nrow,bad_rows=bad,raw_mass=mass,capital_marker_rows=capital,symbol_marker_rows=symbol,compared_simple_word_buckets=len(known),skipped_nonpositive_or_nonsimple_rows=skipped,old_exact_comparison_violations_in_same_subset=oldfails,uppercase_and_accentfolded_dominance_violations=len(fails),broad_dominance_satisfied=parity,common_ratio_denominator_range=[str(den_min),str(den_max)],common_ratio_possible=den_max is not None and den_min<=den_max,source_identity_verified=False,source_replacement_authorized=False,ipm_source_changes=0,source_metadata=['https://openlexicon.fr/datasets-info/Frantext/README-Frantext.html','https://openlexicon.fr/datasets-info/Lexique382/Manuel_Lexique3.html','https://groups.google.com/g/lexiqueorg/c/C2fJ6JLQPK8/m/xN5I4eVFBAAJ'],documented_marker_processing=True,methodology_unchanged=True,production_changed=False,largest_violations=sorted(fails,key=lambda r:-D(r['shortfall']))[:20])
    for name,value in [('receipt.json',report),('dominance-violations.json',fails)]:
        (a.out/name).write_text(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n',encoding='utf8')
    print(json.dumps(report,ensure_ascii=False,sort_keys=True),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('lexique','frantext','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
