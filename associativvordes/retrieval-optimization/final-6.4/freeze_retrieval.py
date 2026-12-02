#!/usr/bin/env python3
"""Merge source-only proposal layers, preserve previous scoped decisions and freeze before validation.
Reference labels are not opened by this script. SQLite masks are candidate discovery provenance only.
"""
import collections as C,gzip,hashlib,json,pathlib as P,sqlite3,sys,time,shutil,os,unicodedata as U
R=P.Path(sys.argv[1]);O=R/'64_resume';F=O/'final';F.mkdir(exist_ok=True);T=time.monotonic()
def need(x,m):
 if not x:raise ValueError(m)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def ro(p):return p.resolve().as_uri()+'?mode=ro&immutable=1'
def receipt(p):return json.loads(p.read_text())
G=O/'general';M=O/'bridge';Grec=receipt(G/'receipt.json');Mrec=receipt(M/'receipt.json');Vrec=receipt(O/'resume-receipt.json');V=O/'retrieval-overlay-v3.sqlite';cat=O/'result/experimental-index.sqlite';base=O/'result/family-routes64-v2.sqlite';pr=O/'paradigm/metadata.json';PP=receipt(pr)
need(sha(G/'general.sqlite')==Grec['db_sha256']==Mrec['general_sha256'],'general lock');need(sha(V)==Vrec['db_sha256'],'v3 lock');need(sha(cat)=='328e40fe01297e9b4341af3edf465f5848352aea990884edd384b6dfbee6ccef','catalog lock');need(sha(base)==Mrec['seed_sha256'],'seed lock');need(sha(pr)==Grec['paradigm_receipt_sha256'],'paradigm lock');need(not Grec['source_labels_opened'] and not Mrec['source_labels_opened'],'frozen source scope')
part=F/'retrieval.sqlite.partial';dest=F/'retrieval.sqlite';need(not part.exists() and not dest.exists(),'preserve checkpoint');shutil.copyfile(G/'general.sqlite',part);d=sqlite3.connect(part);d.execute('pragma foreign_keys=on');d.execute('pragma synchronous=FULL');d.execute('pragma cache_size=-32768');d.execute('attach database ? as prior',(ro(V),));d.execute('attach database ? as catalog',(ro(cat),));d.execute('attach database ? as seeds',(ro(base),));d.execute('attach database ? as original',(ro(G/'general.sqlite'),))
B=Grec['channels'].copy();symold=sum(B.values());new={ch:1<<(len(B)+i) for i,ch in enumerate(Mrec['channels'])};B.update(new);symmetric=sum(B.values());B['development_only_fallback']=1<<len(B);fallback=B['development_only_fallback'];Q=Mrec['query_ids'];need([x[0] for x in d.execute('select id from query order by id')]==Q,'query scope');counts={};basepairs=d.execute('select count(*) from proposal').fetchone()[0]
UPSERT='insert into proposal values (?,?,?,?) on conflict(query,language,word) do update set mask=mask|excluded.mask'
with d:
 for l in ('en','de','fr','es','it','ru'):
  path=M/(l+'-proposals.jsonl.gz');need(sha(path)==Mrec['counts'][l]['proposals_sha256'],'bridge lock '+l);buf=[];n=0;ct=C.Counter()
  with gzip.open(path,'rt',encoding='utf8') as f:
   for r in map(json.loads,f):
    m=C.defaultdict(int)
    for ch,raw in zip(Mrec['channels'],r['masks']):
     bits=int(raw,16);ct[ch]+=bits.bit_count()
     while bits:
      b=bits&-bits;m[Q[b.bit_length()-1]]|=B[ch];bits^=b
    buf.extend((q,l,r['word'],v) for q,v in sorted(m.items()));n+=len(m)
    if len(buf)>=20000:d.executemany(UPSERT,buf);buf.clear()
   d.executemany(UPSERT,buf)
  need(dict(ct)==Mrec['counts'][l]['channel_pairs'],'bridge census');counts[l]=n
 # Exact original row provenance and scoped decisions remain separately stored, with no reinterpretation.
 d.execute('create table development_provenance(query text references query(id),language text,word text,mask integer not null check(mask>0),primary key(query,language,word)) without rowid')
 d.execute('insert into development_provenance select query,language,word,mask from prior.proposal')
 d.execute('insert into proposal select query,language,word,? from development_provenance where true on conflict(query,language,word) do update set mask=mask|excluded.mask',(fallback,))
 for name in ('source','prior_decision'):
  ddl=d.execute('select sql from prior.sqlite_master where name=?',(name,)).fetchone()[0];d.execute(ddl);d.execute('insert into main.'+name+' select * from prior.'+name)
 # Keep all old exact scoped decisions, candidate bindings and their source locations. Not blanket word-level membership.
 for name in ('decision','decision_candidate','decision_reading','owner_decision_history'):
  cols=[x[1] for x in d.execute('pragma catalog.table_info('+name+')')];d.execute('create table catalog_'+name+' as select * from catalog.'+name)
  need(d.execute('select count(*) from catalog_'+name).fetchone()==d.execute('select count(*) from catalog.'+name).fetchone(),'scope copy '+name)
 d.execute('create table query_metadata as select * from seeds.query');d.execute('create table search_seed as select * from seeds.seed')
 # Explicit non-certification; status stored once, not millions of misleading positive labels.
 d.execute('create view proposal_review_state as select query,language,word,mask,\'unadjudicated_candidate_not_membership\' as status from proposal')
 d.execute('update meta set value=? where key=\'channels\'',(js(B),));d.executemany('insert into meta values (?,?)',[('symmetric_mask',str(symmetric)),('development_fallback_bit',str(fallback)),('membership_policy','owner-2026-12-02-index'),('membership_gate','documented etymology + non-deformed national correspondence; identity and scoped evidence required; no target-meaning gate'),('legacy_development_channels',d.execute("select value from prior.meta where key='channels'").fetchone()[0]),('catalog_sha256',sha(cat)),('source_lock',js(Grec['source_pins'])),('status','experimental_frozen_candidates_not_production')])
 # Prior decisions are separate from discovery. All source rows and model records stay in original archives.
 d.execute('create index proposal_by_language_word on proposal(language,word,query)');d.execute('create index catalog_decision_scope on catalog_decision(family,language,lemma)')
need(not d.execute('select query,language,word,mask from original.proposal except select query,language,word,mask&? from main.proposal',(symold,)).fetchone(),'general lost');need(not d.execute('select query,language,word,mask&? from main.proposal where mask&?<>0 except select * from original.proposal',(symold,symold)).fetchone(),'general changed')
for a,b in [('main','prior'),('prior','main')]:need(not d.execute(f'select * from {a}.prior_decision except select * from {b}.prior_decision').fetchone(),'prior decisions changed')
need(not d.execute('select * from prior.proposal except select * from development_provenance').fetchone(),'development provenance lost');need(not d.execute('select query,language,word from development_provenance except select query,language,word from proposal').fetchone(),'development proposals lost')
for name in ('decision','decision_candidate','decision_reading','owner_decision_history'):
 for a,b in [('main.catalog_'+name,'catalog.'+name),('catalog.'+name,'main.catalog_'+name)]:need(not d.execute(f'select * from {a} except select * from {b} limit 1').fetchone(),'catalog changed '+name)
need(d.execute('pragma main.integrity_check').fetchone()==('ok',) and not d.execute('pragma main.foreign_key_check').fetchall(),'integrity');n=d.execute('select count(*) from proposal').fetchone()[0];sym=d.execute('select count(*) from proposal where mask & ? <> 0',(symmetric,)).fetchone()[0];devonly=n-sym
# Verify every bit count by channel after merge, independently of insert counts.
channel_pairs={k:d.execute('select count(*) from proposal where mask & ? <> 0',(v,)).fetchone()[0] for k,v in B.items()}
for k,v in Grec['channel_pairs'].items():need(channel_pairs[k]==v,'old channel count '+k)
for k in new:need(channel_pairs[k]==sum(Mrec['counts'][l]['channel_pairs'][k] for l in counts),'new channel count '+k)
olddec=dict(d.execute('select eligibility,count(*) from catalog_decision group by eligibility'));need(olddec=={'eligible':127,'excluded':78,'unresolved':14},'prior decisions');need(d.execute('select sum(working_membership) from catalog_decision').fetchone()==(3,),'working membership');d.commit();d.close();os.replace(part,dest)
files=[G/'receipt.json',M/'receipt.json',O/'resume-receipt.json',pr,O/'general_routes.py',O/'paradigm_routes.py',O/'morph_bridge.py',O/'freeze_retrieval.py'];r=dict(schema='stage64-frozen-retrieval/1',code_and_receipt_sha256={str(x.relative_to(O)):sha(x) for x in files},db_sha256=sha(dest),bytes=dest.stat().st_size,channels=B,symmetric_mask=symmetric,development_only_bit=fallback,query_count=len(Q),source_pairs_before_bridge=basepairs,symmetric_candidate_pairs=sym,development_only_pairs=devonly,total_candidate_pairs=n,channel_pairs=channel_pairs,bridge_pairs_by_language=counts,prior_decisions=olddec,working_memberships_preserved=3,original_masks_preserved=True,development_provenance_preserved=True,prior_decisions_preserved=True,sqlite_integrity_passed=True,control_opened=False,reference_labels_read=False,production_changed=False,seconds=time.monotonic()-T)
(F/'freeze.json').write_text(json.dumps(r,ensure_ascii=False,indent=2,sort_keys=True)+'\n');print('FREEZE',js(r),flush=True)
