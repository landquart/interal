#!/usr/bin/env python3
"""Independent portable audit of a published stage-6.1 source store."""
import collections, hashlib, json, math, sqlite3, sys, time
from pathlib import Path
from assemble import audit, canon, sha, check
W={'subtitles':.3,'normative':.3,'web':.3,'mixed':.1}
def near(a,b):return a is b if a is None or b is None else math.isclose(a,b,abs_tol=1e-8,rel_tol=1e-10)
def verify(db,receipt):
 t=time.monotonic();r=json.loads(receipt.read_text());check(sha(db)==r['database_sha256'],'published DB pin')
 with sqlite3.connect(f'file:{db}?mode=ro',uri=True) as d:
  check(audit(d)==r['audit'],'audit');check(json.loads(d.execute('select identity from lock').fetchone()[0])==r['identity'],'lock');profiles=observations=pairs=0
  prefixes={};ids=[x[0] for x in d.execute('select id from native_anchor order by priority,id')]
  for p in (1,5,25,100):
   n=(len(ids)*p+99)//100;prefixes[str(p)]={'units':n,'sha256':hashlib.sha256('\n'.join(ids[:n]).encode()).hexdigest()}
  check(prefixes['1']['sha256']=='2a237ef5206e90e96e0b8be6124261a6c7db4914a90fd8d5c1b27c5f9965e6c0','sample pin')
  for k,raw in d.execute('select channel,payload from frequency_receipt order by channel'):
   rec=json.loads(raw);h=hashlib.sha256();l='ru' if k=='ru_projection' else k
   for a,i,ordinal,payload in d.execute('select anchor,native_id,ordinal,payload from frequency_profile where channel=? order by ordinal',(k,)):
    h.update(payload);p=json.loads(payload);profiles+=1;check((p['anchor'],p['native_id'],p['language'])==(a,i,l),'profile key')
    obs={x['sourceId']:x for x in p['observations']};cats=p['conditionalF']['categories'];used=[];f=[0.,0.];ip=[0.,0.]
    for cat,c in cats.items():
     w=W[cat]/sum(W[j] for j in cats);check(near(w,c['weight']),'category weight');ss=c['sourceIds'];used+=ss
     for j in (0,1):
      vals=[obs[s]['ipm'][j] for s in ss];check(vals and all(x is None or x>=0 and math.isfinite(x) for x in vals),'IPM');avg=None if None in vals else sum(vals)/len(vals);score=100. if avg is None else min(100.,100*math.log10(1+avg)/math.log10(301));check(near(avg,c['averageIpm'][j]) and near(score,c['F'][j]),'F');f[j]+=w*score;ip[j]=None if avg is None or ip[j] is None else ip[j]+w*avg
    check(len(used)==len(set(used))==len(obs) and set(used)==set(obs),'source coverage')
    check(all(near(min(100.,f[j]),p['conditionalF']['interval'][j]) and near(ip[j],p['conditionalF']['weightedIpm'][j]) for j in (0,1)),'F interval')
    for sid,payload2 in d.execute('select source_id,payload from frequency_observation where channel=? and anchor=? and native_id=?',(k,a,i)):
     check(json.loads(payload2)==obs.pop(sid),'source observation');observations+=1
    check(not obs,'missing observation')
   check(h.hexdigest()==rec['sha256' if k=='ru_projection' else 'nativeFrequencySHA256'],'profile stream')
   if k!='ru_projection':
    h=hashlib.sha256();counts=collections.Counter();n=0
    for ordinal,q,w,m in d.execute('select ordinal,query,word,mask from frequency_capture where language=? order by ordinal',(l,)):
     n+=1;check(n==ordinal,'capture ordinal');h.update((canon([q,w,m])+'\n').encode());counts[q]+=1
    check(h.hexdigest()==rec['sha256'],'capture stream hash');check(all(counts[q]==v['union'] for q,v in rec['counts'].items()),'capture count');pairs+=n
  check((profiles,observations,pairs)==(9825,38742,2680490),'totals')
  for pin,raw in d.execute('select raw_sha256,payload from wiki_record join wiki_matched_raw using(line)'):check(hashlib.sha256(raw).hexdigest()==pin,'Wiktextract matched raw')
  result={'schema':'stage61-portable-verification/1','database_sha256':r['database_sha256'],'profiles_recomputed':profiles,'observations_verified':observations,'capture_pairs_verified':pairs,'prefixes':prefixes,'foreign_key_errors':0,'scientific_acceptance':False,'seconds':time.monotonic()-t}
  print(json.dumps(result,indent=2));return result
if __name__=='__main__':verify(*map(Path,sys.argv[1:3]))
