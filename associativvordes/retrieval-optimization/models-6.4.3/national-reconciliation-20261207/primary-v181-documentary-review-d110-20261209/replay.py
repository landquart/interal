#!/usr/bin/env python3
"""Replay the exact historical German subtitle normalization and union caps."""
import argparse,gzip,hashlib,json,sys
from collections import Counter,defaultdict
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_UP
from pathlib import Path
from zipfile import ZipFile
p=argparse.ArgumentParser()
for n in ('raw','wheel','code','source-lock','source-root','dlex','handoff','output'):
    p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
sys.dont_write_bytecode=True
sys.path.insert(0,str(a.code.resolve()))
from automatic_frequency import recalc,load_lock
def dig(b):return hashlib.sha256(b).hexdigest()
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
pins={'raw':'a5fc13f4efaaf70fd9226d11295fd3cd4c2264852ee1fad22c0abaf64acec8dc',
      'wheel':'466f21f087e4144bc93800679437ec5a17be7d0888734b1ba880b3ecb0978bc6',
      'source_lock':'d1a0777c5318b35992b60413cf43de203e3f1b7b709b1f3d5e7c5ca769cdee79',
      'dlex':'eda20d8eb4724a3498b472a779135df54e546183221aea419339eac1c953bb3f',
      'handoff':'46a34e194eeb8ccde88d12d5e71cfb8f826b8b1e0a1125f44684cb3711af8874'}
for n,h in pins.items():
    if sha(getattr(a,n))!=h:raise ValueError(n)
assert sha(a.code/'automatic_frequency.py')=='f9c6fef4d829a31c4f2eaae012210fe4844d8ca78d8f8e3a8b744926f2aaee22'
with ZipFile(a.wheel) as z: lc=z.read('spacy_lookups_data/data/de_lemma_lookup.json.gz')
assert dig(lc)=='0c0f5dac443205e90e0a38538b012b04333d88f8982cb82785caa8d1d0637884'
lookup=json.loads(gzip.decompress(lc))
bad=set("0123456789._/@\\|=+*#[]{}<>~^`$%&;:,!?()\"“”«»")
def valid(w):return bool(w) and len(w)<=45 and w.isalpha() and not any(x in bad for x in w)
surfaces={'Datei':{'datei','dateien'},'Präposition':{'präposition','präpositionen'}}
interest=set().union(*surfaces.values())
bins=Counter(); contributors=defaultdict(list); raw_count=0; raw_loci=defaultdict(list)
with a.raw.open('rb') as f:
    for n,line in enumerate(f,1):
        orig,c=line.decode('utf8',errors='ignore').strip().rsplit(maxsplit=1)
        w=orig.lower().strip(); c=int(c); raw_count+=c
        if w in interest:raw_loci[w].append([n,orig,c])
        if not valid(w):continue
        v=lookup.get(w) or w
        if isinstance(v,(list,tuple)):v=v[0] if v else w
        v=str(v).lower().strip()
        if not valid(v):v=w
        bins[v]+=c
        if v in interest:contributors[v].append([n,orig,c])
        if w in interest and w!=v:raise ValueError('surface maps outside the declared buckets')
assert n==1157685 and raw_count==156169536
den=sum(bins.values());assert den==155349177
q=D('.000001')
fresh={str(i):{w:float((D(c)*1_000_000/den).quantize(q,rounding=ROUND_HALF_UP))} for i,(w,c) in enumerate(sorted(bins.items(),key=lambda kv:(-kv[1],kv[0])),1)}
fresh_hash=dig(json.dumps(fresh,ensure_ascii=False,separators=(',',':')).encode())
assert fresh_hash=='55abda4905e1f1de43ca5e7abf02265684044c0a4e6045c0adc14f90a22bd6d2'
src={i:s for i,s in load_lock(a.source_lock,pins['source_lock']).items() if s['language']=='de'}
assert all(sha(a.source_root/i)==s['sha256'] for i,s in src.items())
sid='de/hermit_2018_de_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json'
did='de/dlexdb.lemma.cleaned_ipm6.json'
app={w:[i,f] for i,x in json.loads((a.source_root/sid).read_bytes(),parse_float=D).items() for w,f in x.items() if w in interest}
hist={w:[i,f] for i,x in fresh.items() for w,f in x.items() if w in interest}
assert set(app)==set(hist)==interest and all(app[k][1]==D(str(hist[k][1])) for k in app)
dlex=json.loads(a.dlex.read_bytes())
ks={'Datei':dlex['exact_possible_reading_keys'],
    'Präposition':[x['archive_exact_key'] for x in json.loads(a.handoff.read_bytes())['scoped_evidence'] if x['archive_exact_key'][2][1]==10807]}
assert len(ks['Datei'])==1 and len(ks['Präposition'])==2
notes={'Datei':'https://www.duden.de/rechtschreibung/Datei','Präposition':'https://www.duden.de/rechtschreibung/Praeposition'}
out={}
for head,ws in surfaces.items():
    count=sum(bins[w] for w in ws)
    numer=D(count)*1_000_000/den
    hi=max(sum(app[w][1] for w in ws),numer.quantize(q,rounding=ROUND_UP))
    raw_hi=sum(x[2] for w in ws for x in raw_loci[w])
    assert raw_hi<=count
    du=dlex['DLEX_spelling_IPM_interval'][1] if head=='Datei' else dlex['other_verified_singleton_spelling_aggregate_parity']['präposition']['source_only_spelling_upper']
    obs={i:[0,None] for i in src};obs[sid]=[0,float(hi)];obs[did]=[0,du]
    F,cats=recalc(src,obs)
    out[head]=dict(head=head,arbitrary_orthographic_aliases_not_transferred=True,canonical_model_edited=False,
      exact_scope_candidates=ks[head],morphology_source=notes[head],forms=sorted(ws),
      public_corpus_forms={w:raw_loci[w] for w in sorted(ws)},actual_bucket_preimages={w:contributors[w] for w in sorted(ws)},
      approved_buckets={w:[app[w][0],str(app[w][1])] for w in sorted(ws)},
      exact_tokens_union=count,SPACY_2018_IPM=[0,str(hi)],DLEX_IPM=[0,du],
      F_conditional=F,category_intervals=cats,
      combined_shared_token_upper_not_copied_per_sense=True,frequency_transferred=False)
result=dict(schema='stage643-german-case-neutral-source-union/1',input_locks=pins,
            historical_full_replay_sha256=fresh_hash,raw_token_total=raw_count,normalization_denominator=den,
            source_url='https://github.com/hermitdave/FrequencyWords/blob/525f9b560de45753a5ea01069454e72e9aa541c6/content/2018/de/de_full.txt',
            scope_uncertified=True,counted_acceptance_delta=0,canonical_changes=False,records=out)
a.output.write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
print({x:(v['exact_tokens_union'],v['SPACY_2018_IPM'],v['F_conditional']) for x,v in out.items()},flush=True)
