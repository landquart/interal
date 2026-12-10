#!/usr/bin/env python3
"""Correct the known itWaC denominator defect for the entire approved list.

Original integer numerators are recovered only if the historical decimal
round-trip is unique. The original source is independently rescanned. A
denominator repair does not certify unresolved historical lemma normalization,
POS, or sense allocations. Preserve the old ranking, keys, and corpus identity.
"""
import argparse,collections as C,decimal,gzip,hashlib,json,math,sqlite3,sys,unicodedata
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent.parent.parent/'stage643-v181/ipm-cutoff-20261210/d250-mass-en-competitors/evidence'))
from read_public_7z import member_bytes
D=decimal.Decimal; Q=D('.000001')
OLDN=1559249022
N=1909826323
RAW='3a4e5e52a61898b340edf7d7e16ed46db60ec2ad2ecd288a274b2a43f67ec4bd'
BODY='a4e00668355a26380f98b8c5ad12f94ebcbd773e2a6ae6e4e0135a49aacfe138'
APP='aa1dc78b2bcf1eb34c47c34a47c315933b2ea914e4059281321efdfb531493a1'
S='it/sorted.it.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
PROOFS={'254da720b56d5624a8ed1d761e0a7f98b1f1fe1b667c322edff9647766cd53b4','05f0a6d5e2faf4841a428b2425beaadf3bc836e20c6fd3eff1edd9bfc6d76612'}
def need(x,msg):
    if not x:raise ValueError(msg)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def ipm(n,N):return (D(n)*1000000/N).quantize(Q,rounding=decimal.ROUND_HALF_UP)
def norm(w):return unicodedata.normalize('NFC',w)
def broad(w):return norm(w).lower().strip().strip('"\' .')
# Reuse the already byte-proven WaCky normalization in cutoff_rules.py
# as a global comparison hypothesis, not a per-word count-fitting rule.
P=' \t\n\r.,;:!?()[]{}<>"«»`'
def wacky(w):
    x=w.lower()
    return (x if x.isascii() else unicodedata.normalize('NFKC',x)).strip().strip(P)
def wacky_quote(w):return wacky(w).strip("'").strip(P)
def recover(v):
    n=int((v*OLDN/1000000).quantize(D('1'),rounding=decimal.ROUND_HALF_UP))
    need(n>=0 and ipm(n,OLDN)==v and (not n or ipm(n-1,OLDN)!=v) and ipm(n+1,OLDN)!=v,'nonunique old numerator')
    return n
def run(a):
    need(sha(a.raw)==RAW and sha(a.approved)==APP,'original source/approved input locks')
    p=json.loads(a.parent.read_text())
    need(p['physical_sha256']==sha(a.base) and p['logical_sha256']=='1bc105f1b5b4b379a2db63588b4659326e824f9b13ecbd6cf8c7fc78b5d130ad','D256 receipt lock')
    with sqlite3.connect(a.base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        need(db.execute('SELECT sha256 FROM ipm_source WHERE id=?',(S,)).fetchone()==(APP,),'same approved source')
        locks=set()
        for e, in db.execute('SELECT evidence FROM ipm_lexeme_source WHERE source_id=?',(S,)):
            for q in json.loads(e).get('proofs',[]):
                if q.get('official_corpus_token_count')==N and q.get('approved_original_source',{}).get('raw_member_sha256')==BODY and q.get('official_corpus_info_sha256'):locks.add(q['official_corpus_info_sha256'])
        need(locks==PROOFS,'independent previously archived official corpus-info locks')
    old=json.loads(a.approved.read_bytes(),parse_float=D,parse_int=D)
    entries=[]
    for r,o in old.items():
        (w,v),=o.items()
        need(isinstance(w,str) and w and isinstance(v,D) and v.is_finite() and v>=0,'approved row format')
        entries.append((r,w,v,recover(v)))
    need(len(entries)==len({w for _,w,_,_ in entries}),'unique approved keys')
    wanted={norm(w) for _,w,_,_ in entries}
    lower={norm(w).lower() for w in wanted}
    trim={broad(w) for w in wanted}
    wac={wacky(w) for w in wanted};wacq={wacky_quote(w) for w in wanted}
    transforms=('exact_NFC','lower_NFC','lower_strip_ASCII_quotes_periods','existing_WaCky_NFKC_cleaner','existing_WaCky_cleaner_with_apostrophe')
    groups=[C.Counter() for _ in transforms];counts=[C.Counter() for _ in transforms]
    H=hashlib.sha256();rest=b'';nrows=mass=0
    for b in member_bytes(a.raw):
        H.update(b);lines=(rest+b).split(b'\n');rest=lines.pop()
        for line in lines:
            v,w=line.rstrip(b'\r').split(b'\t',1);v=int(v);need(v>0,'raw positive count')
            word=norm(w.decode('latin1'));nrows+=1;mass+=v
            for j,(k,keys) in enumerate(((word,wanted),(word.lower(),lower),(broad(word),trim),(wacky(word),wac),(wacky_quote(word),wacq))):
                if k in keys:
                    groups[j][k]+=v;counts[j][k]+=1
    need(not rest.strip() and (nrows,mass,H.hexdigest())==(4724603,N+1,BODY),'native publisher row, mass, hash census')
    a.out.mkdir(parents=True,exist_ok=False)
    output=a.out/'sorted.it.lemma.unigrams.denominator_corrected_experimental.json'
    ledger=a.out/'row-proof.jsonl.gz'
    stat=C.Counter();numass=0;corrected_mass=D(0);global_matches=C.Counter();held=[]
    with output.open('w',encoding='utf-8') as f,ledger.open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as g:
        f.write('{\n')
        for j,(r,w,v,n) in enumerate(entries):
            keys=(norm(w),norm(w).lower(),broad(w),wacky(w),wacky_quote(w));raw=[groups[i][k] for i,k in enumerate(keys)];rn=[counts[i][k] for i,k in enumerate(keys)]
            matches=[k for k,x,y in zip(transforms,raw,rn) if x==n and y>0]
            global_matches.update(matches)
            if not matches:held.append(dict(word=w,old_integer_count=n,buckets=raw,bucket_rows=rn))
            state='native_exact_bucket_reconciles' if raw[0]==n and rn[0]>0 else 'native_normalized_bucket_reconciles' if any(x==n and y>0 for x,y in zip(raw,rn)) else 'denominator_only_numerator_not_native_reconciled'
            stat[state]+=1;stat['rounded_value_changed']+=ipm(n,N)!=v;numass+=n;corrected_mass+=ipm(n,N)
            nv=ipm(n,N)
            f.write(json.dumps(r)+':{'+json.dumps(w,ensure_ascii=False)+':'+str(nv)+'}'+(',' if j+1<len(entries) else '')+'\n')
            g.write((J(dict(rank=r,word=w,old_IPM=str(v),old_integer_count=n,new_IPM=str(nv),native_buckets=raw,native_bucket_rows=rn,
                matching_transforms=matches,state=state,lexical_point_certified=False,sense_IPM_certified=False))+'\n').encode())
        f.write('}\n')
    # Independently re-read the complete correction, enforce order and
    # numerator-preserving arithmetic, and ensure the old file is unchanged.
    revised=json.loads(output.read_bytes(),parse_float=D,parse_int=D)
    need(list(revised)==list(old) and len(revised)==len(entries),'preserve all source ranks')
    need(all(revised[r]=={w:ipm(n,N)} for r,w,v,n in entries),'complete output arithmetic replay')
    need(sha(a.approved)==APP and sha(a.raw)==RAW,'immutable inputs')
    res=dict(source=S,source_raw_sha256=RAW,source_body_sha256=BODY,old_approved_sha256=APP,official_info_proof_sha256=sorted(locks),
        old_denominator=OLDN,official_denominator=N,original_export_token_mass=mass,original_export_rows=nrows,approved_rows=len(entries),
        old_integer_numerator_mass=numass,new_rounded_IPM_mass=str(corrected_mass),counts=dict(stat),
        global_transform_matches=dict(global_matches),complete_global_transform=[t for t in transforms if global_matches[t]==len(entries)],
        unresolved_native_numerator_rows=held,denominator_repair_complete=True,old_numerator_normalization_fully_certified=stat['denominator_only_numerator_not_native_reconciled']==0,
        corrected_list_sha256=sha(output),row_proof_sha256=sha(ledger),source_replacement_authorized=False,
        historical_keys_and_cutoff_preserved=True,sense_IPM_certified=False,production_changed=False,global_certified=False)
    (a.out/'receipt.json').write_text(J(res)+'\n')
    print('ITWAC_SOURCE_RECEIPT',J(res),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('raw','approved','base','parent','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
