import sqlite3,json,hashlib,sys
from pathlib import Path
src,native=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
D='immutable_exact_row_hashes_and_parent_workflow'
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
 ('internetbasiert','adj',680333,0,'inter:de:native-compound:network',369,True,'Exact Internet+basiert, operating through/grounded in the Internet. Official federal published procedure uses exact adjective/adverbial form in that literal digital setting; admitted Internet is exact primary carrier, not generic inter prefix or another older Latin descendant.', ['https://www.bundesanzeiger.de/pub/publication/EUfWggccmYLOmamYKHG/content/EUfWggccmYLOmamYKHG/BAnz%2520AT%252031.08.2023%2520B3.pdf%3Finline#page=7','https://www.ostallgaeu.de/buerger-service/serviceportal/dienstleistung/kraftfahrzeug-beantragung-der-neuzulassung']),
 ('intervallisch','adj',247858,0,'inter:de:latin-pivot:intervallum',371,True,'Full frozen single musical pitch scope, structural Intervall+-isch and explicit musical uses in primary published analyses of pitch classes. Existing V67 documented exact positive typed formation intent and V33 earlier structural hold both preserved. Documentary morphology only, not a first coinage or a new ranked competitor.', ['https://www.duden.de/rechtschreibung/Intervall','https://slub.qucosa.de/api/qucosa%3A86403/attachment/ATT-0/#page=35','https://www.schott-music.com/de/lontano-no175056.html']),
 ('importieren','verb',74189,1,'port:de:prefix:direction:in',9254,True,'Exact digital sense only: importing external data into an application, directly used by Microsoft and Apple technical documentation. Same physical frozen head explicitly retains importare < in + portare; if digital usage follows English import, the same formative persists. Commercial slot 0 was separately overlaid before this result; it is not counted here.', ['https://www.duden.de/rechtschreibung/importieren','https://support.microsoft.com/de-de/excel/tutorial-import-data-into-excel-and-create-a-data-model','https://support.apple.com/de-de/guide/numbers-iphone/tan9f3c54bdc/ios']),
 ('linksalternativ','adj',248249,0,'alter:de:latin-pivot:alternus',1728,True,'Exact structural links plus alternative social/political usage. Duden documents the adjective in the social-reform sense and the French/Latin alternus donor; historian interview in taz applies exact adjective in the sense of a left-wing movement rethinking bourgeois social norms. No exclusive coinage, and not a numerical binary-choice reading.', ['https://www.duden.de/rechtschreibung/alternativ','https://taz.de/Historiker-ueber-Linksalternative/%215042137/']),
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
 if w=='importieren':
  assert 'importare' in a['etymology'][0] and len(prior)==1
  assert prior[0]['payload']['frozen_readings'][0]['slot']==0
  assert any(c.execute('select 1 from '+t+' where census_id=? and source_slot=0',(ci,)).fetchone() for t in ls)
 if w=='intervallisch':
  h,v=prior
  assert v['role']['table']=='stage643_v67_exact_next_and_intervallisch_cohorts'
  assert v['payload']['underlying_source']['accepted_prior_structural_hold_exact_scope']['source_proof_sha256']==h['role']['sha256']
  assert v['payload']['underlying_source']['exact_frozen_existing_gloss']['record']['raw_sha']==a['source_sha256']

 rr=dict(reference=ref,census=ci,census_SHA=zh,source_readings=[s['source']],source_glosses=[s['glosses']],source_compounding=a['etymology'],new_full_formation_slots=[j] if ready else [],unmodified_slots=sorted(set(range(len(z['slots'])))-({j} if ready else set())),decision=why,proposed_model=m if ready or w=='propositional' else None,model_SHA=mh if ready or w=='propositional' else None,anchor_contrast_model=m if w=='Teleobjektiv' else None,existing_model_anchor={'scope':ak,'sense':a0['sense'],'name':a0['word'],'gloss':a0['gloss'],'first':a0['documented_first_component'],'SHA':ah},source_links=links,prior_roles=z['all_prior_source_roles'],prior_payloads=prior,prior_overlay_match_count=0,rank_records_preserved=ranks,whole_frozen_article_formative_supported=ready and len(z['slots'])==1,whole_typed_head_all_editions=False,canonically_admitted=False)
 (out if ready else held)[w]=rr
print(json.dumps(dict(schema='interal-d299-de-inter-network-interval-port-and-alter/1',db_SHA=D,native_receipt_SHA=sha(native),native_archive_SHA=S,documentary_routes_total=len(out),cases=out,comparison_drafts=held,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
