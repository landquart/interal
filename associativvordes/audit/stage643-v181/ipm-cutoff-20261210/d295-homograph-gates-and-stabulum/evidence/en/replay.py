"""Immutable exact MOD/PEND source joins, never admission or rank decisions."""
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
assert sha(np)=='b7e541ce2a9cdeedc0a55c1bfe738b9068c21c505728034cadc3fa775b28ffcb'
n=json.loads(np.read_bytes());a=n['articles'];src=n['source_sha256']
def exact(line,k):
 r=a[str(line)];s=r['senses'][k];return [src,line,k,r['source_sha256'],s.get('id')]
CODE='https://meshb.nlm.nih.gov/record/ui?ui=D017004'
REMO=['https://www.merriam-webster.com/dictionary/remodel','https://ahdictionary.com/word/search.html?q=model']
SOURCE_B='https://ahdictionary.com/word/search.html?q=mold'
SOURCE_O='https://www.oxfordlearnersdictionaries.com/us/definition/english/mould_1'
EPA='https://semspub.epa.gov/work/HQ/174468.pdf#page=169'
S={
 (148368,0):('modulus',7616,[(29418,0)],'Native exclusive re- + model; verb reworks physical form/appearance, not noun project. The exact active model verb follows Old Italian modello / Latin modulus.',REMO),
 (148369,0):('modulus',7616,[(148368,0),(29418,0)],'Exact frozen action noun is stated synonym of remodeling; native re- + model. LADBS provides independent count project nominalization (a home kitchen remodel), not an instruction to remodel, and only confirms the contextual building reading. Its source subtree is still the earlier remodel/model verb, not a homographic noun model person or a separate first formative.',REMO+['https://dbs.lacity.gov/start?role=homeowner','https://www.dictionary.com/compare-words/renovation-vs-remodel']),
 (175979,0):('away:de',8814,[(67263,0),(176337,0)],'Explicit co- + dependency; NLM independently distinguishes exact relational state, no inference from shared spelling to any particular clinical diagnosis, no exact count object transfer. Dependence is only a synonym here; no donor claim for French dependance.',[CODE]),
 (151797,0):('away:de',8807,[(151796,0),(34254,1)],'Native depend + -able is unambiguous. Exact count person noun arises from reliable adjective, independently exemplified in original 1948 church bulletin and Australian GRDC publication (plural persons); not identity transfer from literal hanging #34254:2, and no assertion that separate things share their frequency.', ['https://www.episcopalhawaiinews.org/uploads/2/5/4/8/25486559/hcc_1948-05.pdf#page=8','https://grdc.com.au/__data/assets/pdf_file/0032/436847/FarmDecisionMaking_128pp_2006_lowres.pdf#page=44','https://www.merriam-webster.com/dictionary/dependable']),
 (85118,0):('away:de',8807,[(34254,0),(34254,1)],'Original agent-oriented sources contrast depender (one which depends) with dependee, even though frozen gloss also calls it the dependee. Exact morphological route depend + -er under active Latin dē-pendēre is secure; supplied role terminology is preserved as conflicting, not validated or used as a semantic/frequency alias. This records only the actor which depends, not alleged inverse role.', ['https://www.cs.toronto.edu/pub/eric/eric/WIj.pdf#page=10','https://www.dsic.upv.es/docs/bib-dig/tesis/etd-06162008-165945/ThesisHugoEstrada.pdf#page=171']),
 (308271,0):('away:de',8814,[(67263,0),(192561,0),(112010,0)],'Frozen explicit inter- + dependency and official HM Treasury mutual-dependence usage. Collins lists as variant of interdependence; a synonym/variant listing is not independent historical derivation from that separate dependance source carrier. Documentary join uses the frozen explicit dependency formative and does not reassign interdependence.', ['https://www.collinsdictionary.com/dictionary/english/interdependence','https://assets.publishing.service.gov.uk/government/uploads/system/uploads/attachment_data/file/417822/PU1798_Valuing_Infrastructure_Spend_-_lastest_draft.pdf#page=16']),
 (244971,0):('under:sub',8809,[(50398,3),(50398,0)],'Whole literal suspend again, exact native re- + suspend (prior model first branch sub- + pendere), not a new suffix or borrowing of Lat. suspensio noun. Distinct from ecology result slot.', ['https://www.merriam-webster.com/dictionary/suspend',EPA]),
}
H={
 (12213,0):'Official sources have intermodal container; the exact candidate is the standalone count noun and those uses do not establish it. Keep exact standalone/elliptical slot separate from transport adjective, without inferring formation or frequency from intermodal modifier alone.',
 (193821,0):'Frozen backformation from modification is different from the learned modificate verb #193820:0 To qualify, already documented V21. Original Webster records qualify; exact fresh independent modified/change scope and direction not established.',
 (169734,1):'Frozen likely Old English soil noun variant with decay verb influence. Positive evidence for soil family is not independent original support for exact obsolete moulder noun; retain hold, no shaping agent conflation.',
 (169735,0):'Frozen likely fungus noun variant with decay verb influence. Exact obsolete moulder noun independently unverified; retain hold, no shaping agent conflation.',
 (175979,1):'No independent exact concrete something-codependent count referent; NLM plural search term documents relationship-state taxonomy, not this general object slot.',
 (244971,1):'Original EPA directly uses resuspend sediment and resuspension; exact event attested. Native derivation from suspend applies to article, but this specialized gloss also involves the separate active nominal suspensio route. Keep exact technical direction conditional without equating lexical or source frequency for either role.'
}
N={(42425,1):'fungus',(42426,0):'fungus',(42426,1):'fungus',(55653,0):'fungus',(55654,0):'fungus',
   (42427,1):'soil',(42428,0):'soil',(55655,0):'soil',(42429,0):'head',(55656,0):'head'}
C={'fungus':[(42425,0)],'soil':[(42427,0)],'head':[(42429,0)]}
T='stage643_v181_reconciled_census'
K='stage643_current_recorded_pool'
wanted=set(S)|set(N)|set(H)
out=[]; hold=[]; negative=[]
for cid,r in q.execute("select id,payload from "+T):
 z=json.loads(r)
 if (z.get('language'),z.get('family')) not in [('en','et11:family:mod'),('en','et11:family:pend')]:continue
 for j,st in enumerate(z['slots']):
  l,i=st['source'][1:3]
  if (l,i) not in wanted:continue
  t=l,i;wanted.remove(t)
  rr=a[str(l)];ss=rr['senses'][i];ref=rr['word']+'\t'+rr['pos']
  assert exact(l,i)==st['source'] and ss['glosses']==st['glosses'] and ref==z['reference']
  assert st['status']=='undecided' and not st['holds'] and not st.get('model')
  for ver in range(284,294):
   tt=f'stage643_v{ver}_national_formation_scope_overlay'
   if q.execute('select 1 from sqlite_master where name=?',(tt,)).fetchone():
    assert not q.execute(f'select 1 from {tt} where census_id=? and source_slot=?',(cid,j)).fetchone()
  d0=dict(census_id=cid,census_sha256=h(r),source_slot=j,source_tuple=st['source'],reference=ref,source_pos=rr['pos'],glosses=ss['glosses'],source_status_before=st['status'],native_formation=rr['etymology'],source_scope=':'.join(str(x) for x in st['source'][:4]),provenance_exact_scope_only=True,not_membership_admission=True,old_comparators_untouched=True,prior_source_roles=z['all_prior_source_roles'])
  if t in H:
   hold.append(dict(d0,blocker=H[t]));continue
  if t in N:
   g=N[t]; anchors=C[g]
   if g=='fungus':assert 'Old Norse mygla' in rr['etymology']
   elif g=='soil':assert 'Old English molde' in rr['etymology']
   elif g=='head':assert l==55656 or 'old english molda' in rr['etymology'].lower()
   negative.append(dict(d0,documented_not_target_model='stage643:model:mod:en:latin-pivot:modulus',unrelated_lexical_branch=g,exact_contrast_readings=[exact(x,y) for x,y in anchors],publisher_links=[SOURCE_B,SOURCE_O,'https://www.germanic-lexicon-project.org/html/oe_bosworthtoller/b0695.html']));continue
  branch,ai,donors,analysis,urls=S[t]
  cm='stage643:model:'+('mod:en:latin-pivot:' if branch=='modulus' else 'pend:en:prefix:')+branch
  sk=f'et11:membership:{ai}';sr,sh=payload('membership','id=?',(sk,))
  assert sr['documented_model']==cm and q.execute('select model_id from binding where membership_id=?',(sk,)).fetchone()==(cm,)
  _,mh=payload('model','id=?',(cm,))
  refs={}
  for k in ('stage643_model_rank','stage643_working_rank'):
   kr,kh=payload(K,'rank_table=? and model=?',(k,cm))
   refs[k]={'pool_SHA':kh,'current_same_spelling_edges':[x for x in kr['recorded_competitors'] if x[1].split('\t')[0]==rr['word']],'global_certified':kr['global_certified']}
  # Contradictory lexical gloss in exact technical agent: publish support only, not whole frozen slot.
  if t==(85118,0):
   hold.append(dict(d0,bounded_role_supported=True,active_model_checked=cm,exact_donor_readings=[exact(x,y) for x,y in donors],publisher_links=urls,blocker=analysis));continue
  out.append(dict(d0,active_model_checked=cm,active_model_anchor={'scope':sk,'sense':sr['sense'],'gloss':sr['gloss'],'membership_SHA':sh,'model_SHA':mh,'model':cm,'first_formative':sr.get('documented_first_component')},current_rank_receipts=refs,exact_donor_readings=[exact(x,y) for x,y in donors],analysis=analysis,publisher_links=urls,formation_route_status='documented_formation_admission_separate',exact_formation_model=cm))
assert not wanted and (len(out),len(negative),len(hold))==(6,10,7)
print(json.dumps(dict(reference_SQLite_SHA=pin,frozen_native_subset_SHA=sha(np),formation_only_rows=out,wrong_model_scope_evidence=negative,unresolved_or_bounded=hold,membership_changes=0,rank_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
