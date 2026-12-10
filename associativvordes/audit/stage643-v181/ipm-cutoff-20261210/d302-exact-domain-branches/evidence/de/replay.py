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
 ('überregional','adj',247254,0,'reg:de:latin-pivot:regio',12928,True,'Independent morphologist Elke Hentschel 2020, printed p.139, §3.1 explicitly gives regional → überregional as local/prenomial prefix über-. Exact frozen not limited to one region, not over+Region in a different formation. Resolves earlier missing direct word-formation evidence, not original date/coinage; admitted exact regional anchor 12928.', ['https://content.fimsschools.com/academy.fims.org.pk/Basiswissen%20deutsche%20Wortbildung.pdf#page=140','https://www.elke-hentschel.ch/publis.html','https://www.duden.de/rechtschreibung/ueberregional']),
 ('Halbpension','noun',120750,0,'pend:de:latin-pivot:pensio',8825,True,'Explicit word-formation example Halb + Pension by Deutscher Volkshochschul-Verband. Exact provider definition breakfast plus one main meal. Duden Pension(3) accommodation/board is the component and the direct semantic source of Pension(2) admitted hotel anchor. Hence exact pensio carrier, not retirement pension or a new formative at the root.', ['https://www.grundbildung.de/downloads/berufe/lesen-schreiben-loesungen-hotel-und-gaststaettengewerbe-rc-level4.pdf#page=31','https://www.ziegleder.com/deutsch/kontakt/agb/','https://www.duden.de/rechtschreibung/Pension']),
 ('Datensicherung','noun',58912,1,'da:de:latin-pivot:data',3419,False,'Exact positive BSI usage means a completed backup dataset (can be restored), distinct from slot 0 backup procedure already scoped and the frozen slot 1 physical media assertion not supported by this evidence. Only a bounded subreading positive, do not release full slot or apply frequency.', ['https://www.bsi.bund.de/SharedDocs/Downloads/DE/BSI/Grundschutz/IT-GS-Kompendium_Einzel_PDFs_2023/03_CON_Konzepte_und_Vorgehensweisen/CON_3_Datensicherungskonzept_Edition_2023.pdf?__blob=publicationFile&v=3#page=1','https://www.duden.de/rechtschreibung/Sicherungskopie'])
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
 if w=='Datensicherung':
  assert any(c.execute('select 1 from '+t+' where census_id=? and source_slot=0',(ci,)).fetchone() for t in ls)

 rr=dict(reference=ref,census=ci,census_SHA=zh,source_readings=[s['source']],source_glosses=[s['glosses']],source_compounding=a['etymology'],new_full_formation_slots=[j] if ready else [],unmodified_slots=sorted(set(range(len(z['slots'])))-({j} if ready else set())),decision=why,proposed_model=m if ready or w=='Datensicherung' else None,model_SHA=mh if ready or w=='Datensicherung' else None,anchor_contrast_model=m if w=='Teleobjektiv' else None,existing_model_anchor={'scope':ak,'sense':a0['sense'],'name':a0['word'],'gloss':a0['gloss'],'first':a0['documented_first_component'],'SHA':ah},source_links=links,prior_roles=z['all_prior_source_roles'],prior_payloads=prior,prior_overlay_match_count=0,rank_records_preserved=ranks,whole_frozen_article_formative_supported=ready and len(z['slots'])==1,whole_typed_head_all_editions=False,canonically_admitted=False)
 (out if ready else held)[w]=rr
print(json.dumps(dict(schema='interal-d299-de-regio-pensio-and-bounded-backup/1',db_SHA=D,native_receipt_SHA=sha(native),native_archive_SHA=S,documentary_routes_total=len(out),cases=out,comparison_drafts=held,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
