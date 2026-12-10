"""Read-only exact historical route / registry gate; no changes or admission."""
import hashlib,json,sqlite3,sys
from pathlib import Path
p=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
def sha(f):
 with f.open('rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()
def h(s):return hashlib.sha256(s.encode()).hexdigest()
pin='192ddfa41dae3c2ea0a922f534cffb8c5ff20fb990752ca294bd75196e57f16a'  # logically pinned by the parent compiler
q=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
q.execute('pragma query_only=ON')
V='stage643_v313_effective_scope_formation'
T='stage643_v181_reconciled_census'
K='881ca7f1a1745ddf1d85c3639ee153ae95c86fa868481fd2b0b7936c557babdb'
KA='99a7c685f1eb9b514e8d20eab1b4bf40be19c2408abf8f95aba2e8be7614d1b3'
def pay(t,k):
 p,=q.execute('select payload from '+t+' where id=?',(k,)).fetchone()
 return json.loads(p),h(p)
base,bsha=pay(T,K)
assert sha(d/'native.json')=='411112cb6174932ea25b959e63f2f0e21dc62dd1486f2f746f490921672161a2'
n=json.loads((d/'native.json').read_bytes()); au=n['articles']['122763'];s=au['senses'][0]
source=[n['source_sha256'],122763,0,au['source_sha256'],s['id']]
assert source==base['slots'][0]['source'] and s['glosses']==base['slots'][0]['glosses']
assert base['reference']=='projective\tnoun' and base['family']=='et11:family:jac' and not base['slots'][0]['holds']
assert q.execute('select exact_whole_slot_model,exact_whole_slot_status,development_overlay from '+V+' where census_id=? and source_slot=0',(K,)).fetchone()==(None,'undecided',None)
census_adj,adj_sha=pay(T,KA)
P='stage643:model:jac:en:latin-pivot:projectio'
R='stage643:model:jac:en:latin-pivot:proiectum'
G={}
for cid in (K,KA):
 G[cid]=[]
 for i,p,dv,m,t in q.execute('select source_slot,original_slot,development_overlay,exact_whole_slot_model,exact_whole_slot_status from '+V+' where census_id=? order by source_slot',(cid,)):
  G[cid].append(dict(slot=i,source=json.loads(p)['source'],status=t,model=m,overlay_SHA=None if dv is None else h(dv)))
assert [j['slot'] for j in G[KA] if j['model']==P]==[2,3]
assert all(j['model'] is None for j in G[K])
anchors={}
for i,m in [(5584,P),(5583,R)]:
 k=f'et11:membership:{i}'; j,jh=pay('membership',k)
 assert j['documented_model']==m and q.execute('select model_id from binding where membership_id=?',(k,)).fetchone()==(m,)
 anchors[k]={'scope_SHA':jh,'model_SHA':pay('model',m)[1],'sense':j['sense'],'gloss':j['gloss'],'word':j['word'],'model':m}
u={'Morgan_Murray_1938_pp387_529':'https://www.thetedkarchive.com/library/henry-murray-explorations-in-personality',
'Frank_1939_p403_original_DOI':'https://www.tandfonline.com/doi/full/10.1080/00223980.1939.9917671',
'Frank_1939_p403_original_facsimile':'https://www.scribd.com/document/986124463/Frank-1939',
'Lilienfeld_et_al_2000_reference_as_count_noun':'https://journals.sagepub.com/doi/full/10.1111/1529-1006.002',
'Collins_projection_exact_noun_ancestry':'https://www.collinsdictionary.com/us/dictionary/english/projection',
'AHD_project_exact_verb_ancestry':'https://ahdictionary.com/word/search.html?q=project',
'Mitchell_1965_distinct_math_count_noun':'https://pages.jh.edu/rrynasi1/NewFoundations4Math/Literature/Textbooks/Mitchell1965TheoryOfCategories.pdf#page=74',
'Cartan_Eilenberg_1956_original_resolution':'https://www.degruyterbrill.com/document/doi/10.1515/9781400883844-006/html'}
r=dict(census_id=K,census_sha256=bsha,view_slot=0,source_tuple=source,reference=base['reference'],source_glosses=s['glosses'],source_status='undecided',new_documented_partial_route='historical nomenclature route projection tests / projection method → projective method/test → count noun projective',competing_genuine_route='operative verb project + ive; Frank himself uses project upon, no exclusive formative attested',positive_scope_evidence='Lilienfeld et al. use projectives to refer to instruments in matching assessment context; Frank p403 expressly moves between projection method and projective methods in the same explanation after Morgan and Murray used the nominal term in 1938. This does not certify a unique historical derivation, or imply assessment validity.',publisher_links=u,unchanged=True,admission=False,rank_changed=False)
r['other_readings_held']='Mitchell original p69 confirms mathematical noun and exact property, but no original lexical naming direction, as neither proof by a projection nor later terminology alone chooses direct verb versus noun. Cartan-Eilenberg original chapter V is exact source for projective resolution, not lexical formation. Original two geometry slots remain independently complete; no behavioral or mathematical sense transfer.'
print(json.dumps(dict(parent_SQLite_SHA=pin,frozen_native_subset_SHA=sha(d/'native.json'),formation_only_rows=[],held_evidence_only=[r],sibling_roster=G,census_adjective_SHA=adj_sha,competing_active_ancestry_anchors_not_lexical_identity=anchors),sort_keys=True,ensure_ascii=False,indent=2))
