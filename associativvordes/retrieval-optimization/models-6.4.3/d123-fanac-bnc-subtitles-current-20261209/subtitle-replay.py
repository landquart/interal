#!/usr/bin/env python3
"""Replay archived subtitle transformations and derive conditional bounds, not membership."""
import argparse,collections,decimal,gzip,hashlib,json,sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
p=argparse.ArgumentParser()
for n in ('root','bnc-receipt','lookup','source-folder','source-lock','code','registry','output'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
sys.dont_write_bytecode=True
sys.path.insert(0,str(a.code.resolve()))
from automatic_frequency import recalc,load_lock
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert sha(a.bnc_receipt)=='190a98741f1a037f1da3ba747a1c0c6035536211ee31b6304887ccc2cc5cb377'
assert sha(a.lookup)=='8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'
assert sha(a.registry)=='a04bd1575730bebcbf0519b10e94eb10636cf00a833d22f9726ed16ca3b0a8ad'
assert sha(a.code/'automatic_frequency.py')=='f9c6fef4d829a31c4f2eaae012210fe4844d8ca78d8f8e3a8b744926f2aaee22'
srcpins={'2016':('188448ca157531e54dab4858473eebdd47651eced6da9732444ea3d008e09800',534751689,955213,
                 '6d2a32172ebccfca2bd54a1d7ad110d1aa864a5e3ef9aed45398e4c97f521e14'),
          '2018':('7fea67ab954e2c01df6c608c9826e594cf36f8823b3243554f88245fb75dc506',690871569,1656996,
                 '3847f8cffbfd93dd1b210138f1605109925d29f731163f2e13c3ef24933bf2bb')}
S={i:s for i,s in load_lock(a.source_lock,'d1a0777c5318b35992b60413cf43de203e3f1b7b709b1f3d5e7c5ca769cdee79').items() if s['language']=='en'}
assert all(sha(a.source_folder/i)==s['sha256'] for i,s in S.items())
bnc=json.loads(a.bnc_receipt.read_bytes())
lookup=json.loads(gzip.decompress(a.lookup.read_bytes()))
groups={k:set(v['named_forms']) for k,v in bnc['target_groups'].items()}
wanted=set.union(*groups.values())
D=decimal.Decimal; q=D('.000001')
bad=set("0123456789._/@\\|=+*#[]{}<>~^$%&;:,!?()\"“”«»"+chr(96))
def valid(w):return bool(w) and len(w)<=45 and w.isalpha() and not any(x in bad for x in w)
def subtitle(y):
 f=a.root/f'en-{y}.txt';pin,den_expected,rows_expected,hash_expected=srcpins[y]
 assert sha(f)==pin
 cs=collections.Counter(); relevant=[]; outside=[]
 with f.open('rb') as fd:
  for i,b in enumerate(fd,1):
   o,k=b.decode('utf8',errors='ignore').strip().rsplit(maxsplit=1)
   w=o.lower().strip();n=int(k);key=w.replace('‐','-').replace('‑','-')
   if not valid(w):
    if key in wanted:outside.append([i,o,n,key])
    continue
   u=lookup.get(w) or w
   if isinstance(u,(list,tuple)):u=u[0] if u else w
   u=str(u).lower().strip()
   if not valid(u):u=w
   cs[u]+=n
   if u in wanted or key in wanted:relevant.append([i,o,n,u,key])
 den=sum(cs.values());assert i==rows_expected and den==den_expected
 fresh={str(r):{w:float((D(n)*1_000_000/den).quantize(q,rounding=decimal.ROUND_HALF_UP))} for r,(w,n) in enumerate(sorted(cs.items(),key=lambda kv:(-kv[1],kv[0])),1)}
 assert hashlib.sha256(json.dumps(fresh,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()==hash_expected
 sid=f'en/hermit_{y}_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json'
 approve=json.loads((a.source_folder/sid).read_bytes(),parse_float=D)
 app={w:str(v) for row in approve.values() for w,v in row.items() if w in wanted}
 historically={w:str(v) for row in fresh.values() for w,v in row.items() if w in wanted}
 assert all(D(v)==D(historically[w]) for w,v in app.items())
 out={}
 for name,forms in groups.items():
  ends=[r for r in relevant if r[3] in forms or r[4] in forms]; excludes=[r for r in outside if r[3] in forms]
  # Retain exact dictionary spelling aliases outside the historical pipeline as positive diagnostics.
  assert all(r[3] in forms for r in ends)
  n=sum(r[2] for r in ends)
  out[name]=dict(observed_contributors=ends,excluded_literal_aliases=excludes,source_IPM_upper_for_named_pipeline_buckets=str((D(n)*1_000_000/den).quantize(q,rounding=decimal.ROUND_CEILING)),
                 approved_rows={w:v for w,v in app.items() if w in forms})
 return sid,dict(denominator=den,replayed_full_hash=hash_expected,groups=out)
if __name__=='__main__':
 import sqlite3
 with ProcessPoolExecutor(max_workers=2) as ex: subs=dict(ex.map(subtitle,('2016','2018')))
 reg=sqlite3.connect(a.registry.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 payload,=reg.execute('select payload from model where id=?',('stage643:model:ag:en:latin-pivot:activus',)).fetchone()
 active,=[r for r in json.loads(payload)['candidates'] if r['word']=='active']
 floors=active['F'][0];assert floors==22.841492314790425
 bncid='en/bnc-clean2.lemmatized_spacy_ipm6.json'; web='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
 assert bnc['target_groups']['fanac']['zero_for_named_BNC_word_tokens_only']
 obs={sid:[0,None] for sid in S}; obs[bncid]=[0,0]
 for sid,s in subs.items():obs[sid]=[0,float(s['groups']['fanac']['source_IPM_upper_for_named_pipeline_buckets'])]
 def eval(w):return recalc(S,{**obs,web:[0,w]})[0]
 outer=eval(None);lo=0;hi=301
 for _ in range(90):
  m=(hi+lo)/2
  if eval(m)[1]<floors:lo=m
  else:hi=m
 bound=float(D(str(lo)).quantize(q,rounding=decimal.ROUND_DOWN))
 assert eval(bound)[1]<floors and outer[1]>=floors
 out=dict(schema='stage643-v181-d123-historical-subtitle-named-forms/1',source_groups=subs,source_pins=srcpins,active_anchor=active,
          fanac_conditional_F_with_web_unknown=outer,fanac_strict_web_IPM_upper_at_most_if_spelling_closure_proved=bound,
          native_web_source_upper_not_proved=True,strict_pruning_asserted=False,no_frequency_written=True,canonical_changes=False)
 a.output.write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
