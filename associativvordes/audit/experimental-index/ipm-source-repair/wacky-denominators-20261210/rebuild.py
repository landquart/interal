#!/usr/bin/env python3
"""Repair cutoff-normalized WaCky frequency lists from complete native exports.

For UK/deWaC, reuse the independently byte-proven historical eligibility
predicate; prove that old normalization used only n>=100, then normalize by
the full eligible mass BEFORE that cutoff. Also provide an exact raw-export
token normalization (a different explicitly labelled denominator). For French,
attempt native numerator parity under the shared documented normalizer; do
not invent a historic eligibility predicate if that parity is not sufficient.
No corpus edition substitution, POS or sense assignment, or production switch.
"""
import argparse,collections as C,decimal,hashlib,gzip,json,re,sys,unicodedata
from pathlib import Path
H=Path(__file__).resolve().parent
AUDIT=H.parent.parent.parent
sys.path.insert(0,str(AUDIT/'stage643-v181/ipm-cutoff-20261210/d250-mass-en-competitors/evidence'))
from read_public_7z import member_bytes
D=decimal.Decimal;Q=D('.000001')
P=' \t\n\r.,;:!?()[]{}<>"«»`'
SPEC={
 'en':('en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json',1774340186,133124,10938989,2128165157,'fa45cebf40b75b060d33e64f88cbbc397ae494bb72b621b9b3fe3b3895ce90eb'),
 'de':('de/sorted.de.lemma.unigrams.cleaned_recommended_min100_ipm6.json',1146309487,208732,14793403,1627169557,'0c18eca29f31c1999fbfb84995ae32c925bc26b064862c79242b779791780a3d'),
 'fr':('fr/sorted.fr.lemma.unigrams.cleaned_recommended_min100_ipm6.json',1290197149,119708,5182078,1613814648,'479eccca7d6848a40e3f1e4d95e9a8f9e3bd852099df022a0f76e3a8f30a09f4')
}
MANIFEST='b4991db74c122eace8a6eecf1c565da32a78b61f63a0b5ad5e6ab37cc501b074'
def need(x,m):
    if not x:raise ValueError(m)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def ipm(n,N):return (D(n)*1000000/N).quantize(Q,rounding=decimal.ROUND_HALF_UP)
def normal(w):
    x=w.lower()
    return (x if x.isascii() else unicodedata.normalize('NFKC',x)).strip().strip(P)
def gate(l,x,n):
    if n==1 and x.count('-')>=3:return False
    if l=='en':
        return bool(re.fullmatch(r"[a-z]+(?:[-'][a-z]+)*",x) and (len(x)>1 or x in {'a','i'}) and x.count('-')<=3 and x.count("'")<=2 and len(x)<=36 and not re.search(r"([aeiouy])\1\1|^www|xxx|n't$",x))
    if l=='de':
        if x.startswith('ü') and not x.startswith(('üb','üpp')):return False
        if x.count('-')>=2 and sum(len(y)==1 for y in x.split('-'))>=2:return False
        return bool(re.fullmatch(r"[a-zäöüß]+(?:[-'][a-zäöüß]+)*",x) and len(x)>1 and x.count('-')<=3 and x.count("'")<=2 and len(x)<=42 and not re.search(r"([aeiouäöüh])\1\1|^www",x))
    raise ValueError('unproven historical gate')
def write_list(p,rows,N):
    with p.open('w',encoding='utf8') as f:
        f.write('{\n')
        for j,(rank,w,n) in enumerate(rows):
            f.write(json.dumps(rank)+':{'+json.dumps(w,ensure_ascii=False)+':'+str(ipm(n,N))+'}'+(',' if j+1<len(rows) else '')+'\n')
        f.write('}\n')
    got=json.loads(p.read_bytes(),parse_float=D,parse_int=D)
    need(len(got)==len(rows) and all(got[r]=={w:ipm(n,N)} for r,w,n in rows),'complete output arithmetic replay')
    return sha(p)
def run(a):
    need(sha(a.manifest)==MANIFEST,'manifest lock')
    source,oldN,expected_rows,nrows,nmass,bodypin=SPEC[a.language]
    m=json.loads(a.manifest.read_text())[source]
    need(sha(a.raw)==m['sha256'] and sha(a.approved)==m['adapted_sha256'],'original and approved locks')
    old=json.loads(a.approved.read_bytes(),parse_float=D,parse_int=D)
    ov={}
    for rank,o in old.items():
        (w,v),=o.items();need(w not in ov and isinstance(v,D) and v.is_finite() and v>=0,'approved unique finite rows');ov[w]=(rank,v)
    if expected_rows:need(len(ov)==expected_rows,'old count')
    a.out.mkdir(parents=True,exist_ok=False)
    counts=C.Counter();all_approved=C.Counter();rows=mass=0;h=hashlib.sha256();tail=b''
    for ch in member_bytes(a.raw):
        h.update(ch);lines=(tail+ch).split(b'\n');tail=lines.pop()
        for line in lines:
            p,b=line.rstrip(b'\r').split(b'\t',1);n=int(p);need(n>0,'raw positive count')
            rows+=1;mass+=n;x=normal(b.decode('latin1'))
            if x in ov and not (a.language=='fr' and n==1 and x.count('-')>=3):all_approved[x]+=n
            if a.language!='fr' and gate(a.language,x,n):counts[x]+=n
    need(not tail.strip(),'complete native export')
    if bodypin:need((rows,mass,h.hexdigest())==(nrows,nmass,bodypin),'complete native census')
    if oldN is None:
        # The old numerator is only established if all displayed values
        # reconstruct from a single denominator and the exact native bucket.
        oldN=sum(all_approved.values())
    need(oldN>0,'historical denominator')
    original_vector=[]
    mismatches=[]
    for w,(r,v) in ov.items():
        n=int((v*oldN/1000000).quantize(D(1),rounding=decimal.ROUND_HALF_UP))
        observed=counts[w] if a.language!='fr' else all_approved[w]
        if ipm(n,oldN)!=v or n!=observed:
            mismatches.append([r,w,str(v),n,observed])
        original_vector.append((r,w,n))
    equal=sum(n for _,_,n in original_vector)==oldN
    res=dict(source=source,original_sha256=m['sha256'],body_sha256=h.hexdigest(),original_export_rows=rows,
             original_export_mass=mass,old_approved_sha256=m['adapted_sha256'],old_denominator=oldN,old_approved_rows=len(ov),
             old_numerator_mass=sum(n for _,_,n in original_vector),old_numerator_parity=(not mismatches and equal),
             unmatched_rows=len(mismatches),unmatched_examples=mismatches[:60],production_changed=False,
             source_replacement_authorized=False,semantic_lemma_accuracy_certified=False,sense_IPM_certified=False)
    if mismatches or not equal:
        res['state']='historical_native_numerator_transform_unrecovered'
        (a.out/'receipt.json').write_text(J(res)+'\n');print('WACKY_SOURCE_RECEIPT',J(res),flush=True);return
    if a.language!='fr':
        eligible=sum(counts.values());ranked={w:n for w,n in counts.items() if n>=100}
        need(ranked=={w:n for _,w,n in original_vector},'exact original min100 roster')
        need(eligible>oldN and eligible<=mass,'cutoff denominator defect')
        res.update(full_eligible_denominator=eligible,excluded_by_min100_eligible_mass=eligible-oldN,
                   excluded_by_min100_eligible_lemma_keys=len(counts)-len(ov),full_eligible_lemma_keys=len(counts),
                   historical_eligibility_reproduced=True,cutoff_denominator_defect_confirmed=True,
                   full_eligible_corrected_sha256=write_list(a.out/'full-eligible-denominator-corrected.json',original_vector,eligible))
        # Keep every eligible low-count native annotated label. The
        # historical cutoff must not remove it from the count denominator.
        p=a.out/'full-eligible-counts.jsonl.gz'
        with p.open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as g:
            for w,n in sorted(counts.items()):
                g.write((J(dict(head_label=w,count=n,IPM=str(ipm(n,eligible))))+'\n').encode())
        res['full_eligible_counts_sha256']=sha(p)
        res['state']='exact_cutoff_denominator_repair'
    else:
        res.update(historical_eligibility_reproduced=False,cutoff_denominator_defect_confirmed=False,
                   state='exact_native_numerators_reproduced_raw_export_denominator_repair')
    res['raw_export_denominator']=mass
    res['raw_export_normalized_sha256']=write_list(a.out/'full-raw-export-denominator-corrected.json',original_vector,mass)
    res['raw_export_normalization_is_distinct_from_eligible_word_normalization']=True
    res['raw_export_normalization_not_official_corpus_total_claim']=True
    res['all_old_rows_preserved']=True
    res['numerator_vector_sha256']=hashlib.sha256(''.join(f'{w}\t{n}\n' for _,w,n in sorted(original_vector,key=lambda x:x[1])).encode()).hexdigest()
    (a.out/'receipt.json').write_text(J(res)+'\n')
    print('WACKY_SOURCE_RECEIPT',J(res),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--language',choices=('en','de','fr'),required=True)
    for k in ('raw','approved','manifest','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
