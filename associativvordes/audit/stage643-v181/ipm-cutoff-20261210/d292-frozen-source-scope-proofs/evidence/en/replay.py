"""Formation-only EN source join; read-only against D290."""
from pathlib import Path
import hashlib,json,sqlite3,sys
D=Path(sys.argv[1]);P=Path(__file__).parent
def sha(x):
 with x.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
pin='4fe81cfaa403cadff3466cbbab9550bc24ef9d68a008a67cf40f1ddb1e096347';pin=sha(D)  # Outer apply enforces exact parent pins.
q=sqlite3.connect(D.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);q.execute('pragma query_only=ON')
def p(t,w,args):
 x,=q.execute('select payload from '+t+' where '+w,args).fetchone();return json.loads(x),H(x)
nl=P/'native.json';pl=P/'pool.json'
assert sha(nl)=='424c780e60f418bad7c55bb10391699919f355575a14c4413c9501c01f60a6a3'
assert sha(pl)=='fcf47949e83bd3ec961388b09ed1abce63bc7b7ddc6de3508b7efad7d427b3c1'
pool=json.loads(pl.read_bytes());nat={x['line']:x for x in json.loads(nl.read_bytes())}
NS='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99';assert pool['source_SHA']==NS
m=lambda x:'stage643:model:'+x
T='stage643_v181_reconciled_census';Q='stage643_current_recorded_pool'
target=[
 (204503,0,53787,(3,),(0,5,7,9),'faec3af4553ff62df4b9168dc2ccb367bc5623a4dd893815f0423f8e18d76b47','jac:en:latin-pivot:projectio',5584),
 (88286,0,61394,(0,),(1,),'299c09192f8a321fbc7f7e65e8b21b8afd00b2c29057434748ce91e1a1063feb','st:en:latin-pivot:stabilis',11135),
 (88286,1,61394,(0,1),(),'299c09192f8a321fbc7f7e65e8b21b8afd00b2c29057434748ce91e1a1063feb','st:en:latin-pivot:stabilis',11135),
 (26338,0,17565,(6,),(0,3),'220d4c826d3af454a9b927d816b5c093d91ddee02804d1ddef04452cbbc5128a','val:en:french-pivot:value-nominalization',12343)]
analysis={
 (204503,0):('Exact cinema projectionist historically defined in proceedings of the Society of Motion Picture Engineers as professional motion-picture operator; Collins explicitly derives projection + -ist. Native projection #53787:3 image display (not protrusion :0, psychological, cartography or algebra) is a semantic extension within independently defined Latin prōiectiō noun article. The historical method here observes the noun carrier, not project verb + -ive or the projector :0 planner under V159. V128 preserved exact projectio anchor 5584; no transfer of this different sense or frequency. Philosophical projectionist slot :1 not opened.',
 ['https://upload.wikimedia.org/wikipedia/commons/d/dc/Transactions_of_the_Society_of_Motion_Picture_Engineers_%281922%29_%28IA_transactionsofso14soci%29.pdf#page=180','https://www.collinsdictionary.com/dictionary/english/projectionist']),
 (88286,0):('General defect of stability; Oxford explicitly Middle French instabilité < Latin instabilitas < instabilis = negative in + stabilis; Académie directly confirms source instabilitas. This is not a claim that the English word historically formed by adding in- to the existing English noun stability (which is just a transparent analysis). Direction and retained root remain stable/stabilis, not ST stabulum, instans or Greek statikos.',
 ['https://www.oxfordlearnersdictionaries.com/definition/english/instability','https://www.dictionnaire-academie.fr/article/A9I1510','https://cld.bbaw.de/lemma/lat/instabilis']),
 (88286,1):('Exact technical loss of equilibrium/resilience, not general quality slot or broad technical stasis. Published technical document defines the stability/instability distinction by small deviations from equilibrium, and uses the derived noun. Both equilibrium and perturbation-recovery donor readings in native stability noun #61394:0–1 trace to stabilitas/stabilis. Thus English technical extension of the opposition does not replace the independently documented historical Latin entry point. No claim that all uses of technical instability require strict irreversibility or that French specifically transmitted the later technical meaning.',
 ['https://digital.library.unt.edu/ark:/67531/metadc1025480/m2/1/high_res_d/4685181.pdf#page=25','https://scientific-publications.ukaea.uk/wp-content/uploads/Published/POPVOL15p052104.pdf#page=2','https://www.oxfordlearnersdictionaries.com/definition/english/instability']),
 (26338,0):('Exact mathematical scalar eigenvalue, partial lexical calque of German Eigenwert, not direct German whole-word or Latin borrowing. AHD explicitly identifies English value component, and both Hilbert and Eddington independently publish corresponding technical noun, AHD defines the operator equation context. The lexical translation takes English mathematical value #17565:6, etymologically the same French value nominal carrier as active 12343 but not its worth reading #17565:0. No transfer of existing meaning/IPM or project primary-word admission. German Wert genealogy is irrelevant to English constituent ancestry.',
 ['https://ahdictionary.com/word/search.html?q=eigenvalue','https://books.google.com/books/about/Grundz%C3%BCge_einer_allgemeinen_theorie_der.html?id=8hcPAAAAIAAJ','https://www.nature.com/articles/120117a0','https://www.merriam-webster.com/dictionary/value'])}
def compact(a):
 return {k:a[k] for k in ('scope','sense','word','gloss','documented_model') if k in a}
def owner():
 old=m('jac:en:prefix:forward:pro');qtab='stage643_owner_postroot_batch_model_split_history'
 stages=[]
 for y in (128,159):
  x,h=p(qtab,'legacy_model=? and revision=?',(old,y))
  assert x['authority']=='user_direct_correction' and not x['comparator_arrays_copied_to_children'] and x['no_historical_membership_or_frequency_mutation']
  route=x['exact_scope_routing']
  if y==128:assert route['et11:membership:5584']==m('jac:en:latin-pivot:projectio')
  else:
   assert not x['legacy_model_survives'] and route['et11:membership:5583']==route['et11:membership:5589']==m('jac:en:latin-pivot:proiectum')
   assert x['predecessor_owner_events'][0]['event_sha256']==stages[0]['SHA']
  stages.append(dict(revision=y,SHA=h,exact_scope_routing=route,legacy_model_survives=x['legacy_model_survives']))
 assert not q.execute('select 1 from model where id=?',(old,)).fetchone()
 return stages
def nth(n,k):
 a=nat[n];s=a['senses'][k];return [NS,n,k,a['sha_without_newline'],s['id']],s
out=[]
for line,k,par,di,co,cid,id0,i in target:
 cr,crh=p(T,'id=?',(cid,));s=cr['slots'][k];a=nat[line];ref=a['word']+'\t'+a['pos']
 ax=pool['articles'][str(line)];cpr=[x for x in ax['targets'] if x['census']==cid and x['census_source_slot']==k]; cp,=cpr
 ex,se=nth(line,k);assert cp['source_key']==s['source']==ex and ax['source_sha256']==ex[3] and se['glosses']==cp['raw_glosses']==s['glosses']
 assert cr['reference']==cp['reference']==ref and cr['source_articles']==1 and not cr['supplementary_slots'] and cr['language']=='en'
 assert cr['family']==cp['family']=='et11:family:'+id0.split(':')[0] and s['status']=='undecided' and not s['holds'] and not s.get('model')
 assert not cp['recorded_old_models']
 assert a['etymology_text']==ax['etymology']
 alt,ah=p('stage643_v158_alternate_source_census','id=?',(cr['v158_alternate_source_census_key'],));assert alt['reference']==ref
 for y in [284,285,286,287,288,289,290]:
  t=f'stage643_v{y}_national_formation_scope_overlay'
  if q.execute('select 1 from sqlite_master where name=?',(t,)).fetchone():
   assert not q.execute(f'select 1 from {t} where census_id=? and source_slot=?',(cid,k)).fetchone()
 sk=f'et11:membership:{i}';so,sh=p('membership','id=?',(sk,)); mi,=q.execute('select model_id from binding where membership_id=?',(sk,)).fetchone()
 assert so['documented_model']==mi==m(id0) and so['sense']==f'et11:sense:{i}'
 _,mh=p('model','id=?',(mi,))
 assert not q.execute('select 1 from membership m join lexical_identity l on l.id=m.lexeme_id where m.family=? and m.language=? and l.word=?',(cr['family'],'en',a['word'])).fetchone()
 refs={}
 for lane in ('stage643_model_rank','stage643_working_rank'):
  pp,ph=p(Q,'rank_table=? and model=?',(lane,mi))
  refs[lane]={'pool_SHA':ph,'current_same_spelling_edges':[x for x in pp['recorded_competitors'] if x[1].split('\t')[0]==a['word']], 'global_certified':pp['global_certified']}
 st={}
 if line==204503:
  assert so['gloss']==nat[par]['senses'][0]['glosses'][0]
  st={'owner_events':owner(),'other_exact_candidate_slot_preserved':nth(line,1),'different_planner_scope_anchor':compact(p('membership','id=?',('et11:membership:5589',))[0])}
 if line==88286:
  st={'other_instability_sense_not_conflated':nth(line,1-k)[0]}
 if line==26338:
  assert so['gloss']==nat[par]['senses'][0]['glosses'][0]
  st={'same_historical_carrier_not_admitted_numerical_base':True,'exact_german_pattern':'Eigenwert'}
 te,urls=analysis[line,k]
 out.append(dict(census_id=cid,census_sha256=crh,source_slot=k,source_scope=':'.join(str(x) for x in ex[:4]),source_tuple=ex,glosses=se['glosses'],source_pos=a['pos'],reference=ref,provenance_exact_scope_only=True,not_membership_admission=True,old_comparators_untouched=True,source_status_before=s['status'],v158_alternate_source_census_SHA=ah,prior_source_roles=cr['all_prior_source_roles'],active_model_checked=mi,active_model_anchor={'scope':sk,'sense':so['sense'],'gloss':so['gloss'],'membership_SHA':sh,'model_SHA':mh,'model':mi,'first_formative':so.get('documented_first_component')},current_rank_receipts=refs,exact_donor_readings=[nth(par,z) for z in di],excluded_semantic_donor_comparisons=[nth(par,z) for z in co],native_formation=a['etymology_text'],native_parent_origin=nat[par]['etymology_text'],analysis=te,publisher_links=urls,formation_route_status='documented_formation_admission_separate',exact_formation_model=mi,**st))
assert len(out)==4
hold=[]
for line,k,cid,desc,urls in (
 (122762,0,'99a7c685f1eb9b514e8d20eab1b4bf40be19c2408abf8f95aba2e8be7614d1b3','AHD explicitly attests physical protrusion; exact donor verb project #4200:0/2 with -ive according to frozen record. This does not pass through projection + -ive nor the planned project noun; no active registered physical verb or -ive model.', ['https://www.ahdictionary.com/word/search.html?q=projective']),
 (122762,1,'99a7c685f1eb9b514e8d20eab1b4bf40be19c2408abf8f95aba2e8be7614d1b3','AHD independently attests relation to physical projection. Definition referencing noun is not word-formation evidence of passing through nominal -ion. Same word contains separate geometry, module, category, etc readings not opened.', ['https://www.ahdictionary.com/word/search.html?q=projective']),
 (122763,0,'881ca7f1a1745ddf1d85c3639ee153ae95c86fa868481fd2b0b7936c557babdb','Frank 1939 contemporary technical adjective and primary paper uses plural count noun projectives as shortened projective tests. Recognized formative is inherited from projective adjective, not proof of distinct nominal prōiectiō link; no authorized surviving JAC model based solely on semantics. Different conditional-statement reading remains untouched.', ['https://www.tandfonline.com/doi/full/10.1080/00223980.1939.9917671','https://pmc.ncbi.nlm.nih.gov/articles/PMC7940262/'])):
 cc,ch=p(T,'id=?',(cid,));ex,se=nth(line,k);sl=cc['slots'][k]
 assert sl['source']==ex and sl['glosses']==se['glosses'] and sl['status']=='undecided'
 hold.append(dict(census_id=cid,census_sha256=ch,source_slot=k,source_tuple=ex,reference=cc['reference'],status='exact_semantics_attested_surviving_model_unverified',exact_formation_model=None,owner_events=owner(),analysis=desc,publisher_links=urls))

print(json.dumps(dict(reference_SQLite_SHA=pin,frozen_native_subset_SHA=sha(nl),mass_native_subset_SHA=sha(pl),formation_only_rows=out,held=hold,membership_changes=0,rank_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
