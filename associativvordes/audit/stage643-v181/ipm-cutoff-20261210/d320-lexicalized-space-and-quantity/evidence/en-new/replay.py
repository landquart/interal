"""Read-only exact historical route / registry gate; no changes or admission."""
import hashlib,json,sqlite3,sys
from pathlib import Path
p=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
def sha(f):
 with f.open('rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()
def h(s):return hashlib.sha256(s.encode()).hexdigest()
pin='3edf1e446e99439d47e6c14430f5aa4b15eb3cfc604e00dd2ed4fc3a90c01b13'
q=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
q.execute('pragma query_only=ON')
V='stage643_v319_effective_scope_formation'
T='stage643_v181_reconciled_census'
K='bef73791d1ccde3b4375c0a5422ea5a14b4e1f9e0477a973bdb92f9ad39dfd7f'
M='stage643:model:ten:en:prefix:together:con'
def pay(t,k):
 p,=q.execute('select payload from '+t+' where id=?',(k,)).fetchone()
 return json.loads(p),h(p)
base,bsha=pay(T,K)
assert sha(d/'native.json')=='041a557f6dd07eb7d8d8407748cd7ba88f504568f4c9caaad358bfcc511f5b81'
n=json.loads((d/'native.json').read_bytes()); au=n['articles']['91585'];s=au['senses'][0]
source=[n['source_sha256'],91585,0,au['source_sha256'],s['id']]
assert source==base['slots'][0]['source'] and s['glosses']==base['slots'][0]['glosses']
assert base['reference']=='contained\tadj' and base['family']=='et11:family:ten' and not base['slots'][0]['holds']
assert q.execute('select exact_whole_slot_model,exact_whole_slot_status,development_overlay from '+V+' where census_id=? and source_slot=0',(K,)).fetchone()==(None,'undecided',None)
anchor='et11:membership:11751'; a,aSHA=pay('membership',anchor); _,mSHA=pay('model',M)
assert a['documented_model']==M and q.execute('select model_id from binding where membership_id=?',(anchor,)).fetchone()==(M,)
ow,=q.execute("select payload from stage643_owner_postroot_batch_model_split_history where legacy_model=? and revision=128",(M,)).fetchone()
o=json.loads(ow)
x='et11:membership:11753';ma='stage643:model:ten:en:latin-pivot:contentus'
assert o['exact_scope_routing'][anchor]==M and o['exact_scope_routing'][x]==ma and o['legacy_model_survives']
assert q.execute('select model_id from binding where membership_id=?',(x,)).fetchone()==(ma,)
urls=['https://www.metalarchitecture.com/articles/box-rib-metal-panels-wrap-house-on-hillside/','https://www.gleneira.vic.gov.au/media/10841/caulfield-village-stage-9-advertised-documents.pdf#page=57','https://pdfs.semanticscholar.org/de23/a6d350430b09cbdc92a2bae48d01d1cd4942.pdf#page=8','https://ahdictionary.com/word/search.html?q=contain','https://www.anglo-norman.net/entry/contenant']
r=dict(census_id=K,census_sha256=bsha,source_slot=0,source_tuple=source,reference=base['reference'],glosses=s['glosses'],source_pos='adj',source_status_before='undecided',active_model_checked=M,exact_formation_model=M,formation_route_status='documented_formation_admission_separate',existing_anchor={'scope':anchor,'scope_sha':aSHA,'model_sha':mSHA,'owner_revision':128,'owner_event_SHA':h(ow)},scope='Restricted in literal space: original architect firsthand quote feels very contained with respect to the interior; original SJB planning report contrasts physically more contained lane and larger public realm; Aalto article links physically more contained space to lower ceiling. Predicative degree after feel and comparative attributive use attest this adjective, not a merely finite or contextual verbal passive. Native contain + English -ed retains the exact accepted containment verb; AHD explicitly gives con/com + tenere and spatial restriction and Anglo-Norman historical entry differentiates hold/include from restrain within the same verb. English -ed here is not a direct borrowing of the separate Latin contentus lexicalized route, protected owner split #11753 left intact. No score transfer between adjective and verb.',publisher_links=urls,membership_admitted=False,rank_changed=False,freq_changed=False)
print(json.dumps(dict(parent_logical_SHA=pin,frozen_native_subset_SHA=sha(d/'native.json'),formation_only_rows=[r],preserved_registry_sibling=ma),sort_keys=True,ensure_ascii=False,indent=2))
