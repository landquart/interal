"""Immutable exact EN VER/CARN/REGUL/CORP/FLEX source joins, never admission or rank decisions."""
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
assert sha(np)=='be36cef8c3a99fd7613282be7ca03a16faf859541c30bb9029b921f5df3aaafc'
n=json.loads(np.read_bytes());a=n['articles'];src=n['source_sha256']
def exact(line,k):
 r=a[str(line)];s=r['senses'][k];return [src,line,k,r['source_sha256'],s.get('id')]
VER='stage643:model:ver:en:latin-pivot:ueritas'
CAR='stage643:model:carn:en:prefix:direction:in'
RG='stage643:model:regul:en:latin-pivot:regulo'
COR='stage643:model:corp:en:latin-pivot:corporeus'
FL='stage643:model:flex:en:prefix:back:re'
VA='https://ahdictionary.com/word/search.html?q=verity'
VW='https://1828.mshaffer.com/d/word/verity'
S={
 (88692,0):(VER,12423,[(39937,0)],'Original Webster explicitly Latin veritas from verus true and AHD independently gives the complete Anglo-French/Middle English path with truth/reality sense. Existing same ueritas family carrier veritable has later -able and separate POS; no use of uerax/verax honesty branch. Do not equate every generic truth with a count doctrine.',[VA,VW,'https://www.cnrtl.fr/etymologie/v%C3%A9rit%C3%A9']),
 (88692,1):(VER,12423,[(39937,0)],'AHD exact count verity statement/principle accepted as true and religious truths examples separated from abstract quality. Same historical veritas recorded originally in Webster and native. The count reading does not have a different first formative, but no lexical sense/IPM pooling with abstract verity or veritable.',[VA,VW]),
 (319278,0):(CAR,13088,[(34988,2),(34988,3),(97704,0),(97705,0)],'Native incarnation + -al; primary Cambridge theology authors use the exact adjective in the Christian Incarnation context. Existing active incarnation owner route preserves ecclesiastical incarnatio < incarnari after in + carn-; no alternate adjectival carnal, negative in-carnate, wound terminology, or separate latest normative registry assumed. Verify lexeme only, not doctrinal claims.', ['https://www.cambridge.org/core/books/abs/constructing-an-incarnational-theology/an-incarnational-theology/90E3357BF0D612A206414A7E0D7C3F36','https://www.ahdictionary.com/word/search.html?q=incarnation']),
 (243241,0):(RG,185,[(20730,0),(39327,2)],'Native English dys- + regulation; independent original dictionaries and authors use exact failure/improper regulation as lexical sense, with emotion-regulation source witness distinct from statutory rules. Earlier regulation < regulate < Latin regulō stays family-facing in the established branch; external dys- added after and not treated as original model, not legal deregulation. No medical advice or biology procedure.', ['https://www.merriam-webster.com/medical/dysregulation','https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2024.1320520/full','https://www.ahdictionary.com/word/search.html?q=regulate']),
 (260266,0):(RG,190,[(127789,0),(110011,0),(148377,0)],'Native English de- + regulatory. Collins lists deregulatory as adjective of deregulate family and independent Federal Register 2025 uses deregulatory action expressly in deregulation context. Both direct adjective-based and modern deregulate-related treatment retain regulate via regulō; not regularis/rule noun or spontaneous regulatory failure; no current-law recommendation.', ['https://www.collinsdictionary.com/dictionary/english/deregulate','https://public-inspection.federalregister.gov/2025-13766.pdf?1753101916=#page=5','https://www.ahdictionary.com/word/search.html?q=regulate']),
 (160960,1):(COR,3025,[(17755,0),(17756,0)],'Original Imperial encyclopaedia uses count a corporeity and immediately distinguishes literal body from substance. Original New American Dictionary explicitly bodily substance; LSE author independently uses count differentiated corporeities in context of corporeal beings. Native historical French corp(o)réité or Medieval Latin corporeitas share corporeus; no identity migration from prior V30 quality/state slot0, and do not claim all old mass uses refer to physical individuals.', ['https://www.e-rara.ch/download/pdf/28670389.pdf#page=39','https://upload.wikimedia.org/wikipedia/commons/7/7f/The_new_American_dictionary_of_the_English_language_%28IA_newamericandicti00newyiala%29.pdf#page=89','https://eprints.lse.ac.uk/124375/1/Delestrade_Corporeity-and-the-Eurocentric-community--published.pdf#page=22']),
 (325086,0):(FL,4286,[(90354,1),(90354,3),(454357,0),(454357,1)],'Native explicit meta- + reflective, source exact opinions/thought adjective unlike ordinary optical reflex anchor. Original authors explicitly distinguish prereflective, reflective and metareflective in parallel and discuss higher-level consideration of perspectives; independent original pairs metareflective exercise with reflections. Frozen gloss uses the process noun metareflection but a gloss is not its formative; native meta + reflective chain preserved without conflating with separately registered reflexio or claiming reverse historical origin.', ['https://karger.com/hde/article-abstract/51/5-6/294/158101/Taking-and-Coordinating-Perspectives-From?redirectedFrom=fulltext','https://www.scientiasocialis.lt/pec/files/pdf/vol18/161-166.Barysheva_Vol.18.pdf#page=6'])
}
H={
 (89030,0):('V40 prior exact gerund history only; not a new independent derivative or ranking role, no counting twice. Keep original gerund separate from adjectival participle and already established verb.',['https://www.ahdictionary.com/word/search.html?q=increase']),
 (309127,0):('Mamyrin et al. 1973 exact device name attested in original Soviet journal English translation; frozen modern reflect + -tron analysis plausible but contemporary paper does not establish exact immediate English donor versus translated Russian scientific nomenclature or established reflector. Research only; no model/event promotion, no apparatus claims.',['https://www.jetp.ras.ru/cgi-bin/dn/e_037_01_0045.pdf#page=1','https://jetp.ras.ru/cgi-bin/dn/e_049_05_0762.pdf#page=1']),
 (89247,1):('Original psychiatry source supports specialized tangential replies, but expressly separates this from spontaneous changes and loose-association digression; frozen gloss calls it a mental condition and general digression by association. Keep exact wording/identity open rather than equating clinical sign and broader paraphrase.',['https://www.cambridge.org/core/journals/psychiatric-bulletin/article/ordered-thoughts-on-thought-disorder/BA4DD966870B5776E723A799614BB9A7','https://cssh.northeastern.edu/cali/wp-content/uploads/sites/57/2022/09/Scale-for-the-assessment-of-thought-language-and-communication.pdf#page=4'])
}
T='stage643_v181_reconciled_census'; V='stage643_v300_effective_scope_formation'; Q='stage643_current_recorded_pool'
out=[];hold=[];wanted=set(S)|set(H)
for cid,r in q.execute("select id,payload from "+T):
 z=json.loads(r)
 if (z.get('language'),z.get('family')) not in [('en','et11:family:'+suffix) for suffix in ('ver','carn','regul','corp','flex','cresc','tag')]:continue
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
  if l in (89030,160960):
   pr,=z['all_prior_source_roles']
   prev,ph=payload(pr['table'],'model=? and reference=? and reading=?',(pr['model'],ref,pr['key']))
   assert ph==pr['sha256']
   d0['unchanged_prior_scope_evidence_SHA']=ph
   if l==89030: assert pr['classification']=='exact_gerund_history_not_rank_role'
   else:
    assert pr['key']!=st['source'][-1]
    porig,pm,ps=q.execute('select original_slot,exact_whole_slot_model,exact_whole_slot_status from '+V+' where census_id=? and source_slot=0',(cid,)).fetchone()
    assert json.loads(porig)['source']==exact(160960,0) and pm==COR and ps=='documented_formation_admission_separate'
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
assert not wanted and (len(out),len(hold))==(7,3),wanted
assert not q.execute("""select e.census_id from """+V+""" e join """+T+""" t on t.id=e.census_id where e.exact_whole_slot_status='undecided' and json_extract(t.payload,'$.language')='en' and json_extract(t.payload,'$.family') in ('et11:family:cord','et11:family:dent','et11:family:gen','et11:family:spir','et11:family:mit','et11:family:lig','et11:family:mitt','et11:family:miss')""").fetchone()
print(json.dumps(dict(reference_SQLite_SHA=pin,frozen_native_subset_SHA=sha(np),effective_scope_view=V,formation_only_rows=out,untouched_prior_or_bounded=hold,membership_changes=0,rank_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
