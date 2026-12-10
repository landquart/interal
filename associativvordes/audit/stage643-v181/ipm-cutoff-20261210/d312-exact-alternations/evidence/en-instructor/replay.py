"""Read-only exact historical route / registry gate; no changes or admission."""
import hashlib,json,sqlite3,sys
from pathlib import Path
p=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
def sha(f):
 with f.open('rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()
def h(s):return hashlib.sha256(s.encode()).hexdigest()
pin='8dcf6286d09b53e11712fbb5ecf8644cde32b178f296fb412190451240b3c875'  # logically pinned by the parent compiler
q=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
q.execute('pragma query_only=ON')
V='stage643_v311_effective_scope_formation'
T='stage643_v181_reconciled_census'
K='1ce1a8b157176ecb2b81a9230285ed6d88cc310f3f6e62fd99150de341957a24'
ref='instructor\tnoun'
raw,=q.execute('select payload from '+T+' where id=?',(K,)).fetchone()
v=json.loads(raw);st,=v['slots']
assert sha(d/'native.json')=='d7759eafdf7664d4734de10f35adec3e1598255f3a9e07fa14603a3328cece90'
n=json.loads((d/'native.json').read_bytes())
r=n['articles']['112144'];s=r['senses'][0]
source=[n['source_sha256'],112144,0,r['source_sha256'],s['id']]
assert source==st['source'] and s['glosses']==st['glosses']
assert ref==v['reference']==r['word']+'\t'+r['pos'] and not st['holds'] and st['status']=='undecided'
assert q.execute('select exact_whole_slot_model,exact_whole_slot_status,development_overlay from '+V+' where census_id=? and source_slot=0',(K,)).fetchone()==(None,'undecided',None)
old,=v['all_prior_source_roles']
hist,=q.execute('select payload from '+old['table']+' where model=? and reference=? and reading=?',(old['model'],ref,old['key'])).fetchone()
assert h(hist)==old['sha256']
models=dict((k,h(a)) for k,a in q.execute("select id,payload from model where id like 'stage643:model:struct:en:%' order by id"))
assert len(models)==11 and all('instructor' not in k and 'agent' not in k for k in models)
receipts={}
for key in ('stage643_model_rank','stage643_working_rank'):
 (a,),=q.execute('select payload from stage643_current_recorded_pool where rank_table=? and model=?',(key,old['model'])).fetchall()
 j=json.loads(a)
 receipts[key]={'pool_sha256':h(a),'exact_ref_edges':[x for x in j['recorded_competitors'] if x[1] and x[1].casefold()==ref]}
urls=['https://upload.wikimedia.org/wikipedia/commons/1/14/The_Century_dictionary_-_an_encyclopedic_lexicon_of_the_English_language-_prepared_under_the_superintendence_of_William_Dwight_Whitney_%28IA_centurydictipt1100whituoft%29.pdf#page=147','https://www.cnrtl.fr/etymologie/instructeur','https://www.dictionnaire-academie.fr/article/A9I1541']
analysis='Exact English teacher noun and specialized Latin donor confirmed: scanned Century s.v. instructor tracks Latin preparer to Medieval Latin teacher; TLFi explicitly forms Latin instructor on the supine instructum of instruere, also distinguishing the Christian and medieval educator; Académie attests the same Latin semantic change. The in- prefix is already present before Latin postroot agent -tor, not a basis to disregard this first significant postroot event. Native potential transmission directly or through French does not erase the same Latin agent form. V61 is prior positive exact lexical-scope evidence on the broad old parent, not an authority to suppress a postroot distinct model. Active registry here has no exact instructor or agent model. Do not equate -tor with legacy bare in- or instruction noun -tio, or write new model/transfer rank.'
print(json.dumps(dict(parent_logical_sha256=pin,effective_scope_view=V,formation_only_rows=[],documented_distinct_historical_route_registry_unresolved=[dict(census_id=K,census_sha256=h(raw),source_slot=0,source_tuple=source,reference=ref,gloss=s['glosses'],prior_scope_role=old,registered_struct_model_receipts=models,former_parent_pool_receipts=receipts,primary_locators=urls,analysis=analysis,unregistered_family_facing_candidate={'carrier':'Latin instructor from instructum of instruere','first_postroot_event':'agent -tor','possible_direct_or_french_transmission_unresolved':True,'exact_active_model':None},source_before_status=st['status'],membership_admitted=False,other_scopes_unchanged=True,rank_changed=False)],global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
