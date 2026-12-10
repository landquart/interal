import sqlite3,json,hashlib,sys
from pathlib import Path
src,native=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
D='1ca444d00cba94ec2c597212cb899422feac5a2f811f0a10d55ec5ef85bc7dbd'  # logically pinned by the parent compiler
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
 ('übernatürlich','adj',468716,1,'nasc:de:latin-pivot:natura',7934,True,'Exact beyond normal degree, not supernatural/unexplainable. Duden separately defines second measure reading with explicit natürlich sense, and frozen etymology explicitly über + natürlich. Existing natürlich7934 retains natura. V96 supernatural [0] remains separately authorized; no assumption of first independent coinage.', ['https://www.duden.de/rechtschreibung/uebernatuerlich','https://www.duden.de/rechtschreibung/natuerlich_folgerichtig_zwanglos_echt']),
 ('kontextsensitiv','adj',110454,0,'tex:de:prefix:together:con',12002,True,'Exact ordinary adjective sensitive to contextual input, not a grammar class. V109 already captures linguistic subreading. Original Bergmann linguistic/social interaction analysis, original Maxl applied factual/situational-person-context definition, and Hamburg research operationalizing context sensitivity independently cover the same ordinary Kontext+sensitive construction across the broader frozen scope. Keep formal slots [1,2], and do not silently fix erroneous [3].', ['https://www.uni-bielefeld.de/fakultaeten/soziologie/fakultaet/personen/emeriti/bergmann/publikationen/pdf/Bergmann_1981_Ethnomethodologische_Konversationsanalyse.pdf#page=22','https://d-nb.info/1020402024/34#page=67','https://www.math.uni-hamburg.de/home/loewe/pdf/mueller-hill.eva.pdf#page=101','https://www.duden.de/rechtschreibung/Kontext']),
 ('Präteritumperfekt','noun',427742,1,'fac:de:prefix:completion:per',1217,False,'Duden meaning 2 explicitly authorizes narrower instance of a verb form in that tense, structurally the same Perfekt carrier as the tense; IDS confirms the distinction between tense and individual forms. Frozen raw slot broadly says Verb, which cannot be reinterpreted as a lexeme or every verb without split/correction and prior [0] cannot authorize that change. Record bounded documentary positive for actual Verbform only, not a full raw scope.', ['https://www.duden.de/rechtschreibung/Praeteritumperfekt','https://grammis.ids-mannheim.de/kontrastive-grammatik/4181'])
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
 assert prior and all(q['role']['model']==m for q in prior)
 if w=='übernatürlich':
  assert z['slots'][0]['status']=='documented_formation_admission_separate'
  assert a['etymology']==['Zusammensetzung von über und natürlich']
 elif w=='kontextsensitiv':
  assert len(prior)==3 and prior[0]['role']['classification']=='fresh_bounded_ordinary_linguistic_subreading'
  for k in (1,2):
   assert any(c.execute('select 1 from '+t+' where census_id=? and source_slot=?',(ci,k)).fetchone() for t in ls)
 else:
  assert any(c.execute('select 1 from '+t+' where census_id=? and source_slot=0',(ci,)).fetchone() for t in ls)
  assert s['glosses'][0].startswith('Verb, das')

 rr=dict(reference=ref,census=ci,census_SHA=zh,source_readings=[s['source']],source_glosses=[s['glosses']],source_compounding=a['etymology'],new_full_formation_slots=[j] if ready else [],unmodified_slots=sorted(set(range(len(z['slots'])))-({j} if ready else set())),decision=why,proposed_model=m if ready else None,model_SHA=mh if ready else None,anchor_contrast_model=m if w=='Teleobjektiv' else None,existing_model_anchor={'scope':ak,'sense':a0['sense'],'name':a0['word'],'gloss':a0['gloss'],'first':a0['documented_first_component'],'SHA':ah},source_links=links,prior_roles=z['all_prior_source_roles'],prior_payloads=prior,prior_overlay_match_count=0,donor_owner_event=owner,rank_records_preserved=ranks,whole_frozen_article_formative_supported=ready and len(z['slots'])==1,whole_typed_head_all_editions=False,canonically_admitted=False)
 (out if ready else held)[w+'_'+str(j)]=rr
print(json.dumps(dict(schema='interal-d306-de-measure-context-and-bounded-preterite-perfect/1',parent_logical_SHA=D,native_receipt_SHA=sha(native),native_archive_SHA=S,documentary_routes_total=len(out),cases=out,comparison_drafts=held,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
