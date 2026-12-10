"""Immutable exact EN TEND/SENT source joins, never admission or rank decisions."""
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
assert sha(np)=='59abed04fae4a475256b4a1b9f789cc17ea7225ccba667a1aada3f95153bb6e1'
n=json.loads(np.read_bytes());a=n['articles'];src=n['source_sha256']
def exact(line,k):
 r=a[str(line)];s=r['senses'][k];return [src,line,k,r['source_sha256'],s.get('id')]


TD='stage643:model:tend:en:latin-pivot:intentio'
SE='stage643:model:sent:en:latin-pivot:sensus'
D=['https://www.oed.com/dictionary/sensibility_n','https://www.ahdictionary.com/word/search.html?q=sensibility','https://www.ahdictionary.com/word/search.html?q=sensible']
S={
(1183216,1):(TD,11857,[(49346,0),(46969,1)],'Published 1960 US administrative decision No. 1116 translates the Italian category in English and explicitly describes consequence more serious than expected in appendix; independent source Council of Europe pairs preterintentional with separate intentional and unintentional categories. Treccani parses Italian candidate as praeter + intenzione (from Latin intentio) and Priberam likewise Portuguese cognate as preter + intencional; both and English intentional share the same family-facing intentio event as active 11857. No claim exclusively Italian borrowing or new standalone Latin prefix model; precise legal sense, not practical legal advice. D296 general slot0 not repeated.', ['https://www.justice.gov/eoir/vll/intdec/vol09/1116.pdf','https://rm.coe.int/CoERMPublicCommonSearchServices/DisplayDCTMContent?documentId=0900001680470e63#page=27','https://www.treccani.it/vocabolario/preterintenzionale/','https://www.treccani.it/vocabolario/intenzione/','https://dicionario.priberam.org/preterintencional']),
(98822,1):(SE,835,[(98824,0),(98824,1),(44777,3)],'Richardson original Grandison IV.22 p.176 scan uses exact plural for gratitude expressed in direct response to offered exceptional kindness. Original OED classifies this as obsolete feelings of gratitude, not token of gratitude or mere readiness to feel. Native sensibility + plural, Middle French sensibilite <- Latin sensibilitas/sensibilis, existing anchor sensibility 835 in sensus. Do not equate precise new reading to anchor IPM or generic sensibilities.',D+['https://upload.wikimedia.org/wikipedia/commons/9/90/The_history_of_Sir_Charles_Grandison_%3B_in_a_series_of_letters._%28IA_historyofsirchar04richiala%29.pdf#page=184']),
(98822,2):(SE,835,[(98824,0),(44777,3)],'OED sole early exact example Tirwhyt 1634 Balzac Letters p.36 contrasts what feels distasteful with what reason can persuade us to accept. Historical lexicographers document specifically intuitive inclinations or aversions, within the gloss instincts, not conditioned reflexes or any biological claim. Native source exact plural distinct from other sensibilities slots; observed branch sensibilitas/sensibilis + later English plural preserves active sensus carrier.',D+['https://studyres.com/doc/16973444/oxford-english-dictionary--oed-','https://www.christs.cam.ac.uk/sites/default/files/inline-files/Letter-Ba-Bl-combined.pdf#page=15']),
}
H={
(213320,0):('Webster and Century show precisely adj intent (Latin intentus) + ness focused state. Not noun intent from entente, not intension from intensus, not intentio merely by linguistic gloss. No approved EN intentus owner model after verifying model roster; evidence would require explicit evaluation of active bare in plus postroot formation.', ['https://webstersdictionary1828.com/Dictionary/intentness','https://upload.wikimedia.org/wikipedia/commons/1/14/The_Century_dictionary_-_an_encyclopedic_lexicon_of_the_English_language-_prepared_under_the_superintendence_of_William_Dwight_Whitney_%28IA_centurydictipt1100whituoft%29.pdf#page=158']),
(150152,1):('The cited Merriam-Webster leads to attender but does not document the exact passive noun attendee. Frozen sense not overturned but cannot inherit prior active event-participant scope #150152:0 as proof. Retain hold.', ['https://www.merriam-webster.com/dictionary/attendee','https://en.wiktionary.org/wiki/attendee']),
}
T='stage643_v181_reconciled_census'; V='stage643_v303_effective_scope_formation'; Q='stage643_current_recorded_pool'
out=[];hold=[];wanted=set(S)|set(H)
for cid,r in q.execute("select id,payload from "+T):
 z=json.loads(r)
 if (z.get('language'),z.get('family')) not in [('en','et11:family:'+suffix) for suffix in ('tend','sent')]:continue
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
assert not wanted and (len(out),len(hold))==(3,2),wanted
print(json.dumps(dict(reference_logical_SHA=pin,frozen_native_subset_SHA=sha(np),effective_scope_view=V,formation_only_rows=out,untouched_prior_or_bounded=hold,membership_changes=0,rank_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
