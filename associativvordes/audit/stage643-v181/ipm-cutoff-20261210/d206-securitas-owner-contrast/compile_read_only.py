#!/usr/bin/env python3
"""Read frozen complete source + verify both D202 rank projections. Write JSON to stdout."""
import gzip, hashlib, json, sqlite3, sys, unicodedata
from pathlib import Path
assert len(sys.argv) == 3, 'usage: compile_read_only.py D202.sqlite pinned-en.gz'
database, source = map(Path, sys.argv[1:])
assert database.is_file() and database.stat().st_size>1e9 and source.is_file()
def sha(blob):
    if isinstance(blob,str): blob=blob.encode()
    return hashlib.sha256(blob).hexdigest()
archive_sha='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
with source.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==archive_sha
db=sqlite3.connect(database.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
db.execute('PRAGMA query_only=ON')
def query(table, clause, *arg):
    p,=db.execute('SELECT payload FROM '+table+' WHERE '+clause,arg).fetchone()
    return p,json.loads(p)
legacy='stage643:model:cur:en:prefix:apart:se'
child='stage643:model:cur:en:latin-pivot:securitas'
scope_parent='et11:membership:3332'
scope_child='et11:membership:3337'
floor=88.69081922236529
case_hash='d8f5b37bf1b54470999ddff03395fc078e2205244ea3881a3f69b18a4f665547'
route_hash='8823f498dd12f6500958dc2e0b894eefa7caafbe1a16799f65e99d600765bdaf'
eb=db.execute("select * from stage643_owner_postroot_batch_model_split_history where payload like '%securitas%' and payload like '%:cur:en:%'").fetchall()
er=db.execute("select * from stage643_owner_postroot_batch_scope_route_history where payload like '%securitas%' and payload like '%:cur:en:%'").fetchall()
assert len(eb)==len(er)==1 and eb[0][0]==er[0][0]==128 and sha(eb[0][-1])==case_hash and sha(er[0][-1])==route_hash
case=json.loads(eb[0][-1]); route=json.loads(er[0][-1])
assert case['authority']=='user_direct_correction' and case['legacy_model_survives'] and case['comparator_arrays_copied_to_children'] is False
assert case['exact_scope_routing']=={scope_parent:legacy,scope_child:child}
assert route['exact_owner_row']['expected_F']==[floor,floor]
for mid,w in ((scope_parent,'secure'),(scope_child,'security')):
    _,m=query('membership','id=?',mid)
    assert m['word']==w and m['documented_model']==case['exact_scope_routing'][mid]
ranks={}
for rank_table,old_hash in [('stage643_model_rank','792e01eecb3489ac550b8779dfe6f6e6c07c9a3396cc4ac1ed8fdaa87b9cfcc3'),('stage643_working_rank','34a86d45fff8590252189e065ab78d0ee99fd801233d2270cd239d19d0950cf6')]:
    p,ol=query('stage643_original_cap_model_disposition','rank_table=? AND model=?',rank_table,legacy)
    q,ap=query('stage643_current_recorded_pool','rank_table=? AND model=?',rank_table,legacy)
    r,ch=query('stage643_current_recorded_pool','rank_table=? AND model=?',rank_table,child)
    assert (sha(p),sha(q),sha(r))==(old_hash,'2dd7c1d684ffe440de77dab09ccd59967ac7ef346e04dd314676fab7a7ca15b2','b2b0b1b6bc0854ae06a0222b4769408c3e33b68c9c109594041223cb8c47bd45')
    old,active_parent,active_child=(x['recorded_competitors'] for x in (ol,ap,ch))
    normalize=lambda x: list(map(tuple,x))
    assert len(set(normalize(old)))==len(old)==30
    assert len(active_parent)==25 and len(active_child)==5
    assert set(normalize(active_parent)).isdisjoint(normalize(active_child))
    assert set(normalize(old))==set(normalize(active_parent))|set(normalize(active_child))
    threats=[x for x in old if x[3]>=floor]
    assert threats==[['external','sure',97.49282898839571,97.49282898839571],['external','sure-handed',100,100]]
    assert all(x in active_parent for x in threats)
    assert ch['representative_F_lower']==floor and ch['documented_representative']=='et11:lexeme:3337'
    ranks[rank_table]={'archive_payload_sha256':sha(p),'current_parent_payload_sha256':sha(q),'current_child_payload_sha256':sha(r),'archive_comparators':old,'parent_comparators':active_parent,'child_comparators':active_child,'parent_retained_over_floor_bare':threats,'remaining_archive_maximum_F_upper':max(x[3] for x in old if x not in threats)}
names=('sure','sure-handed','surehanded','surety','security','secure')
lex={x:[] for x in names}
def norm(w): return unicodedata.normalize('NFC',w).casefold()
with gzip.open(source,'rb') as f:
    n=0
    for n,line in enumerate(f,1):
        obj=json.loads(line)
        candidate=norm(obj.get('word',''))
        if candidate not in lex or obj.get('lang_code')!='en': continue
        lex[candidate].append({'line':n,'sha256_exact_line_with_newline':sha(line),'word':obj['word'],'pos':obj.get('pos'),'etymology_number':obj.get('etymology_number'),'etymology_text':obj.get('etymology_text'),'etymology_templates':obj.get('etymology_templates',[]),'senses':[{'slot':i,**{k:s.get(k) for k in ('id','glosses','tags','alt_of','form_of')}} for i,s in enumerate(obj.get('senses',[]))]})
assert n==1499161
assert all(lex[x] for x in names)
out={'schema':'stage643-d206-cur-securitas-owner-contrast-read-only/1','source_sha256_compressed':archive_sha,'source_archive_workflow_run':47840692864,'source_archive_artifact':16067239172,'source_lines_examined':n,'source_filter':'Every NFC(casefold) exact English head and each archived slot. No negative assertion about other sources or live editions.','owner_history_event':128,'owner_model_split_payload_sha256':case_hash,'owner_scope_route_payload_sha256':route_hash,'active_owner_partitions':case['exact_scope_routing'],'rank_projections':ranks,'exact_source':lex,
'interpretation':'Read-only exact frozen archive source and owner roster compiler. See findings.md for the model decision or residual gate. No global, membership, frequency, ranking or source selection mutation.'}
print(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2))
