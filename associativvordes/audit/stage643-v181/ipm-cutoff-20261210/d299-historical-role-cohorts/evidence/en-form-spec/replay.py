"""Immutable exact EN FORM/SPEC source joins, never admission or rank decisions."""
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
assert sha(np)=='adc7fdc47748443dc08ba3a5c169ff3d06a2ed454ddd90e202fcfe6a6e8bf076'
n=json.loads(np.read_bytes());a=n['articles'];src=n['source_sha256']
def exact(line,k):
 r=a[str(line)];s=r['senses'][k];return [src,line,k,r['source_sha256'],s.get('id')]
I='stage643:model:spec:en:latin-pivot:inspector'
SPE='stage643:model:spec:en:latin-pivot:specto'
F='stage643:model:form:en:prefix:direction:in'
C='https://www.collinsdictionary.com/dictionary/english/inspectorate'
D='https://www.dictionary.com/browse/inspectorate'
AH='https://ahdictionary.com/word/search.html?q=spectacles'
COL='https://www.collinsdictionary.com/dictionary/english/spectacled'
W='https://www.gutenberg.org/files/664/664-h/664-h.htm'
S={
 (231872,0):(I,10976,[(41290,0)],'Exact inspector body noun on inspector + -ate followed by collective scope; Collins directly defines group of inspectors. Hansard original contrasts individual minister-appointed inspectors with the ministerial inspectorate. Not the act of inspection or unmarked inspect, nor literal software inspector.',[C,D,'https://api.parliament.uk/historic-hansard/commons/1968/may/21/clause-6']),
 (231872,1):(I,10976,[(41290,0)],'Exact inspector office/function independently defined by Collins/Webster’s New World and original Dictionary.com etymology explicitly inspector + -ate. English addition after existing -or first formative; not same concept as act of inspection or range of jurisdiction.',[C,D]),
 (231872,2):(I,10976,[(41290,0)],'Exact territorial jurisdiction use in 1911 British Columbia mining statute, uses places located within an inspector’s inspectorate; independent Canadian Specific Claims primary record uses travel between agencies within his inspectorate, not between members of a group. Native inspector + -ate common earlier registry carrier, despite different contextual office/body senses. No government authority or period identity claim.',[C,D,'https://www.bclaws.gov.bc.ca/civix/document/id/hstats/hstats/728196537#page=19','https://atssc-rwut.sct-trp.ca/apption/cms/UploadedDocuments/20195009/001-SCT-5009-19-Doc1%281%29.pdf#page=5']),
 (240618,0):(SPE,10961,[(24614,0),(36107,3)],'English adjective formed on spectacle + -ed using eyewear spectacles only, independently Webster 1828 and Collins. AHD documents spectacles eyewear under inherited spectāculum from spectāre, which is the same earlier family-facing event as original attraction noun but not a gloss alias. No evidence that it is formed from spectacular or that all spectacles meanings share frequency.',[AH,COL,'https://webstersdictionary1828.com/Dictionary/spectacled']),
 (240618,1):(SPE,10961,[(24614,0),(36107,3)],'Exact simile adjective on eyewear in animal appearance, not wearing actual objects. Original Century distinguishes pattern resembling spectacles from separate striking or spectral sense. English possessive -ed operates after source formative spectāre -> spectāculum; no inference from the spectacular merely worth seeing branch or species naming/technical scope.',[AH,COL,'https://upload.wikimedia.org/wikipedia/commons/c/c9/The_Century_dictionary_-_an_encyclopedic_lexicon_of_the_English_language-_prepared_under_the_superintendence_of_William_Dwight_Whitney_%28IA_centurydictipt2000whituoft%29.pdf#page=101']),
 (61067,0):(F,4408,[(52992,4)],'Spenser original 1590 Book III Canto 6 stanza 8 describes creatures formed in Nile mud. Webster 1913 independently documents positive informed as participle of give form inform < L. informare, with positive directional in, distinguishing the negative shapeless inform < informis. Frozen alternative analysis directional in- + formed yields the same family-facing direction for this exact historical context, but do not claim independent preference between analyses. V51 source supported modern instructed slot 61066:0 only, not this exact created reading; D270 separate A-TIVE computation not used.', [W,'https://rpo.library.utoronto.ca/content/faerie-queene-book-iii-canto-6','https://en.wikisource.org/wiki/Page%3AThe_Faerie_Queene_%28Books_1_to_3%29_-_Spenser_%281590%29.djvu/482'])
}
H={
 (82135,0):'Exact V113 chemical homograph held with source definition and distinct blend formation. Do not copy model of a person who conforms or infer registry conformatio from shared ancestry.',
 (82135,1):'Exact V113 technical homograph held. No reopening, method generalization, or transfer from other scopes.',
 (82136,1):'V113 already documented both person roles with same source raw and religious reading explicitly. Do not count as new merely because effective view still shows undecided for capitalized Conformist.',
 (104903,1):'V113 exact moth common name attested but separate donor remains held. Actual taxon name and historical capitalization establish nomenclature, not why that vernacular was selected. No stored-branch move.',
 (61067,1):'Spenser Hymn in Honour of Beauty text and original Webster/Century verify obsolete negative unformed/shapeless separately. Do not conflate negative in-, Latin informis comparative route or formed base with active directional informare or positive native -ative. No exact registered negative model here, no new whole-slot model.',
 (61067,2):'Webster explicitly cross-references informed stars under Unformed: source branch outside constellation figures (not lack of awareness). Negative in- + formed separate from model positive directional informare. Keep diagnostic mathematical or historical meaning separate, no model addition.'
}
T='stage643_v181_reconciled_census'; V='stage643_v298_effective_scope_formation'; Q='stage643_current_recorded_pool'
out=[];hold=[];wanted=set(S)|set(H)
for cid,r in q.execute("select id,payload from "+T):
 z=json.loads(r)
 if (z.get('language'),z.get('family')) not in [('en','et11:family:spec'),('en','et11:family:form')]:continue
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
  if l in (82135,82136,104903):
   pr,=[x for x in z['all_prior_source_roles'] if x['key']==st['source'][-1]]
   prev,ph=payload(pr['table'],'model=? and reference=? and reading=?',(pr['model'],ref,pr['key']))
   assert ph==pr['sha256']
   d0['untouched_exact_V113_sha256']=ph
  if l==61067:
   pr,=z['all_prior_source_roles']
   prev,ph=payload(pr['table'],'model=? and reference=? and reading=?',(pr['model'],ref,pr['key']))
   rec=prev['underlying_source']
   assert ph==pr['sha256'] and rec['source_line']==61066 and rec['source_slot']==0
   d0['unchanged_V51_old_positive_different_slot_SHA']=ph
  if t in H:
   urls=([W,'https://www.spenserarchive.org/spenserArchivePrototype/html/fowre_hymnes_an_hymne_in_honour_of_beautie.html'] if l==61067 else [])
   hold.append(dict(d0,blocker=H[t],publisher_links=urls));continue
  cm,ix,donors,an,urls=S[t]
  sk=f'et11:membership:{ix}';sr,sh=payload('membership','id=?',(sk,))
  assert sr['documented_model']==cm and q.execute('select model_id from binding where membership_id=?',(sk,)).fetchone()==(cm,)
  _,mh=payload('model','id=?',(cm,))
  refs={}
  for k in ('stage643_model_rank','stage643_working_rank'):
   kr,kh=payload(Q,'rank_table=? and model=?',(k,cm))
   refs[k]={'pool_SHA':kh,'current_same_spelling_edges':[x for x in kr['recorded_competitors'] if x[1] and x[1].split('\t')[0].casefold()==rr['word'].casefold()],'global_certified':kr['global_certified']}
  out.append(dict(d0,active_model_checked=cm,active_model_anchor={'scope':sk,'sense':sr['sense'],'gloss':sr['gloss'],'membership_SHA':sh,'model_SHA':mh,'model':cm,'first_formative':sr.get('documented_first_component')},current_rank_receipts=refs,exact_donor_readings=[exact(x,y) for x,y in donors],analysis=an,publisher_links=urls,formation_route_status='documented_formation_admission_separate',exact_formation_model=cm))
assert not wanted and (len(out),len(hold))==(6,6),wanted
print(json.dumps(dict(reference_SQLite_SHA=pin,frozen_native_subset_SHA=sha(np),effective_scope_view=V,formation_only_rows=out,untouched_prior_or_bounded=hold,membership_changes=0,rank_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
