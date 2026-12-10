import sqlite3,json,hashlib,sys
from pathlib import Path
src,native=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
D='a42cf321b01821388d8e82967529b27c6582cf6cde707ebffa16d48319435ab3'  # logically pinned by the parent compiler
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,w,args):
 x,=c.execute('select payload from '+t+' where '+w,args).fetchone()
 return json.loads(x),H(x)
S='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
T='stage643_v181_reconciled_census';M='stage643:model:'
duden='https://www.duden.de/rechtschreibung/'
raw=json.loads(native.read_bytes()); assert raw['source_SHA']==S
R=('stage643_model_rank','stage643_working_rank')
refs=[('eruptiv', 'adj', 67582, 0, 'rup:de:prefix:out:ex', 10078, False, 'German geological lexical usage is independently shown by Humboldt Kosmos V (1862 edition Eruptiv-Charakter) in addition to original DWB citations starting 1861. DWB2 leaves three possible immediate routes. Académie/TLFi distinguishes French éruptif built directly on Latin eruptus from French éruption borrowed from Latin eruptio. Thus the foreign adjective route and native Eruption route do not supply identical adjacent derived formations; lexical meaning and common ex-rump ancestry cannot settle it. Registered German model contains only the noun Eruption; no independent contracted -iv model is in the current inventory. Exact geological comparator remains active under its frozen historical scope with unchanged bounds.', ['https://lautwandel.de/lemma/eruptiv', 'https://www.dictionnaire-academie.fr/article/A9E2523', 'https://www.cnrtl.fr/definition/%C3%A9ruptif', 'https://www.dictionnaire-academie.fr/article/A9E2524', 'https://www.textgridrep.de/browse/4bnpn.0?lang=de']), ('eruptiv', 'adj', 67582, 1, 'rup:de:prefix:out:ex', 10078, False, 'Pfeifer records transferred hervorbrechend separately, but this sense cannot inherit the narrow old geological rank comparator. French adjective and native Eruption routes stay genuinely competing until primary exact donor or a documented historical recipient derivation is available. The branch threshold cannot be solved solely by finding a general German token from the same head.', ['https://lautwandel.de/lemma/eruptiv', 'https://www.dictionnaire-academie.fr/article/A9E2523', 'https://www.cnrtl.fr/definition/%C3%A9ruptif', 'https://www.dictionnaire-academie.fr/article/A9E2524', 'https://www.textgridrep.de/browse/4bnpn.0?lang=de'])]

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
 assert q['reading']=='geological' and q['other_readings_held']
 assert a0['word']=='Eruption'
 assert q['current_edge']==['external','eruptiv\tadj',34.8949640732187,34.8949640732187]
 assert all(q['current_edge'] in ranks[m][proj]['exact_held_entries'] for proj in R)
 assert not any('eruptiv' in i or 'iv'==i.rsplit(':',1)[-1] for i, in c.execute("select id from model where language='de' and family='et11:family:rup'"))
 ww={}
 for proj in R:
  zrank,zrh=p(proj,'model=?',(m,))
  assert zrank['documented_representative']=='et11:lexeme:10078' and zrank['strict_representative_within_documented_and_recorded_residual_pool'] is None
  ww[proj]={'rank_SHA':zrh,'status':zrank['current_recorded_pool_status'],'documented_representative':zrank['documented_representative']}

 rr=dict(reference=ref,census=ci,census_SHA=zh,source_readings=[s['source']],source_glosses=[s['glosses']],source_compounding=a['etymology'],new_full_formation_slots=[j] if ready else [],unmodified_slots=sorted(set(range(len(z['slots'])))-({j} if ready else set())),decision=why,proposed_model=m if ready else None,model_SHA=mh if ready else None,anchor_contrast_model=m if w=='Teleobjektiv' else None,existing_model_anchor={'scope':ak,'sense':a0['sense'],'name':a0['word'],'gloss':a0['gloss'],'first':a0['documented_first_component'],'SHA':ah},source_links=links,prior_roles=z['all_prior_source_roles'],prior_payloads=prior,prior_overlay_match_count=0,donor_owner_event=owner,rank_records_preserved=ranks,current_rank_status=ww,whole_frozen_article_formative_supported=ready and len(z['slots'])==1,whole_typed_head_all_editions=False,canonically_admitted=False)
 (out if ready else held)[w+'_'+str(j)]=rr
print(json.dumps(dict(schema='interal-d315-de-eruptiv-first-adjacent-route-gate/1',parent_logical_SHA=D,native_receipt_SHA=sha(native),native_archive_SHA=S,documentary_routes_total=len(out),cases=out,comparison_drafts=held,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
