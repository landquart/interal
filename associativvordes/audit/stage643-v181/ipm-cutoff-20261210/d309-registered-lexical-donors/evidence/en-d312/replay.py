"""Immutable exact EN LIBER/SIMIL source joins, never admission or rank decisions."""
import hashlib, json, sqlite3, sys
from pathlib import Path
p=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
def sha(f):
 with f.open('rb') as s: return hashlib.file_digest(s,'sha256').hexdigest()
def h(s): return hashlib.sha256(s.encode()).hexdigest()
pin='65f84f99d00e13c1b17f21af2dcb957109f80f32cc2231d048b4a3d0454bb332'  # logically pinned by the parent compiler
q=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
q.execute('pragma query_only=ON')
def payload(t,w,a):
 (x,),=q.execute('select payload from '+t+' where '+w,a).fetchall()
 return json.loads(x),h(x)
np=d/'native.json'
assert sha(np)=='c74643e85513e24b6d2919882f495e889ccdc9405e78264288b82a900a8d063c'
n=json.loads(np.read_bytes());a=n['articles'];src=n['source_sha256']
def exact(line,k):
 r=a[str(line)];s=r['senses'][k];return [src,line,k,r['source_sha256'],s.get('id')]


LI='stage643:model:liber:en:latin-pivot:liberalis'
SI='stage643:model:simil:en:latin-pivot:simulo'
S={
 (56515,0):(LI,6006,[(56514,0)],'Ruskin original Fors Clavigera p.124 directly contrasts count nouns Liberals and Illiberals, explains opposing relationship to liberty, and personally employs singular an Illiberal. In a separate documented modern text, the OUP author explicitly defines an illiberal as a person with a substantive opposition to liberalism. This supports the frozen noun opposed to liberal principles; it is a conversion of the documented political adjective, whose inherited Latin/French liberalis carrier remains the same. No transfer from narrow-minded/stingy sense, no equivalence to neoliberal versus non-neoliberal. The separate adjective proof rows and admission/IPM remain unchanged.', ['https://www.lancaster.ac.uk/media/lancaster-university/content-assets/documents/ruskin/27-29ForsClavigera.pdf#page=124','https://api.pageplace.de/preview/DT0400.9780197639115_A50204676/preview-9780197639115_A50204676.pdf#page=62','https://www.merriam-webster.com/dictionary/illiberal']),
}
H={}
T='stage643_v181_reconciled_census'; V='stage643_v308_effective_scope_formation'; Q='stage643_current_recorded_pool'
out=[];hold=[];wanted=set(S)|set(H)
for cid,r in q.execute("select id,payload from "+T):
 z=json.loads(r)
 if (z.get('language'),z.get('family')) not in [('en','et11:family:'+suffix) for suffix in ('liber','simil')]:continue
 for j,st in enumerate(z['slots']):
  l,i=st['source'][1:3];t=l,i
  if t not in wanted:continue
  wanted.remove(t)
  rr=a[str(l)];ss=rr['senses'][i];ref=rr['word']+'\t'+rr['pos']
  assert exact(l,i)==st['source'] and ss['glosses']==st['glosses'] and ref==z['reference']
  assert st['status']=='undecided' and not st['holds'] and not st.get('model')
  ev,=q.execute('select exact_whole_slot_model,exact_whole_slot_status,development_overlay from '+V+' where census_id=? and source_slot=?',(cid,j)).fetchall()
  if l==35782:
   assert ev[:2]==(None,'undecided')
   old=json.loads(ev[2])
   assert old['disposition']=='bounded_formation_subreading_only' and old['proposed_model']==SI
   assert old['source']==st['source']
   old_hash=h(ev[2])
  else:
   assert ev==(None,'undecided',None)
   old_hash=None
  d0=dict(census_id=cid,census_sha256=h(r),source_slot=j,source_tuple=st['source'],reference=ref,source_pos=rr['pos'],glosses=ss['glosses'],source_status_before=st['status'],native_formation=rr['etymology'],source_scope=':'.join(str(x) for x in st['source'][:4]),provenance_exact_scope_only=True,not_membership_admission=True,old_comparators_untouched=True,prior_source_roles=z['all_prior_source_roles'])
  if old_hash:d0['replaced_bounded_overlay_SHA']=old_hash
  if t in H:
   bl,urls=H[t];hold.append(dict(d0,blocker=bl,publisher_links=urls));continue
  cm,ix,donors,an,urls=S[t]
  sk=f'et11:membership:{ix}';sr,sh=payload('membership','id=?',(sk,))
  assert sr['documented_model']==cm and q.execute('select model_id from binding where membership_id=?',(sk,)).fetchone()==(cm,)
  _,mh=payload('model','id=?',(cm,))
  refs={}
  for k in ('stage643_model_rank','stage643_working_rank'):
   kr,kh=payload(Q,'rank_table=? and model=?',(k,cm))
   refs[k]={'pool_SHA':kh,'current_same_spelling_edges':[x for x in kr['recorded_competitors'] if x[1] and x[1].split('\t')[0].casefold()==rr['word'].casefold()],'global_certified':kr['global_certified']}
  out.append(dict(d0,active_model_checked=cm,active_model_anchor={'scope':sk,'sense':sr['sense'],'gloss':sr['gloss'],'membership_SHA':sh,'model_SHA':mh,'model':cm,'first_formative':sr.get('documented_first_component')},current_rank_receipts=refs,exact_donor_readings=[exact(x,y) for x,y in donors],analysis=an,publisher_links=urls,formation_route_status='documented_formation_admission_separate',exact_formation_model=cm))
assert not wanted and (len(out),len(hold))==(1,0),wanted
print(json.dumps(dict(reference_logical_SHA=pin,frozen_native_subset_SHA=sha(np),effective_scope_view=V,formation_only_rows=out,untouched_prior_or_bounded=hold,membership_changes=0,rank_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
