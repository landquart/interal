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
 ('unzivilisiert','adj',214680,0,'civ:de:latin-pivot:civilis',2681,True,'Exact German un- + zivilisiert, structured antonym of the same (Gesittung) sense in Duden; the base is modeled and French civilisé belongs to the civiliser/civil route. Keep historical French influence, no independent coinage assumed.', ['unzivilisiert','zivilisiert','zivilisieren','zivil']),
 ('sensibilisieren','verb',72561,0,'sent:de:latin-pivot:sensibilis',842,True,'Exact general to make sensitive/aware, not immunological induction. Frozen origin explicitly von sensibel and Duden defines through sensibel. Possible French stimulus does not change retained sensibilis (Académie: sensibiliser derives from sensible).', ['sensibilisieren','sensibel']),
 ('Passionsfrucht','noun',1025624,0,'pat:de:latin-pivot:passio',8594,True,'Exact edible fruit of a Passionsblume. Independent botanical original and Duden show the plant name points to the Passion of Christ, not the unrelated figurative intense interest. Retained Passions- is the modeled Passion + linking s, via botanical compound label; no independent chronology claimed.', ['Passionsfrucht','Passionsblume','Passion']),
 ('propositional','adj',381292,0,'pon:de:latin-pivot:propositio',9159,False,'Exact frozen epistemic propositional scope explicitly defined through Proposition. Duden and Dudengrammatik restrict this to proposition as assertion content, from Latin propositio; current admitted anchor is official Proposition. Earlier bare pro V12 documentary comparison preserved; positive competing post-root proposition route does not authorize migration or change rank.', ['propositional','Proposition']),
 ('Teleobjektiv','noun',31969,0,'jac:de:prefix:toward:ob',5603,False,'Explicit frozen and Duden tele- + Objektiv, the long-focus optical lens. Pfeifer independently traces technical Objektiv through Objektivglas, with separate medieval objectivus stem. Active ob anchor is the different impartial adjective, not optical Objektiv, and no active DE JAC objectivus model exists. Formation candidate only; do not assume bare ob suffices.', ['Teleobjektiv','Objektiv'])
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
 assert not any(c.execute('select 1 from '+t+" where json_extract(payload,'$.census_id')=?",(ci,)).fetchone() for t in ls)
 assert not c.execute("select 1 from membership where language='de' and json_extract(payload,'$.word')=?",(w,)).fetchall()
 mdl,mh=p('model','id=?',(m,)); ak=f'et11:membership:{aid}';a0,ah=p('membership','id=?',(ak,))
 assert a0['documented_model']==m and c.execute('select model_id from binding where membership_id=?',(ak,)).fetchone()==(m,)
 prior=[]
 for q in z['all_prior_source_roles']:
  qq,qh=p(q['table'],'model=? AND reference=? AND reading=?',(q['model'],ref,q['key']))
  assert qh==q['sha256'] and q['scope_only'] and 'hold' not in q['classification']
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
 if w=='sensibilisieren':
  assert a['etymology']==['von sensibel'];links=[duden+l for l in links]+['https://www.dictionnaire-academie.fr/article/A9S1229']
 elif w=='Passionsfrucht':
  assert len(prior)==1 and prior[0]['role']['model']==m;links=[duden+l for l in links]+['https://www.botanik-bochum.de/jahrbuch/Pflanzenportraet_Passiflora.pdf#page=1']
 elif w=='propositional':
  assert len(prior)==1 and prior[0]['role']['model']==M+'pon:de:prefix:forward:pro'
  links=[duden+l for l in links]+['https://www.duden.de/Verzeichnis-der-Fachausdruecke-Buchstabe-P']
 elif w=='Teleobjektiv':
  assert len(a['etymology'])==1 and 'gebundenen Lexem tele-' in a['etymology'][0]
  assert not c.execute("select 1 from model where id like 'stage643:model:jac:de:%ob%iv%'").fetchall()
  links=[duden+l for l in links]+['https://lautwandel.de/lemma/objektiv/pfeifer_etym?formid=PF_Objektiv']
 else: links=[duden+l for l in links]
 rr=dict(reference=ref,census=ci,census_SHA=zh,source_readings=[s['source']],source_glosses=[s['glosses']],source_compounding=a['etymology'],new_full_formation_slots=[j] if ready else [],unmodified_slots=sorted(set(range(len(z['slots'])))-({j} if ready else set())),decision=why,proposed_model=m if ready or w=='propositional' else None,model_SHA=mh if ready or w=='propositional' else None,anchor_contrast_model=m if w=='Teleobjektiv' else None,existing_model_anchor={'scope':ak,'sense':a0['sense'],'name':a0['word'],'gloss':a0['gloss'],'first':a0['documented_first_component'],'SHA':ah},source_links=links,prior_roles=z['all_prior_source_roles'],prior_payloads=prior,prior_overlay_match_count=0,rank_records_preserved=ranks,whole_frozen_article_formative_supported=ready and len(z['slots'])==1,whole_typed_head_all_editions=False,canonically_admitted=False)
 (out if ready else held)[w]=rr
print(json.dumps(dict(schema='interal-d299-de-exact-scopes-and-competing-donor-gates/1',db_SHA=D,native_receipt_SHA=sha(native),native_archive_SHA=S,documentary_routes_total=len(out),cases=out,comparison_drafts=held,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
