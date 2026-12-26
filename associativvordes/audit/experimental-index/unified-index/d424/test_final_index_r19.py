"""Usage: python test_final_index_r19.py public-index.sqlite [locally-hydrated.sqlite]. No live access."""
import sys,sqlite3,tempfile,hashlib,gzip,json
from pathlib import Path
from formal_index_r19 import connect,member
def check(file,licensed):
 d=connect(file);assert d.execute('pragma integrity_check').fetchone()==('ok',) and not d.execute('pragma foreign_key_check').fetchall()
 assert d.execute('select count(*),count(distinct canonical_key) from final_key_ledger').fetchone()==(1200,1196)
 assert dict(d.execute('select disposition,count(*) from final_key_ledger group by 1'))==dict(supported=141,incompatible_in_scoped_evidence=877,frequency_not_demonstrated=143,semantics_or_form_not_demonstrated=26,missing_required_data=13)
 for tbl,n in [('reading_status',139),('scoped_primary_chain',24),('reviewed_derivative_route',8188),('exact_ru_derivation_r17',18306),('terminal_frequency_r19',145),('terminal_form_r19',40),('imc_panel_r19',38)]:assert d.execute('select count(*) from '+tbl).fetchone()==(n,),tbl
 assert d.execute('select sum(N) from v5_evidence_shard').fetchone()==(10078319,)
 assert d.execute('select count(*) from formal_route_lookup').fetchone()==((101785 if licensed else 18306),)
 if licensed:
  assert not d.execute('select f.shard from licensed_morphynet_route_local f left join v5_evidence_shard s on f.shard=s.path where s.path is null or min(f.child_ordinal,f.parent_ordinal)<0 or max(f.child_ordinal,f.parent_ordinal)>=s.N or f.child_lemma_id=f.parent_lemma_id limit 1').fetchone()
 assert d.execute("select n,k from imc_panel_r19 where id=1069").fetchone()==(121,29)
 assert d.execute("select n,k from imc_panel_r19 where id=57").fetchone()==(40,7)
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp);p='members/en/00.json.gz';q=root/p;q.parent.mkdir(parents=True);q.write_bytes(gzip.compress(b'{}'))
  try:member(d,root,p)
  except ValueError as e:assert 'unregistered' in str(e)
  else:raise AssertionError('stale member accepted')
 d.close()
if __name__=='__main__':
 check(sys.argv[1],False)
 if len(sys.argv)>2:check(sys.argv[2],True)
 print('OK: scoped ledger, complete search, separated evidence namespaces, private/public licensing scope and stale input refusal.')
