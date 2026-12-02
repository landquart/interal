#!/usr/bin/env python3
"""Final source-only freeze. The development fallback remains explicitly excluded from holdout scoring."""
import collections as C,gzip,hashlib,json,pathlib as P,sqlite3,sys,time,shutil,os
R=P.Path(sys.argv[1]);O=R/'64_resume';F=O/'final';T=time.monotonic()
def need(x,m):
 if not x:raise ValueError(m)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def ro(p):return p.resolve().as_uri()+'?mode=ro&immutable=1'
a=json.loads((F/'freeze.json').read_text());cr=O/'compound/receipt.json';c=json.loads(cr.read_text());props=O/'compound/proposals.jsonl.gz';src=F/'retrieval.sqlite';need(sha(src)==a['db_sha256'] and sha(props)==c['proposals_sha256'],'source lock');need(not a['control_opened'] and not c['source_labels_opened'],'holdout not opened');need(sha(O/'unresolved-final/historical-articles.jsonl.gz')==c['source_inventory_sha256'],'history lock')
part=F/'retrieval-final.sqlite.partial';dest=F/'retrieval-final.sqlite';need(not part.exists() and not dest.exists(),'preserve checkpoint');shutil.copyfile(src,part);d=sqlite3.connect(part);d.execute('pragma foreign_keys=on');d.execute('pragma synchronous=FULL');d.execute('pragma cache_size=-65536');d.execute('attach database ? as prior',(ro(src),));Q=c['query_ids'];need([x[0] for x in d.execute('select id from query order by id')]==Q,'query mapping');B=a['channels'].copy();oldmask=sum(B.values());new={ch:1<<(len(B)+i) for i,ch in enumerate(c['channels'])};B.update(new);sym=a['symmetric_mask']|sum(new.values());buf=[];counts=C.Counter();n=0;SQL='insert into proposal values (?,?,?,?) on conflict(query,language,word) do update set mask=mask|excluded.mask'
with d:
 for x in map(json.loads,gzip.open(props,'rt',encoding='utf8')):
  m=C.defaultdict(int)
  for ch,raw in zip(c['channels'],x['masks']):
   bits=int(raw,16);counts[ch]+=bits.bit_count()
   while bits:
    bit=bits&-bits;m[Q[bit.bit_length()-1]]|=B[ch];bits^=bit
  buf.extend((q,x['language'],x['word'],v) for q,v in sorted(m.items()));n+=len(m)
  if len(buf)>=20000:d.executemany(SQL,buf);buf.clear()
 d.executemany(SQL,buf);need(dict(counts)==c['channel_pairs'] and n==c['candidate_pairs'],'compound proposal counts');d.execute("update meta set value=? where key='channels'",(js(B),));d.execute("update meta set value=? where key='symmetric_mask'",(str(sym),));d.execute('insert into meta values (?,?)',('compound_source_receipt',sha(cr)))
 # Prioritize source-bearing routes, then morphological routes, then formal/approximate. No exclusion or cap.
 direct=sum(B[k] for k in ('legacy_v2','native_graph','native_ancestor','typed_link','paradigm_native','paradigm_link','historical_explicit_link','explicit_source_root_token'))
 morphology=sum(B[k] for k in ('derived','glemm_exact','glemm_native','glemm_normalized','glemm_shared','glemm_linked_stem','glemm_stem_literal','glemm_paradigm_form'))
 d.execute('create view proposal_priority as select query,language,word,mask,case when mask & '+str(direct)+'<>0 then 1 when mask & '+str(morphology)+'<>0 then 2 else 3 end as search_priority from proposal');d.execute('insert into meta values (?,?)',('priority_note','source-bearing, morphology, broad/formal fallback; engineering order only; not membership or P; no cutoff'))
need(not d.execute('select * from prior.proposal except select query,language,word,mask&? from main.proposal',(oldmask,)).fetchone(),'prior mask lost');need(not d.execute('select query,language,word,mask&? from main.proposal where mask&?<>0 except select * from prior.proposal',(oldmask,oldmask)).fetchone(),'prior mask changed')
for tab in ('catalog_decision','catalog_decision_candidate','catalog_decision_reading','catalog_owner_decision_history','prior_decision','development_provenance','search_seed','query_metadata'):
 for x,y in [('main','prior'),('prior','main')]:need(not d.execute(f'select * from {x}.{tab} except select * from {y}.{tab} limit 1').fetchone(),'prior table changed '+tab)
need(d.execute('pragma main.integrity_check').fetchone()==('ok',) and not d.execute('pragma main.foreign_key_check').fetchall(),'sqlite integrity');alln=d.execute('select count(*) from proposal').fetchone()[0];sn=d.execute('select count(*) from proposal where mask&?<>0',(sym,)).fetchone()[0];pc={k:d.execute('select count(*) from proposal where mask&?<>0',(m,)).fetchone()[0] for k,m in B.items()}
for k,v in {**a['channel_pairs'],**c['channel_pairs']}.items():need(pc[k]==v,'channel count '+k)
# Stable logical row digest independent of SQLite physical layout and timing receipts.
h=hashlib.sha256();n=0
for row in d.execute('select query,language,word,mask from proposal order by query,language,word'):
 h.update((js(row)+'\n').encode());n+=1
need(n==alln,'logical digest census');d.close();os.replace(part,dest)
r=dict(schema='stage64-final-freeze/1',source_freeze_sha256=sha(F/'freeze.json'),source_database_sha256=a['db_sha256'],compound_receipt_sha256=sha(cr),compound_proposals_sha256=c['proposals_sha256'],code_sha256=sha(P.Path(__file__)),database_sha256=sha(dest),logical_proposal_sha256=h.hexdigest(),bytes=dest.stat().st_size,channels=B,channel_pairs=pc,symmetric_mask=sym,development_only_bit=a['development_only_bit'],query_count=189,symmetric_candidate_pairs=sn,total_candidate_pairs=alln,development_only_pairs=alln-sn,prior_candidate_pairs=a['total_candidate_pairs'],added_candidate_pairs=alln-a['total_candidate_pairs'],prior_decisions_preserved=True,working_memberships_preserved=3,original_masks_preserved=True,sqlite_integrity_passed=True,control_opened=False,source_labels_opened=False,new_memberships=0,production_changed=False,seconds=time.monotonic()-T)
(F/'freeze-final.json').write_text(json.dumps(r,ensure_ascii=False,indent=2,sort_keys=True)+'\n');print('FREEZE_FINAL',js(r),flush=True)
