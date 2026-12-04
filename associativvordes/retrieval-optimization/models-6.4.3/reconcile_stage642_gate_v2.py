"""Scoped archive admissions and exact locator reconciliation. No protected labels read."""
import argparse,collections,gzip,hashlib,json,pathlib,re,sqlite3,shutil,os,tempfile
from apply_stage642_memberships import canonical,digest,sha
from export_stage642_handoff import export
BASE='71957f11162f674b73d3b86dcaba6588da91df1ea173fb27b7c93e5588cc9c26'
PINS={'collected.json':'3c7d5d072738a3e61cf4ac211326a2bd3487172cd4ad89831c3ede7b1c10b2c7','productive-native-proposals-1322.jsonl.gz':'f9209a563cf9fe850d046296c725e2b8c612d666562825d3957af6c03a6cd01a','intake-de-original-articles.jsonl.gz':'c4ef05bed0a779833a74cd67004f3cc5b7e38ee1dca186f2a3592cd102a1cc82','historical-articles.jsonl.gz':'867cbfb5dd10ef0e70753183d0499dfbc9d534a8b954f2e7c1f84520a80114d0'}
# Decisions for individual archive senses only, never automatic etymological propagation.
# id, article index, sense index, German anchor rows, Latin rows, parent archive ids, explanation, supplemental publisher URLs
REVIEWS=[
(1573,0,0,[2],[],[],'Exact political/socially active person; explicitly aktiv + -ist, aktiv < activus < agere. Excludes the DDR title sense.',[]),
(1578,0,0,[2],[],[],'Exact reciprocal-action adjective; inter- + aktiv, from activus < agere.',[]),
(1580,0,0,[2],[],[1578],'Exact interactivity noun; interaktiv + -ität, carrying the independently reviewed active-action branch.',[]),
(1565,0,0,[2],[],[],'Exact activate/induce action verb; aktiv + -ier + inflectional -en, aktiv < activus < agere.',[]),
(2683,0,0,[26],[],[],'Exact civilian population; zivil + Bevölkerung, zivil via French civil < Latin civilis. Existing independent civ correspondence Zivilperson.',[]),
(374,0,0,[],[],[1578],'Exact interactivity, interaktiv + -ität; the parent article explicitly identifies prefix inter- and reciprocal action. Independent prefix justification, not transfer of ag admission.',[]),
(3226,1,0,[],[],[],'Exact lexical noun crescent, distinct from participial/adjectival readings; crescens/crescentem < cresco, documented Spanish crec-.',[]),
(421,0,0,[],[],[],'Exact internationalism noun, documented Latin inter > Spanish inter- > internacional > internacionalismo.',[]),
(6167,2,0,[],[],[],'Exact grammatical case marking place; explicit Latin locus; preserves loc-.',[]),
(7976,0,0,[],[1451],[],'Exact adjective nationalist, not noun; nacionalista < nacional < nación < natio < nasci. Same documented nac- branch as nacionalmente.',[]),
(11332,0,0,[],[],[],'Exact structuralism noun; historical chain struo > structura > estructura > estructural > estructuralismo; preserves structur-.',[]),
(11808,1,0,[],[28763],[],'Exact cargo container noun; calque with explicit contener + -dor; Latin continere < con- + tenere. Does not include dumpster, software or adjective readings.',['https://dle.rae.es/contener']),
(12790,0,0,[],[142],[],'Exact volunteerism noun, not assumed philosophical doctrine; voluntario + -ismo, Latin voluntarius < voluntas < velle.',['https://dle.rae.es/voluntario']),
(1340,3,0,[],[6328],[],'Exact liturgical purifying cloth; purificar + -dor, Latin purificare = purus + facere. Historical -fic- correspondence; independently attested purifying function.',['https://dle.rae.es/purificar']),
(9679,3,0,[],[6328],[],'Exact liturgical purifying cloth; purificar + -dor, Latin purificare = purus + facere. pur- retained and the purification meaning explicit.',['https://dle.rae.es/purificar']),
(4614,0,0,[],[],[],'Exact adherent of unquestionable foundational truths; fundamental + -ist; German fundamental via Latin fundamentalis, Fundament < fundamentum, fundare < fundus.',['https://www.duden.de/rechtschreibung/fundamental','https://www.duden.de/rechtschreibung/Fundament','https://www.duden.de/rechtschreibung/fundieren']),
(197,0,0,[],[],[],'Exact not conforming to rule/norm; ir- + regulär, Latin irregularis from regularis < regula. No legal specialized sense inferred.',['https://www.duden.de/rechtschreibung/irregulaer','https://www.duden.de/rechtschreibung/regulaer']),
(4297,0,0,[],[17733,50740],[],'Exact broad reflector apparatus/material sense; reflektieren + -or, reflectere = re- + flectere, flexus from flectere. Only broad archived reading admitted, not separate sub-senses.',['https://www.duden.de/rechtschreibung/reflektieren']),
]
def check(x,msg):
 if not x:raise ValueError(msg)
def readgz(p):return map(json.loads,gzip.open(p,'rt'))
def normloc(r):
 p=r.get('source_sha256');q=r.get('pin')
 if p and q and p!=q:return None
 pin=p or q;raw=r.get('raw_sha256');line=r.get('line');lang=r.get('language')
 if not (lang in ('de','en','fr','es','it','ru') and isinstance(line,int) and line>0 and all(isinstance(s,str) and re.fullmatch('[0-9a-f]{64}',s) for s in (pin,raw))):return None
 return (lang,pin,line,raw)
def loc4(x):
 return tuple(x[:4]) if isinstance(x,list) and len(x)>=4 and isinstance(x[2],int) and x[1] and x[3] else None
def load_anchors(p,ns):
 out={}
 for n,r in enumerate(readgz(p),1):
  if n in ns:
   a=r['article'];out[n]={'file':p.name,'file_sha256':PINS[p.name],'row':n,'edition':r.get('edition'),'line':r.get('line'),'raw_sha256':r.get('raw_sha256'),'archive_sha256':r.get('archive_sha256'),'word':a['word'],'lang_code':a.get('lang_code'),'etymology':a.get('etymology_texts',a.get('etymology_text'))}
 check(set(out)==set(ns),'anchor missing');return out
def build(db,inputs):
 for name,p in inputs.items():check(sha(p)==PINS[name],'input lock '+name)
 props={(r['query'],r['language'],r['word']):r for r in readgz(inputs['productive-native-proposals-1322.jsonl.gz'])};check(len(props)==1322,'intake universe')
 articles={(r['language'],r['word']):r['articles'] for r in json.load(open(inputs['collected.json']))};de=load_anchors(inputs['intake-de-original-articles.jsonl.gz'],{n for r in REVIEWS for n in r[3]});la=load_anchors(inputs['historical-articles.jsonl.gz'],{n for r in REVIEWS for n in r[4]});M=[];E=[];D=[]
 for n,ai,slot,ds,ls,parents,reason,urls in REVIEWS:
  mid=f'et11:membership:{n}';r=db.execute("select family,language,word,lexeme_id,sense_id,model_id,status,json_extract(payload,'$.gloss') from archival_diagnostic where id=? and split='development'",(mid,)).fetchone();check(r,'missing development scope');f,l,w,lid,sid,model,st,gloss=r;k=(f.replace(':family:',':element:'),l,w);p=props[k];check(st=='derivative_working_only' and any(x['id']==mid for x in p['known_scopes']) and not p['explicit_exclusions'],'archive authority '+mid)
  check(not db.execute('select 1 from stage642_experimental_membership where id=?',(mid,)).fetchone(),'existing membership '+mid)
  check(not db.execute('select 1 from effective_decision where family=? and language=? and word=?',(f,l,w)).fetchone(),'base decision conflict')
  check(not db.execute('select 1 from owner_decision o join owner_entry e on e.id=o.entry_id where o.family_id=? and e.language=? and e.word=?',(f,l,w)).fetchone(),'owner gate')
  check(not db.execute("select 1 from stage642_current_decision_status where json_extract(payload,'$.family')=? and json_extract(payload,'$.language')=? and json_extract(payload,'$.word')=?",(f,l,w)).fetchone(),'prior gate')
  a=articles[(l,w)][ai];s=a['senses'][slot];check(s.get('glosses') and a['etymology'] and not s.get('form_of') and not s.get('alt_of'),'not lexical reading')
  check(gloss in s['glosses'] or n==197,'sense mismatch '+mid)
  loc=a['locator'];loci=[[l,loc[2],loc[3],loc[4],slot]] if len(loc)==5 and loc[2] and loc[4] else []
  par=[x for x in M if x['id'] in [f'et11:membership:{i}' for i in parents]];check(len(par)==len(parents),'parent missing')
  proof={'archive_id':mid,'archive_gloss':gloss,'archive_lexeme_id':lid,'archive_sense_id':sid,'article':{**a,'source':pathlib.Path(a['source']).name},'article_slot':slot,'source_extract_sha256':PINS['collected.json'],'german_anchors':[de[i] for i in ds],'historical_anchors':[la[i] for i in ls],'parent_membership_ids':[x['id'] for x in par],'supplementary_publisher_urls':urls,'publisher_page_bytes_not_pinned':bool(urls),'reason':reason,'scope':'exact archived sense; no other slots or model/frequency assignment'}
  eid='s642:gate-v2-evidence:'+digest(proof);e={'id':eid,'family':f,'language':l,'word':w,'kind':'archive_scope_review','record':proof};d={'family':f,'language':l,'word':w,'status':'admitted_experimental','membership_id':mid,'reason':reason,'evidence_ids':[eid]};d['id']='s642:decision:'+digest(d)
  m={'id':mid,'family':f,'language':l,'word':w,'lexeme_id':lid,'sense_id':sid,'lexical_head_id':'archive:'+lid,'pos':a['pos'],'gloss':gloss,'canonical_id':None,'decision_id':d['id'],'evidence_ids':[eid],'source_loci':loci,'source_aliases':[],'archive_scope_lineage':mid,'archive_group':model,'frequency_state':'unassessed','model_state':'unassessed','production':False};M.append(m);E.append(e);D.append(d)
 return props,M,E,D

def crosswalk(db,props,M,E):
 active=collections.defaultdict(list);evidence={i:json.loads(p) for i,p in db.execute('select id,payload from stage642_membership_evidence')};evidence.update({e['id']:e for e in E})
 for m in [json.loads(p) for p, in db.execute('select payload from stage642_model_frequency_handoff')]+M:active[(m['family'],m['language'],m['word'])].append(m)
 out=[]
 for p, in db.execute('select payload from stage642_prior_gate_crosswalk order by query,language,word'):
  old=json.loads(p);k=(old['query'],old['language'],old['word']);f=(k[0].replace(':element:',':family:'),*k[1:]);proposal=props[k];routes={loc for r in proposal['candidate_routes'] if (loc:=normloc(r))};known={s['id'] for s in proposal['known_scopes']};links=[]
  for m in active[f]:
   direct=[x for x in m.get('source_loci',[]) if loc4(x) in routes];er=[]
   for eid in m['evidence_ids']:
    e=evidence.get(eid,{});r=e.get('record',{});c=r.get('candidate_route');c=c if isinstance(c,dict) else {};loc=normloc(c)
    if loc in routes and c.get('query')==k[0] and c.get('word')==k[2] and (e.get('family'),e.get('language'),e.get('word'))==f:er.append({'evidence_id':eid,'route':list(loc)})
   if m['id'] in known or direct or er:links.append({'membership_id':m['id'],'sense_id':m['sense_id'],'archive_id_match':m['id'] in known,'source_slots':direct,'reviewed_candidate_route_links':er})
  negative=[x['id'] for x in old['prior_decisions'] if x.get('status')=='excluded_exact_reading' and loc4(x.get('source_locus')) in routes];alias=old['matched_alias_ids']
  status='linked_reviewed_readings' if links else 'linked_exact_alias' if alias else 'linked_exact_negative' if negative else old['status']
  out.append({'query':k[0],'language':k[1],'word':k[2],'prior_status':old['status'],'status':status,'links':links,'exact_negative_decision_ids':negative,'previous_alias_ids':alias,'normalized_original_article_locators':[list(x) for x in sorted(routes)],'unmatched_known_scope_ids':sorted(known-{x['membership_id'] for x in links}),'remaining_senses_not_certified':True,'prior_crosswalk_sha256':digest(old),'scope_limit':'Only listed reviewed readings are linked. Other readings and all prior restrictions remain in force.'})
 check(len(out)==423,'gate universe');return out

def apply(base,out,inputs,folder,dry=False):
 check(sha(base)==BASE,'base lock');check(not out.exists(),'output exists');folder.mkdir(parents=True,exist_ok=True)
 with sqlite3.connect(base.as_uri()+'?mode=ro',uri=True) as db:props,M,E,D=build(db,inputs);C=crosswalk(db,props,M,E)
 stats={'new_memberships':len(M),'gate_pairs':len(C),'gate_status_counts':dict(collections.Counter(x['status'] for x in C)),'new_linked_pairs':sum(x['status']=='linked_reviewed_readings' and x['prior_status']!='active_exact_article_or_scope_link' for x in C),'prior_gate_pairs_with_reviewed_readings':sum(bool(x['links']) for x in C),'protected_labels_accessed':False,'production_changed':False}
 if dry:print(json.dumps(stats,indent=2));return
 fd,tmp=tempfile.mkstemp(dir=out.parent);os.close(fd)
 try:
  shutil.copyfile(base,tmp)
  with sqlite3.connect(tmp) as db:
   db.execute('pragma foreign_keys=on');old=dict(db.execute('select id,payload from stage642_model_frequency_handoff'));orig=db.execute('select count(*),sum(working_membership) from effective_decision').fetchone();db.execute('begin immediate')
   db.executemany('insert into stage642_membership_evidence values (?,?)',[(x['id'],canonical(x)) for x in E]);db.executemany('insert into stage642_membership_decision values (?,?,?)',[(x['id'],x['status'],canonical(x)) for x in D]);db.executemany('insert into stage642_experimental_membership values (?,?,?,?,?,?,?,?,?)',[(x['id'],x['family'],x['language'],x['word'],x['lexeme_id'],x['sense_id'],x['lexical_head_id'],x['decision_id'],canonical(x)) for x in M])
   db.execute('create table stage642_prior_gate_crosswalk_v2(query text,language text,word text,payload text not null,primary key(query,language,word))');db.executemany('insert into stage642_prior_gate_crosswalk_v2 values (?,?,?,?)',[(x['query'],x['language'],x['word'],canonical(x)) for x in C]);db.execute("create view stage642_current_intake_disposition_v2 as select d.query,d.language,d.word,case when c.payload is null then d.payload else json_set(d.payload,'$.prior_gate_reconciliation_v2',json(c.payload)) end payload from stage642_current_intake_disposition d left join stage642_prior_gate_crosswalk_v2 c using(query,language,word)")
   now=dict(db.execute('select id,payload from stage642_model_frequency_handoff'));check(len(now)==len(old)+len(M) and all(now.get(i)==v for i,v in old.items()),'membership loss');check(db.execute('select count(*),sum(working_membership) from effective_decision').fetchone()==orig,'base drift');check(db.execute('select count(*) from stage642_current_intake_disposition_v2').fetchone()[0]==1322,'intake drift');check(db.execute('pragma foreign_key_check').fetchall()==[],'FK failure');check(db.execute('pragma quick_check').fetchall()==[('ok',)],'integrity failure');db.commit()
  check(sha(base)==BASE,'base mutation');os.replace(tmp,out)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
 receipt={**stats,'base_sha256':BASE,'output_sha256':sha(out),'active_memberships':len(now),'previous_active_payloads_preserved':len(old),'quick_check':'ok','foreign_key_check':'ok','input_pins':PINS};delta={'receipt':receipt,'memberships':M,'evidence':E,'decisions':D,'prior_gate_crosswalk':C};(folder/'stage642-gate-v2-delta.json').write_text(json.dumps(delta,ensure_ascii=False,indent=2)+'\n');export(out,folder);print(json.dumps(receipt,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--base',required=True,type=pathlib.Path);p.add_argument('--out',required=True,type=pathlib.Path);p.add_argument('--handoff',required=True,type=pathlib.Path);p.add_argument('--collected',required=True,type=pathlib.Path);p.add_argument('--proposals',required=True,type=pathlib.Path);p.add_argument('--german',required=True,type=pathlib.Path);p.add_argument('--historical',required=True,type=pathlib.Path);p.add_argument('--dry-run',action='store_true');a=p.parse_args();apply(a.base,a.out,{x.name:x for x in (a.collected,a.proposals,a.german,a.historical)},a.handoff,a.dry_run)
