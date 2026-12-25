"""Run after extracting interal.zip; second argument is optional untouched D422 DB."""
import hashlib,json,sqlite3,sys,pathlib
P=pathlib.Path
db=P(sys.argv[1]);c=sqlite3.connect('file:'+str(db.resolve())+'?mode=ro',uri=True);c.execute('pragma temp_store=memory')
read=lambda q:c.execute(q).fetchone()[0]
assert read('pragma integrity_check')=='ok' and not list(c.execute('pragma foreign_key_check'))
assert (read('select count(*) from legacy180_family'),read('select count(*) from stage02_route'),read('select count(distinct id) from stage02_route'))==(180,12890,12890)
assert read("select count(*) from legacy180_row where old_status='excluded'")==14
assert not read('select count(*) from legacy180_row a join et11_bridge b on a.id=b.original_id where a.family!=b.prior_family or a.spelling!=b.spelling or a.label_language!=b.language')
assert read('select count(*) from lexical_ipm')==read('select count(*) from freq_keys k join source30 s on s.language=k.lang')
assert read("select count(*) from lexical_ipm where (ipm is null and state in ('exact_spelling','unique_normalized_spelling')) or (ipm is not null and state not in ('exact_spelling','unique_normalized_spelling'))")==0
assert read('select count(*) from source30')==30 and read("select count(*) from source30 where phase='new7'")==7
assert read('select count(*) from previous_lexical_evidence')==34939 and read('select count(*) from original18_evidence')==39224
assert read('select count(*) from catalogue')==8584 and read('select count(*) from model')==4007
assert read("select count(*) from stage02_route where family='civ' and current_family='stage64:owner-family:cit'")==1
assert read("select count(*) from stage02_route where family='act' and current_family='et11:family:ag' and current_active=1")==132
assert read('select count(*) from scope_review')==21 and read('select count(*) from nonadmitted')==21
assert read("select count(*) from catalogue where word='héritage' and model is null")>=1
if len(sys.argv)>2:
 p=sqlite3.connect('file:'+str(P(sys.argv[2]).resolve())+'?mode=ro',uri=True)
 for name, in p.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'"):
  def checksum(conn):
   h=hashlib.sha256()
   for row in conn.execute('select * from "'+name+'"'):h.update((json.dumps(row,ensure_ascii=False,separators=(',',':'),default=str)+'\n').encode())
   return h.digest()
  assert checksum(p)==checksum(c),name
print('OK: historical registry, current catalogue, correspondence, source cells, decisions and held-out scopes')
