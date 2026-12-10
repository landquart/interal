import sqlite3,json,hashlib,sys
from pathlib import Path
src,native=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
D='8dcf6286d09b53e11712fbb5ecf8644cde32b178f296fb412190451240b3c875'  # logically pinned by the parent compiler
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,w,args):
 x,=c.execute('select payload from '+t+' where '+w,args).fetchone()
 return json.loads(x),H(x)
S='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
T='stage643_v181_reconciled_census';M='stage643:model:'
duden='https://www.duden.de/rechtschreibung/'
raw=json.loads(native.read_bytes()); assert raw['source_SHA']==S
R=('stage643_model_rank','stage643_working_rank')
refs=[
 ('containern','verb',463968,0,'ten:de:english-pivot:container',11770,True,'Exact lexical term for recovering discarded edible food from refuse containers, without discussing conduct. Bundestag scholarly document independently matches source gloss. Duden directly identifies the English noun container as donor, and Deutsche Welle expressly classifies the exact refuse-bin noun under the English borrowing. Resolution of old V87 scope-limitation: no unsupported freight/waste semantic identity, but sufficient exact evidence for the same formative borrowed Container and current English container (agent/carrier) model. No archival comparator migration.', ['https://www.duden.de/rechtschreibung/containern','https://www.duden.de/rechtschreibung/Container','https://static.dw.com/downloads/31446856/deutschlandlaborfolge11muellmanuskript.pdf#page=5','https://www.bundestag.de/resource/blob/897204/acbfe3e8186f60d9a1a204b034bbf81b/WD-7-017-22-pdf-data.pdf#page=4']),
 ('Niederschrift','noun',405853,0,'scrib:de:german-pivot:schrift',498,False,'Exact act of committing something to writing. Duden and DWB explicitly relate it to niederschreiben, frozen original states implicit derivation. No admitted DE SCRIB nieder model and no admitted exact niederschreiben. Thus positive formative evidence but cannot link to admitted bare Schrift or to another native-prefix model.', ['https://www.duden.de/rechtschreibung/Niederschrift','https://lautwandel.de/lemma/niederschrift','https://lautwandel.de/lemma/niederschreiben/gwb?formid=N02178']),
 ('Niederschrift','noun',405853,1,'scrib:de:german-pivot:schrift',498,False,'Exact product (something committed to writing), separately supported by DWB under same entry. Native derivation from niederschreiben and exact productive nieder route remain documented, but no current admitted model for this first event. This is not a full modeled slot or permission to borrow bare Schrift.', ['https://www.duden.de/rechtschreibung/Niederschrift','https://lautwandel.de/lemma/niederschrift']),
 ('Mitschrift','noun',502260,0,'scrib:de:german-pivot:schrift',498,False,'Exact notes made during a lecture or talk in original university archive. Independent Duden header for mitschreiben confirms exact verbal base in this use. The lexical use cannot distinguish by itself historical deverbal conversion vs native mit+Schrift and no active DE SCRIB mit model/mit-recipient anchor exists. Do not select bare Schrift from association alone.', ['https://uni-tuebingen.de/pt/einrichtungen/universitaetsbibliothek/uniarchiv/archivbenutzung/quellenfuehrer/vorlesungsmit-und-nachschriften/','https://www.uni-giessen.de/de/fbz/fb03/institutefb03/elementarbildung/studium/leitfaden/%40%40download/file/Leitfaden%20zum%20wissenschaftlichen%20Arbeiten.pdf#page=13','https://www.duden.de/rechtschreibung/mitschreiben'])
]

ls=[t for t, in c.execute("select name from sqlite_master where type='table' and name like '%formation_scope_overlay' order by name")]
out={};held={}
for w,pos,line,j,mid,aid,ready,why,links in refs:
 ref=w+'\t'+pos;m=M+mid;a=raw['articles'][str(line)]
 assert a['word']==w and a['pos']==pos
 z0,=[t for t in a['targets'] if t['reference']==ref and t['census_source_slot']==j]; ci=z0['census']
 z,zh=p(T,'id=?',(ci,));s=z['slots'][j]
 assert z['reference']==ref and z['language']=='de' and z['whole_typed_model'] is None
 assert s['source']==z0['source_key']==[S,line,0 if w=='Model' else j,a['source_sha256'],None] and s['glosses']==z0['raw_glosses'] and s['status']=='undecided' and not s['holds'],(w,s,z0)
 assert not any(c.execute('select 1 from '+t+' where census_id=? and source_slot=?',(ci,j)).fetchone() for t in ls)
 assert not c.execute("select 1 from membership where language='de' and json_extract(payload,'$.word')=?",(w,)).fetchall()
 mdl,mh=p('model','id=?',(m,)); ak=f'et11:membership:{aid}';a0,ah=p('membership','id=?',(ak,))
 assert a0['documented_model']==m and c.execute('select model_id from binding where membership_id=?',(ak,)).fetchone()==(m,)
 prior=[]
 for q in z['all_prior_source_roles']:
  qq,qh=p(q['table'],'model=? AND reference=? AND reading=?',(q['model'],ref,q['key']))
  assert qh==q['sha256'] and q['scope_only'] and ('hold' not in q['classification'] or w=='containern')
  prior.append(dict(role=q,payload=qq))
 mm={m}|{q['model'] for q in z['all_prior_source_roles']}
 ranks={}
 for model in sorted(mm):
  ranks[model]={}
  for r in R:
   if not c.execute("select 1 from stage643_current_recorded_pool where rank_table=? AND model=?",(r,model)).fetchone():
    ranks[model][r]={"SHA":None,"exact_held_entries":[],"absent_projection":True};continue
   Pool,ph=p('stage643_current_recorded_pool','rank_table=? AND model=?',(r,model))
   ranks[model][r]={'SHA':ph,'exact_held_entries':[v for v in Pool['recorded_competitors'] if v[1] in (ref,ref.replace('\t',r'\t'),w.lower())]}
 owner=[]
 if w=='containern':
  assert len(prior)==1 and prior[0]['role']['classification']=='hold_exact_original_source_limit'
  old=prior[0]['role']['model'];assert old==M+'ten:de:prefix:together:con'
  assert a0['word']=='Container' and 'Güterfernverkehr' in a0['gloss']
  assert any('Container' in e for e in a['etymology'])
  for x, in c.execute('select payload from stage643_owner_postroot_batch_model_split_history where legacy_model=? order by revision',(old,)):
   evt=json.loads(x)
   if ak in evt['exact_owner_rows'] and evt['exact_owner_rows'][ak]['new_model']==m:
    assert evt['authority']=='user_direct_correction';owner.append(dict(SHA=H(x),revision=evt['revision'],case=evt['exact_owner_rows'][ak]))
  assert len(owner)==1
 else:
  assert not prior
  assert not c.execute("select 1 from model where id like 'stage643:model:scrib:de:%:nieder%' or id like 'stage643:model:scrib:de:%:mit%'").fetchall()
  assert not c.execute("select 1 from membership where language='de' and json_extract(payload,'$.word') in ('niederschreiben','mitschreiben')").fetchall()

 rr=dict(reference=ref,census=ci,census_SHA=zh,source_readings=[s['source']],source_glosses=[s['glosses']],source_compounding=a['etymology'],new_full_formation_slots=[j] if ready else [],unmodified_slots=sorted(set(range(len(z['slots'])))-({j} if ready else set())),decision=why,proposed_model=m if ready else None,model_SHA=mh if ready else None,anchor_contrast_model=m if w=='Teleobjektiv' else None,existing_model_anchor={'scope':ak,'sense':a0['sense'],'name':a0['word'],'gloss':a0['gloss'],'first':a0['documented_first_component'],'SHA':ah},source_links=links,prior_roles=z['all_prior_source_roles'],prior_payloads=prior,prior_overlay_match_count=0,donor_owner_event=owner,rank_records_preserved=ranks,whole_frozen_article_formative_supported=ready and len(z['slots'])==1,whole_typed_head_all_editions=False,canonically_admitted=False)
 (out if ready else held)[w+'_'+str(j)]=rr
print(json.dumps(dict(schema='interal-d311-de-container-and-scrib-registry-gates/1',parent_logical_SHA=D,native_receipt_SHA=sha(native),native_archive_SHA=S,documentary_routes_total=len(out),cases=out,comparison_drafts=held,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
