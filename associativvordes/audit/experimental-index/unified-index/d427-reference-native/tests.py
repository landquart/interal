from query import reviewed
from chains import ro,candidate
import sys,json,zlib,struct,time
p=sys.argv[1];d=ro(p);t=time.perf_counter()
a=reviewed(p,'et11:family:inter','en','между')
assert len(a['members'])==34 and len(a['nonindependent_evidence'])==1
assert not reviewed(p,'et11:family:inter','en','wrong_target')['members']
assert d.execute('select count(*) from national_target_unassigned').fetchone()==(6,)
assert d.execute("select count(*) from et_chain where verification='source_assertion_not_scientific_validation'").fetchone()==(7651,)
assert d.execute("select count(*) from entry where chain is not null").fetchone()==(1215,)
assert d.execute("select count(*) from family_language").fetchone()==(690,)
assert d.execute("select count(*) from national_reading_set").fetchone()==(666,)
assert not d.execute('pragma foreign_key_check').fetchall()
hits={}
for l,w in zip(('en','de','fr','es','it','ru'),('port','bank','port','banco','volare','лук')):
 b,w=d.execute('select routes,w from rg_word_'+l+' where f=? and routes is not null order by w=? desc limit 1',(w,w)).fetchone()
 s,j=next(struct.iter_unpack('>BI',b));g=d.execute('select groups from rg_memberblock where lang=? and sh=?',(l,s)).fetchone()[0]
 lo,f=next((v,k) for v,k in reversed(json.loads(zlib.decompress(g))) if v<=j)
 x=candidate(p,f,l,'test-not-approved',j-lo,1)['rows'][0]
 assert x['word']==w and not x['counts_as_confirmed'];hits[l]=[len(x['source_readings']),len(x['wordnet'])]
print(hits,round(time.perf_counter()-t,3))
