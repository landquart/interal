"""python verify_candidate.py --help ; UTF-8 JSON request, JSON response. No external API."""
import argparse,sys,json,time
from engine import Engine
from frequency import FrequencyPack
def main():
 p=argparse.ArgumentParser();p.add_argument('--r28',required=True);p.add_argument('--d423',required=True);p.add_argument('--v5',required=True);p.add_argument('--cache');p.add_argument('--frequency-manifest');p.add_argument('--prepared',help='optional private directory from prepare_sources.py');p.add_argument('--reviews');p.add_argument('--evidence-root');p.add_argument('--register-review',action='store_true',help='deliberately record an explicit local expert attestation; never a default action')
 for s in ('kaikki','ruwordnet','glemm','morphynet'):p.add_argument('--'+s)
 g=p.add_mutually_exclusive_group(required=True);g.add_argument('--request',help='JSON object');g.add_argument('--lines',action='store_true',help='one JSON request per stdin line; retains read-only snapshot in memory')
 a=p.parse_args();start=time.perf_counter();e=Engine(a.r28,a.d423,a.v5,a.cache,{k:getattr(a,k) for k in ('kaikki','ruwordnet','glemm','morphynet') if getattr(a,k)})
 try:
  if a.prepared:
   from prepared import Prepared
   e.prepared=Prepared(e,a.prepared)
  freq=FrequencyPack(a.frequency_manifest) if a.frequency_manifest else None
  store=None
  if a.reviews:
   from local_review import ReviewStore
   if not a.evidence_root:raise ValueError('--evidence-root required with --reviews')
   store=ReviewStore(a.reviews,a.evidence_root,e)
  if a.register_review and not store:raise ValueError('--register-review requires --reviews')
  inp=[a.request] if a.request is not None else sys.stdin
  for line in inp:
   if not line.strip():continue
   try:
    t=time.perf_counter();z=json.loads(line);out=store.register(z) if a.register_review else (store.resolve(z,freq) if store else {'status':'insufficient_evidence','reason':'no opt-in local review store'}) if z.get('kind') in ('local_primary','local_derivative') else e.run(z,freq);print(json.dumps({'ok':True,'query_ms':round((time.perf_counter()-t)*1000,3),'result':out},ensure_ascii=False),flush=True)
   except (ValueError,KeyError,IndexError,FileNotFoundError,TypeError) as err:
    print(json.dumps({'ok':False,'error':str(err)},ensure_ascii=False),flush=True)
    if not a.lines:return 2
 finally:e.close()
 return 0
if __name__=='__main__':sys.exit(main())
