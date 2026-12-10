import sqlite3,json,hashlib,sys
from pathlib import Path
src,native=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
D='4ec3a7dcf8f99ffc2a9ee29aab5bee7781233109460070b2f041411d29990cc8'  # logically pinned by the parent compiler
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
 ('unattraktiv','adj',456057,0,'trah:de:latin-pivot:attractivus',12164,True,'Primary 2001 metalexicographic article records exact unattraktiv as German adjectival un- negation; independent Duden anchors the exact attractive adjective borrowed via French attractif to attractivus. This retains -iv rather than old bare ad comparison. Previous V35 remains evidence and historical rank only.', ['https://tidsskrift.dk/her/article/download/21460/18912/48846#page=6','https://www.duden.de/rechtschreibung/unattraktiv','https://www.duden.de/rechtschreibung/attraktiv']),
 ('präjudiziell','adj',5610,1,'judic:de:prefix:before:prae',5681,True,'Broader consequential-for-a-later-decision, Duden meaning 2, backed independently by Kinne IDS historical precise definition including the 1870 lexical witness; its rightward expansion is not simply being a legal precedent. Same lexeme and direct French préjudiciel < late Latin praeiudicialis, no extension to another homonym. Preserve previously scoped legal [0].', ['https://www.duden.de/rechtschreibung/praejudiziell','https://ids-pub.bsz-bw.de/frontdoor/deliver/index/docId/4674/file/SDS_18_2000_II._bis_II.6.pdf#page=86']),
 ('Reportage','noun',142561,0,'port:de:english-pivot:reporter',9263,True,'Exact German reportage journalistic text/field report borrowed from French per Duden. Académie française identifies its base as reporter II the journalist noun, NOT reporter I the verb. TLFi independently specifies formal noun reporter II stem plus -age and probable semantic translation of English reporting for earlier meaning 1; semantic calquing does not replace the documented formal carrier with the French verb or German Report. Current Reporter is exact English-origin noun carrier with first agentive event; preserve separate bare Report model.', ['https://www.duden.de/rechtschreibung/Reportage','https://www.duden.de/rechtschreibung/Reporter','https://www.dictionnaire-academie.fr/article/A9R1904','https://www.cnrtl.fr/etymologie/reportage']),
 ('eruptiv','adj',67582,0,'rup:de:prefix:out:ex',10078,False,'Exact geo sense, but published DWB explicitly gives French éruptif or English eruptive or native Eruption formation; first post-root adjective versus action formative not established. Duden semantic definition through Eruption does not select donor. No forced native Eruption route or bare ex. Untouched scope [1] and existing V12 exact locator preserved.', ['https://www.duden.de/rechtschreibung/eruptiv','https://lautwandel.de/lemma/eruptiv/pfeifer_etym?formid=PF_eruptiv'])
]

ls=[t for t, in c.execute("select name from sqlite_master where type='table' and name like '%formation_scope_overlay' order by name")]
out={};held={}
for w,pos,line,j,mid,aid,ready,why,links in refs:
 ref=w+'\t'+pos;m=M+mid;a=raw['articles'][str(line)]
 assert a['word']==w and a['pos']==pos
 z0,=[t for t in a['targets'] if t['reference']==ref and t['census_source_slot']==j]; ci=z0['census']
 z,zh=p(T,'id=?',(ci,));s=z['slots'][j]
 assert z['reference']==ref and z['language']=='de' and z['whole_typed_model'] is None
 assert s['source']==z0['source_key']==[S,line,j,a['source_sha256'],None] and s['glosses']==z0['raw_glosses'] and s['status']=='undecided' and not s['holds']
 assert not any(c.execute('select 1 from '+t+' where census_id=? and source_slot=?',(ci,j)).fetchone() for t in ls)
 assert not c.execute("select 1 from membership where language='de' and json_extract(payload,'$.word')=?",(w,)).fetchall()
 mdl,mh=p('model','id=?',(m,)); ak=f'et11:membership:{aid}';a0,ah=p('membership','id=?',(ak,))
 assert a0['documented_model']==m and c.execute('select model_id from binding where membership_id=?',(ak,)).fetchone()==(m,)
 prior=[]
 for q in z['all_prior_source_roles']:
  qq,qh=p(q['table'],'model=? AND reference=? AND reading=?',(q['model'],ref,q['key']))
  assert qh==q['sha256'] and q['scope_only'] and ('hold' not in q['classification'] or (w=='intervallisch' and q['table']=='stage643_v33_exact_national_native_scoped_population'))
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
 if w=='präjudiziell':
  assert any(c.execute('select 1 from '+t+' where census_id=? and source_slot=0',(ci,)).fetchone() for t in ls)
  assert len(prior)==1 and prior[0]['role']['model']==m
 elif w=='unattraktiv':
  assert len(prior)==1 and prior[0]['role']['model']==M+'trah:de:prefix:direction:ad'
  assert not c.execute('select 1 from model where id=?',(prior[0]['role']['model'],)).fetchall()
  for x, in c.execute('select payload from stage643_owner_postroot_batch_model_split_history where legacy_model=? order by revision',(prior[0]['role']['model'],)):
   evt=json.loads(x)
   if ak in evt['exact_owner_rows'] and evt['exact_owner_rows'][ak]['new_model']==m:
    assert evt['authority']=='user_direct_correction';owner.append(dict(SHA=H(x),revision=evt['revision'],case=evt['exact_owner_rows'][ak]))
  assert len(owner)==1
 elif w=='Reportage':
  assert not prior
  assert p('membership','id=?',('et11:membership:9256',))[0]['documented_model']==M+'port:de:prefix:back:re'
 elif w=='eruptiv':
  assert len(prior)==1 and prior[0]['role']['model']==m

 rr=dict(reference=ref,census=ci,census_SHA=zh,source_readings=[s['source']],source_glosses=[s['glosses']],source_compounding=a['etymology'],new_full_formation_slots=[j] if ready else [],unmodified_slots=sorted(set(range(len(z['slots'])))-({j} if ready else set())),decision=why,proposed_model=m if ready else None,model_SHA=mh if ready else None,anchor_contrast_model=m if w=='Teleobjektiv' else None,existing_model_anchor={'scope':ak,'sense':a0['sense'],'name':a0['word'],'gloss':a0['gloss'],'first':a0['documented_first_component'],'SHA':ah},source_links=links,prior_roles=z['all_prior_source_roles'],prior_payloads=prior,prior_overlay_match_count=0,donor_owner_event=owner,rank_records_preserved=ranks,whole_frozen_article_formative_supported=ready and len(z['slots'])==1,whole_typed_head_all_editions=False,canonically_admitted=False)
 (out if ready else held)[w]=rr
print(json.dumps(dict(schema='interal-d302-de-attractivus-prae-reporter-and-eruptive-conflict/1',parent_logical_SHA=D,native_receipt_SHA=sha(native),native_archive_SHA=S,documentary_routes_total=len(out),cases=out,comparison_drafts=held,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
