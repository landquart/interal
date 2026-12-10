import sqlite3,json,hashlib,sys
from pathlib import Path
src,native=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
D='97efa9faebb5a51c908fb7fc799cc487a54c543172cfec8173da8ffbd5e3af08'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,w,args):
 x,=c.execute('select payload from '+t+' where '+w,args).fetchone()
 return json.loads(x),H(x)
S='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
T='stage643_v181_reconciled_census';M='stage643:model:'
duden='https://www.duden.de/rechtschreibung/'
raw=json.loads(native.read_bytes()); assert raw['source_SHA']==S
R=('stage643_model_rank','stage643_working_rank')
refs=[('elektronegativ', 'adj', 567661, 0, 'neg:de:latin-pivot:negativus', 8071, True, 'Independent continuity is now evidenced, not just common spelling or equal scientific definitions. Berzelius German translation (1827 vol. 3.1 p79) names the opposing electrically negative/positive roles in combinations. Original Brockhaus s.v. Elektronegativ explicitly lexicalizes the equivalence with negativ elektrisch. Duden negative adjective sense 4 is electrical, expressly under the same adjectival negativus etymon, and does not distinguish an alternative homonym. Pauling 1932 explicitly relates his modern quantity to the older intuitive chemical concept and applies comparative electronegative to bonded atoms. Original LMU teaching gives the actual modern German adjective comparative/superlative in the identical frozen covalent bonding-electron attraction meaning; HHU teaching explicitly connects the more electronegative member to developing partial negative charge without equating electronegative to already electrically negative in every possible context. Existing same-domain noun Elektronegativität is already documentary under NEG/negativus in V181. Conserved exact first -ivus documented; no source-identity or sense-frequency inheritance from ordinary anchor negativ, no claims of a unique language of coinage or a direct German adjective-from-noun derivation. Preserve earlier V84 as historical eligibility decision.', ['https://books.google.com.ly/books?hl=ar&id=PYwNAAAAYAAJ', 'https://retrobibliothek.de/retrobib/seite.html?id=125407', 'https://www.duden.de/rechtschreibung/negativ', 'https://amit1b.wordpress.com/wp-content/uploads/2010/05/pauling-1932-the-nature-of-the-chemical-bond-iv-the-energy-of-single-bonds-and-the-relative-electronegativity-of-atoms.pdf#page=14', 'https://cup.uni-muenchen.de/ac/kluefers/homepage/L_ac1.html', 'https://www.schelm.hhu.de/scheLM_i4_POC/pages/Kapitel_200_400/Start.html?Farbenblind=Aus&VeranstaltungName=POC&deviceState=1'])]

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
 assert len(prior)==1 and prior[0]['role']['classification']=='hold_exact_source_specialist_reading_not_active_predicate'
 assert a0['word']=='negativ' and a0['documented_first_component']=='-ivus'
 noun,nh=p(T,"id=?",('add03fd10bd03afb11c2430eee434767b67ae609a51359dcabb9490efa0bb3e9',))
 ns,=noun['slots']
 assert ns['status']=='documented_formation_admission_separate' and ns['model']==m and 'Bindungselektronen' in ns['glosses'][0]
 supporting=dict(census_SHA=nh,reference=noun['reference'],source=ns['source'],model=ns['model'])

 rr=dict(reference=ref,census=ci,census_SHA=zh,source_readings=[s['source']],source_glosses=[s['glosses']],source_compounding=a['etymology'],new_full_formation_slots=[j] if ready else [],unmodified_slots=sorted(set(range(len(z['slots'])))-({j} if ready else set())),decision=why,proposed_model=m if ready else None,model_SHA=mh if ready else None,anchor_contrast_model=m if w=='Teleobjektiv' else None,existing_model_anchor={'scope':ak,'sense':a0['sense'],'name':a0['word'],'gloss':a0['gloss'],'first':a0['documented_first_component'],'SHA':ah},source_links=links,prior_roles=z['all_prior_source_roles'],prior_payloads=prior,prior_overlay_match_count=0,donor_owner_event=owner,rank_records_preserved=ranks,supporting_correspondence=supporting,whole_frozen_article_formative_supported=ready and len(z['slots'])==1,whole_typed_head_all_editions=False,canonically_admitted=False)
 (out if ready else held)[w+'_'+str(j)]=rr
print(json.dumps(dict(schema='interal-d319-de-elektronegativ-technical-specialization/1',parent_logical_SHA=D,native_receipt_SHA=sha(native),native_archive_SHA=S,documentary_routes_total=len(out),cases=out,comparison_drafts=held,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
