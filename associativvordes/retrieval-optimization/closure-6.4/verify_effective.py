#!/usr/bin/env python3
"""Independent read-only audit of all frozen rows, owner scopes, replay and frequency.
Uses old opened validation only as regression, never as independent gold."""
import collections as C, gzip, hashlib, json, math, pathlib as P, resource, sqlite3, sys, tempfile, time
from replay_scope_cache import build, records, row, sha, logical, need, canon
ROOT=P.Path(sys.argv[1]);HERE=P.Path(__file__).parent;OUT=HERE/'effective'; old=HERE/'64_resume/final/retrieval-final.sqlite';new=OUT/'effective-index.sqlite';sc=HERE/'scopes';receipt=json.loads((OUT/'effective-receipt.json').read_text());sr=json.loads((sc/'new-scope-receipt.json').read_text());freeze=json.loads((HERE/'64_resume/final/freeze-final.json').read_text());owner=json.loads((ROOT/'owner64/owner-decisions.json').read_text());t=time.monotonic()
def ro(p):return p.resolve().as_uri()+'?mode=ro&immutable=1'
need(sha(new)==receipt['database_sha256'] and sha(old)==freeze['database_sha256'],'database pins');d=sqlite3.connect(ro(new),uri=True);d.execute('attach database ? as frozen',(ro(old),));d.execute('attach database ? as newscope',(ro(sc/'new-scopes.sqlite'),));
# Full equality, not merely aggregate count. Preserve frozen masks and all auxiliary tables.
for tb in ('query','proposal','development_provenance','source','prior_decision','catalog_decision','catalog_decision_candidate','catalog_decision_reading','catalog_owner_decision_history','query_metadata','search_seed'):
 need(d.execute(f'select count(*) from main.{tb}').fetchone()==d.execute(f'select count(*) from frozen.{tb}').fetchone(),'table census '+tb)
 for a,b in [('main','frozen'),('frozen','main')]:need(d.execute(f'select * from {a}.{tb} except select * from {b}.{tb} limit 1').fetchone() is None,'table mismatch '+tb)
 print('preserved',tb,flush=True)
need(d.execute('select * from owner_proposal except select * from newscope.proposal').fetchone() is None and d.execute('select * from newscope.proposal except select * from owner_proposal').fetchone() is None,'incremental pair equivalence')
need(d.execute('select count(*) from effective_proposal').fetchone()==(5484693,),'total pairs');need(d.execute('select count(*) from effective_query').fetchone()==(192,),'queries')
# All decisions, transfers, base exclusion from derivative routing and source evidence hashes.
for e in owner['entries']:
 for x in e['decisions']:
  r=d.execute('select status,family,word,sense from effective_decision where id=?',(x['id'],)).fetchall();need(r==[(x['status'],x['family_id'],e['word'],e['gloss'])],'effective scope');r2=d.execute('select family_id,language,word,lexeme_id,sense_id from owner_confirmed_membership where decision_id=?',(x['id'],)).fetchall();need(r2==([(x['family_id'],e['language'],e['word'],e['lexeme_id'],e['sense_id'])] if x['status']=='eligible' else []),'membership scope')
need(d.execute("select count(*) from archival_diagnostic where role='base' and model_id is not null").fetchone()==(0,),'base model leakage');need(d.execute("select count(*) from archival_diagnostic where role='base'").fetchone()==(492,),'base census');need(d.execute('select count(*) from archival_model_audit').fetchone()==(4362,),'model audit');need(d.execute("select count(*) from archival_model_audit where json_extract(payload,'$.selected_membership') is not null or json_extract(payload,'$.pool_closed')<>0").fetchone()==(0,),'false model closure')
# Actual source witness replay, normal and interrupted/resumed, and independent order/duplicate union.
log=sc/'new-scope-evidence.jsonl.gz';assert sha(log)==sr['evidence_sha256'];expected=sr['evidence_sha256'];events=[row(x) for _,x in records(log)];rev={}
for q,l,w,m in reversed(events+events):rev[q,l,w]=rev.get((q,l,w),0)|m
need(sorted((q,l,w,m) for (q,l,w),m in rev.items())==d.execute('select query,language,word,mask from owner_proposal order by query,language,word').fetchall(),'reversed duplicate event equivalence')
with tempfile.TemporaryDirectory() as td:
 p=P.Path(td);start=time.monotonic();fresh=build(log,expected,p/'fresh.sqlite');freshseconds=time.monotonic()-start;mid=build(log,expected,p/'resumed.sqlite',interrupt_at=12345);need(mid['state']=='interrupted' and not (p/'resumed.sqlite').exists(),'interruption unpublished');start=time.monotonic();resumed=build(log,expected,p/'resumed.sqlite');resume_seconds=time.monotonic()-start;need(fresh['logical_sha256']==resumed['logical_sha256'] and fresh['pairs']==resumed['pairs']==sr['pairs'],'resume equality');need(build(log,expected,p/'resumed.sqlite')['state']=='already_complete','repeat checkpoint');
 # Exercise corrupted and unavailable real source data. No unpinned fallback.
 (p/'corrupt.gz').write_bytes(log.read_bytes()[:-17]);bad=False
 try:build(p/'corrupt.gz',expected,p/'bad.sqlite')
 except ValueError:bad=True
 need(bad and not (p/'bad.sqlite').exists(),'corrupt source rejected');bad=False
 try:build(p/'missing.gz',expected,p/'missing.sqlite')
 except FileNotFoundError:bad=True
 need(bad and not (p/'missing.sqlite').exists(),'missing source rejected');
 # Actual checkpoint logical corruption (valid SQLite page, wrong masks) must be rejected.
 build(log,expected,p/'tampered.sqlite',interrupt_at=12345)
 with sqlite3.connect(p/'tampered.partial') as c:
  key=c.execute('select query,language,word from proposal limit 1').fetchone();c.execute('update proposal set mask=mask|64 where query=? and language=? and word=?',key)
 bad=False
 try:build(log,expected,p/'tampered.sqlite')
 except ValueError:bad=True
 need(bad and not (p/'tampered.sqlite').exists(),'checkpoint logical corruption rejected')
# Compare every previously published registered frequency profile whose exact-mode key exists.
freqcount=C.Counter();maxerr=0
with gzip.open(HERE/'64_resume/final/registered-frequency-profiles.jsonl.gz','rt') as f:
 for line in f:
  r=json.loads(line);l,w,mode=r['language'],r['word'],r['mode'];x=d.execute('select payload from spelling_frequency where language=? and word=? and mode=?',(l,w,mode)).fetchone()
  if x is None:freqcount['previous_profile_not_in_exact_frame']+=1;continue
  a=json.loads(x[0]);freqcount['compared']+=1;maxerr=max(maxerr,abs(a['F'][1]-r['F'][1]));need(a['F'][0]==r['F'][0] and abs(a['F'][1]-r['F'][1])<1e-10,'old frequency formula regression');need(a['sense_IPM_certified']==r['sense_IPM_certified']==False,'sense frequency');
  p1={x['source']:x for x in a['observations']};p2={x['source']:x for x in r['observations']};need(set(p1)==set(p2),'frequency sources')
  for sid in p1:
   v,y=p1[sid],p2[sid];need(v['coverage']==y['coverage'] and v['cutoffIpm']==y['cutoffIpm'],'coverage');need(sorted(v['hits'],key=lambda x:x['rank'])==sorted(y['hits'],key=lambda x:x['rank']),'frequency raw observations');need(v['upper_IPM']==y['upper_IPM'] or isinstance(v['upper_IPM'],(int,float)) and isinstance(y['upper_IPM'],(int,float)) and math.isclose(v['upper_IPM'],y['upper_IPM'],rel_tol=1e-14,abs_tol=1e-14),'frequency upper interval')
# Original frozen evaluation regression; unchanged labels, opened internal split, not independent.
reg=C.defaultdict(C.Counter)
with gzip.open(HERE/'64_resume/final/frozen-evaluation-rows.jsonl.gz','rt') as f:
 for line in f:
  r=json.loads(line)
  if not r['registered']:continue
  v=d.execute('select mask from proposal where query=? and language=? and word=?',(r['query'],r['language'],r['word'])).fetchone();m=v[0] if v else 0;found=bool(m if r['split']=='development' else m&freeze['symmetric_mask']);need(found==r['retrieved'],'frozen evaluation mismatch');reg[r['split']]['rows']+=1;reg[r['split']]['hits']+=found
need(reg['development']=={'rows':7108,'hits':6292} and reg['internal_validation']=={'rows':1736,'hits':1552},'frozen evaluation totals')
# Actual complete enumeration of all registered query-language slots, locally cached SQLite.
lat=[];count=0
for q,src in d.execute('select * from effective_query order by id').fetchall():
 for l in ('de','en','es','fr','it','ru'):
  ts=time.perf_counter();tb='proposal' if src=='frozen' else 'owner_proposal';count+=sum(1 for _ in d.execute(f'select word,mask from {tb} where query=? and language=?',(q,l)));lat.append((time.perf_counter()-ts)*1000)
need(count==receipt['effective_pairs'] and len(lat)==1152,'complete enumeration');lat.sort();quant=lambda p:lat[min(len(lat)-1,math.ceil(p*len(lat))-1)]
need(d.execute('pragma integrity_check').fetchone()==('ok',) and not d.execute('pragma foreign_key_check').fetchall(),'final database integrity');d.close();need(sha(old)==freeze['database_sha256'] and sha(new)==receipt['database_sha256'],'read-only audit preserved hashes')
r=dict(schema='stage64-effective-regression/1',original_rows_exact_preserved=True,original_pairs=freeze['total_candidate_pairs'],added_pairs=sr['pairs'],all_queries=192,all_query_language_slots=len(lat),all_candidate_pairs_enumerated=count,latency_local_ms={'p50':quant(.5),'p95':quant(.95),'p99':quant(.99)},source_event_count=len(events),full_replay=fresh,resumed_replay=resumed,recovery_seconds=resume_seconds,fresh_replay_seconds=freshseconds,reverse_duplicate_equivalent=True,missing_source_rejected=True,corrupt_source_rejected=True,corrupt_checkpoint_rejected=True,original_frozen_coverage={k:dict(v) for k,v in reg.items()},frequency_profile_regression=dict(freqcount),frequency_max_abs_error=maxerr,owner_scope_integrity=True,reference_changed=False,production_changed=False,independent_test_available=False,seconds=time.monotonic()-t,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
(OUT/'regression-receipt.json').write_text(json.dumps(r,ensure_ascii=False,indent=2,sort_keys=True)+'\n');print(canon(r),flush=True)
