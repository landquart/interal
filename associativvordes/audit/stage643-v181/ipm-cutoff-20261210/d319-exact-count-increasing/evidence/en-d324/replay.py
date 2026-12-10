"""Read-only exact historical route / registry gate; no changes or admission."""
import hashlib,json,sqlite3,sys
from pathlib import Path
p=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
def sha(f):
 with f.open('rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()
def h(s):return hashlib.sha256(s.encode()).hexdigest()
pin='37a827f4618f9114d49c1be78946ca122038e82fcfd7a121cf881118025a7b13'  # logically pinned by the parent compiler
q=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
q.execute('pragma query_only=ON')
V='stage643_v318_effective_scope_formation'
T='stage643_v181_reconciled_census'
K='bc72429b4c438be734ce7bc9e696ee71faba659c1e5d3f385a519d018893802a'
M='stage643:model:cresc:en:prefix:direction:in'
def pay(t,k):
 p,=q.execute('select payload from '+t+' where id=?',(k,)).fetchone()
 return json.loads(p),h(p)
base,bsha=pay(T,K)
assert sha(d/'native.json')=='41a95c63851b91f44624294453dca56d12926b233899d323795e1a7b00dc0517'
n=json.loads((d/'native.json').read_bytes()); au=n['articles']['89030'];s=au['senses'][0]
source=[n['source_sha256'],89030,0,au['source_sha256'],s['id']]
assert source==base['slots'][0]['source'] and s['glosses']==base['slots'][0]['glosses']
assert base['reference']=='increasing\tnoun' and base['family']=='et11:family:cresc' and not base['slots'][0]['holds']
assert q.execute('select exact_whole_slot_model,exact_whole_slot_status,development_overlay from '+V+' where census_id=? and source_slot=0',(K,)).fetchone()==(None,'undecided',None)
old,=base['all_prior_source_roles']
p,=q.execute('select payload from '+old['table']+' where model=? and reference=? and reading=?',(old['model'],base['reference'],old['key'])).fetchone()
assert h(p)==old['sha256'] and old['model']==M and json.loads(p)['classification']=='exact_gerund_history_not_rank_role'
anchor='et11:membership:3197'; a,aSHA=pay('membership',anchor); _,mSHA=pay('model',M)
assert a['documented_model']==M and q.execute('select model_id from binding where membership_id=?',(anchor,)).fetchone()==(M,)
ow,=q.execute("select payload from stage643_owner_postroot_batch_model_split_history where legacy_model=? and revision=128",(M,)).fetchone()
o=json.loads(ow)
assert o['exact_scope_routing'][anchor]==M and set(o['exact_owner_rows'])=={'et11:membership:3201','et11:membership:3204'} and o['legacy_model_survives']
assert all(o['exact_scope_routing'][k]=='stage643:model:cresc:en:latin-pivot:incrementum' for k in o['exact_owner_rows'])
registry=[x for x, in q.execute("select id from model where id like 'stage643:model:cresc:en:%' order by id")]
assert len(registry)==8 and not any('encresing' in x or 'increase' in x or '-ing' in x or 'increscentia' in x for x in registry)
urls=['https://pdf.library.soton.ac.uk/WSA_open_access/00394022.pdf#page=46','https://paperspast.natlib.govt.nz/newspapers/NZTIM18860803.2.26','https://oregonnews.uoregon.edu/lccn/sn83045782/1915-01-24/ed-1/seq-54/','https://uplopen.com/chapters/503/files/70d1de9d-4d65-49d8-aaf8-035ad4438fcf.pdf#page=27','https://ahdictionary.com/word/search.html?q=increase']
r=dict(census_id=K,census_sha256=bsha,source_slot=0,source_tuple=source,reference=base['reference'],glosses=s['glosses'],source_pos='noun',source_status_before='undecided',active_model_checked=M,exact_formation_model=M,formation_route_status='documented_formation_admission_separate',existing_anchor={'scope':anchor,'scope_sha':aSHA,'model_sha':mSHA,'prior_exact_role':old,'owner_revision':128,'owner_event_SHA':h(ow)},scope='Count noun specific to knitting: original manuals juxtapose named increase with a counted number of increasings; archival papers also use numbered count noun and contrast decreases. This supports a separately witnessed terminology meaning, not mere nonfinite verbal usage. Original Middle English source edition glossary attests encresing as the nominal gerund of the already prefixed encresce verb; modern count lexicalization retains this order (not a new immediate formation at a bare CRESC root). AHD traces retained English increase carrier through Old French to Latin increscere with in-. Both earlier ME inheritance and later semantic specialization of deverbal increase + ing preserve that first relative event. The separate owner-approved Latin incrementum model is not a synonym route. Prior gerund rank status remains unchanged; do not treat historical gloss or present lexical collocation as authority to pool any earlier rank or IPM.',publisher_links=urls,membership_admitted=False,rank_changed=False,freq_changed=False)
print(json.dumps(dict(parent_logical_SHA=pin,frozen_native_subset_SHA=sha(d/'native.json'),formation_only_rows=[r],existing_registry=registry),sort_keys=True,ensure_ascii=False,indent=2))
