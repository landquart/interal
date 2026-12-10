import sqlite3,json,hashlib,sys
from pathlib import Path
src,native=map(Path,sys.argv[1:])
def H(x):return hashlib.sha256(x.encode()).hexdigest()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
D='immutable_exact_row_hashes_and_parent_workflow'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,w,args):
 x,=c.execute('select payload from '+t+' where '+w,args).fetchone()
 return json.loads(x),H(x)
S='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
T='stage643_v181_reconciled_census'
R=('stage643_model_rank','stage643_working_rank')
M='stage643:model:'
refs={
'Grazie':(381622,'grat:de:latin-pivot:gratia','s642:membership:bbbdf80aefb6cc681991a8b3733c1e621811e9a5bbddf12ebbb7345e6a8f63e4','noun','lateinischen Substantiv gratia',[0,1],'Duden exact grace of motion and Roman mythological Grace, Latin gratia in both branch witnesses. Gratiszeitung is an existing lexical carrier anchor only, not a semantic synonym. Unchanged youth-language beautiful woman slot2.',['https://www.duden.de/rechtschreibung/Grazie_Goettin','https://woerterbuchnetz.de/?lemma=Grazie&sigle=DWB']),
'präjudiziell':(5610,'judic:de:prefix:before:prae','et11:membership:5681','adj','praeiudicialis',[0],'Exact legal precedent adjective, French préjudiciel <- late Latin praeiudicialis. Related admitted Präjudiz generic prejudgment is the carrier model, not semantic word replacement. Preserve wider relevance-for-future-assessment slot1.',['https://www.duden.de/rechtschreibung/praejudiziell','https://www.duden.de/rechtschreibung/Praejudiz'])}
raw=json.loads(native.read_bytes()); assert raw['source_SHA']==S
def anchor(scope,model):
 a,ah=p('membership','id=?',(scope,))
 assert a['documented_model']==model and c.execute('select model_id from binding where membership_id=?',(scope,)).fetchone()==(model,)
 return a,{'scope':scope,'sense':a['sense'],'name':a['word'],'gloss':a['gloss'],'first':a['documented_first_component'],'SHA':ah}
out={}
layers=[t for t, in c.execute("select name from sqlite_master where type='table' and name like '%formation_scope_overlay' order by name")]
for w,(line,mi,aid,pos,lit,slots,why,links) in refs.items():
 m=M+mi; ref=w+'\t'+pos; d=raw['articles'][str(line)]
 assert d['word']==w and d['pos']==pos and any(lit in txt for txt in d['etymology'])
 relevant=[i for i in d['targets'] if i['reference']==ref];cid,={x['census'] for x in relevant}
 z,zh=p(T,'id=?',(cid,))
 assert z['reference']==ref and z['language']=='de' and z['whole_typed_model'] is None
 for j,x in enumerate(z['slots']):
  t,=[t for t in relevant if t['census_source_slot']==j]
  assert x['source']==t['source_key']==[S,line,j,d['source_sha256'],None] and x['glosses']==t['raw_glosses'] and x['status']=='undecided' and not x['holds']
 for t in layers:
  assert not c.execute("select 1 from "+t+" where json_extract(payload,'$.census_id')=?",(cid,)).fetchall(),(w,t)
 mdl,mh=p('model','id=?',(m,));_,a=anchor(aid,m)
 for q in z['all_prior_source_roles']:
  dd,dh=p(q['table'],'model=? AND reference=? AND reading=?',(m,ref,q['key']))
  assert dh==q['sha256'] and q['scope_only'] and 'hold' not in q['classification']
  assert dd['scope_only'] and not dd['lexical_identity_joined'] and dd['other_readings_held']
  links+= [x['url'] for x in dd['source_proofs']]
 rank={}
 for r in R:
  pool,ph=p('stage643_current_recorded_pool','rank_table=? AND model=?',(r,m))
  entries=[v for v in pool['recorded_competitors'] if v[1] in (ref,w.lower())]
  rank[r]=dict(pool_SHA=ph,physical_entries=entries)
 assert not c.execute("select id from membership where language='de' and json_extract(payload,'$.word')=?",(w,)).fetchall()
 out[w]=dict(reference=ref,census=cid,census_SHA=zh,source_readings=[z['slots'][j]['source'] for j in slots],source_glosses=[z['slots'][j]['glosses'] for j in slots],
    source_compounding=d['etymology'],new_full_formation_slots=slots,unmodified_slots=sorted(set(range(len(z['slots'])))-set(slots)),decision=why,
    proposed_model=m,model_SHA=mh,existing_model_anchor=a,source_links=list(dict.fromkeys(links)),prior_roles=z['all_prior_source_roles'],prior_overlay_match_count=0,
    whole_frozen_article_formative_supported=len(slots)==len(z['slots']),whole_typed_head_all_editions=False,canonically_admitted=False,rank_records_preserved=rank,untouched_supplemental_slots=z['supplementary_slots'])
old=M+'volu:de:prefix:back:re'; new=M+'volu:de:latin-pivot:revolutio'; w='Konterrevolution'; ref=w+'\tnoun'; ci='ad5b8a41add357356db0748f1548997584cafbde24cec6415211abd34429dbd3'
zz,zh=p(T,'id=?',(ci,)); xx,=zz['slots']; nat=raw['articles']['568047']; tt,=nat['targets']
assert zz['reference']==ref and xx['status']=='undecided' and not xx['holds'] and xx['source']==tt['source_key']==[S,568047,0,nat['source_sha256'],None]
assert 'contre-révolution' in nat['etymology'][0] and len(zz['slots'])==1 and not zz['supplementary_slots']
for t in layers:assert not c.execute("select 1 from "+t+" where json_extract(payload,'$.census_id')=?",(ci,)).fetchall()
qp,=zz['all_prior_source_roles']; vp,ph=p(qp['table'],'model=? AND reference=? AND reading=?',(old,ref,qp['key']))
assert ph==qp['sha256'] and vp['frozen_proofs'][0]['raw_sha256']==nat['source_sha256'] and vp['frozen_proofs'][0]['slot']==0 and not vp['membership_admitted']
d1,h1=p('model','id=?',(new,));assert d1['first_postroot_formative']=='action:-tion / latin-pivot:revolutio'
events={}
for rev in (128,139):
 d,dh=p('stage643_owner_postroot_batch_model_split_history','revision=? AND legacy_model=?',(rev,old))
 assert d['authority']=='user_direct_correction' and all(v in (old,new) for v in d['exact_scope_routing'].values())
 assert all(w.lower() not in json.dumps(v,ensure_ascii=False).lower() for v in d['exact_owner_rows'].values())
 moved={k:v for k,v in d['exact_scope_routing'].items() if v==new}
 events[rev]={'SHA':dh,'exact_new_children':{k:anchor(k,new)[1] for k in sorted(moved)}}
assert len(events[128]['exact_new_children'])==2 and len(events[139]['exact_new_children'])==4
coverage={}
for r in R:
 ag={}
 for model in (old,new):
  obj,oh=p('stage643_current_recorded_pool','rank_table=? AND model=?',(r,model))
  edge=[a for a in obj['recorded_competitors'] if a[1]==ref]
  assert bool(edge)==(model==old)
  ag[model]={'pool_SHA':oh,'typed_edges':edge,'recorded_winner':obj['strict_recorded_representative'],'F_lower':obj['representative_F_lower']}
 coverage[r]=ag
for t in ('membership','intake_identity','residual','owner_model_resolution','stage643_owner_postroot_batch_scope_route'):
 assert not c.execute("select 1 from "+t+" where instr(lower(payload),?)>0",('"'+w.lower()+'"',)).fetchall()
extra=dict(reference=ref,census=ci,census_SHA=zh,reading=xx['source'],literal=nat['etymology'],old_existing_role=qp,
 previously_unrouted_candidate_only=new,current_model_SHA=h1,owner_revisions=events,both_rank_projections=coverage,
 sources=vp['shared_base_sources']+['https://www.dictionnaire-academie.fr/article/A9C4019'],
 decision='Competing developmental formation prospect: through preformed French révolution and historical Latin revolutio (-tion) in specific German named opposing forces reading. Duden independent donor and exact overlapping sense but Marxist qualifier not imported into entire frozen sense. Current numerical bare-re edge and owner exact revisions remain as-is; do not activate or count this prospect as a resolved formation/model.',
 developmental_only=True,rank_changed=False,family_admission_changed=False,counts_as_resolved=False)
print(json.dumps(dict(schema='interal-d295-de-three-native-scopes-and-one-developmental-competing-route/1',db_SHA=D,native_receipt_SHA=sha(native),documentary_routes_total=sum(len(x['new_full_formation_slots']) for x in out.values()),cases=out,comparison_draft=extra,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
