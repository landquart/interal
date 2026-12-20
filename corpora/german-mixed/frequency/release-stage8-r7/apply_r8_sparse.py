#!/usr/bin/env python3
"""Private sparse R8 exact address overlay over a pinned R7 authority."""
import argparse, csv, gzip, hashlib, io, json, os, sys, unicodedata
from collections import Counter, defaultdict
from decimal import Decimal, localcontext, ROUND_HALF_EVEN
from itertools import groupby, zip_longest
from pathlib import Path
import zstandard as Z

BASE='02fb5ac7cb7155ae7a8f43aadccf491211683b7fa6f26aecdf3fc1e15964d49c'
D415='126a4f0f4765a033c701248749736752137fb5e1523ff233070b8eeb2d98e4c3'
SCHEMA='interal-de-observed-frequency-v1.2'
POS=set('ADJ ADP ADV AUX CCONJ DET INTJ NOUN NUM PART PRON PROPN SCONJ VERB X'.split())
KINDS=('global','genre','source')
CHUNK=1024**2
def need(test,msg):
    if not test:raise ValueError(msg)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def jc(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()+b'\n'
def records(path):
    with Z.open(path,'rb') as src,io.BufferedReader(src) as z:
        for raw in z:yield raw,json.loads(raw)
def ipm(n,N):
    q,r=divmod(n*10**12,N);q+=2*r>N or (2*r==N and q%2)
    return f'{q//10**6}.{q%10**6:06d}'
def decipm(n,N):
    return str((Decimal(n)*1000000/Decimal(N)).quantize(Decimal('.000001'),ROUND_HALF_EVEN)) if n*10**12>=N else f'{(Decimal(n)*1000000/Decimal(N)).quantize(Decimal(".000001"),ROUND_HALF_EVEN):f}'
def overlay(r):
    deltas={k:Counter() for k in KINDS}; scope=Counter();seen=set()
    for x in r['rows']:
        s,g,l,p,n=x
        need(all(isinstance(x,str) and x for x in (s,g,l,p)) and p in POS and l==unicodedata.normalize('NFC',l) and type(n) is int and n!=0,'invalid signed typed row')
        need((s,g,l,p) not in seen,'duplicate addressed signed row')
        seen.add((s,g,l,p));deltas['global'][l,p]+=n;deltas['genre'][g,l,p]+=n;deltas['source'][s,l,p]+=n
        scope['global','all']+=n;scope['genre',g]+=n;scope['source',s]+=n
    for k in ('N_delta','UD_delta','punct_sym_delta'):need(type(r[k]) is int,'non-integer denominator delta')
    need(scope['global','all']==r['N_delta']==r['UD_delta']-r['punct_sym_delta'],'inconsistent denominator ledger')
    return {k:{x:n for x,n in v.items() if n} for k,v in deltas.items()},scope
def read_preamble(it):
    h=next(it);c=next(it);need(h[1][0]=='header' and c[1][0]=='columns' and h[1][1]['schema']==SCHEMA,'lineage or schema mismatch')
    totals={}
    while True:
        item=next(it,None)
        if item is None or item[1][0]!='totals':break
        _,k,g,N=item[1];need((k,g) not in totals and type(N) is int and N>0,'invalid baseline totals')
        totals[k,g]=N
    from itertools import chain
    return h[1][1],c,totals,chain(() if item is None else (item,),it)
def group(kind,key):return (kind,'all' if kind=='global' else key[0])
def header(old,r,hashd,new):
    h=dict(old);den=dict(h['denominator'])
    den['raw_UD_words_unchanged']+=r['UD_delta'];den['original_PUNCT_SYM_excluded']+=r['punct_sym_delta'];den['effective_lexical_N']=new
    need(new==den['raw_UD_words_unchanged']-den['original_PUNCT_SYM_excluded']-den['additional_technical_SYM_excluded']-den['approved_non_target_lexical_excluded'],'new denominator mismatch')
    h.update(observed_N=new,denominator=den,
      effective_snapshot_sha256=hashlib.sha256(jc(['private-r8-address-delta',old['effective_snapshot_sha256'],hashd])).hexdigest(),
      scope='Private R8 addressed-correction view based on mechanically complete R7; no production ingestion or Stage7 acceptance',
      addressed_r8={'delta_sha256':hashd,'baseline_archive_sha256':r['baseline_archive_sha256'],'N_delta':r['N_delta'],'UD_delta':r['UD_delta'],'punct_sym_delta':r['punct_sym_delta'],'raw_R7_immutable':True})
    return h
def dominant(l,c):
    if not c:return None
    m=max(c.values());return ['dominant',l,sum(c.values()),m,sorted(p for p,n in c.items() if n==m)]
def merge(orig,changes):
    it=iter(sorted(changes.items())); q=next(it,None)
    for raw,row in orig:
        k=tuple(row[1:-2])
        while q is not None and q[0]<k:
            yield q[0],q[1],None,None;q=next(it,None)
        if q is not None and q[0]==k:
            yield k,row[-2]+q[1],None,None;q=next(it,None)
        else:yield k,row[-2],row,raw
    while q is not None:
        yield q[0],q[1],None,None;q=next(it,None)
def build(base,output,r,hashd):
    delta,scope=overlay(r); old,cols,tot,it=read_preamble(records(base))
    need(set(scope)<=set(tot),'new source or genre unsupported for pinned R8')
    NT={x:n+scope[x] for x,n in tot.items()};need(min(NT.values())>0,'source/genre disappeared')
    h=header(old,r,hashd,NT['global','all'])
    affected={l for l,p in delta['global']}; values=defaultdict(dict);stats=Counter();scount=Counter()
    dig=hashlib.sha256()
    with output.open('xb') as f,Z.ZstdCompressor(level=7,write_checksum=True,threads=0).stream_writer(f) as z:
        def emit(row,raw=None):
            k=row[0]
            if raw is None:raw=jc(row)
            z.write(raw);dig.update(raw);stats['type_'+k]+=1
            if (k=='global' or k=='source') and row[-2]==1:stats[k+'_hapax_lemma_POS']+=1
            if k=='dominant':
                stats['dominant_tied' if len(row[-1])>1 else 'dominant_unique']+=1
                if row[2]==1:stats['global_hapax_lemma']+=1
        emit(['header',h]);emit(cols[1],cols[0])
        for k,N in NT.items():emit(['totals',*k,N])
        for kind,batch in groupby(it,key=lambda item:item[1][0]):
            if kind in KINDS:
                for k,n,row,raw in merge(batch,delta[kind]):
                    need(n>=0,'addressed subtraction exceeded pinned row total')
                    if n==0:continue
                    dim=group(kind,k);scount[dim]+=n
                    if row is None or NT[dim]!=tot[dim]:row=[kind,*k,n,ipm(n,NT[dim])];raw=None
                    if kind=='global' and k[0] in affected:values[k[0]][k[1]]=n
                    emit(row,raw)
            elif kind=='dominant':
                pending=iter(sorted(affected)); want=next(pending,None)
                for raw,row in batch:
                    l=row[1]
                    while want is not None and want<l:
                        y=dominant(want,values[want])
                        if y:emit(y)
                        want=next(pending,None)
                    if want==l:
                        y=dominant(want,values[want])
                        if y:emit(y)
                        want=next(pending,None)
                    else:emit(row,raw)
                while want is not None:
                    y=dominant(want,values[want])
                    if y:emit(y)
                    want=next(pending,None)
            else:raise ValueError('bad archive row type')
        need(scount==NT,'generated scopes fail mass conservation')
    return h,dict(stats),dig.hexdigest()
def verify(base,out,r,target,hashd):
    # Independent merge-join: observe AFTER minus BEFORE; compare directly with signed ledger.
    # This never calls the application merge or its integer IPM function.
    before,bc,bt,bi=read_preamble(records(base));after,ac,at,ai=read_preamble(records(out))
    need(bc==ac and set(bt)==set(at),'schema columns or scope changed')
    need(after==header(before,r,hashd,at['global','all']),'header mismatch')
    intended=defaultdict(Counter)
    for s,g,l,p,n in r['rows']:
        intended['global'][l,p]+=n;intended['genre'][g,l,p]+=n;intended['source'][s,l,p]+=n
    actual=defaultdict(Counter);masses=Counter();domain=Counter();tgt=defaultdict(set)
    affected={l for l,p in intended['global'] if intended['global'][l,p]}
    val=defaultdict(dict);seen_dominant=set();old_key=new_key=None
    order={k:i for i,k in enumerate((*KINDS,'dominant'))}
    def k(x):
        row=x[1];return (order[row[0]],tuple(row[1:-2]) if row[0]!='dominant' else (row[1],))
    x=next(bi,None);y=next(ai,None)
    while x is not None or y is not None:
        a=k(x) if x else None;b=k(y) if y else None
        take_x=x is not None and (b is None or a<=b)
        take_y=y is not None and (a is None or b<=a)
        if take_x:
            need(old_key is None or old_key<a,'baseline duplicate or unordered key');old_key=a
        if take_y:
            need(new_key is None or new_key<b,'output duplicate or unordered key');new_key=b
        row=(y if take_y else x)[1];kind=row[0]
        if kind in KINDS:
            key=tuple(row[1:-2]);tag=group(kind,key); old=x[1][-2] if take_x else 0; new=y[1][-2] if take_y else 0; d=new-old
            if d:actual[kind][key]=d
            if take_y:
                need(type(new) is int and new>0 and y[1][-1]==decipm(new,at[tag]),'independent Decimal IPM mismatch')
                masses[tag]+=new;domain[kind]+=1
                if kind=='global':
                    l,p=key
                    if l in affected:val[l][p]=new
                    if l in target:tgt[l].add(p)
        else:
            l=row[1]
            if l in affected:
                want=dominant(l,val.get(l,{}))
                need((y[1] if take_y else None)==want,'affected dominance mismatch')
                seen_dominant.add(l)
            else:need(take_x and take_y and x[0]==y[0],'unaffected dominance changed')
        if take_x:x=next(bi,None)
        if take_y:y=next(ai,None)
    need(masses==at and set(l for l,v in val.items() if v)<=seen_dominant,'scope mass or dominant coverage mismatch')
    expected={k:{x:y for x,y in c.items() if y} for k,c in intended.items()}
    for k in KINDS:need(actual[k]==expected.get(k,{}),'independent sparse differences do not match addresses')
    return {'scoped_rows':dict(domain),'distinct_nonzero_delta_keys':{k:len(actual[k]) for k in KINDS}},tgt

def d415_read(path):
    need(sha(path)==D415,'D415 namespace digest mismatch')
    mapping={'noun':'NOUN','verb':'VERB','adj':'ADJ','adv':'ADV','intj':'INTJ'}
    with path.open(encoding='utf-8',newline='') as f:raw=list(csv.DictReader(f,delimiter='\t'))
    need(len(raw)==937 and all(len({r[k] for r in raw if r[k]})==937 for k in ('history_id','lexeme_id','sense_id')),'D415 namespace cardinality mismatch')
    return [(unicodedata.normalize('NFC',r['word']),mapping.get(r['pos'])) for r in raw]
def d415_status(rows,target):
    status=Counter()
    for l,p in rows:
        k=('unmapped_requested_POS' if p is None else 'exact_form_POS' if p in target[l] else 'AUX_fallback' if p=='VERB' and 'AUX' in target[l] else 'other_POS_only' if target[l] else 'unobserved_not_zero')
        status[k]+=1
    return {'statuses':dict(status),'private_input_sha256':D415,'verified_unique_IDs':len(rows),'no_index_change':True}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for a in ('base','delta','out','target'):p.add_argument('--'+a,type=Path,required=True)
    p.add_argument('--delta-sha256',required=True)
    a=p.parse_args();os.umask(0o077)
    need(a.out.resolve().is_relative_to(Path('/tmp')) and not a.out.exists() and a.out.parent.is_dir(),'new private temporary output required')
    d0=a.delta.read_bytes();dh=hashlib.sha256(d0).hexdigest();r=json.loads(d0)
    need(dh==a.delta_sha256 and r['baseline_archive_sha256']==sha(a.base)==BASE,'pinned baseline or delta digest mismatch')
    rbp=a.base.with_name(a.base.name+'.receipt.json'); rb=json.loads(rbp.read_bytes())
    need(rb['complete_R7_mechanically'] is True and rb['ready_blocks']==478 and rb['artifact_sha256']==BASE and rb['all_S5_vs_independent_S4_exact_scoped_counts_equal'] is True,'pinned baseline receipt not verified')
    targets=d415_read(a.target)
    rec=a.out.with_name(a.out.name+'.receipt.json');need(not rec.exists(),'new receipt required')
    tmp=a.out.with_name('.'+a.out.name+'.tmp')
    try:
        h,stats,stream=build(a.base,tmp,r,dh)
        with localcontext() as c:
            c.prec=55
            v,dt=verify(a.base,tmp,r,{l for l,p in targets},dh)
        exact=d415_status(targets,dt)
        N=h['observed_N'];ld=h['denominator'];art=sha(tmp);size=tmp.stat().st_size
        patch_fields={k:x for k,x in r.items() if isinstance(x,str) and ('receipt' in k.lower() or 'patch' in k.lower()) and len(x)==64 and all(y in 'abcdef0123456789' for y in x)}
        need(bool(patch_fields),'confirmed patch-receipt SHA missing')
        inherit=('ready_snapshot_sha256','locked_stage1_receipt_sha256','input_manifest_sha256','ready_blocks','blocks_expected','preliminary_words_expected','observed_preliminary_words','observed_documents','source_count','source_genre_cells','technical_markup_N_delta','approved_non_German_lexical_N_delta','post_exclusion_preliminary_word_count')
        w={k:rb[k] for k in inherit}
        w.update(schema=SCHEMA,export=a.out.name,artifact_sha256=art,artifact_bytes=size,canonical_uncompressed_sha256=stream,schema_counts=stats,
          effective_snapshot_sha256=h['effective_snapshot_sha256'],observed_N=N,UD_including_PUNCT_and_SYM=ld['raw_UD_words_unchanged'],
          denominator_ledger=ld,genre_N={k:rb['genre_N'][k]+sum(x[-1] for x in r['rows'] if x[1]==k) for k in rb['genre_N']},
          complete_R7_mechanically=True,all_S5_vs_independent_S4_exact_scoped_counts_equal=False,
          pinned_R7_baseline_all_S5_vs_independent_S4_exact_scoped_counts_equal=True,
          R8_exact_confirmed_address_delta_independent_replay_verified=True,
          integer_Decimal_IPM_equal_and_verified_after_decompress=True,base_archive_sha256=BASE,base_archive_receipt_sha256=sha(rbp),
          address_delta_sha256=dh,patch_lineage_sha256_fields=patch_fields,delta_N=r['N_delta'],delta_UD=r['UD_delta'],delta_punct_sym=r['punct_sym_delta'],
          D415=exact,independent_stream_delta_check=v,no_raw_or_annotation_mutation_here=True,stage7_accuracy_accepted=False,public_release=False)
        os.link(tmp,a.out)
        with rec.open('xb') as f:f.write(jc(w))
        print(jc(w).decode(),end='',flush=True)
    finally:
        if tmp.exists():tmp.unlink()
if __name__=='__main__':main()
