"""Formation-only EN source join; read-only against immutable audit state."""
from pathlib import Path
import hashlib,json,sqlite3,sys
D=Path(sys.argv[1]);P=Path(__file__).parent
def sha(x):
 with x.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
pin='immutable_exact_row_hashes_and_parent_workflow'
q=sqlite3.connect(D.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);q.execute('pragma query_only=ON')
def p(t,w,args):
 x,=q.execute('select payload from '+t+' where '+w,args).fetchone();return json.loads(x),H(x)
nl=P/'native.json';pl=P/'pool.json'
assert sha(nl)=='4c3d4177039684f6876cd35dc3f8dbb32c69aea55e1afc2d47f5d0c7136aacad'
assert sha(pl)=='7984ddfe825078a988e067f10a16e87105acf419fcad4dd3ff4e935ae24f6e1a'
u=P/'uniform-native.json';assert sha(u)=='5c11a949986f77516023d62e2753da9af487bd12c54c30f0a586a4252bbb98be'
pool=json.loads(pl.read_bytes());nat={x['line']:x for x in json.loads(nl.read_bytes())+json.loads(u.read_bytes())}
NS='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99';assert pool['source_SHA']==NS
m=lambda x:'stage643:model:'+x
T='stage643_v181_reconciled_census';Q='stage643_current_recorded_pool'
target=[
 (56514,0,6142,(0,6),(4,5),'8d8198ecb15c78655d5ca3271795c511314804fbd4d4878dc383c866931a6b3c','liber:en:latin-pivot:liberalis',6006),
 (56514,1,6142,(2,),(0,6),'8d8198ecb15c78655d5ca3271795c511314804fbd4d4878dc383c866931a6b3c','liber:en:latin-pivot:liberalis',6006),
 (56514,2,6142,(0,1),(2,6),'8d8198ecb15c78655d5ca3271795c511314804fbd4d4878dc383c866931a6b3c','liber:en:latin-pivot:liberalis',6006),
 (87724,2,43756,(0,),(1,2,3,4),'3bf6dc9a4e416b6485b14ddc967da67ed8603359aa68011ca251b9e59f43e799','form:en:latin-pivot:uniformis',4407),
 (87724,3,43756,(0,1),(2,3,4),'3bf6dc9a4e416b6485b14ddc967da67ed8603359aa68011ca251b9e59f43e799','form:en:latin-pivot:uniformis',4407),
 (87724,4,43756,(1,),(0,2,3,4),'3bf6dc9a4e416b6485b14ddc967da67ed8603359aa68011ca251b9e59f43e799','form:en:latin-pivot:uniformis',4407)]
LIB=['https://www.merriam-webster.com/dictionary/illiberal','https://www.oxfordlearnersdictionaries.com/us/definition/english/illiberal','https://www.gutenberg.org/cache/epub/664/pg664-images.html']
analysis={
 (56514,0):('The modern political restrictive-rights sense is explicitly defined as such by Merriam-Webster. Morphological chain in same target dictionary and independently Oxford/Webster: negative il/in + liberalis via French illibéral or directly Latin, with both carrying same prior liberalis branch; no claim exact political meaning was inherited unchanged from classical Latin or equates to general generosity 6006. Retain distinction from illiberal but economically neoliberal.',LIB+['https://academic.oup.com/edited-volume/62566/chapter/560111960']),
 (56514,1):('Narrow-minded/opinion-bigoted sense, explicitly independent in original Webster and modern Merriam-Webster. Contrast exact English liberal #6142:2 broad-minded; common adjective liberalis route, no frequency transfer from the canonical generosity reading or political subreading.',LIB),
 (56514,2):('Stingy/ungenerous sense, independently Webster and Merriam-Webster; the latter preserves a later Samuel Butler example and marks this sense archaic. The literal historical Latin illiberalis ignoble/stingy sense has formally inherited liberalis, which exactly supports the negative of historical generous anchor, but does not conflate distinct adjective slots.',LIB),
 (87724,2):('Pejorative lack of ordinary-life variety; distinguish the native contextual reading from neutral sameness/regular operation #87724:0/1. Original Scott narrator specifically juxtaposes monotony of life with uniformity of amusements causing weariness; Macaulay likewise explicitly places dull uniformity in a monotonous routine. These attest a transparently narrowed reading of the same historical uniformity noun, not a new suffix or synonymous transfer from unrelated monotony.',
 ['https://upload.wikimedia.org/wikipedia/commons/8/8c/The_Waverley_novels_%28IA_cu31924065003398%29.pdf#page=125','https://upload.wikimedia.org/wikipedia/commons/b/bc/The_life_and_letters_of_Lord_Macaulay_%28IA_lifelettersoflor00treviala%29.pdf#page=62']),
 (87724,3):('Original Whewell and Lyell use geological uniformity of causes and historical operation, with Lyell also discussing intensity/force and the constancy of causes. Preserve the frozen description as a historical specialized reading, not a claim that all uniformitarian usages require universal equal rates or exclude catastrophes. The original form derives from the existing uniformity noun with Latin uniformitas via French or directly, not a reverse word formation from later uniformitarianism #158566, or from neutral mathematical uniform #43756:2.',
 ['https://www.gutenberg.org/cache/epub/68693/pg68693-images.html','https://www.gutenberg.org/cache/epub/33224/pg33224-images.html','https://wallace-online.org/content/contentblock?basepage=1&hitpage=294&itemID=WS2.1&viewtype=side']),
 (87724,4):('Religious or normative conformity, not merely uniform outer appearance. Original Act of Uniformity paragraph explicitly places uniform service, rites and sacrament order under prescriptive adherence; the original Book of Common Prayer confirms parallel use. This contextualizes same independently verified historical noun uniformitas under the norm-conforming donor uniform #43756:1, not clothing uniform or the geometric/etc adjectives.',
 ['https://www.originalsources.com/Document.aspx?DocID=YPNL2WQ39K2IQMP','https://justus.anglican.org/resources/bcp/1662/Orig_manuscript/'])}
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
 for y in [284,285,286,287,288,289,290,291,292]:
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
 if line==56514:
  assert so['gloss']==nat[par]['senses'][0]['glosses'][0]
  no,nh=p(T,'id=?',('e505638c3aff03f5317df88ae487e2538ce5e1682cff550147bb434cb0cc20b0',))
  assert no['slots'][0]['source']==nth(56515,0)[0]
  z=cr['slots'][3];assert z['source']==nth(line,3)[0] and z['status']=='undecided'
  st={'unchanged_neither_nor_unsupported':nth(line,3)[0],'unchanged_separate_noun':[nh,nth(56515,0)[0]]}
 if line==87724:
  assert so['gloss']==nat[par]['senses'][0]['glosses'][0]
  prior=[]
  for k0 in (0,1):
   old,= [z for z in cr['slots'] if z['source'][2]==k0]; tk=nth(line,k0)[0];assert tk==old['source'] and old['status']=='documented_formation_admission_separate'
   ap,aph=p('stage643_v30_english_primary_exact_historical_word_roles','model=? and reference=? and reading=?',(mi,ref,tk[-1]))
   assert ap['dictionary_glosses']==old['glosses'] and not ap['membership_admitted'] and not ap['frequency_changed']
   prior.append(dict(source=tk,exact_historical_donor_proof_SHA=aph))
  st={'unchanged_previously_resolved_source_slots':prior,'uniformitarianism_not_direct_donor':nth(158566,0)[0]}
 te,urls=analysis[line,k]
 out.append(dict(census_id=cid,census_sha256=crh,source_slot=k,source_scope=':'.join(str(x) for x in ex[:4]),source_tuple=ex,glosses=se['glosses'],source_pos=a['pos'],reference=ref,provenance_exact_scope_only=True,not_membership_admission=True,old_comparators_untouched=True,source_status_before=s['status'],v158_alternate_source_census_SHA=ah,prior_source_roles=cr['all_prior_source_roles'],active_model_checked=mi,active_model_anchor={'scope':sk,'sense':so['sense'],'gloss':so['gloss'],'membership_SHA':sh,'model_SHA':mh,'model':mi,'first_formative':so.get('documented_first_component')},current_rank_receipts=refs,exact_donor_readings=[nth(par,z) for z in di],excluded_semantic_donor_comparisons=[nth(par,z) for z in co],native_formation=a['etymology_text'],native_parent_origin=nat[par]['etymology_text'],analysis=te,publisher_links=urls,formation_route_status='documented_formation_admission_separate',exact_formation_model=mi,**st))
assert len(out)==6
print(json.dumps(dict(reference_SQLite_SHA=pin,frozen_native_subset_SHA=sha(nl),mass_native_subset_SHA=sha(pl),frozen_uniform_native_subset_SHA=sha(u),formation_only_rows=out,membership_changes=0,rank_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
