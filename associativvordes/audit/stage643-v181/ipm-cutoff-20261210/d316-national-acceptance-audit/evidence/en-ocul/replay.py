"""Read-only exact historical route / registry gate; no changes or admission."""
import hashlib,json,sqlite3,sys
from pathlib import Path
p=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
def sha(f):
 with f.open('rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()
def h(s):return hashlib.sha256(s.encode()).hexdigest()
pin='a42cf321b01821388d8e82967529b27c6582cf6cde707ebffa16d48319435ab3'  # logically pinned by the parent compiler
q=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
q.execute('pragma query_only=ON')
V='stage643_v315_effective_scope_formation'
T='stage643_v181_reconciled_census'
K='7e1c9390afbf1eb48877c93e8c861a8f7ca5d709844c4ec65aae9784bca93bbf'
M='stage643:model:ocul:en:prefix:direction:in'
def pay(t,k):
 p,=q.execute('select payload from '+t+' where id=?',(k,)).fetchone()
 return json.loads(p),h(p)
base,bsha=pay(T,K)
assert sha(d/'native.json')=='c25932b6bca4b6bb9620ee8dbe92df2dc5727350d2292d8e94078effd35ff01b'
n=json.loads((d/'native.json').read_bytes()); au=n['articles']['35035'];s,=au['senses']
source=[n['source_sha256'],35035,4,au['source_sha256'],s['id']]
assert source==base['slots'][4]['source'] and s['glosses']==base['slots'][4]['glosses']
assert base['reference']=='inoculation\tnoun' and base['family']=='et11:family:ocul' and not base['slots'][4]['holds']
assert q.execute('select exact_whole_slot_model,exact_whole_slot_status,development_overlay from '+V+' where census_id=? and source_slot=4',(K,)).fetchone()==(None,'undecided',None)
lit=v=q.execute('select exact_whole_slot_model,exact_whole_slot_status from '+V+' where census_id=? and source_slot=0',(K,)).fetchone()
assert lit==(M,'documented_formation_admission_separate')
old,=base['all_prior_source_roles']
p,=q.execute('select payload from '+old['table']+' where model=? and reference=? and reading=?',(old['model'],base['reference'],old['key'])).fetchone()
assert h(p)==old['sha256'] and old['model']==M and json.loads(p)['target_model']==M
anchor='et11:membership:124'; a,aSHA=pay('membership',anchor); _,mSHA=pay('model',M)
assert a['documented_model']==M and q.execute('select model_id from binding where membership_id=?',(anchor,)).fetchone()==(M,)
assert q.execute("select 1 from stage643_owner_postroot_batch_model_split_history where legacy_model=?",(M,)).fetchone() is None
registry=[x for x, in q.execute("select id from model where id like 'stage643:model:ocul:en:%' order by id")]
assert len(registry)==5 and not any('inoculat' in x for x in registry)
oth=[]
for i,slot,ov,m,t in q.execute('select source_slot,original_slot,development_overlay,exact_whole_slot_model,exact_whole_slot_status from '+V+' where census_id=? and source_slot<>4 order by source_slot',(K,)):
 oth.append(dict(view_slot=i,source=json.loads(slot)['source'],status=t,model=m,overlay_SHA=None if ov is None else h(ov)))
urls=['https://pubmed.ncbi.nlm.nih.gov/41151144/','https://www.repository.cam.ac.uk/items/cebe74ab-b20f-4203-8871-ee180ef64ea2','https://journals.sagepub.com/doi/pdf/10.1177/00027162221087936#page=3','https://doi.org/10.1016/S0065-2601(08)60052-0']
r=dict(census_id=K,census_sha256=bsha,source_slot=4,source_tuple=source,reference=base['reference'],glosses=s['glosses'],source_pos='noun',source_status_before='undecided',active_model_checked=M,exact_formation_model=M,formation_route_status='documented_formation_admission_separate',existing_anchor={'scope':anchor,'scope_sha':aSHA,'model_sha':mSHA,'prior_literal_exact_source':base['slots'][0]['source'],'prior_literal_role':old},scope='Only the frozen nonbiological misinformation synonym. Actual research uses psychological inoculation in apposition with prebunking and explicitly describes the name as a metaphorical transfer of the earlier noun, not a new suffix. Other authors use wider and narrower technical distinctions; no claim that every prebunking or abstract inoculation is synonymous. The existing V30 exact literal route fixes the same modeled in- carrier; unchanged remaining readings, no instructions, procedures or medical claims.',publisher_links=urls,membership_admitted=False,rank_changed=False,freq_changed=False)
print(json.dumps(dict(parent_SQLite_SHA=pin,frozen_native_subset_SHA=sha(d/'native.json'),formation_only_rows=[r],sibling_roster=oth,existing_registry=registry),sort_keys=True,ensure_ascii=False,indent=2))
