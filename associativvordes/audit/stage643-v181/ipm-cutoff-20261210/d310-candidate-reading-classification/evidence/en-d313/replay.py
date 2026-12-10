"""Immutable exact EN SON/MERC source joins, never admission or rank decisions."""
import hashlib, json, sqlite3, sys
from pathlib import Path
p=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
def sha(f):
 with f.open('rb') as s: return hashlib.file_digest(s,'sha256').hexdigest()
def h(s): return hashlib.sha256(s.encode()).hexdigest()
pin='b413d17cbb9e9997aa4aad2602365d975658d16a3386b8ee87f4bc0b9d5238a7'  # logically pinned by the parent compiler
q=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
q.execute('pragma query_only=ON')
def payload(t,w,a):
 (x,),=q.execute('select payload from '+t+' where '+w,a).fetchall()
 return json.loads(x),h(x)
np=d/'native.json'
assert sha(np)=='b6a9058ffe08e91fc94b7088a2754f7f7f93a3de4b89481bc9bf93572f6e3c52'
n=json.loads(np.read_bytes());a=n['articles'];src=n['source_sha256']
def exact(line,k):
 r=a[str(line)];s=r['senses'][k];return [src,line,k,r['source_sha256'],s.get('id')]


ME='stage643:model:merc:en:latin-pivot:mercor'
SO='stage643:model:son:en:native-suffix:relational:-ic'
sonic_adj,=[int(l) for l,r in a.items() if r['word']=='sonic' and r['pos']=='adj']
subsonic_adj,=[int(l) for l,r in a.items() if r['word']=='subsonic' and r['pos']=='adj']
S={
(704723,1):(ME,7070,[(1808,0),(1808,5)],'EUDA and original Europol public summary explicitly present the two terms as alternate names in a selected recognized lexical usage. This does not claim uniform technical taxonomy across scholars, nor equals frozen neighbouring cryptocurrency-trade #704723:0. Current source noun market organized exchange has independent AHD exact definition and explicitly from mercatus < mercari < merx; the later crypto- modifier does not change the first established mercor carrier used for active #7070. No discussion of access, procedures, market use, or capabilities; lexical context only.', ['https://www.euda.europa.eu/darknet_en','https://www.europol.europa.eu/publications-events/publications/drugs-and-darknet-perspectives-for-enforcement-research-and-policy','https://www.ahdictionary.com/word/search.html?q=market']),
(58682,0):(SO,10888,[(subsonic_adj,0),(sonic_adj,0)],'Original archival NASA civil commercial aviation text actually counts these aircraft with standalone plural subsonics in contrast with a class of commercial transport; independent official civil-agency definition provides the underlying adjectival carrier. English archived noun/adjective share sub- + sonic and the original standard lexicon dates the later count short form of subsonic aircraft; initial relational -ic in sonic remains documentarily anchored at #10888. This is a lexical naming witness only, no aircraft specs, design, or military claims. Unchanged neighbouring adjective and other SON scope.', ['https://ntrs.nasa.gov/api/citations/19850020600/downloads/19850020600.pdf?attachment=true#page=180','https://www.icao.int/sustainability/Documents/Compendium_FairCompetition/InternationalOrganisations/ICAO-doc/ICAO-Doc9626_en.pdf#page=173','https://www.collinsdictionary.com/dictionary/english/subsonic','https://www.dictionary.com/browse/subsonic']),
}
H={
(146610,0):('Literary Wilson original 1991/1992 text quoted by later urban cultural history gives unmistakable passive upmarketed for rendering properties more upscale. Independent exact intransitive become-upmarket verb not found, only constructions with go/move upmarket. Frozen transitive tag conflicts with wider whole gloss; preserve exact whole slot and record transitive use only as evidence.',['https://dokumen.pub/remaking-london-decline-and-regeneration-in-urban-culture-1780763077-9781780763071.html','https://dictionary.cambridge.org/dictionary/english/upmarket']),
(88778,0):('Existing source quotations are nominal downmarketing process, while Cambridge registers adjective/adverb and move downmarket. This is not sufficient headword evidence for both render and become; do not infer direct noun to verb conversion on symmetry with upmarket.',['https://dictionary.cambridge.org/dictionary/english/downmarket']),
}
T='stage643_v181_reconciled_census'; V='stage643_v309_effective_scope_formation'; Q='stage643_current_recorded_pool'
out=[];hold=[];wanted=set(S)|set(H)
for cid,r in q.execute("select id,payload from "+T):
 z=json.loads(r)
 if (z.get('language'),z.get('family')) not in [('en','et11:family:'+suffix) for suffix in ('son','merc')]:continue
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
assert not wanted and (len(out),len(hold))==(2,2),wanted
print(json.dumps(dict(reference_logical_SHA=pin,frozen_native_subset_SHA=sha(np),effective_scope_view=V,formation_only_rows=out,untouched_prior_or_bounded=hold,membership_changes=0,rank_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
