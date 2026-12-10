"""Immutable exact EN CURR/FIN/PAT/SIMIL source joins, never admission or rank decisions."""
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
assert sha(np)=='85bfa0c3a0a863363177424645199ac907cafb024303310f379b5b12a22a2436'
n=json.loads(np.read_bytes());a=n['articles'];src=n['source_sha256']
def exact(line,k):
 r=a[str(line)];s=r['senses'][k];return [src,line,k,r['source_sha256'],s.get('id')]

FI='stage643:model:fin:en:latin-pivot:finalis'
CU='stage643:model:curr:en:french-pivot:current-lexicalized-adjective'
PA='stage643:model:pat:en:latin-pivot:passio'
SI='stage643:model:simil:en:latin-pivot:simulo'
FU=['https://www.merriam-webster.com/dictionary/finial','https://www.ahdictionary.com/word/search.html?q=finial','https://www.ahdictionary.com/word/search.html?q=final','https://www.oxfordlearnersdictionaries.com/definition/english/finial']
S={
(32144,0):(FI,4204,[(17741,0)],'Both Merriam-Webster and AHD explicitly derive Middle English finial from the adjective final/finial; AHD final traces Latin finalis. The precise Gothic upper ornament is the primary sense in MW and AHD. Oxford Learner lists fin/finis as deeper ancestry; its compressed origin gives no alternative dated immediate adjective. Earlier Webster finire shorthand is noted, not silently equated; the documented English variant event is independently supported by two dictionaries and native historical spelling. No secondary architectural term inferred.',FU),
(32144,1):(FI,4204,[(17741,0)],'Merriam-Webster independently defines its crowning detail including decorative knobs, and AHD records ornamental usually curved terminal pieces for objects. Same Middle English final/finial carrier and Latin finalis as architectural scope, not fruit or terminal action. Distinct broader object-fitting sense kept separate.',FU),
(186417,0):(CU,3251,[(2199,3),(186416,0)],'Original Noah Webster 1828 explicitly parses counter + current and gives independent exact adjectival running opposite, before defining its noun separately. Active current adjective is French lexicalized -ant (running). Native counter is a later element; even related current flow noun shares the lexicalized adjectival donor but does not collapse POS or claim own frequency. No electrical/current-time transfer.', ['https://1828.mshaffer.com/d/word/countercurrent','https://www.collinsdictionary.com/us/dictionary/english/countercurrent']),
(412874,0):(PA,8582,[(384815,0),(412875,0)],'Webster 1913 independently separates positive affected/impassioned adjective from same-spelling opposite negative adjective. OED original impassionato ← impassionare ← in + passione, and original Century gives Medieval Latin impassionatus ← impassionare; either immediate path preserves earlier passion noun and its passio carrier. Different prefix sense and borrowing direction not merged with prior 412876 negative exact slot.', ['https://www.gutenberg.org/files/664/664-h/664-h.htm#p733','https://cfcanada.fticonsulting.com/twinbutte/docs/Reply%20Brief%20filed%20June%2026%2C%202017.pdf#page=128','https://upload.wikimedia.org/wikipedia/commons/1/14/The_Century_dictionary_-_an_encyclopedic_lexicon_of_the_English_language-_prepared_under_the_superintendence_of_William_Dwight_Whitney_%28IA_centurydictipt1100whituoft%29.pdf#page=25']),
(35782,3):(SI,10714,[(52862,0)],'Original Shakespeare Measure for Measure IV.ii literally contrasts the likelihood with a certainty, Folger line 2073; Webster New World explicitly documents obsolete likelihood/probability. Exact first event is independent French re(s)sembler via existing English resemble anchor: Anglo-Norman historical evidence plus TLFi for the nominal chain. This resolves only #35782:3, not D300 documented slots 0/1 or bounded comparison slot 2.', ['https://www.folger.edu/explore/shakespeares-works/measure-for-measure/read/','https://www.collinsdictionary.com/dictionary/english/resemblance','https://www.anglo-norman.net/entry/resemblance','https://www.cnrtl.fr/etymologie/ressemblance','https://www.ahdictionary.com/word/search.html?q=resemble']),
}
H={
(32144,2):('General completion/end is not an ornamental endpoint. MW/AHD and Oxford historical note do not demonstrate an English noun use of this independent frozen reading; preserve.',FU),
(148196,0):('Collins provides a secondary agreement and assignment under such an agreement, not unequivocal lexical use of subcontract meaning the actual portion of the project rather than its contract; no transfer from verb.', ['https://www.collinsdictionary.com/dictionary/english/subcontract']),
(148195,0):('Collins exact transitive scope established. Historical native sub- + contract is not by itself decisive as to whether specifically English legal verb contract, which can inherit Middle French contracter from contractum or the noun contract, carries contractual branch contractus or separate con parent. Preserve owner postroot distinction pending direct derivational evidence, do not bind purely by paraphrase.', ['https://www.collinsdictionary.com/dictionary/english/subcontract','https://www.ahdictionary.com/word/search.html?q=contract']),
}
T='stage643_v181_reconciled_census'; V='stage643_v301_effective_scope_formation'; Q='stage643_current_recorded_pool'
out=[];hold=[];wanted=set(S)|set(H)
for cid,r in q.execute("select id,payload from "+T):
 z=json.loads(r)
 if (z.get('language'),z.get('family')) not in [('en','et11:family:'+suffix) for suffix in ('curr','fin','pat','simil','trah')]:continue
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
assert not wanted and (len(out),len(hold))==(5,3),wanted
print(json.dumps(dict(reference_SQLite_SHA=pin,frozen_native_subset_SHA=sha(np),effective_scope_view=V,formation_only_rows=out,untouched_prior_or_bounded=hold,membership_changes=0,rank_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
