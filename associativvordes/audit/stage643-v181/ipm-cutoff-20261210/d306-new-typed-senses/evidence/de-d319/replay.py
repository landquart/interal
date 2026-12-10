import sqlite3,json,hashlib,sys
from pathlib import Path
src,native=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
D='6621ae3ec2682e95f6ad6219018ffc341404578179a3beb542c80f0e1fb75a68'  # logically pinned by the parent compiler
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
 ('kontextfrei','adj',110425,0,'tex:de:prefix:together:con',12002,True,'Exact ordinary without context: original 2018 publisher excerpt on pedagogical interpretation explicitly pairs kontextfrei with not considering context while analyzing an utterance, outside formal grammars/languages. Native Kontext+frei; exact Kontext 12002 already accepted. Formal [1–3] keep their separate earlier evidence.', ['https://api.pageplace.de/preview/DT0400.9783847412465_A37729450/preview-9783847412465_A37729450.pdf#page=24','https://www.duden.de/rechtschreibung/Kontext']),
 ('Grazie','noun',381622,2,'grat:de:latin-pivot:gratia','s642:membership:bbbdf80aefb6cc681991a8b3733c1e621811e9a5bbddf12ebbb7345e6a8f63e4',True,'Exact jocular young woman reading; DWB explicitly tracks historical transfer of mythological Graces to actual girls and provides independent historical attestations; original SZ modern literal people in plural and Cambridge exact definition. Retains same mythological gratia source already separately overlaid, not independent Italian greeting or abstract movement noun.', ['https://woerterbuchnetz.de/?lemma=Grazie&sigle=DWB','https://www.sueddeutsche.de/muenchen/starnberg/mitten-in-utting-aristophanes-und-die-drei-grazien-1.2552939','https://dictionary.cambridge.org/dictionary/german-english/grazie','https://www.duden.de/rechtschreibung/Grazie_Goettin']),
 ('Beißreflex','noun',408413,0,'flex:de:latin-pivot:reflexus',4293,True,'Exact infant stimulated rhythmic jaw movement during suckling independently confirmed by neonatal university clinic and bibliography cited by V27. Duden physiological Reflex < French réflexe < Latin reflexus; native Beiß+Reflex (explicit specialist class). Owner split reflexus scope 4293 is the optics reading used solely as first-formative anchor, not physiological sense itself. Prior V27 bare re active comparison retained without migration; fish swallowing and figurative opinions untouched.', ['https://www.uniklinikumgraz.at/kinderklinik/neonatologie','https://www.pschyrembel.de/Bei%C3%9Freflex/T00W4','https://www.duden.de/rechtschreibung/Reflex'])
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
 mdl,mh=p('model','id=?',(m,)); ak=(aid if isinstance(aid,str) else f'et11:membership:{aid}');a0,ah=p('membership','id=?',(ak,))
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
 prior_slots={'Grazie':(0,1),'kontextfrei':(1,2,3),'Beißreflex':()}[w]
 for k in prior_slots:
  assert any(c.execute('select 1 from '+t+' where census_id=? and source_slot=?',(ci,k)).fetchone() for t in ls)
 if w=='Beißreflex':
  old=prior[0]['role']['model'];assert old==M+'flex:de:prefix:back:re'
  evt,eh=p('stage643_owner_postroot_batch_model_split_history','legacy_model=? AND revision=?',(old,149))
  assert evt['authority']=='user_direct_correction' and evt['exact_owner_rows'][ak]['new_model']==m
  owner.append(dict(SHA=eh,revision=149,case=evt['exact_owner_rows'][ak]))

 rr=dict(reference=ref,census=ci,census_SHA=zh,source_readings=[s['source']],source_glosses=[s['glosses']],source_compounding=a['etymology'],new_full_formation_slots=[j] if ready else [],unmodified_slots=sorted(set(range(len(z['slots'])))-({j} if ready else set())),decision=why,proposed_model=m if ready else None,model_SHA=mh if ready else None,anchor_contrast_model=m if w=='Teleobjektiv' else None,existing_model_anchor={'scope':ak,'sense':a0['sense'],'name':a0['word'],'gloss':a0['gloss'],'first':a0['documented_first_component'],'SHA':ah},source_links=links,prior_roles=z['all_prior_source_roles'],prior_payloads=prior,prior_overlay_match_count=0,donor_owner_event=owner,rank_records_preserved=ranks,whole_frozen_article_formative_supported=ready and len(z['slots'])==1,whole_typed_head_all_editions=False,canonically_admitted=False)
 (out if ready else held)[w+'_'+str(j)]=rr
print(json.dumps(dict(schema='interal-d304-de-context-grace-and-infant-reflex/1',parent_logical_SHA=D,native_receipt_SHA=sha(native),native_archive_SHA=S,documentary_routes_total=len(out),cases=out,comparison_drafts=held,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
