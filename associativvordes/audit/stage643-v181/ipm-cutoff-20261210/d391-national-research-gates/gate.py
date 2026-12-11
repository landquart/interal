"""Read-only partition by next actionable formation gate, not a disposition."""
import sys,sqlite3,json,collections,hashlib
from pathlib import Path
p,front,out=map(Path,sys.argv[1:])
h=lambda x: hashlib.sha256(x).hexdigest()
raw=front.read_bytes()
assert h(raw)=='e0150e87f598dc95aa231d57e7a5b263f0e296ba588888fd7cbedfc9622f4c24'
with p.open('rb') as f:
 assert hashlib.file_digest(f,'sha256').hexdigest()=='0b73ad6c1ab0c6358b70ad0d3c4525051002af4e1ceb3f80ddd59f0c4c0b4962'
prev=json.loads(raw)
key=lambda x:(x['census_id'],x['view_slot'])
scope={key(x):x for x in prev['exact_open_scopes']}
gates={
 'literal_definition_erratum_already_documented': [(578819,0),(110454,3),(44349,5),(304040,0)],
 'scope_or_semantic_boundary': [(88778,0),(146610,0),(408413,1),(161824,0),(9714,2),(31012,2),(81514,0),(93942,1),(56514,3)],
 'exact_donor_or_formative_fork': [(126069,2),(126069,3),(126069,4),(1314183,0),(104903,1),(193821,0),(470330,0),(67582,0),(67582,1),(148195,0),(61481,0),(11264,0),(126072,0)],
 'exact_usage_not_yet_supported': [(1241523,2),(133145,0),(510278,0),(222988,1),(175979,1),(77871,2)],
 'root_integrity_after_clipping': [(527868,0)],
 'other_specialized_lexical_scope': [(35035,1),(35035,3),(694808,0),(290975,1),(31017,0)],
}
byid={v:g for g,vs in gates.items() for v in vs}
assert len(byid)==38
with sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
 db.execute('pragma query_only=ON')
 query='select census_id,source_slot,reference,original_slot from stage643_v391_effective_scope_formation where exact_whole_slot_status=\'undecided\' order by census_id,source_slot'
 rows=[]
 for c,s,ref,o in db.execute(query):
  old=scope[(c,s)]; orig=json.loads(o)
  assert orig['source']==old['exact_source'] and old['typed_head']==ref and not orig['holds']
  rows.append({'gate':byid[tuple(orig['source'][1:3])],**old})
 keys={key(r) for r in rows}
 assert len(rows)==len(keys)==39
 assert {tuple(r['exact_source'][1:3]) for r in rows}==set(byid)
 assert {r['family'] for r in rows if r['exact_source'][1:3]==[193821,0]}=={'et11:family:mod','et11:family:fac'}
 assert len(set(scope)-keys)==1
 closed=scope[(set(scope)-keys).pop()]
 assert closed['exact_source'][1:3]==[148196,0]
 edges=[]
 for e in prev['typed_recorded_head_edges']:
  selected=[k for k in e['covered_search_scope_keys'] if tuple(k) in keys]
  if not selected:continue
  # The two stored projection payloads are not assumed unchanged on wake.
  for table,link in e['rank_projections'].items():
   assert table in ('stage643_model_rank','stage643_working_rank')
   cur=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(e['model'],table)).fetchone()
   assert cur and h(cur[0].encode())==link['prior_rank_payload_sha256']
  edges.append({**e,'covered_search_scope_keys':selected})
 for r in rows:
  impacts=[e for e in edges if list(key(r)) in e['covered_search_scope_keys']]
  categories={'strict' if all(x['status']=='strictly_dominated_for_documented_incumbent' for x in e['rank_projections'].values()) else 'not_dominated' for e in impacts}
  r['rank_search_hint']='not_dominated' if 'not_dominated' in categories else 'strict_recorded_edges_only' if categories else 'no_recorded_head_edge'
summary={g:dict(collections.Counter(r['rank_search_hint'] for r in rows if r['gate']==g)) for g in sorted(gates)}
out.write_text(json.dumps({'checkpoint':'D391N','rows':rows,'edges':len(edges),'summary':summary,'rank_not_a_membership_decision':True,'new_closures':0},ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
print(json.dumps(summary,ensure_ascii=False,sort_keys=True))
