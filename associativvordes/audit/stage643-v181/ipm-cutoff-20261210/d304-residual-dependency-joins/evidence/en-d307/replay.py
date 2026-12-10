"""Immutable exact EN JAC/FAC/SIMIL source joins, never admission or rank decisions."""
import hashlib, json, sqlite3, sys
from pathlib import Path
p=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
def sha(f):
 with f.open('rb') as s: return hashlib.file_digest(s,'sha256').hexdigest()
def h(s): return hashlib.sha256(s.encode()).hexdigest()
pin='c1e3079b51939037ea413b08bd99c2b1e17cfbb6d6297d9d20d82cf6222fe803'  # logically pinned by the parent compiler
q=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
q.execute('pragma query_only=ON')
def payload(t,w,a):
 (x,),=q.execute('select payload from '+t+' where '+w,a).fetchall()
 return json.loads(x),h(x)
np=d/'native.json'
assert sha(np)=='deb8a19bc67814630ab38d5b7eae2c50c49c3c7a2c7f01d7e2b59cc01158b582'
n=json.loads(np.read_bytes());a=n['articles'];src=n['source_sha256']
def exact(line,k):
 r=a[str(line)];s=r['senses'][k];return [src,line,k,r['source_sha256'],s.get('id')]


JA='stage643:model:jac:en:latin-pivot:projectio'
P=['https://www.cnrtl.fr/etymologie/projectif','https://www.e-rara.ch/zut/content/titleinfo/14939600','https://upload.wikimedia.org/wikipedia/commons/4/45/Elements_of_projective_geometry_%28IA_cu31924001106149%29.pdf#page=10','https://www.ahdictionary.com/word/search.html?q=projective']
F=['https://www.ahdictionary.com/word/search.html?q=effective']
S={
(122762,2):(JA,5584,[(53787,8)],'Poncelet 1822 original named geometrical projectives; TLFi explicitly analyses French projectif from the noun projection plus -if, not from projectile verb. Original English geometry text translator explicitly states choosing Projective Geometry for the central projection technique and because Poncelet used propriétés projectives in his title. AHD independently defines the exact invariant property. This is specific naming transfer to the geometry slot, overriding context-free native whole head analysis only for this exact historical field. Frozen noun projection has distinct compatible geometric reading, same proiectionem family carrier as active model but no transfer from physical protrusion scope or frequency.',P),
(122762,3):(JA,5584,[(53787,8)],'Continuation of the original projective-geometry naming as shown by English translator explicitly relating specified projection methods to Poncelet 1822, French denomination on projection noun. Primary contemporary Stacks authors document projective varieties by projective-space embedding (the archetypal exact geometry space sense), independent evidential route from invariance. This applies only to geometry; algebra module lifting, topology and homological scopes held.',P+['https://stacks.math.columbia.edu/tag/04L0','https://stacks.math.columbia.edu/tag/01ND']),
}
H={}
for i in range(7):
 msg=('Native archived adjective traces through French effectif/Late Latin effectivus as a whole; American Heritage independently records adjectival historical chain. Exact active effectivus ID absent (active effectus is a different carrier, and efficax and efficiens are distinct). No new normative registration or fallback. ')
 msg+=['Power to produce effect exact ordinary sense.','Decisive result exact ordinary sense.','Prior exact V56 occupational/functional witness retained, not counted again.','Actually in effect exact ordinary sense.','Nonnegative coefficient technical subreading not transferred to other scopes.','Faithfulness/trivial-action technical wording needs formal precision and source before substantive admission; preserve.','Approximation status technical context must not be collapsed into ordinary effective use.'][i]
 H[(44349,i)]=(msg,F)
for i in range(4,8):
 H[(122762,i)]=('Exact historical route of the technical term cannot be inferred from geometry, even when a mathematical projection/lifting operation motivates the name. The history documents a preliminary graded projection operator and later definitions, but no direct assignment to active exact projectio or proiectum carrier. Existing native whole-head project (verb) plus -ive alternative unresolved for this scoped use.', ['https://www.claymath.org/wp-content/uploads/2025/05/Asok-ms.pdf#page=82','https://encyclopediaofmath.org/wiki/Projective_module'])
H[(122763,1)]=('Category-theory adjective-to-noun conversion carries the unresolved exact adjectival origin, not a geometry synonym. No rank or active carrier assignment.',['https://www.claymath.org/wp-content/uploads/2025/05/Asok-ms.pdf#page=82'])
H[(245244,0)]=('TLFi expressly derives French assimilatif from assimilation + -if and rejects purported Late Latin assimilativus origin for the general sense. Native English entry proposes French through Late Latin, alternatively surface assimilate + -ive. This unresolved derivational scope can straddle active documented assimilatio and simulo; immediately after root must not be guessed from similarity.',['https://www.cnrtl.fr/definition/assimilative','https://www.collinsdictionary.com/dictionary/english/assimilative'])
T='stage643_v181_reconciled_census'; V='stage643_v303_effective_scope_formation'; Q='stage643_current_recorded_pool'
out=[];hold=[];wanted=set(S)|set(H)
for cid,r in q.execute("select id,payload from "+T):
 z=json.loads(r)
 if (z.get('language'),z.get('family')) not in [('en','et11:family:'+suffix) for suffix in ('jac','fac','simil')]:continue
 for j,st in enumerate(z['slots']):
  l,i=st['source'][1:3];t=l,i
  if t not in wanted:continue
  wanted.remove(t)
  rr=a[str(l)];ss=rr['senses'][i];ref=rr['word']+'\t'+rr['pos']
  assert exact(l,i)==st['source'] and ss['glosses']==st['glosses'] and ref==z['reference']
  assert st['status']=='undecided' and not st['holds'] and not st.get('model')
  ev,=q.execute('select exact_whole_slot_model,exact_whole_slot_status,development_overlay from '+V+' where census_id=? and source_slot=?',(cid,j)).fetchall()
  assert ev==(None,'undecided',None),(t,ev)
  d0=dict(census_id=cid,census_sha256=h(r),source_slot=j,source_tuple=st['source'],reference=ref,source_pos=rr['pos'],glosses=ss['glosses'],source_status_before=st['status'],native_formation=rr['etymology'],source_scope=':'.join(str(x) for x in st['source'][:4]),provenance_exact_scope_only=True,not_membership_admission=True,old_comparators_untouched=True,prior_source_roles=z['all_prior_source_roles'])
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
assert not wanted and (len(out),len(hold))==(2,13),wanted
assert list(q.execute("select id from model where id like 'stage643:model:fac:en:%effectiv%'"))==[]
assert q.execute("select id from model where id='stage643:model:fac:en:latin-pivot:effectus'").fetchone()
for scope in hold:
 if scope['source_tuple'][1:3]==[44349,2]:
  prior,=[r for r in scope['prior_source_roles'] if r['key']==scope['source_tuple'][-1]]
  _,ph=payload(prior['table'],'model=? and reference=? and reading=?',(prior['model'],scope['reference'],prior['key']))
  assert ph==prior['sha256']
print(json.dumps(dict(reference_logical_SHA=pin,frozen_native_subset_SHA=sha(np),effective_scope_view=V,formation_only_rows=out,untouched_prior_or_bounded=hold,membership_changes=0,rank_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
