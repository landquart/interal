import collections as C,gzip,hashlib,json,pathlib,sqlite3,time,zipfile,unicodedata as U
R=pathlib.Path('/mnt/data');O=R/'64_resume';D=O/'result';t=time.monotonic()
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def ro(p):return p.resolve().as_uri()+'?mode=ro&immutable=1'
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
p=O/'retrieval-overlay-v3.sqlite';d=sqlite3.connect(p);d.execute('pragma foreign_keys=on');d.execute('attach database ? as prior',(ro(R/'stage64_delta/retrieval-overlay-v2.sqlite'),));oldB=json.loads(d.execute("select value from prior.meta where key='channels'").fetchone()[0]);oldmask=sum(oldB.values());B=json.loads(d.execute("select value from main.meta where key='channels'").fetchone()[0]);gn=[n for n in B if n.startswith('glemm_')];gm=sum(B[n] for n in gn);vm=B['legacy_v2_exact'];
for a,b in [('main','prior'),('prior','main')]:
 need(not d.execute(f'select * from {a}.prior_decision except select * from {b}.prior_decision limit 1').fetchone(),'prior decisions changed')
need(not d.execute('select query,language,word,mask from prior.proposal except select query,language,word,mask & ? from main.proposal',(oldmask,)).fetchone(),'old pairs lost')
need(not d.execute('select query,language,word,mask & ? from main.proposal where mask & ? <> 0 except select query,language,word,mask from prior.proposal',(oldmask,oldmask)).fetchone(),'old masks changed')
need(d.execute('pragma main.integrity_check').fetchone()==('ok',) and not d.execute('pragma main.foreign_key_check').fetchall(),'integrity');n=d.execute('select count(*) from proposal').fetchone()[0]
# Independently verify all GLeMM proposal masks match the SQLite overlay exactly.
qs=[x[0] for x in d.execute('select id from query order by id')];names=['glemm_exact_seed','glemm_native_endpoint','glemm_normalized_stem','glemm_shared_native_stem'];counts={};paircount=C.Counter()
for line in (O/'resume.log').read_text().splitlines():
 if line.startswith('RESUMED '):_,l,j=line.split(' ',2);counts[l]=json.loads(j)
 elif len(line)>3 and line[:2] in ('de','en','es','fr','it','ru') and line[2:4]==' {':l,j=line.split(' ',1);counts[l]=json.loads(j)
need(len(counts)==6 and sum(sum(v['source_rows'].values()) for v in counts.values())==2802615,'source census')
for l in counts:
 seen=0
 with gzip.open(O/(l+'-glemm-proposals.jsonl.gz'),'rt',encoding='utf8') as f:
  for x in map(json.loads,f):
   m=C.defaultdict(int)
   for ch,raw in zip(names,x['masks']):
    bits=int(raw,16);paircount[ch]+=bits.bit_count()
    while bits:
     b=bits&-bits;m[qs[b.bit_length()-1]]|=B[ch];bits^=b
   for q,val in m.items():need(d.execute('select mask & ? from proposal where query=? and language=? and word=?',(gm,q,l,x['word'])).fetchone()==(val,),'GLeMM mask mismatch')
   seen+=len(m)
 need(seen==d.execute('select count(*) from proposal where language=? and mask & ? <>0',(l,gm)).fetchone()[0],'GLeMM pairs census '+l)
ct=C.Counter();lang=C.defaultdict(C.Counter);fam=C.defaultdict(C.Counter)
with zipfile.ZipFile(R/'Interal_reference_projection.zip') as z:
 f='projections/development/families.jsonl';b=z.read(f);need(hashlib.sha256(b).hexdigest()==json.loads(z.read('projections/development/SHA256SUMS.json'))['families.jsonl'],'family pin');families={x['id']:x['element_id'] for x in map(json.loads,b.splitlines())}
with (O/'development-v3-audit.jsonl').open() as f, (O/'development-v3-verified.jsonl').open('w') as out:
 for r in map(json.loads,f):
  q,l,w=families[r['family']],r['language'],U.normalize('NFC',r['word']);m=d.execute('select mask from proposal where query=? and language=? and word=?',(q,l,w)).fetchone();m=m[0] if m else 0;old=bool(m&oldmask);g=bool(m&gm);v=bool(m&vm);state='previously_covered' if old else 'new_glemm' if g else 'restored_legacy' if v else 'not_found';need(old==r['union_retrieved'] and bool(m)==r['union_v3'] and v==r['legacy_v2_exact'],'record mismatch');r['state_v3']=state
  for c in (ct,lang[l],fam[r['family']]):
   c['records']+=1;c['legacy_found']+=v;c['previous_found']+=old;c['glemm_found']+=g;c['old_legacy_overlap']+=v and old;c['union_found']+=bool(m);c[state]+=1;c['legacy_and_glemm']+=v and g;c['missing_with_glemm_carrier']+=not m and r['glemm_carrier']
  out.write(js(r)+'\n')
need(ct['records']==7108 and ct['legacy_found']==931 and ct['previous_found']==5041,'baseline census');need(sum(ct[k] for k in ('previously_covered','new_glemm','restored_legacy','not_found'))==7108,'disjoint partition');need(ct['union_found']==ct['previously_covered']+ct['new_glemm']+ct['restored_legacy'],'union count')
# Verify old morphology source raw rows against attached exact archive directly by locator, not only hashes.
import bz2
m=sqlite3.connect(ro(D/'family-morphology64-v2.sqlite'),uri=True);oldrows=0
with zipfile.ZipFile(R/'GLeMM-2.0-39502017(4).zip') as z:
 for a in json.loads(z.read('source-lock.json'))['artifacts']:
  expect=dict(m.execute('select line,raw from observation where source=?',(a['id'],)));seen=0
  with z.open(a['path']) as raw,bz2.BZ2File(raw) as stream:
   for ln,row in enumerate(stream,1):
    if ln in expect:need(row==expect[ln],'old morphology source row mismatch');seen+=1
  need(seen==len(expect),'old morphology lost');oldrows+=seen
need(oldrows==15246,'old morphology count');d.commit();d.execute('pragma wal_checkpoint(TRUNCATE)');d.close()
receipt=dict(schema='stage64-resumed-development/1',source_pins={x.name:sha(x) for x in [R/'GLeMM-2.0-39502017(4).zip',R/'Interal_native_experiment.zip',R/'Interal_reference_projection.zip',D/'family-routes64-v2.sqlite',D/'family-morphology64-v2.sqlite',D/'experimental-index.sqlite',R/'stage64_delta/retrieval-overlay-v2.sqlite']},counts=counts,glemm_candidate_pairs=paircount,legacy_distinct_pairs=sqlite3.connect(p).execute('select count(*) from proposal where mask & ?<>0',(vm,)).fetchone()[0],candidate_pairs=n,development=ct,by_language=lang,by_family=fam,coverage=ct['union_found']/ct['records'],source_rows=2802615,old_morphology_raw_rows_verified=oldrows,old_masks_preserved=True,prior_decisions_preserved=True,sqlite_integrity_passed=True,control_opened=False,new_canonical_memberships=0,production_changed=False,stage64_complete=False,verification_seconds=time.monotonic()-t,db_sha256=sha(p));(O/'resume-receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2,sort_keys=True)+'\n');print(js({k:receipt[k] for k in ('development','candidate_pairs','coverage','glemm_candidate_pairs','old_morphology_raw_rows_verified','verification_seconds','db_sha256')}),flush=True)
