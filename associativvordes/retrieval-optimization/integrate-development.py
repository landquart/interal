#!/usr/bin/env python3
"""Merge the already measured retrieval overlays; preserve source evidence and original decisions."""
import collections as C,gzip,hashlib,json,os,pathlib,sqlite3,sys,time,unicodedata as U,zipfile
root,out=map(pathlib.Path,sys.argv[1:3]);out.mkdir(parents=True,exist_ok=True)
t=time.monotonic()
LOCK={
 'v5':(15554190057,'0a69b6f6fb2e42d68cade5ec363f6b1eb2779084db8f7ca17435b437aa0793de'),
 'native':(15554718659,'cc1ecf0c9047ef36e20e12fd82e5fc312f1efc65a89ccbb6c0523c7b8c5e0220'),
 'dictionary':(15555770254,'789b4a5e07a8b49cb0bf1e028d1221a6ad54286a5738b517de576d131802f431'),
 'reanchor':(15554868412,'a0bb655837b3eaf17cab301f031c361caccf32edeed633610b28eae5210bcc6b'),
 'structural':(15554393702,'1b6321899a4a2b1a69003a04d49bbea85047c06c35c086182a336b5dcfa5e4f4'),
 'policy':(15551742976,'5cca47a9aebd7b4a67e0f67afeaaf43147131e1a098918271e060a529ef5b116'),
 'reference':(15334035661,'8bac5bd17fe1ad3e8d7fd7fc6c0b63c99605c871ca771651a1280d2b2f00e5b1')}
def need(x,m):
    if not x:raise ValueError(m)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def entry(z,n):
    ns=[x for x in z.namelist() if x.rsplit('/',1)[-1]==n];need(len(ns)==1,'artifact entry '+n);return ns[0]
def gzrows(z,n):
    with z.open(entry(z,n)) as raw,gzip.GzipFile(fileobj=raw) as stream:
        for b in stream:yield json.loads(b)
def nfc(x):return U.normalize('NFC',x)
for k,(ident,h) in LOCK.items():need(sha(root/(k+'.zip'))==h,'source lock '+k)
with zipfile.ZipFile(root/'native.zip') as z:
    r=json.loads(z.read(entry(z,'receipt.json')));need(r['split']=='development' and not r['control_opened'],'development scope')
    queries=sorted(r['query_stats']);Q=set(queries)
need(len(Q)==112,'query count')
names=['v5_exact','native_exact_graph','native_ancestor_upstream','native_ancestor_expansion','native_edit1_expansion','literal_form_candidate','dictionary_form','dictionary_native_seed','dictionary_typed_link','dictionary_donor_form','dictionary_derived','v5_ancestor_route','native_exact_structural','reviewed_anchor_structural','v5_blocked_source']
B={k:1<<i for i,k in enumerate(names)}
def mask(*a):return sum(B[k] for k in a)
p=out/'retrieval-overlay.partial.sqlite';dest=out/'retrieval-overlay.sqlite'
need(not p.exists() and not dest.exists(),'preserve checkpoint')
d=sqlite3.connect(p);d.execute('pragma synchronous=FULL');d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768')
d.executescript('''create table source(name text primary key,artifact_id integer,sha256 text,scope text);
create table query(id text primary key);
create table proposal(query text references query(id),language text,word text,mask integer not null check(mask>0),primary key(query,language,word)) without rowid;
create table prior_decision(id text primary key,query text references query(id),language text,word text,eligibility text,source_payload text,spelling_candidate integer);
create table meta(key text primary key,value text);''')
d.executemany('insert into source values (?,?,?,?)',((k,i,h,'immutable source; reference restricted to development') for k,(i,h) in LOCK.items()))
d.executemany('insert into query values (?)',((q,) for q in queries))
buf=[];srcstats=C.Counter()
def flush():
    if buf:
        with d:d.executemany('insert into proposal values (?,?,?,?) on conflict(query,language,word) do update set mask=mask|excluded.mask',buf)
        buf.clear()
def add(q,l,w,m,source):
    if q not in Q:return
    need(l in ('en','de','es','fr','it','ru') and isinstance(w,str) and w and m>0,'candidate source shape')
    buf.append((q,l,nfc(w),m));srcstats[source]+=1
    if len(buf)>=20000:flush()
for k,ch in [('v5','v5_exact'),('reanchor','v5_ancestor_route')]:
    with zipfile.ZipFile(root/(k+'.zip')) as z:
        for x in gzrows(z,'legacy-routes.jsonl.gz'):
            m=B[ch]
            if x.get('source_status') in ('blocked_from_runtime','rejected','split_required'):m|=B['v5_blocked_source']
            for q in x['query_ids']:add(q,x['language'],x['record']['word'],m,k)
    flush();print(k,srcstats[k],flush=True)
with zipfile.ZipFile(root/'native.zip') as z:
    for fn in ('graph-routes.jsonl.gz','seed-and-form-routes.jsonl.gz'):
        for x in gzrows(z,fn):
            if 'word' in x:add(x['query'],x['language'],x['word'],B[x['channel']],'native')
flush()
with zipfile.ZipFile(root/'dictionary.zip') as z:
    receipt=json.loads(z.read(entry(z,'receipt.json')));need(receipt['query_ids']==queries,'dictionary bit mapping')
    dn=names[6:11]
    for x in gzrows(z,'dictionary-proposals.jsonl.gz'):
        mm=C.defaultdict(int)
        for c,h in zip(dn,x['masks']):
            v=int(h,16)
            while v:
                b=v&-v;i=b.bit_length()-1;need(i<len(queries),'unknown query bit')
                mm[queries[i]]|=B[c];v^=b
        for q,m in mm.items():add(q,x['language'],x['word'],m,'dictionary')
flush()
with zipfile.ZipFile(root/'structural.zip') as z:
    for x in gzrows(z,'structural-paths.jsonl.gz'):
        q,l,w=x['query'],x['language'],nfc(x['word'])
        existing=d.execute('select mask from proposal where query=? and language=? and word=?',(q,l,w)).fetchone()
        need(existing is not None and existing[0]&B['native_exact_graph'],'structural path must be in native exact route')
        m=B['native_exact_structural']
        if x['anchor_status']=='reviewed_seed_unique_native_spelling':m|=B['reviewed_anchor_structural']
        add(q,l,w,m,'structural')
flush()
# Priority is scheduling metadata only; no candidate is discarded or accepted.
priority=[
 ('exact_structural_path',mask('native_exact_structural')),
 ('typed_source_route',mask('native_exact_graph','native_ancestor_upstream','native_ancestor_expansion','dictionary_native_seed','dictionary_typed_link')),
 ('explicit_derived_route',mask('dictionary_derived')),
 ('legacy_index_route',mask('v5_exact')),
 ('formal_or_approximate',mask('native_edit1_expansion','literal_form_candidate','dictionary_form','dictionary_donor_form')),
 ('v5_ancestor_fallback',mask('v5_ancestor_route'))]
case='case '+' '.join("when mask & %d <> 0 then '%s'"%(b,n) for n,b in priority)+" else 'unexpected' end"
d.execute('create view review_queue as select query,language,word,mask,'+case+" as priority, 'scope_and_two_criteria_unverified' as status from proposal")
d.execute('insert into meta values (?,?)',('channels',js(B)))
d.execute('insert into meta values (?,?)',('membership_policy','owner-2026-12-02-index'))
d.execute('insert into meta values (?,?)',('source_status','GLeMM exact source unavailable in this run; old v2 row-level databases unavailable; no LLM phase yet'))
d.execute('insert into meta values (?,?)',('policy','Candidate spelling overlay only. No canonical identity, membership or model is inferred. All source artifacts retained.'))
d.commit()
total=d.execute('select count(*) from proposal').fetchone()[0]
pairs={k:d.execute('select count(*) from proposal where mask & ? <> 0',(b,)).fetchone()[0] for k,b in B.items()}
priorities=dict(d.execute('select priority,count(*) from review_queue group by priority'))
need(sum(priorities.values())==total and 'unexpected' not in priorities,'queue partition')
# Previous decisions remain exactly scoped. Never infer a decision for a different homonym.
with zipfile.ZipFile(root/'policy.zip') as z:
    x=json.loads(z.read(entry(z,'policy-replay.json')));need(len(x['rows'])==151 and x['receipt']['policy']=='owner-2026-12-02-index','policy replay')
    controls=C.Counter()
    with d:
        for r in x['rows']:
            q=r['element']
            if q not in Q:continue
            hit=d.execute('select 1 from proposal where query=? and language=? and word=?',(q,r['language'],nfc(r['lemma']))).fetchone() is not None
            d.execute('insert into prior_decision values (?,?,?,?,?,?,?)',(r['id'],q,r['language'],r['lemma'],r['current'],js(r),int(hit)))
            controls[r['current']+(' / retrieved' if hit else ' / not retrieved')]+=1
# Evaluate only development after overlay completion. Exact row-level union must match prior experiments.
with zipfile.ZipFile(root/'reference.zip') as z:
    pre='projections/development/';b=z.read(pre+'families.jsonl');need(hashlib.sha256(b).hexdigest()==json.loads(z.read(pre+'SHA256SUMS.json'))['families.jsonl'],'family metadata')
    fam={x['id']:x['element_id'] for x in map(json.loads,b.splitlines())}
with zipfile.ZipFile(root/'reanchor.zip') as z:
    rr=[json.loads(b) for b in z.read(entry(z,'development-reanchor-rows.jsonl')).splitlines()]
need(len(rr)==7108 and len({r['id'] for r in rr})==7108,'development census')
bylang=C.defaultdict(C.Counter);byfam=C.defaultdict(C.Counter);hits=0;states=C.Counter();priorityhits=C.Counter()
with (out/'development-audit.jsonl').open('w',encoding='utf8') as f:
    for r in rr:
        row=d.execute('select mask,priority from review_queue where query=? and language=? and word=?',(fam[r['family']],r['language'],nfc(r['word']))).fetchone()
        expected=bool(r['union_channels'] or r['reanchor_hits'])
        need(bool(row)==expected,'source union mismatch '+r['id'])
        hits+=bool(row);states[r['remaining_class']]+=1
        for a,k in [(bylang,r['language']),(byfam,r['family'])]:
            a[k]['records']+=1;a[k]['found']+=bool(row)
        if row:priorityhits[row[1]]+=1
        f.write(js(dict(id=r['id'],family=r['family'],language=r['language'],word=r['word'],retrieved=bool(row),channels=[k for k,b in B.items() if row and row[0]&b],priority=row[1] if row else None,remaining_class=r['remaining_class']))+'\n')
need(hits==4915,'expected union')
need(d.execute('pragma integrity_check').fetchone()==('ok',) and not d.execute('pragma foreign_key_check').fetchall(),'sqlite integrity')
d.commit();d.close();os.replace(p,dest)
receipt=dict(schema='retrieval-opt-development-integrated/1',source_lock=LOCK,scope='development only',control_opened=False,query_count=len(Q),candidate_spelling_pairs=total,per_source_occurrences=dict(srcstats),per_channel_pairs=pairs,priority_queue=priorities,priority_reference_hits=dict(priorityhits),development_records=7108,development_retrieved=hits,development_coverage=hits/7108,remaining_states=dict(states),by_language=bylang,by_family=byfam,prior_scoped_decision_retrieval=dict(controls),prior_decisions_are_not_independent_gold=True,baseline_v2_exact_count=931,baseline_v2_row_overlap=None,baseline_union_bounds=[4915,5846],new_canonical_memberships=0,new_models=0,llm_calls=0,stage64_complete=False,production_changed=False,blockers=['GLeMM original archive not available; official raw and Git recovery failed.','Original v2 SQLite overlay and catalog unavailable, so exact overlap with prior search is not established.','No independent identity and non-deformation acceptance for unverified candidates; no final control evaluation.'],integrity_passed=True,sha256=sha(dest),bytes=dest.stat().st_size,seconds=time.monotonic()-t)
(out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
print('INTEGRATED',js({k:receipt[k] for k in ('candidate_spelling_pairs','per_channel_pairs','priority_queue','priority_reference_hits','development_retrieved','development_coverage','prior_scoped_decision_retrieval','remaining_states','seconds','sha256','bytes')}),flush=True)
