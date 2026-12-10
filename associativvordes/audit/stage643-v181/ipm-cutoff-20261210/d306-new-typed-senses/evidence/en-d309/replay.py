"""Immutable exact EN JUR/SALV/MOD/VOC source joins, never admission or rank decisions."""
import hashlib, json, sqlite3, sys
from pathlib import Path
p=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
def sha(f):
 with f.open('rb') as s: return hashlib.file_digest(s,'sha256').hexdigest()
def h(s): return hashlib.sha256(s.encode()).hexdigest()
pin='6621ae3ec2682e95f6ad6219018ffc341404578179a3beb542c80f0e1fb75a68'  # logically pinned by the parent compiler
q=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
q.execute('pragma query_only=ON')
def payload(t,w,a):
 (x,),=q.execute('select payload from '+t+' where '+w,a).fetchall()
 return json.loads(x),h(x)
np=d/'native.json'
assert sha(np)=='ae4cd7a3fd8cdeb2b770de2c5dc98d905f2d2abfef2fa203446ebb066442a99b'
n=json.loads(np.read_bytes());a=n['articles'];src=n['source_sha256']
def exact(line,k):
 r=a[str(line)];s=r['senses'][k];return [src,line,k,r['source_sha256'],s.get('id')]


JU='stage643:model:jur:en:latin-pivot:iuro'
S={
 (52101,0):(JU,5711,[(52101,1)],'Collins/Webster New World independently separates the longstanding sworn-person juratus loan from the sworn-statement sense documented from neuter juratum, participle of jurare. Cornell LII uses the exact oath certificate reading and details what it records; no current legal advice. Current active iuro owner jury #5711 derives from feminine jurata, same exact first -ō from ius and participial -āt- stem, not a new suffix from a coincidentally similar root. The neuter case/carrier and role remain pinned as different from documented sworn-person jurat #52101:1–6, which are not reopened or counted. No sense/IPM/canonical membership transfer.', ['https://www.collinsdictionary.com/dictionary/english/jurat','https://www.law.cornell.edu/wex/jurat']),
}
X={
 (31012,1):('Original government botanist Maiden labels a genuine nonwillow tree with the standalone local name Sally and explicitly relates it to British sallow/willow in Forest Flora p.79. Original NSW Flora generalizes across multiple Acacia names and also explicitly identifies local Sally as a deformation of sallow. This evidences extension to willow-resembling plants (not literal botanical membership or arbitrary universal nickname) and excludes the Latin salvus/salvō branch for this precise scope without affecting separate reclamation/rescue salver or other sally senses.', ['https://upload.wikimedia.org/wikipedia/commons/f/fa/The_forest_flora_of_New_South_Wales_%28IA_forestfloraofnew5415maid%29.pdf#page=79','https://files02.sl.nsw.gov.au/fotoweb/pdf/1573/157370000.pdf#page=69','https://apps.lucidcentral.org/plants_se_nsw/text/entities/acacia_salicina.htm']),
 (169734,1):('Original Nashe 1592 signature I verso uses noun earthly moulder, opposed to aerial bodies, as substance; Oxford exact historical taxonomy places this soil/earth noun under moulder n.2 separate from agent-of-shaping n.1. Independent AHD marks friable earth mold from English molde, separate from form/matrix mold < Latin modulus. Frozen archived article records likely earth noun, influenced by crumble moulder, not form/mould agent; neither proposed source connects to the active modeled modulus branch. Distinct bread crumbs and other readings remain unaffected.', ['https://archive.org/details/bim_early-english-books-1475-1640_pierce-penilesse-his-sup_nash-thomas_1592/page/n69/mode/1up','https://doi.org/10.1093/OED/1179821096','https://ahdictionary.com/word/search.html?id=M5402600','https://www.dsl.ac.uk/entry/dost/moulder','https://ahdictionary.com/word/search.html?q=mold']),
}
H={
 (169735,0):('Blackburn 1817 original pp.144–145 shows noun moulder in a series with rust and mildew, validating noun but not proving fungal-growth identity rather than general material decay; separate word mildew actively undermines automatic synonym inference. OED has separate homographic n.3, no original publisher definition was accessible here; preserve exact fungal frozen reading and do not claim new exclusion until positive disambiguation.', ['https://archive.org/details/treatiseonscienc00blac/page/145/mode/1up','https://doi.org/10.1093/OED/7644852625']),
 (1241523,2):('Yamaha authorial account positively explains the coined proper-product name from vocal android and defines it as its proprietary system. This does not independently establish a generic exact noun for any singing voice synthesis software; colloquial generic use sometimes applies to virtual singers rather than software. Proper-name and broader class scope not merged. No technology operational detail.', ['https://www.yamaha.com/en/stories/the-key/003-01/','https://www.yamaha.com/en/about/experience/innovation-road/collection/detail/2034/']),
}
T='stage643_v181_reconciled_census'; V='stage643_v305_effective_scope_formation'; Q='stage643_current_recorded_pool'
out=[];hold=[];wrong=[];wanted=set(S)|set(H)|set(X)
for cid,r in q.execute("select id,payload from "+T):
 z=json.loads(r)
 if (z.get('language'),z.get('family')) not in [('en','et11:family:'+suffix) for suffix in ('jur','salv','mod','voc')]:continue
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
  if t in X:
   msg,urls=X[t]
   peers=[(json.loads(w)['source'],e,m) for w,e,m in q.execute('select original_slot,exact_whole_slot_status,exact_whole_slot_model from '+V+' where census_id=?',(cid,)) if json.loads(w)['source']!=st['source']]
   wrong.append(dict(d0,analysis=msg,publisher_links=urls,disposition='documented_wrong_family_exact_source_scope',no_whole_head_rejection=True,exact_formation_model=None,unchanged_same_reference_scopes=peers))
   continue
  cm,ix,donors,an,urls=S[t]
  sk=f'et11:membership:{ix}';sr,sh=payload('membership','id=?',(sk,))
  assert sr['documented_model']==cm and q.execute('select model_id from binding where membership_id=?',(sk,)).fetchone()==(cm,)
  _,mh=payload('model','id=?',(cm,))
  refs={}
  for k in ('stage643_model_rank','stage643_working_rank'):
   kr,kh=payload(Q,'rank_table=? and model=?',(k,cm))
   refs[k]={'pool_SHA':kh,'current_same_spelling_edges':[x for x in kr['recorded_competitors'] if x[1] and x[1].split('\t')[0].casefold()==rr['word'].casefold()],'global_certified':kr['global_certified']}
  out.append(dict(d0,active_model_checked=cm,active_model_anchor={'scope':sk,'sense':sr['sense'],'gloss':sr['gloss'],'membership_SHA':sh,'model_SHA':mh,'model':cm,'first_formative':sr.get('documented_first_component')},current_rank_receipts=refs,exact_donor_readings=[exact(x,y) for x,y in donors],analysis=an,publisher_links=urls,formation_route_status='documented_formation_admission_separate',exact_formation_model=cm))
assert not wanted and (len(out),len(wrong),len(hold))==(1,2,2),wanted
print(json.dumps(dict(reference_logical_SHA=pin,frozen_native_subset_SHA=sha(np),effective_scope_view=V,formation_only_rows=out,wrong_model_scope_evidence=wrong,untouched_prior_or_bounded=hold,membership_changes=0,rank_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
