"""Promote exactly one same-family N reading in scope; preserve rejected/unknown alternatives."""
import sqlite3,json,math,hashlib,sys
from family_primary import digest
def apply(p,panel,freq):
 assert digest(p)=='12ab5cff4846fbf2cd63794600848be4fd6d362beb20f9f4e071d0c6d5771373'
 assert digest(freq)=='364ec62763121d6e0ec15766c6546f4ab23e6bdf77045545a5143ce43445a0e5'
 totalipm=json.load(open(freq))['1786']['atome'];assert totalipm==15.024297
 v=json.load(open(panel));a=v['sample'];addrhash=hashlib.sha256(json.dumps([r[:2] for r in a],ensure_ascii=False,separators=(',',':')).encode()).hexdigest();assert v['M']==386 and len(a)==60 and addrhash=='4a23215f699ff85d189166f19314110737d3bfda0a111766b5af48c1ac1ab821'
 yes=sorted(set(range(45))-{5,8,12,23,26,36});m=v['M'];n=len(a);k=len(yes);N=49652906;z=1.96;q=k/n
 floor=m*1e6/N*(q+z*z/(2*n)-z*math.sqrt(q*(1-q)/n+z*z/(4*n*n)))/(1+z*z/n);assert 3<=floor<=totalipm
 d=sqlite3.connect(p);d.execute('pragma foreign_keys=on');d.execute('begin')
 (mid,sense),=d.execute("select id,sense from history where role='primary_candidate' and family='method:p28:atom' and language='fr' and word='atome'").fetchall()
 assert sense=='en-atome-fr-noun-GZkTsnLd'
 d.execute("update history set role='primary',disposition='verified_primary_scope' where id=?",(mid,))
 d.execute('insert into member_attestation values(?,?,?,?,?,?,?,?)',(mid,'FMC:N:chemical_atom',addrhash,digest(freq),None,None,'noun','primary'))
 d.execute('insert into primary_operand_scope values(?,?,?,?,?)',(mid,'method:p28:atom','fr',sense,'n'))
 d.execute("""create table step1_primary_verdict(id text primary key,family text references family,lang text,pos text,scope text,corpus text,corpus_tokens integer,eligible_addresses integer,sample_size integer,accepted_tokens integer,reviewed_positive_indices text,lower_IPM real,threshold real,sample_hash text,verb_applicability text)""")
 d.execute("insert into step1_primary_verdict values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(mid,'method:p28:atom','fr','n',sense,'FMC',N,m,n,k,json.dumps(yes),floor,3,addrhash,'not_applicable_to_atom_as_physical_object_p28'))
 for view,extra in [('current_primary_v2'," select id,id,'methodology_p28','supported' from step1_primary_verdict"),('current_national_v2'," select family,lang,scope,'step1_full_primary_N_only_method_p28' from step1_primary_verdict")]:
  sql=d.execute('select sql from sqlite_master where name=?',(view,)).fetchone()[0];d.execute('drop view '+view);d.execute(sql+' union all '+extra)
 assert d.execute('select count(*) from current_national_v2').fetchone()==(37,)
 assert d.execute("select count(*) from membership_register where kind='primary' and model is null").fetchone()==(151,)
 assert d.execute('select count(*) from family_primary_candidates').fetchone()==(17,)
 d.commit();print(k,n,m,N,floor,digest(p))
if __name__=='__main__':apply(*sys.argv[1:])
