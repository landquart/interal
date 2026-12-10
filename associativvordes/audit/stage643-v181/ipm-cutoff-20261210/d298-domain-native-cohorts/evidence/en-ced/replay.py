"""Immutable exact CED source joins, never admission or rank decisions."""
import hashlib, json, sqlite3, sys
from pathlib import Path
p=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
def sha(f):
 with f.open('rb') as s: return hashlib.file_digest(s,'sha256').hexdigest()
def h(s): return hashlib.sha256(s.encode()).hexdigest()
pin='immutable_parent_with_locked_sources_and_active_rosters'
q=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
q.execute('pragma query_only=ON')
def payload(t,w,a):
 (x,),=q.execute('select payload from '+t+' where '+w,a).fetchall()
 return json.loads(x),h(x)
np=d/'native.json'
assert sha(np)=='6f8d81335c6eb3855dc6dde40094690c6d9a195c7ad6eed1ffc6dc5bab6fe2dd'
n=json.loads(np.read_bytes());a=n['articles'];src=n['source_sha256']
def exact(line,k):
 r=a[str(line)];s=r['senses'][k];return [src,line,k,r['source_sha256'],s.get('id')]
C='stage643:model:ced:en:'
AD=C+'prefix:direction:ad'
US=C+'latin-pivot:accessus'
IO=C+'latin-pivot:accessio'
OED='https://commons.princeton.edu/deaccession/'
AHD='https://www.ahdictionary.com/word/search.html?q=access'
MZ='https://maa.missouri.edu/sites/default/files/2024-06/collections-mgmt-policy-approved-2023.pdf#page=31'
S={
 (894,1):(AD,2461,[(895,1)],'Native accessible + -ity, also explicitly learned parallel accessibilitas from same Late Latin accessibilis. Do not route from appearance alone of access noun (different owner split) or the unrelated accession noun. Original Android source uses accessibility as a switchable feature arrangement, not solely abstract property, and Google ChromeOS documentation identifies the feature set by exact audio/display/input functions. Original product virtual tours guide explicitly uses bare lowercase accessibility with actual accessible navigation effects; W3C calls that specialized accessibility feature class out. Prior generic accessibility slot0 remains untouched. Technical donor adjective #895:1 is not semantic/frequency alias to generic #895:0.', ['https://android.googlesource.com/platform/frameworks/base/%2B/ccacaf9434bdd0d89aede6dfa1409a4ab6241063/core/java/android/webkit/AccessibilityInjector.java','https://developers.google.com/chromeos/app-development/learn/kiosk-accessibility','https://knowledge.lcpmedia.com/knowledge/tourbuilder-virtual-tours-accessibility','https://www.w3.org/TR/2025/NOTE-wcag2ict-22-20251211/']),
 (160209,0):(US,2460,[(2280,0),(2280,1),(2279,2),(2279,9),(2279,10)],'Explicit English access + -or, not accede or accession. AHD connects data / computer access verb to access noun and registers Latin accessus. Original US patent application expressly defines an accessor as person or organization accessing data (only a lexical witness), independently research literature and original disability-access report use the role/natural or functional implement. Scope is agent/tool, not necessarily a value-returning getter, and is not semantically equated to entrance anchor #2279:0.', [AHD,'https://patentimages.storage.googleapis.com/7b/1b/cb/98c89b4bc1ae02/US20060031301A1.pdf#page=10','https://academic.oup.com/idpl/article/13/1/47/7022049','https://files.eric.ed.gov/fulltext/ED413713.pdf#page=46']),
 (160209,1):(US,2460,[(2280,1),(2279,9)],'Exact getter/function reading of access + -or. Oracle record API specifies one accessor per component with same return type and officially implemented field-return behavior; an explicitly implemented accessor can do more, so no universal side-effect-free claim. This later job-specific reading is not itself a separate Latin -or donor following the family root; frozen English derivation uses the already formed access verb, grounded by AHD accessus route. No imported pressure from personal accessor slot0.', [AHD,'https://docs.oracle.com/en/java/javase/24/docs/api/java.base/java/lang/Record.html','https://cr.openjdk.org/~gbierman/jep395/latest/']),
 (180978,0):(IO,2462,[(2289,0),(2288,2)],'Native de- + accession. OED etymology reproduced by Princeton explicitly gives de- + accession verb; original museum policy uses deaccession as process of formally removing object from collections. The catalogue operation reverses museum accession and preserves -ion branch already in current accessio, not bare accede/ad or accessus. Later sale/disposal is a separate outcome, not obligatory for the formal operation.', [OED,MZ,'https://www.americanantiquarian.org/node/12754','https://www.collinsdictionary.com/dictionary/english/deaccession']),
 (180979,0):(IO,2462,[(180978,0),(2288,2),(2289,0)],'Exact noun covers process/action and removed object per Science Museum of Minnesota policy; original CAA defines action and University of Missouri independently labels removed result as noun. Frozen de- + accession and OED deaccession verb via museum accession give same accessio carrier under metonymy/conversion or direct nominal formation. Retain the single frozen source slot covering two contextual readings, do not claim deaccession and subsequent sale always coincide or equate to 2462 broad accession act.', [OED,MZ,'https://smm.org/collections/policy/','https://www.collegeart.org/standards-and-guidelines/guidelines/deaccession'])
}
T='stage643_v181_reconciled_census'; V='stage643_v297_effective_scope_formation'; Q='stage643_current_recorded_pool'
tab='stage643_owner_postroot_batch_scope_route'
authority={}
for i,cm in [(2460,US),(2462,IO)]:
 sk='et11:membership:'+str(i)
 _,old,new,raw=q.execute('select * from '+tab+' where scope=?',(sk,)).fetchone()
 dec=json.loads(raw)
 assert old==AD and new==cm and dec['exact_owner_row']['scope']==sk and dec['exact_owner_row']['new_model']==cm
 assert dec['exact_owner_row']['sense']=='et11:sense:'+str(i)
 authority[sk]={'row_sha256':h(raw),'original_source_audit_proof_sha256':dec['exact_owner_row']['proof_sha256'],'former_model':old,'registered_model':new}
assert q.execute('select count(*) from '+tab+" where scope='et11:membership:2461'").fetchone()==(0,)
out=[]
wanted=set(S)
for cid,r in q.execute("select id,payload from "+T):
 z=json.loads(r)
 if (z.get('language'),z.get('family'))!=('en','et11:family:ced'):continue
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
  cm,ix,donors,an,urls=S[t]
  sk=f'et11:membership:{ix}';sr,sh=payload('membership','id=?',(sk,))
  assert sr['documented_model']==cm and q.execute('select model_id from binding where membership_id=?',(sk,)).fetchone()==(cm,)
  _,mh=payload('model','id=?',(cm,))
  refs={}
  for k in ('stage643_model_rank','stage643_working_rank'):
   kr,kh=payload(Q,'rank_table=? and model=?',(k,cm))
   refs[k]={'pool_SHA':kh,'current_same_spelling_edges':[x for x in kr['recorded_competitors'] if x[1] and x[1].split('\t')[0].casefold()==rr['word'].casefold()],'global_certified':kr['global_certified']}
  if t==(894,1):
   pr,=q.execute('select exact_whole_slot_model,exact_whole_slot_status,development_overlay from '+V+' where census_id=? and source_slot=0',(cid,)).fetchall()
   assert pr[:2]==(AD,'documented_formation_admission_separate')
   assert json.loads(pr[2])['source']==exact(894,0)
   d0['unchanged_general_slot_exact_SHA']=h(pr[2])
  out.append(dict(d0,active_model_checked=cm,active_model_anchor={'scope':sk,'sense':sr['sense'],'gloss':sr['gloss'],'membership_SHA':sh,'model_SHA':mh,'model':cm,'first_formative':sr.get('documented_first_component'),'exact_owner_route':authority.get(sk)},current_rank_receipts=refs,exact_donor_readings=[exact(x,y) for x,y in donors],analysis=an,publisher_links=urls,formation_route_status='documented_formation_admission_separate',exact_formation_model=cm))
assert not wanted and len(out)==5
print(json.dumps(dict(reference_SQLite_SHA=pin,frozen_native_subset_SHA=sha(np),effective_scope_view=V,formation_only_rows=out,exact_owner_split=authority,membership_changes=0,rank_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
