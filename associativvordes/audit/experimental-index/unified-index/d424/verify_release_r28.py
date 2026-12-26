"""python verify_release_r28.py d424-research-r28.zip [--expanded /your/private.sqlite] [--d423 original-D423.sqlite]
Read-only; no external dependency. A fixed-locator acceptance check, not a new linguistic evaluation."""
import argparse,collections,hashlib,itertools,json,pathlib,sqlite3,struct,zipfile
ZIP='02dcaf7e1326bff741a074e68bfb75446b65ebc72b5311ebdd6fb4d877be0fb3'
DB='89b3ed1bbab9de14bf9e4dd0a36e76ead7322553e70f528e4a921052eb67d389'
def ro(p):
 c=sqlite3.connect(pathlib.Path(p).resolve().as_uri()+'?mode=ro',uri=True);c.execute('pragma temp_store=MEMORY');c.execute('pragma query_only=on');return c
def contents(c):
 assert c.execute('pragma integrity_check').fetchone()==('ok',) and not c.execute('pragma foreign_key_check').fetchall()
def count(c,t):return c.execute('select count(*) from '+t).fetchone()[0]
def test(archive,expanded=None,d423=None):
 assert hashlib.sha256(pathlib.Path(archive).read_bytes()).hexdigest()==ZIP
 with zipfile.ZipFile(archive) as z:
  assert z.namelist()==['d424-index.sqlite'] and z.testzip() is None; b=z.read('d424-index.sqlite')
 assert hashlib.sha256(b).hexdigest()==DB;c=sqlite3.connect(':memory:');c.deserialize(b);c.execute('pragma query_only=on');contents(c)
 canonical=dict(c.execute('select disposition,count(distinct canonical_key) from final_key_ledger group by disposition'))
 exp={'supported':139,'incompatible_in_scoped_evidence':871,'frequency_not_demonstrated':143,'semantics_or_form_not_demonstrated':30,'missing_required_data':13}
 assert canonical==exp and c.execute('select count(*),count(distinct canonical_key) from final_key_ledger').fetchone()==(1200,1196)
 assert not c.execute('select canonical_key from final_key_ledger group by canonical_key having count(distinct disposition)>1 limit 1').fetchone()
 assert count(c,'reading_status')==139 and c.execute('select count(*),count(distinct family) from scoped_primary_chain').fetchone()==(24,12)
 assert c.execute('select count(*),sum(original_rows) from historical_family_coverage').fetchone()==(180,12890)
 assert c.execute('select count(*),count(distinct membership_id),count(distinct family),count(distinct model_id) from reviewed_derivative_route').fetchone()==(8188,8188,115,4007)
 uq=['select lang,root,child from derivative_reading_r22','select lang,root,child from derivative_definition_reading_r23','select language,family,child from derivative_reading_r24','select language,family,child from derivative_context_reading_r25','select language,target_family,child from scoped_chain_r26'];a=[list(c.execute(u)) for u in uq];allr=list(itertools.chain.from_iterable(a))
 assert [len(r) for r in a]==[45,88,218,77,6] and len(set(allr))==431 and len(set((l,w) for l,f,w in allr))==431
 assert count(c,'derivative_context_ledger_r25')==904 and c.execute("select count(*) from derivative_context_ledger_r25 where status='not_certified_on_current_evidence'").fetchone()==(827,)
 locator=['derivative_search_locator_r22','derivative_definition_locator_r23','derivative_lookup_r24','derivative_context_addr_r25','scoped_chain_locator_r26'];loc=[t for s in locator for t in c.execute('select shard,child_ordinal from '+s)];assert (len(loc),len(set(loc)))==(978,975)
 sh=c.execute('select path,N,C0,C1,C2,C3,overlay from v5_evidence_shard').fetchall();assert len(sh)==1536 and tuple(sum(s[i] for s in sh) for i in range(1,6))==(10078319,8008152,2009716,60339,112)
 weak={(p,j) for p,n,*s in sh for j,m in struct.iter_unpack('<IB',s[-1]) if m&1};g=set()
 for t,n in [('inflection_geometry_r27',12490),('inflection_geometry_r28',10803)]:
  rows=list(c.execute('select shard,ordinal from '+t));assert len(rows)==len(set(rows))==n and not g.intersection(rows);g.update(rows)
 assert len(weak)==count(c,'weak_inflection_witness')==4329 and not weak&g
 assert count(c,'scoped_false_friend_r27')+count(c,'scoped_false_friend_r28')==212
 assert count(c,'licensed_morphynet_route_local')==0 and count(c,'formal_route_lookup')==18306
 out={'archive_bytes':pathlib.Path(archive).stat().st_size,'sqlite_bytes':len(b),'primary_unique_keys':canonical,'full_primary_chains':24,'derivative_batches':[len(r) for r in a],'derivative_language_spelling_pairs':431,'reviewed_D423_routes':8188,'geometry_new':len(g),'named_cautions_subset':212}
 if d423:
  p=ro(d423);old=set(p.execute('select e.id,e.model,e.word,e.sense,m.family,m.language from entry e join model m on e.model=m.id'));rr=set(c.execute('select membership_id,model_id,word,sense_id,family,language from reviewed_derivative_route'));assert old==rr and len(rr)==8188
  present={(l,f,w) for l,f,w in p.execute('select language,family,word from record_path where active')};out['research_cards_with_active_D423_language_family_spelling_overlap']=sum(tuple(x) in present for x in allr);assert out['research_cards_with_active_D423_language_family_spelling_overlap']==19;p.close()
 if expanded:
  e=ro(expanded);contents(e);ns={t[0] for t in c.execute("select name from sqlite_master where type='table'")};es={t[0] for t in e.execute("select name from sqlite_master where type='table'")};assert ns==es and len(ns)==102
  for t in sorted(ns-{'licensed_morphynet_route_local'}):
   for x,y in itertools.zip_longest(c.execute(f'select * from "{t}"'),e.execute(f'select * from "{t}"')):assert x==y,t
  edges=list(e.execute('select shard,child_ordinal,parent_ordinal from formal_route_lookup'));assert (len(edges),len(set(edges)),len({(p,i) for p,i,j in edges}))==(101785,93317,92232)
  assert count(e,'licensed_morphynet_route_local')==83479;out['private_formal_records_unique_edges_unique_child_addresses']=[101785,93317,92232];e.close()
 print(json.dumps(out,ensure_ascii=False));c.close()
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('archive');a.add_argument('--expanded');a.add_argument('--d423');v=a.parse_args();test(v.archive,v.expanded,v.d423)
