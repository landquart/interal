"""Resolve a difficult pre-registered R72 case via 4 national primaries + 1 genuinely nonfull country with a qualified derivative. Never extrapolate the German POS or a normalized root spelling."""
import hashlib,sys,sqlite3,pathlib,shutil,json,gzip
from associative_candidate_selector import wilson,select
from associative_selector_native import admit,store_result
from r81_sexus_profile import build,T,FID
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
def measure(inp,ids):
 d=json.load(open(inp));v=d['hits']['sex/SUBST'];rows=v['sample'];n=len(rows);M=v['M'];N=d['N'];assert (n,M,N,d['allmap'])==(489,489,95796123,2121)
 assert len({tuple(r[1:-1]) for r in rows})==n and len(ids)==len(set(ids)) and all(rows[i][0]==i for i in ids)
 lower=wilson(len(ids),n)[0]*M*1e6/N
 assert len(ids)==312 and lower>3
 return dict(lemma='sex',proper_scope='05006898-n: sex as an individual attribute, not one sex as a group. 312 confirmed observations within complete 489-candidate frame. Ambiguous and unreviewed possibilities all counted as zero for the bound; contextually named statute titles themselves excluded.',occurrence_frame=M,whole_corpus_N=N,review_sample=n,positive_rows=ids,address_sha=hashlib.sha256(json.dumps([r[1:-1] for r in rows],ensure_ascii=False,separators=(',',':')).encode()).hexdigest(),input_evidence_sha=sha(inp),lower=lower,observed_floor=len(ids)*1e6/N)
def apply(src,dst,historical,measures):
 assert sha(src)=='0fe19f59f1347b81464fa3e38183ff30adfde12775ff92b4e3f84b70aaa19541' and not pathlib.Path(dst).exists()
 prov=json.load(open('r81-national-measurements.json'));prov['sex/en']=measures
 case,info=build(prov,json.load(gzip.open('r75-checked-ranks.json.gz')))
 case['boundary']['proof']+=' Interal six is the NUMERAL, not this root. General biological property is not restricted to a specialist community. No common inherited cognate with similar final forms across the six languages: Russian пол; German ordinary Geschlecht.'
 # Primary evidence is scoped to the real source/receipt, including the English national review from this release.
 en=case['countries']['en']['operands']['n']['options'][0]
 for d,k in [(en['frequency'],'ref'),(en['primary_member'],'source_ref')]:d[k]=d[k].replace('r81-national-measurements.json','r84-en-measurement.json')
 shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(historical,))
 rr,added=admit(c,case,info);assert added and (rr['status'],rr['full'],rr['nonfull_with_derivative'])==('hybrid',4,1);store_result(c,case,rr)
 c.execute('insert into r81_verified_national_operand values(?,?,?,?,?,?)',(T,'en','sex','n',measures['lower'],json.dumps(measures,sort_keys=True)))
 assert c.execute("update r59_extended_queue set action='new_native_associative_candidate',decision='r84_four_primary_RU_derivative' where target=? and origin_id=57705 and action='national_complete_word_and_primaries_first'",(T,)).rowcount==1
 c.execute("update candidate_selector_blind_named set action='new_native_hybrid_candidate' where target=? and origin_id=57705",(T,));c.execute("update selection_expensive_work set work='native_hybrid_candidate' where target=? and origin_id=57705",(T,))
 c.execute("update r72_actual_sample_review set state='native_hybrid',review='R84: EN/FR/ES/IT full. Russian nonfull with genuinely derived сексизм. German left unresolved; not needed by the rule.' where target=?",(T,))
 assert c.execute('select count(*) from recovery_primary_receipt where family=?',(FID,)).fetchone()==(4,)
 assert c.execute("select count(*) from entry where id='r81:entry:ru:сексизм'").fetchone()==(1,)
 assert c.execute('select count(*) from unified_index_family_catalog').fetchone()==(172,)
 for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
 assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
 c.commit();c.close();print('Hybrid',rr['full'],rr['nonfull_with_derivative'],'SHA',sha(dst))
if __name__=='__main__':
 if sys.argv[1]=='measure':
  m=measure(sys.argv[2],json.load(open('r84-en-scope-reviewed.json')));pathlib.Path('r84-en-measurement.json').write_text(json.dumps(m,sort_keys=True,separators=(',',':'))+'\n');print(m['lower'],m['observed_floor'])
 else:apply(*sys.argv[1:4],json.load(open('r84-en-measurement.json')))
