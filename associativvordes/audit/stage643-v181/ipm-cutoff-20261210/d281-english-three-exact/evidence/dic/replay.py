"""Audit exact archived DIC contra verb comparisons; never write database."""
import sqlite3,json,hashlib,sys
from pathlib import Path
src,rr=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
D='78a8e0cfc4611e4b8d1ab873d57384a4afaceb0fd2bf199daac75736fb858050'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,w,args):
 x,=c.execute('select payload from '+t+' where '+w,args).fetchone()
 return json.loads(x),H(x)
DIC='stage643:model:dic:en:prefix:against:contra'; NOM='stage643:model:dic:en:latin-pivot:contradictio'
R=('stage643_model_rank','stage643_working_rank')
A=('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS')
P0='stage643_owner_postroot_batch_model_split_history'; Q='stage643_current_recorded_pool'
F0=30.779044094989
X={('contradictoriness','noun'):(184210,'From contradictory + -ness.'),('self-contradictory','adj'):(166041,'From self- + contradictory.'),('self-contradiction','noun'):(200838,'From self- + contradiction.')}
dictionary={(x['word'],x['pos']):x for x in json.loads(rr.read_bytes())}
assert set(dictionary)==set(X)
ev={i:p(P0,'legacy_model=? AND revision=?',(DIC,i)) for i in (126,142)}
for ix,(d,h) in ev.items():
 assert d['authority']=='user_direct_correction' and d['exact_scope_routing']['et11:membership:3653']==DIC
 assert d['exact_scope_routing']['et11:membership:3661']==(NOM if ix==142 else DIC)
assert ev[126][0]['exact_scope_routing']['et11:membership:3662']==NOM
aa={}
for m,key in [(DIC,3653),(NOM,3661),(NOM,3662)]:
 i=f'et11:membership:{key}'
 a,b,d,q=c.execute('select m.lexeme_id,m.sense_id,b.model_id,m.payload from membership m join binding b on m.id=b.membership_id where m.id=?',(i,)).fetchone()
 assert d==m
 j=json.loads(q);aa[i]=dict(bind=d,lexeme=a,sense=b,payload_SHA=H(q),word=j['word'],gloss=j['gloss'])
assert [q['word'] for q in aa.values()]==['contradict','contradictory','contradiction']
routes={}
for (w,pos),(i,edge) in X.items():
 ref=w+'\t'+pos
 x=dictionary[w,pos]; assert x['line']==i and edge in x['etymology_text']
 ck,raw=c.execute("select id,payload from stage643_v181_reconciled_census where json_extract(payload,'$.reference')=?",(ref,)).fetchone()
 v=json.loads(raw); item,=v['slots']; sl,=x['senses']
 assert item['source'][1:]==[i,0,x['sha_without_newline'],sl['id']] and item['glosses']==sl['glosses'] and not v['supplementary_slots']
 if w=='self-contradiction':
  sc=item['conditional_formation']; z,=sc['anchors']
  assert item['status']=='undecided' and not item.get('model') and sc['definition_explicitly_names_parent'] and sc['semantic_identity_and_admission_open'] and sc['model']==NOM
  assert z['scope']=='et11:membership:3662' and z['sha256']==aa[z['scope']]['payload_SHA']
  assert sc['literal']['args']['3']=='self-' and sc['literal']['args']['4']=='contradiction'
  reason='Exact natural nominal carrier contradiction, not direct verb contradict. Semantic scope or membership of self-contradiction remains undecided. Exclude only as a recorded comparator for this verb-led partition.'
 else:
  assert item['status']=='documented_formation_admission_separate' and item['model']==NOM
  reason='Exact continued carrier contradictory, now owner-routed to nominal model under revision 142. No model or membership change.'
 routes[ref]=dict(census_SHA=H(raw),census=ck,native_line=i,exact_source_SHA=x['sha_without_newline'],source_sense=sl['id'],reported_formative=edge,glosses=item['glosses'],status=item['status'],comparison_reason=reason)
scans={}
for rank in R:
 d,dh=p(rank,'model=?',(DIC,));l,lh=p(Q,'rank_table=? AND model=?',(rank,DIC))
 q,=d['documented_candidates']; assert q['F']==[F0,F0] and q['typed_frequency'] and q['lexeme']==d['documented_representative']=='et11:lexeme:3653'
 assert l['representative_F_lower']==F0 and l['status']=='coverage_recheck_required' and not l['coverage_complete'] and not l['global_certified']
 assert not d['open_internal_competitors'] and not d['open_prior_competitors'] and l['recorded_competitors']==[['external','self-contradiction\tnoun',67.0888339715814,67.0888339715814]]
 full=None;hh={}
 for t in A:
  z,zh=p('stage643_'+t+'_disposition','rank_table=? AND model=?',(rank,DIC));hh[t]=zh
  if full is None:full=z['recorded_competitors']
  else:assert z['recorded_competitors']==full
 assert len(full)==4 and {a[1] for a in full}==set(routes)|{'et11:membership:3655'}
 assert [a for a in full if a[0]=='internal']==[['internal','et11:membership:3655',18.166713012646404,18.166713012646404]]
 evs={}
 for ix,(em,eh) in ev.items():
  rr0,qq=em['original_rank'][rank];rj=json.loads(qq)['recorded_competitors'];assert rj==[a for a in full if a[0]=='external']; evs[ix]=[eh,H(rr0),H(qq),rj]
 scans[rank]=dict(live_rank_SHA=dh,live_pool_SHA=lh,all_archived=full,archive_pins=hh,all_owner_events=evs,active_overlap=l['recorded_competitors'])
print(json.dumps(dict(schema='interal-d279-english-dic-contra-recorded-only/1',source_sqlite_sha256=D,dictionary_extract_SHA=sha(rr),model=DIC,documented_floor=F0,documented_representative='et11:lexeme:3653',owner_memberships=aa,exact_immutable_comparator_routes=routes,scans=scans,strict_all_recorded=True,membership_changes=0,source_interval_changes=0,global_certified=False,coverage_complete=False),sort_keys=True,ensure_ascii=False,indent=2))
