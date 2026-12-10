import sqlite3,json,hashlib,sys
from pathlib import Path
src,native=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
D='b413d17cbb9e9997aa4aad2602365d975658d16a3386b8ee87f4bc0b9d5238a7'  # logically pinned by the parent compiler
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
 ('Beißreflex','noun',408413,2,'flex:de:latin-pivot:reflexus',4293,True,'Exact public-discourse figurative reflexive rejection as pejorative: primary Deutschlandfunk column applies word to anticipatory rejection of persons and arguments, Der Standard explicit stimulus/reaction automatism and unreflective opposition. Duden independent Reflex meaning is figuratively automatic response, via français réflexe < Lat reflexus; semantic metaphor transfer retains native Beiß+Reflex. Human infant [0] already scoped separately, fish swallowing [1] untouched. V27 bare re comparator remains unchanged.', ['https://www.deutschlandfunkkultur.de/linke-initiative-aufstehen-die-beissreflexe-der-schnell-100.html','https://www.derstandard.at/story/3000000335596/ob-im-austropop-oder-beim-bundeskanzler-wir-sind-suechtig-nach-erregung','https://www.duden.de/rechtschreibung/Reflex']),
 ('liefern','verb',77871,0,'liber:de:latin-pivot:libero',6018,False,'Exact goods delivery is historically established by Duden, DRW witness transport from Lübeck to Frankfurt, and University Graz historical lexicography. Recipient modern liefern reflects the altered liber→livr→lever→lief family root; it is not shown undeformed by shared etymology. V33 and family-admissibility hold remain. Not a new positive model or automatic exclusion.', ['https://drw.hadw-bw.de/drw-cgi/zeige?index=lemmata&term=liefern','https://wortschaetze.uni-graz.at/de/wortschaetze/wortschaetze-nach-themen/belegdatenbank-recht/g/geliefert/','https://www.duden.de/rechtschreibung/liefern']),
 ('liefern','verb',77871,2,'liber:de:latin-pivot:libero',6018,False,'Duden corroborates providing information/evidence, not independent research as an obligatory lexical entailment. Scope positive only as provision/delivery of information, frozen researching requirement remains unattested in cited same head. Even if later published fuller examples are found, LIBER nondeformation remains unresolved. Prior rejected scope untouched.', ['https://www.duden.de/rechtschreibung/liefern']),
 ('liefern','verb',77871,3,'liber:de:latin-pivot:libero',6018,False,'Duden supports productive function-verb constructions, e.g. giving a performance, but not every construction or the exact audience-reference generalization of the frozen slot. Historical head is documented without demonstrating current root nondeformation. Preserve separate V103 objectless and fight holds.', ['https://www.duden.de/rechtschreibung/liefern','https://fwb-online.de/lemma/liefern.s.3v'])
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
  assert qh==q['sha256'] and q['scope_only'] and ('hold' not in q['classification'] or w=='liefern')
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
 if w=='Beißreflex':
  old=prior[0]['role']['model'];assert old==M+'flex:de:prefix:back:re'
  evt,eh=p('stage643_owner_postroot_batch_model_split_history','legacy_model=? AND revision=?',(old,149))
  assert evt['authority']=='user_direct_correction' and evt['exact_owner_rows'][ak]['new_model']==m
  owner.append(dict(SHA=eh,revision=149,case=evt['exact_owner_rows'][ak]))
  assert c.execute("select 1 from stage643_v306_national_formation_scope_overlay where census_id=? and source_slot=0",(ci,)).fetchone()
 else:
  assert {k for k,x in enumerate(z['slots']) if x['status']=='prior_exact_scope_hold'}=={1,4,5}

 rr=dict(reference=ref,census=ci,census_SHA=zh,source_readings=[s['source']],source_glosses=[s['glosses']],source_compounding=a['etymology'],new_full_formation_slots=[j] if ready else [],unmodified_slots=sorted(set(range(len(z['slots'])))-({j} if ready else set())),decision=why,proposed_model=m if ready else None,model_SHA=mh if ready else None,anchor_contrast_model=m if w=='Teleobjektiv' else None,existing_model_anchor={'scope':ak,'sense':a0['sense'],'name':a0['word'],'gloss':a0['gloss'],'first':a0['documented_first_component'],'SHA':ah},source_links=links,prior_roles=z['all_prior_source_roles'],prior_payloads=prior,prior_overlay_match_count=0,donor_owner_event=owner,rank_records_preserved=ranks,whole_frozen_article_formative_supported=ready and len(z['slots'])==1,whole_typed_head_all_editions=False,canonically_admitted=False)
 (out if ready else held)[w+'_'+str(j)]=rr
ici='04a1b2103e16d9755b30fd7d68996c32ea2ddf2811212a268b3c5b804c5a2192'
x,xh=p('stage643_v286_national_formation_scope_overlay','census_id=? and source_slot=0',(ici,))
assert x['proof']['reference']=='importorientiert\tadj'
imports=dict(census=ici,overlay_SHA=xh,source_slot=0,status='already_resolved_not_counted')
print(json.dumps(dict(schema='interal-d308-de-figurative-reflex-and-liefer-holds/1',parent_logical_SHA=D,native_receipt_SHA=sha(native),native_archive_SHA=S,documentary_routes_total=len(out),existing_importorientiert_check=imports,cases=out,comparison_drafts=held,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
