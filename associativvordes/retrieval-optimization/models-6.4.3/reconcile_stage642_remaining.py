"""Conservative follow-up: source-locked scoped decisions and full prior-gate crosswalk."""
import collections, gzip, hashlib, json, pathlib, sqlite3, shutil, tempfile, os, base64, argparse
from apply_stage642_memberships import canonical,digest,sha
from reconcile_stage642_cross_edition import check
from export_stage642_handoff import export
P=pathlib.Path(__file__).parent
BASE='8b2885c96ce7cd10443aed034cd13de96a1cce1fe5134caff8949d86b9d3ba7c'
CAPTURE='fb9edd0cc125cf2f38c3f02058fac41e1668a619ebc91c60801ec19d051ad25c'
# (family, language, word, edition, line, slot, editorial decision, explicit parent, additional source word)
REVIEW=[
 ('ven','de','Konventionalität','kaikki_native',1,0,'The quality of conforming to conventions; explicitly suffixation of documented konventionell, preserving ven.','konventionell',None),
 ('val','ru','эквивалентно','kaikki_native',1,0,'Adverb of equivalent, equal in value; explicitly aequivalens > aequivalere > valere, retaining вал.','эквивалентный',None),
 ('val','ru','эквивалентность','kaikki_native',1,0,'Quality of equivalence; explicitly aequivalens > aequivalere > valere, retaining вал.','эквивалентный',None),
 ('labor','ru','лаборантский','kaikki_native',1,0,'Relational adjective of laboratory assistant; source explicitly gives Laborant < laborans < laborare, retaining лабор.',None,None),
 ('labor','ru','лаборантская','kaikki_native',1,0,'Lexicalized room for laboratory assistants, with the same explicit laborans < laborare chain; distinct noun, not adjective inflection.','лаборантский',None),
 ('dorm','es','adormecimiento','kaikki_native',1,0,'Action or effect of inducing sleep/numbness; exact adormecer derivation and corroborating historical chain from dormio via addormiscere in captured English-edition article.',None,'adormecimiento'),
 ('dorm','es','adormecedor','kaikki_native',1,0,'Induces sleep or numbness; explicit adormecer plus -dor; the sibling article documents the same intermediate adormecer from addormiscere and dormio.',None,'adormecimiento'),
 ('mod','es','modelar','kaikki_en',1,0,'To model; article explicitly records modelo < modello < modulus < modus; native entry corroborates the derivational parent but has no gloss.',None,'modelar'),
]
NEG=('grad','es','gradecer','kaikki_native',1,0,'Obsolete variant of agradecer, explicitly from Latin gratus (pleasing), not gradus (step). Exact reading rejected only in grad family.')
def rows(p):return [json.loads(x) for x in gzip.open(p,'rt')]
def load_sources(p,words):
 h=hashlib.sha256();out={}
 with gzip.open(p,'rb') as f:
  for n,b in enumerate(f,1):
   h.update(b);r=json.loads(b)
   if r['word'] not in words or r['status']!='captured' or not r.get('articles'):continue
   raw=base64.b64decode(r['raw_base64']);check(hashlib.sha256(raw).hexdigest()==r['sha256'],'response drift')
   for a in r['articles']:
    rawline=raw.splitlines()[a['line']-1];check(hashlib.sha256(rawline).hexdigest()==a['raw_sha256'] and json.loads(rawline)==a['article'],'article drift');out[(r['language'],r['word'],r['kind'],a['line'])]=(n,r,a)
 check(h.hexdigest()==CAPTURE,'source lock mismatch');return out
def source(s,slot):
 n,r,a=s;x=a['article'];sense=x['senses'][slot];return {'locus':[r['language'],r['sha256'],a['line'],a['raw_sha256'],slot],'capture_row':n,'url':r['url'],'article_word':x['word'],'pos':x['pos'],'sense_sha256':digest(sense),'glosses':sense.get('glosses',[]),'etymology':x.get('etymology_texts',x.get('etymology_text')),'tags':sense.get('tags',[])}
def plan(db,packet,capture):
 ledger={tuple(x['key']):x for x in rows(packet/'stage642-intake-followup-ledger.jsonl.gz')};props={(x['query'],x['language'],x['word']):x for x in rows(packet/'recovery-inputs/productive-native-proposals-1322.jsonl.gz')};src=load_sources(capture,{x[2] for x in REVIEW+[NEG]}|{x[-1] for x in REVIEW if x[-1]})
 M=[];D=[];E=[];R=[]
 for row in REVIEW+[NEG]:
  fam,lang,word,kind,line,slot,reason,*extra=row;family='et11:family:'+fam;query='et11:element:'+fam;k=(query,lang,word);check(ledger[k]['status']=='held_followup_specific','not original hold');check(not props[k]['explicit_exclusions'],'owner exclusion');check(not db.execute('select 1 from stage642_current_decision_status where json_extract(payload,\'$.family\')=? and json_extract(payload,\'$.language\')=? and json_extract(payload,\'$.word\')=?',(family,lang,word)).fetchone(),'existing decision');check(not db.execute("select 1 from archival_diagnostic where family=? and language=? and word=? and split='development'",(family,lang,word)).fetchone(),'existing archive');check(not db.execute('select 1 from effective_decision where family=? and language=? and word=?',(family,lang,word)).fetchone(),'base decision');s=source(src[(lang,word,kind,line)],slot);check(s['article_word']==word and s['glosses'] and s['etymology'],'missing source evidence');loc=s['locus'];pos=s['pos'];head='s642:head:'+digest([lang,loc[1],loc[2],loc[3],pos]);lid='s642:lexeme:'+digest([head,word]);sid='s642:sense:'+digest([head,slot]);mid='s642:membership:'+digest([family,lid,sid]);parents=[];sup=[];neg=row==NEG
  if extra and extra[0]:
   parents=[json.loads(p) for p, in db.execute('select payload from stage642_model_frequency_handoff where family=? and language=? and word=?',(family,lang,extra[0]))]+[m for m in M if (m['family'],m['language'],m['word'])==(family,lang,extra[0])];check(parents and len({m['lexical_head_id'] for m in parents})==1,'parent not uniquely established')
   if word=='эквивалентно':parents=[m for m in parents if m['gloss'].startswith('равнозначный')];check(len(parents)==1,'parent sense')
  if extra and extra[1]:
   other='kaikki_en' if kind=='kaikki_native' else 'kaikki_native';sup=[source(src[(lang,extra[1],other,1)],0)];check(sup[0]['etymology'],'missing chain');
  proof={'source':s,'supplementary_sources':sup,'parent_membership_ids':[m['id'] for m in parents],'parent_evidence_ids':sorted({e for m in parents for e in m['evidence_ids']}),'source_capture_sha256':CAPTURE,'original_hold':ledger[k]['reason'],'candidate_routes_sha256':digest(props[k]['candidate_routes']),'editorial_reason':reason,'decision_scope':'exact_reading_only'};eid='s642:remaining-evidence:'+digest(proof);e={'id':eid,'family':family,'language':lang,'word':word,'kind':'source_locked_remaining_review','record':proof};status='excluded_exact_reading' if neg else 'admitted_experimental';d={'status':status,'family':family,'language':lang,'word':word,'reason':reason,'evidence_ids':sorted(set([eid]+proof['parent_evidence_ids'])),'source_locus':loc,'membership_id':None if neg else mid};d['id']='s642:decision:'+digest(d);D.append(d);E.append(e)
  if not neg:
   m={'id':mid,'family':family,'language':lang,'word':word,'pos':pos,'gloss':'; '.join(s['glosses']),'lexical_head_id':head,'lexeme_id':lid,'sense_id':sid,'decision_id':d['id'],'evidence_ids':d['evidence_ids'],'source_loci':[loc],'source_aliases':[],'canonical_id':None,'archive_scope_lineage':None,'frequency_state':'unassessed','model_state':'unassessed','production':False};M.append(m)
  R.append({'query':query,'language':lang,'word':word,'status':status,'membership_id':None if neg else mid,'decision_id':d['id'],'reason':reason,'source_locus':loc})
 return M,D,E,R,props

def census(db,packet,props):
 h=json.load(open(packet/'recovery-inputs/intake-current.json'))['held'];check(len(h)==423,'prior gate universe drift')
 active=collections.defaultdict(list);ds=collections.defaultdict(list);aliases=collections.defaultdict(list)
 for p, in db.execute('select payload from stage642_model_frequency_handoff'):
  m=json.loads(p);active[(m['family'],m['language'],m['word'])].append(m)
 for i,s,p in db.execute('select id,status,payload from stage642_current_decision_status'):
  d=json.loads(p);ds[(d.get('family'),d.get('language'),d.get('word'))].append((i,s,d))
 for i,p in db.execute('select id,payload from stage642_source_alias_binding'):
  d=json.loads(p);aliases[(d['family'],d['language'],d['word'])].append((i,d))
 out=[]
 for q in h:
  k=(q['query'],q['language'],q['word']);family=k[0].replace(':element:',':family:');f=(family,*k[1:]);p=props[k];known={s['id'] for s in p['known_scopes']};locs={(r['language'],r['source_sha256'],r['line'],r['raw_sha256']) for r in p['candidate_routes'] if all(r.get(a) is not None for a in ('language','source_sha256','line','raw_sha256'))};matched=[m['id'] for m in active[f] if m['id'] in known or any(tuple(x[:4]) in locs for x in m.get('source_loci',[]) if isinstance(x,list))];exactaliases=[i for i,a in aliases[f] if tuple(a['source_locus'][:4]) in locs];prior=[{'id':i,'status':s,'reason':d.get('reason'),'source_locus':d.get('source_locus')} for i,s,d in ds[f]];arc=[{'id':i,'status':s,'lexeme_id':l,'sense_id':si} for i,s,l,si in db.execute("select id,status,lexeme_id,sense_id from archival_diagnostic where family=? and language=? and word=? and split='development'",f) if i in known];base=[{'id':i,'status':s,'working_membership':bool(w)} for i,s,w in db.execute('select id,status,working_membership from effective_decision where family=? and language=? and word=?',f) if i in known];status='active_exact_article_or_scope_link' if matched else 'existing_exact_alias_link' if exactaliases else 'prior_decision_review_required' if prior else 'known_development_scope_review_required' if arc else 'base_exact_scope_retained' if base else 'prior_gate_evidence_alignment_required';out.append({**q,'status':status,'matched_membership_ids':sorted(set(matched)),'matched_alias_ids':sorted(exactaliases),'prior_decisions':prior,'known_development_scopes':arc,'base_exact_scopes':base,'candidate_known_scopes':p['known_scopes'],'explicit_exclusions':p['explicit_exclusions'],'candidate_routes_sha256':digest(p['candidate_routes']),'scope_limit':'Article-level match is not proof for every sense; no pair-wide admission.','missing_proof':None if matched or exactaliases or base else 'Exact source reading and membership crosswalk; preserve all prior gates.'})
 return out

def apply(base,out,packet,capture,output):
 check(sha(base)==BASE,'base lock');check(not out.exists(),'output exists');output.mkdir(parents=True,exist_ok=True)
 with sqlite3.connect(base.as_uri()+'?mode=ro',uri=True) as db:M,D,E,R,props=plan(db,packet,capture);C=census(db,packet,props)
 fd,tmp=tempfile.mkstemp(dir=out.parent);os.close(fd)
 try:
  shutil.copyfile(base,tmp)
  with sqlite3.connect(tmp) as db:
   db.execute('pragma foreign_keys=on');old=dict(db.execute('select id,payload from stage642_model_frequency_handoff'));orig=db.execute('select count(*),sum(working_membership) from effective_decision').fetchone();db.execute('begin immediate');db.execute('create table stage642_remaining_review(query text,language text,word text,payload text not null,primary key(query,language,word))');db.execute('create table stage642_prior_gate_crosswalk(query text,language text,word text,payload text not null,primary key(query,language,word))');db.executemany('insert into stage642_membership_evidence values (?,?)',[(x['id'],canonical(x)) for x in E]);db.executemany('insert into stage642_membership_decision values (?,?,?)',[(x['id'],x['status'],canonical(x)) for x in D]);db.executemany('insert into stage642_experimental_membership values (?,?,?,?,?,?,?,?,?)',[(x['id'],x['family'],x['language'],x['word'],x['lexeme_id'],x['sense_id'],x['lexical_head_id'],x['decision_id'],canonical(x)) for x in M]);
   for t,data in [('stage642_remaining_review',R),('stage642_prior_gate_crosswalk',C)]:db.executemany('insert into '+t+' values (?,?,?,?)',[(x['query'],x['language'],x['word'],canonical(x)) for x in data])
   # Rename view by recreating its exact SQL; preserve original and current cross-edition history.
   sql=db.execute("select sql from sqlite_master where name='stage642_current_intake_disposition'").fetchone()[0];db.execute('drop view stage642_current_intake_disposition');db.execute(sql.replace('stage642_current_intake_disposition','stage642_cross_edition_intake_disposition',1));db.execute('''create view stage642_current_intake_disposition as select d.query,d.language,d.word,case when r.payload is not null then json_set(d.payload,'$.remaining_review',json(r.payload)) when c.payload is not null then json_set(d.payload,'$.prior_gate_crosswalk',json(c.payload)) else d.payload end payload from stage642_cross_edition_intake_disposition d left join stage642_remaining_review r using(query,language,word) left join stage642_prior_gate_crosswalk c using(query,language,word)''');now=dict(db.execute('select id,payload from stage642_model_frequency_handoff'));check(len(now)==len(old)+len(M) and all(now.get(i)==v for i,v in old.items()),'membership loss');check(db.execute('select count(*),sum(working_membership) from effective_decision').fetchone()==orig,'base drift');check(db.execute('select count(*) from stage642_current_intake_disposition').fetchone()[0]==1322,'intake loss');check(db.execute('pragma foreign_key_check').fetchall()==[],'FK failure');check(db.execute('pragma quick_check').fetchall()==[('ok',)],'integrity failure');db.commit()
  check(sha(base)==BASE,'base mutation');os.replace(tmp,out)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
 receipt={'base_sha256':BASE,'output_sha256':sha(out),'active_memberships':len(now),'previous_active_payloads_preserved':len(old),'new_memberships':len(M),'exact_negative_decisions':len(D)-len(M),'prior_gate_pairs':len(C),'gate_status_counts':dict(collections.Counter(x['status'] for x in C)),'protected_labels_accessed':False,'production_changed':False,'quick_check':'ok','foreign_key_check':'ok'};delta={'receipt':receipt,'memberships':M,'decisions':D,'evidence':E,'reviews':R,'prior_gate_crosswalk':C};(output/'stage642-remaining-delta.json').write_text(json.dumps(delta,ensure_ascii=False,indent=2)+'\n');export(out,output);print(json.dumps(receipt,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--base',required=True,type=pathlib.Path);p.add_argument('--out',required=True,type=pathlib.Path);p.add_argument('--capture',required=True,type=pathlib.Path);p.add_argument('--packet',default=P,type=pathlib.Path);p.add_argument('--handoff',required=True,type=pathlib.Path);a=p.parse_args();apply(a.base,a.out,a.packet,a.capture,a.handoff)
