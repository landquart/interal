"""Run: python test_route_r17.py extracted-d424-index.sqlite [shard live_blob_sha ordinal]
Lookup is limited to Apache-licensed RU direct source pairs. All other candidates remain searchable."""
import sys,sqlite3,struct,bisect,json
def checked_query(d,sh,h,i):
 r=d.execute('select live_blob,N from v5_evidence_shard where path=?',(sh,)).fetchone()
 if not r or h!=r[0] or not 0<=i<r[1]:raise ValueError('unknown or stale source address')
 return [dict(family=q[0],child=q[1],parent=q[2],external_child=q[3],external_parent=q[4],parent_ordinal=q[5],source='UDer 1.1 / DerivBase.Ru',scope='exact-source-formal-edge-only',searchable=True,semantic_approval=False) for q in d.execute('select family,child_lemma_id,parent_lemma_id,external_child_id,external_parent_id,parent_ordinal from exact_ru_derivation_r17 where shard=? and child_ordinal=?',(sh,i))]
def verify(d):
 c=0
 for p,h,n,ov in d.execute("select path,live_blob,N,overlay from v5_evidence_shard where path like 'members/ru/%'"):
  weak={i for i,m in struct.iter_unpack('<IB',ov) if m&1}
  for i,j,w,v,u,z in d.execute('select child_ordinal,parent_ordinal,child_lemma_id,parent_lemma_id,external_child_id,external_parent_id from exact_ru_derivation_r17 where shard=?',(p,)):
   assert 0<=i<n and 0<=j<n and i!=j and i not in weak and j not in weak and w!=v and u!=z;c+=1
 assert c==d.execute("select matched_uder_address_pairs from morph_source_r17 where language='ru'").fetchone()[0]==18306
 assert d.execute('select sum(coverage_checked) from morph_source_r17').fetchone()[0]==10078319
 assert d.execute('select count(*) from reviewed_derivative_route').fetchone()[0]==8188
 assert d.execute("select count(*) from limited_extension_r17 where expanded_n=60").fetchone()==(13,)
 sh,h,i=d.execute('select r.shard,s.live_blob,r.child_ordinal from exact_ru_derivation_r17 r join v5_evidence_shard s on s.path=r.shard limit 1').fetchone();assert len(checked_query(d,sh,h,i))==1
 try:checked_query(d,sh,'incorrect',i)
 except ValueError:pass
 else:raise AssertionError
 return {'all_search_routes':10078319,'semantic_benchmark':8188,'formal_only_ru':c}
if __name__=='__main__':
 d=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro',uri=True);print(json.dumps(verify(d) if len(sys.argv)==2 else checked_query(d,sys.argv[2],sys.argv[3],int(sys.argv[4]))))
