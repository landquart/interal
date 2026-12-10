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
 ('containerweise','adj',512568,0,'ten:de:english-pivot:container',11770,False,'Novel primary judgment 11 K 990/05 F proves inflected non-freight attributive containerweisen Signierung; its Court explanation explicitly refers to grouping several documents into a single electronic container, not general large quantity. Published morphology study classifies the exact form as adverbial -weise derivation. Neither that evidence nor physical-container delivery proves the broad frozen adjective in großer Menge. Retain V87 narrow freight positive and generic semantic hold; no alias, typo or broad-model promotion.', ['https://recht.nulegal.eu/rechtsprechung/fg-muenster/2006-03-23/11-k-990-05-f','https://publikacio.uni-eszterhazy.hu/4787/1/germ_8.pdf#page=108','https://data.netzausbau.de/Vorhaben/3/PF/C2/V3C2_Antrag_auf_Planfeststellungsbeschluss.pdf#page=97']),
 ('Tensid','noun',470330,0,'tend:de:latin-pivot:tensio',11862,False,'First-author 1960 proposal isolated, E. Götte, Fette Seifen Anstrichm. 62(9):789–790, exact DOI 10.1002/lipi.19600620901. Original author abstract explains motivating boundary orientation forces and paired coinage Sapid, but does not state Latin tensio or tensus directly. Independent ETH named tensio vs Altmeyer tensus and frozen alternative; neither proves exclusive onomasiological route. Keep V31 genuine conditional candidate and explicit evidence request for pp.789–790 full text, not an automatic closure.', ['https://doi.org/10.1002/lipi.19600620901','https://www.researchgate.net/publication/247992948_Vorschlage_zur_Terminologie_der_grenzflachenaktiven_amphiphilen_Verbindungen','https://www.research-collection.ethz.ch/server/api/core/bitstreams/c83ee936-b8e1-4233-bd83-d9924fa4f4bd/content#page=20','https://www.altmeyers.org/de/dermatologie/tenside-16190'])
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
  assert qh==q['sha256'] and q['scope_only'] and ('hold' not in q['classification'] or w=='containerweise')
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
 if w=='containerweise':
  assert len(prior)==2 and {q['role']['classification'] for q in prior}=={'documented_exact_original_document_use','hold_exact_original_source_limit'}
 else:
  assert len(prior)==1 and prior[0]['role']['classification']=='tensus_or_tensio_conflict_keep_real_frequency_candidate'

 rr=dict(reference=ref,census=ci,census_SHA=zh,source_readings=[s['source']],source_glosses=[s['glosses']],source_compounding=a['etymology'],new_full_formation_slots=[j] if ready else [],unmodified_slots=sorted(set(range(len(z['slots'])))-({j} if ready else set())),decision=why,proposed_model=m if ready else None,model_SHA=mh if ready else None,anchor_contrast_model=m if w=='Teleobjektiv' else None,existing_model_anchor={'scope':ak,'sense':a0['sense'],'name':a0['word'],'gloss':a0['gloss'],'first':a0['documented_first_component'],'SHA':ah},source_links=links,prior_roles=z['all_prior_source_roles'],prior_payloads=prior,prior_overlay_match_count=0,donor_owner_event=owner,rank_records_preserved=ranks,whole_frozen_article_formative_supported=ready and len(z['slots'])==1,whole_typed_head_all_editions=False,canonically_admitted=False)
 (out if ready else held)[w+'_'+str(j)]=rr
print(json.dumps(dict(schema='interal-d311-de-bulk-and-tensid-original-source-gates/1',parent_logical_SHA=D,native_receipt_SHA=sha(native),native_archive_SHA=S,documentary_routes_total=len(out),cases=out,comparison_drafts=held,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
