import sqlite3,json,hashlib,sys
from pathlib import Path
src,native=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
D='d86e57ff58c04ad42a6af668d75b2963fd91111c12094c277ddb8b61d3971847'  # logically pinned by the parent compiler
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,w,args):
 x,=c.execute('select payload from '+t+' where '+w,args).fetchone()
 return json.loads(x),H(x)
S='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
T='stage643_v181_reconciled_census';M='stage643:model:'
duden='https://www.duden.de/rechtschreibung/'
raw=json.loads(native.read_bytes()); assert raw['source_SHA']==S
R=('stage643_model_rank','stage643_working_rank')
refs=[('Nonkonformist', 'noun', 1049302, 1, 'form:de:prefix:agreement:con', 's642:membership:a0a162a7b1eb1a0216b5384ea1d083bba18240af492a23f76226e0edec930030', True, 'Duden derives the exact ecclesiastical German sense from English nonconformist. Pfeifer traces the exact pair Anglican conformist / dissenting nonconformist to ecclesiastical to conform, from Old French conformer or directly Latin conformare; either route retains the already-documented con-form structure. Historical German source research independently documents both opposed names and early Nonkonformist. The active matched ecclesiastical Konformist anchor already uses con-, not -ist or generic Konformist. Do not claim that German Nonkonformist was directly formed from the German noun, or copy the already documented ordinary social slot 0; no ranks or admission affected.', ['https://www.duden.de/rechtschreibung/Nonkonformist', 'https://www.duden.de/rechtschreibung/Konformist', 'https://www.dwds.de/wb/etymwb/Konformismus', 'https://lautwandel.de/lemma/konformismus/pfeifer_etym?hop=1', 'https://ids-pub.bsz-bw.de/frontdoor/deliver/index/docId/10428/file/Zindler_Anglizismen_in_der_deutschen_Presse_nach__1945.pdf#page=50', 'https://www.diva-portal.org/smash/get/diva2%3A163826/FULLTEXT01.pdf#page=169'])]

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
 mdl,mh=p('model','id=?',(m,)); ak=aid;a0,ah=p('membership','id=?',(ak,))
 assert a0['documented_model']==m and c.execute('select model_id from binding where membership_id=?',(ak,)).fetchone()==(m,)
 prior=[]
 for q in z['all_prior_source_roles']:
  qq,qh=p(q['table'],'model=? AND reference=? AND reading=?',(q['model'],ref,q['key']))
  assert qh==q['sha256'] and q['scope_only'] and ('hold' not in q['classification'] or w in ('juxtarenal',))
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
 assert len(prior)==1
 q=prior[0]['payload']
 p0=a0['source']['published_binding']
 assert q['underlying_source']['status']=='exact_documentary_model_role_only'
 assert 'slot 1' in q['underlying_source']['source_role_summary']
 assert p0['source_reading']=='Mitglied der anglikanischen Staatskirche'
 assert p0['source_locus'][4]==1 and a0['documented_first_component']=='con-'
 assert z['slots'][0]['status']=='documented_formation_admission_separate'
 assert z['slots'][0]['model']==m and j==1 and a['etymology']==[]

 rr=dict(reference=ref,census=ci,census_SHA=zh,source_readings=[s['source']],source_glosses=[s['glosses']],source_compounding=a['etymology'],new_full_formation_slots=[j] if ready else [],unmodified_slots=sorted(set(range(len(z['slots'])))-({j} if ready else set())),decision=why,proposed_model=m if ready else None,model_SHA=mh if ready else None,anchor_contrast_model=m if w=='Teleobjektiv' else None,existing_model_anchor={'scope':ak,'sense':a0['sense'],'name':a0['word'],'gloss':a0['gloss'],'first':a0['documented_first_component'],'SHA':ah},source_links=links,prior_roles=z['all_prior_source_roles'],prior_payloads=prior,prior_overlay_match_count=0,donor_owner_event=owner,rank_records_preserved=ranks,whole_frozen_article_formative_supported=ready and len(z['slots'])==1,whole_typed_head_all_editions=False,canonically_admitted=False)
 (out if ready else held)[w+'_'+str(j)]=rr
print(json.dumps(dict(schema='interal-d314-de-nonkonformist-ecclesiastical-con/1',parent_logical_SHA=D,native_receipt_SHA=sha(native),native_archive_SHA=S,documentary_routes_total=len(out),cases=out,comparison_drafts=held,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
