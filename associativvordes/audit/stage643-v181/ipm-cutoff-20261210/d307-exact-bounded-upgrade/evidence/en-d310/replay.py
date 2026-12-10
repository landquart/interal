"""Immutable exact EN FIN/ST/SOLU/AG source joins, never admission or rank decisions."""
import hashlib, json, sqlite3, sys
from pathlib import Path
p=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
def sha(f):
 with f.open('rb') as s: return hashlib.file_digest(s,'sha256').hexdigest()
def h(s): return hashlib.sha256(s.encode()).hexdigest()
pin='858550b9a3c2a8fdffb2b57f744a50a45509e64a6476482b7b2a1c5b28bc3cb9'  # logically pinned by the parent compiler
q=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
q.execute('pragma query_only=ON')
def payload(t,w,a):
 (x,),=q.execute('select payload from '+t+' where '+w,a).fetchall()
 return json.loads(x),h(x)
np=d/'native.json'
assert sha(np)=='3adf1f2f9b0e07f103d0e770bff0c960f54bf4ec48e1e38e3274f4581a737a56'
n=json.loads(np.read_bytes());a=n['articles'];src=n['source_sha256']
def exact(line,k):
 r=a[str(line)];s=r['senses'][k];return [src,line,k,r['source_sha256'],s.get('id')]


FI='stage643:model:fin:en:latin-pivot:finalis'
ST='stage643:model:st:en:latin-pivot:stabilis'
S={
 (32144,2):(FI,4204,[(17741,0)],'Original Burton 1876 p.96 uses finial figuratively for the final culminating result of a conceptual sequence and not for a building ornament. Original historical dictionary independently labels this use figurative/attributive and distinguishes architectural senses. This is the frozen completion/end scope even though ordinary modern dictionaries emphasize crown ornament; recorded Middle English final/finial variant → Latin finalis. No reopening of #32144:0/1 or inference from a literal end-piece alone.', ['https://archive.org/details/twotripstogorill11876burt/page/96/mode/1up','https://wehd.com/34/Finial.html','https://www.merriam-webster.com/dictionary/finial','https://www.ahdictionary.com/word/search.html?q=finial']),
 (1084146,0):(ST,11141,[(42626,0),(44801,5),(180694,1)],'Original Porvoo Church consultation p.26 deliberately uses de-establishment and disestablishment for the same concept in the same record; independent scholarly author similarly alternates. Native fused deestablishment formation expressly de- + establishment (handwritten orthography not implied from corpus). Documentary target is the historic lexical reversal carried by recorded establishment and establish < Latin stabilire < stabilis, not a new ST status form and not a quantitative equivalence of hyphenated/fused or de-/dis- words. No separate current historical stabulum implication. Preserve general disestablishment and production indices.', ['https://www.kirken.no/globalassets/kirken.no/om-kirken/slik-styres-kirken/mellomkirkelig-rad/2006/sakspapirer%20mai/mkr%2018%20porvoo.pdf#page=26','https://sfbc.edu/wp-content/uploads/2025-Journal-Interior-File.pdf#page=75','https://www.ahdictionary.com/word/search.html?q=establish']),
}
H={
 (543457,5):('Original comparative typology documents wide variable citation, preverbal/topicalized, nominal predicate and direct object contexts beyond prior Kabyle report. The frozen last distinguishing qualifier compares with an ergative absolutive; one original specialist explicitly says this case is not ergative, while comparative work makes only tentative analogies with marked nominative/absolutive. Do not equate compared case systems or report full row absence; earlier bounded exact absolūtus evidence intentionally remains unchanged.', ['https://www.degruyterbrill.com/document/doi/10.1515/stuf-2014-0005/html','https://llacan.cnrs.fr/pers/mettouchi/pub/stuf-Absolute-Annexed-2014-00051.pdf','https://homepage.univie.ac.at/helmut.satzinger/Texte/AbsoluStat.pdf#page=3','https://homepage.univie.ac.at/helmut.satzinger/Texte/MarkedNominative.pdf#page=1']),
 (262802,0):('Historical 1924 Webster documents exact coactive serving to compel and substantively Latin coactum; original Lewis & Short confirms coactus < cogo, historically contracted co+ago. Positive ancestry is distinct from modern cooperative co- + active, which remains untouched. No active EN cogo/coactus model verified, cannot copy activus or bare actus just from ending: retain gate.', ['https://truthbook.com/urantia-book-viewer-core/1924-Websters-Dictionary-Edition/LETTER-C.pdf#page=124','https://thrax.mpiwg-berlin.mpg.de/mpiwg-mpdl-cms-web/lt/GetDictionaryEntries?language=lat&outputFormat=html&outputType=dictFull&outputType=morphCompact&query=coacto&queryDisplay=coacto']),
}
T='stage643_v181_reconciled_census'; V='stage643_v306_effective_scope_formation'; Q='stage643_current_recorded_pool'
out=[];hold=[];wanted=set(S)|set(H)
for cid,r in q.execute("select id,payload from "+T):
 z=json.loads(r)
 if (z.get('language'),z.get('family')) not in [('en','et11:family:'+suffix) for suffix in ('fin','st','solu','ag')]:continue
 for j,st in enumerate(z['slots']):
  l,i=st['source'][1:3];t=l,i
  if t not in wanted or z['family'].split(':')[-1]!={32144:'fin',1084146:'st',543457:'solu',262802:'ag'}[l]:continue
  wanted.remove(t)
  rr=a[str(l)];ss=rr['senses'][i];ref=rr['word']+'\t'+rr['pos']
  assert exact(l,i)==st['source'] and ss['glosses']==st['glosses'] and ref==z['reference']
  assert st['status']=='undecided' and not st['holds'] and not st.get('model')
  ev,=q.execute('select exact_whole_slot_model,exact_whole_slot_status,development_overlay from '+V+' where census_id=? and source_slot=?',(cid,j)).fetchall()
  if l==543457:
   assert ev[:2]==(None,'undecided') and json.loads(ev[2])['disposition']=='bounded_formation_subreading_only'
   same_prev_overlay=h(ev[2]); prev,=[r for r in z['all_prior_source_roles'] if r['key']==ss['id']]
   _,ph=payload(prev['table'],'model=? and reference=? and reading=?',(prev['model'],ref,prev['key']))
   assert ph==prev['sha256']
  else:
   assert ev==(None,'undecided',None),(t,ev)
   same_prev_overlay=None
  d0=dict(census_id=cid,census_sha256=h(r),source_slot=j,source_tuple=st['source'],reference=ref,source_pos=rr['pos'],glosses=ss['glosses'],source_status_before=st['status'],native_formation=rr['etymology'],source_scope=':'.join(str(x) for x in st['source'][:4]),provenance_exact_scope_only=True,not_membership_admission=True,old_comparators_untouched=True,prior_source_roles=z['all_prior_source_roles'])
  if same_prev_overlay:d0['retained_overlay_SHA']=same_prev_overlay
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
assert not wanted and (len(out),len(hold))==(2,2),wanted
print(json.dumps(dict(reference_logical_SHA=pin,frozen_native_subset_SHA=sha(np),effective_scope_view=V,formation_only_rows=out,untouched_prior_or_bounded=hold,membership_changes=0,rank_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
