import sqlite3,json,hashlib,sys
from pathlib import Path
src,native=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
D='c2e44dbbea73dbcc23229a01e405f0c6c94a697dd25f14bd8f01ae939d315b7e'  # logically pinned by the parent compiler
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
 ('sensibilisieren','verb',72561,1,'sent:de:latin-pivot:sensibilis',842,True,'Exact medical immunological sensitivity sense (word meaning only): Duden directly defines this distinct sense in the same verbal entry. Published biological dictionary explicitly confirms inflected verb usage, and the frozen same head states von sensibel. If French influence, Académie traces sensibiliser through sensible, so the first sensibilis carrier remains. Separate from general awareness [0] and photography.', ['https://www.duden.de/rechtschreibung/sensibilisieren','https://www.spektrum.de/lexikon/biologie/sensibilisierung/61046','https://www.dictionnaire-academie.fr/article/A9S1229']),
 ('elektronegativ','adj',567661,0,'neg:de:latin-pivot:negativus',8071,False,'Exact modern chemical attraction of bonding electrons is positively attested in chemistry. Historical electropositive/electronegative contrast refers to polarity, while the modern relative concept is not equivalent to a negative charge, as Pauling originally distinguished. Existing NEG/negativus has evaluative/denial and scalar negative extensions but no matching approved electrical predecessor for this slot. Preserve V84 scope and real comparison; no inference of exclusion or exact reassignment.', ['https://ac2praktikum.cup.uni-muenchen.de/PDFs/jander-blasius-lehrbuch-der-analytischen-und-prparativen-anorganischen-chemie-16-auflage_compress.pdf#page=60','https://www.clb.de/ck2011rx52_files/CLB07-01.pdf#page=29']),
 ('Treibhauseffekt','noun',6673,0,'fac:de:prefix:out:ex',1219,False,'Explicit thermal effect under German compound and Duden analogy, but official UBA distinguishes underlying greenhouse mechanism and modern actual temperature trend. Raw generalized slot requires an increase through emissions/accumulation, not all greenhouse effects; the natural one also maintains higher stable baseline. Document bounded formation only and leave raw semantic reconciliation open.', ['https://www.duden.de/rechtschreibung/Treibhauseffekt','https://www.umweltbundesamt.de/service/glossar/treibhauseffekt','https://www.umweltbundesamt.de/themen/klima-energie/klimawandel/klima-treibhauseffekt']),
 ('Treibhauseffekt','noun',6673,1,'fac:de:prefix:out:ex',1219,False,'Official sources attest human-enhanced greenhouse effect but explicitly distinguish it from resulting human-caused global warming. The frozen gloss directly equates those, so no whole-slot proof or semantic rewrite. Same compound positive only for bounded anthropogenic greenhouse mechanism.', ['https://www.umweltbundesamt.de/service/uba-fragen/wie-funktioniert-der-treibhauseffekt','https://www.bundestag.de/resource/blob/531134/b36cc962e088087756aa96782032f62e/wd-8-028-17-pdf-data.pdf#page=57'])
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
  assert qh==q['sha256'] and q['scope_only'] and ('hold' not in q['classification'] or w=='elektronegativ')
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
 if w=='sensibilisieren':
  assert a['etymology']==['von sensibel']
  assert any(c.execute('select 1 from '+t+' where census_id=? and source_slot=0',(ci,)).fetchone() for t in ls)
 elif w=='elektronegativ':
  assert len(prior)==1 and prior[0]['role']['classification']=='hold_exact_source_specialist_reading_not_active_predicate'

 rr=dict(reference=ref,census=ci,census_SHA=zh,source_readings=[s['source']],source_glosses=[s['glosses']],source_compounding=a['etymology'],new_full_formation_slots=[j] if ready else [],unmodified_slots=sorted(set(range(len(z['slots'])))-({j} if ready else set())),decision=why,proposed_model=m if ready else None,model_SHA=mh if ready else None,anchor_contrast_model=m if w=='Teleobjektiv' else None,existing_model_anchor={'scope':ak,'sense':a0['sense'],'name':a0['word'],'gloss':a0['gloss'],'first':a0['documented_first_component'],'SHA':ah},source_links=links,prior_roles=z['all_prior_source_roles'],prior_payloads=prior,prior_overlay_match_count=0,donor_owner_event=owner,rank_records_preserved=ranks,whole_frozen_article_formative_supported=ready and len(z['slots'])==1,whole_typed_head_all_editions=False,canonically_admitted=False)
 (out if ready else held)[w+'_'+str(j)]=rr
print(json.dumps(dict(schema='interal-d310-de-sensitive-and-native-climate-polarity-holds/1',parent_logical_SHA=D,native_receipt_SHA=sha(native),native_archive_SHA=S,documentary_routes_total=len(out),cases=out,comparison_drafts=held,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
