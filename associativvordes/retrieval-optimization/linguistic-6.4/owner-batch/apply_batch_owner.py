#!/usr/bin/env python3
"""Apply the 24 explicit owner decisions to their finite 87 archival scopes.
Copy the experimental index; preserve original sources, identities, audit history,
other memberships, model IDs, frozen retrieval and frequency profiles. No production/gold promotion.
"""
import collections as C,csv,gzip,hashlib,json,pathlib as P,shutil,sqlite3,sys,unicodedata as U,zipfile
YES={1,2,3,5,6,7,8,9,10,11,12,13,15,16,19,20,21,22,23,24}
NO={4,14,17,18}
PARENT='a06179239f218b80a4ccaa5b4e44f84b9872e1a9'
BASE_PIN='1e181dcbdbcc44c9ce93b30c4d254d35b47bdfc46d346dcf6905f009688ecf6a'
HANDOFF_PIN='94464f1c0d23f7016173330abb6834b04004da89ec34e400a95ea6224e0aa6b9'
REVIEW_PIN='18c06e951d95c1fa09394ce7712c1c14bf64cba423d183a9960cefdf50d9c8c8'
LEDGER_PIN='abf278fa39637f4e1e1839c6baaadf9d239feac7ad2890b091d03e1b736d0588'
OWNER_TEXT='да\n1\n2\n3\n5\n6\n7\n8\n9\n10\n11\n12\n13\n15\n16\n19\n20\n21\n22\n23\n24\n\nнет\n4\n14 (simular - интернационализм)\n17\n18'
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def digest(x):return hashlib.sha256(js(x).encode()).hexdigest()
def need(c,m):
 if not c:raise ValueError(m)
def nfc(s):return U.normalize('NFC',s)
def norm(s):return nfc(s).casefold()
def ro(p):return p.resolve().as_uri()+'?mode=ro&immutable=1'
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def stable(prefix,*keys):return prefix+':'+digest(keys)
# The finite handoff specifies historical components; do not retain archival suffix-bearing forms
# as newly inferred roots. Q08 accepts the branch, not an independent root mensur-.
FORMS={1:'creas',2:'cre',4:'feit',5:'fraz',6:'herit',7:'iez',10:'rez',11:'ruz',12:'scriz',13:'sez',14:'simul',15:'spez',16:'striz',17:'tiss',18:'tess',19:'traz',20:'diz',21:'diz',22:'tenz',23:'posiz',24:'rot'}
EXTERNAL={2:['crementum','cresco','incrementare','incrementum'],3:['tradere','traditio','estradizione'],8:['metior','mensura'],9:['quaero'],18:['tessere','tessile','tessuto'],20:['iudex','iudicium','iudiciarius']}
for i in (5,7,10,11,12,13,15,16,19,21,22,23):EXTERNAL[i]=['italian-z']
def form_for(g,row):
 if g==3:return {'en':'dit','es':'dic','it':'diz'}[row['language']]
 if g==8:return row['proposed_correspondence'] # full branch carrier; root boundary separate
 if g==9:return 'quêt' if row['word']=='requête' else row['proposed_correspondence']
 if g==6 and row['word']=='héritage':return 'hérit'
 return FORMS[g]
def run(base,ling,out):
 h=ling/'handoff-final'; b=ling/'batch-final'; led=ling/'handoff-v3'/'review-ledger.jsonl';out.mkdir(parents=True,exist_ok=True)
 need(sha(base)==BASE_PIN,'base lock');need(sha(h/'scope-evidence.json')==HANDOFF_PIN,'scope lock');need(sha(h/'owner-review.tsv')==REVIEW_PIN,'review lock');need(sha(led)==LEDGER_PIN,'ledger lock')
 rec=json.loads((h/'receipt.json').read_text());need(all(sha(h/n)==v for n,v in rec['files'].items()),'handoff file pins')
 br=json.loads((b/'batch-receipt.json').read_text());need(sha(b/'evidence-records.jsonl.gz')==br['output_pins']['evidence-records.jsonl.gz'],'evidence pin')
 rows=list(csv.DictReader((h/'owner-review.tsv').open(encoding='utf-8-sig'),delimiter='\t')); q=json.loads((h/'questions.json').read_text()); s={x['scope_id']:x for x in json.loads((h/'scope-evidence.json').read_text())}; ledger={x['scope_id']:x for x in map(json.loads,led.open())}; evidence={x['evidence_id']:x for x in map(json.loads,gzip.open(b/'evidence-records.jsonl.gz','rt'))}; ext=json.loads((h/'source-refinements.json').read_text())
 need(len(rows)==len(s)==87 and len(ledger)==654 and len(evidence)==8008,'finite census');need(YES.isdisjoint(NO) and YES|NO==set(range(1,25)),'group coverage')
 need(set(s)=={x['ID'] for x in rows}=={i for g in q.values() for i in g['scope_ids']},'question exact coverage')
 for k,v in q.items():need(set(v['scope_ids'])=={r['ID'] for r in rows if r['Группа']==k},'question mapping '+k)
 d=sqlite3.connect(ro(base),uri=True); decisions=[];used=set();affected=C.defaultdict(list);counts=C.Counter();all_profiles={};readings=0
 previous_scope_keys={(f,l,li,si) for f,l,li,si in d.execute('select x.family_id,e.language,e.lexeme_id,e.sense_id from owner_decision x join owner_entry e on e.id=x.entry_id')}
 for r in rows:
  i=r['ID'];x=s[i];z=ledger[i];g=int(r['Группа'][1:]);status='eligible' if g in YES else 'excluded';form=form_for(g,z)
  need(x['owner_question']==r['Группа'] and z['owner_question']==r['Группа'] and z['status']=='owner_boundary_question',i+' question binding')
  need((x['family_id'].split(':')[-1],x['language'],x['word'],x['gloss'])==(r['Семья'],r['Язык'],r['Слово'],r['Значение (архив)']),i+' tsv binding')
  for k in ('family_id','language','word','lexeme_id','sense_id','gloss','pos'):need(x[k]==z[k],i+' ledger binding '+k)
  a=d.execute('select family,language,word,lexeme_id,sense_id,role,model_id,split,status,payload from archival_diagnostic where id=?',(i,)).fetchone();need(a is not None and a[:5]==tuple(x[k] for k in ('family_id','language','word','lexeme_id','sense_id')),i+' archive scope');need(json.loads(a[-1])['gloss']==x['gloss'],i+' archive reading');need(a[6]==z['working_model_id'],i+' model binding');need(a[7]=='development','no control tuning')
  need((x['family_id'],x['language'],x['lexeme_id'],x['sense_id']) not in previous_scope_keys,'prior explicit conflict '+i)
  # Prior catalog constraints: no new decision if an earlier same-family spelling row exists,
  # even if the source's exact sense ID is unresolved.
  need(d.execute('select 1 from effective_decision where language=? and word=? and family in (?,?)',(x['language'],x['word'],x['family_id'],r['Семья'])).fetchone() is None,'prior catalog scope '+i)
  need(norm(form) in norm(x['word']),i+' approved form not in actual word')
  refs=set(x['exact_reading_refs'])|set(x['historical_witness_refs'])|set(z['morphology_refs'])|set(z['native_typed_edge_refs']);need(refs<=set(evidence),i+' evidence refs');used|=refs
  bindings=[]
  for e in x['exact_reading_refs']:
   v=evidence[e];article=v.get('article',v.get('raw_article',{}))
   if 'location' in v:loc=v['location']
   else:
    need(v['kind']=='batch_pinned_national_reading' and i in v['scope_ids'],i+' pinned reading scope');loc={k:v[k] for k in ('edition','language','word','line','raw_sha256','pos')};loc['sense_slots']=[j for j,gs in enumerate(v['glosses']) if x['gloss'] in gs]
   need(loc.get('language',article.get('lang_code'))==x['language'] and norm(loc.get('word',article.get('word','')))==norm(x['word']),i+' source carrier')
   # Original handoff binds exact archived reading; preserve the exact source slot(s).
   slots=loc.get('sense_slots',[]);need(bool(slots),i+' source slots');bindings.append({'id':e,'kind':v['kind'],'locator':loc});readings+=1
  fid=x['family_id'];entry=stable('stage64:batch-owner-entry',i,x['lexeme_id'],x['sense_id']);did=stable('stage64:batch-owner-decision',fid,x['language'],x['lexeme_id'],x['sense_id']);mid=stable('stage64:confirmed-membership',fid,x['language'],x['lexeme_id'],x['sense_id']) if status=='eligible' else None
  fp=d.execute("select payload from spelling_frequency where language=? and word=? and mode='exact'",(x['language'],x['word'])).fetchone();need(fp is not None,i+' frequency profile');fr=json.loads(fp[0]);need(not fr['sense_IPM_certified'],'sense frequency not certified');all_profiles[i]={'language':x['language'],'word':x['word'],'F':fr['F'],'profile_sha256':digest(fr),'sense_IPM_certified':False}
  z1=dict(id=did,entry_id=entry,scope_id=i,family_id=fid,language=x['language'],word=x['word'],gloss=x['gloss'],pos=x['pos'],lexeme_id=x['lexeme_id'],sense_id=x['sense_id'],identity_aliases=[],authority='owner_explicit',status=status,group=r['Группа'],owner_answer='да' if status=='eligible' else 'нет',approved_correspondence=form,correspondence_scope='this exact archived lexeme and sense only',component_boundary_status='branch_approved_root_segment_not_independently_validated' if g==8 else 'approved_handoff_form',prior_archival_correspondence=z['archival_correspondence'],question=r['Вопрос'],reason='owner_rejected_associative_membership; simular classified as internationalism' if g==14 else 'owner_approved_documented_correspondence' if status=='eligible' else 'owner_rejected_correspondence',source_readings=bindings,historical_witness_refs=x['historical_witness_refs'],additional_evidence_refs=sorted(refs-set(x['exact_reading_refs'])-set(x['historical_witness_refs'])),external_source_statements=[{'id':k,**ext[k]} for k in EXTERNAL.get(g,[])],archival_role=x['archival_role'],proposed_role=x['proposed_role'],archive_model_id=a[6],model_validated=False,selected_representative=None,experimental_membership_id=mid,canonical_membership_id=None,scientific_label=None,production_changed=False,previous_status=a[8],previous_review_status=z['status'],frequency_profile=all_profiles[i])
  decisions.append(z1);counts[status]+=1
  if a[6]:affected[a[6]].append(z1)
 need(counts=={'eligible':78,'excluded':9},'owner results');need(len({x['id'] for x in decisions})==87,'unique decisions')
 old_counts=dict(d.execute('select status,count(*) from effective_decision group by status'));oldmembers=d.execute('select count(*) from owner_confirmed_membership').fetchone()[0];oldpairs=d.execute('select count(*) from effective_proposal').fetchone()[0];d.close()
 # Atomic rebuild of experimental copy. Original table values remain available in append-only history.
 target=out/'effective-index.sqlite'; part=out/'effective-index.partial.sqlite';need(not target.exists() and not part.exists(),'fresh output required');shutil.copyfile(base,part);d=sqlite3.connect(part);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768')
 d.executescript('''create table batch_owner_scope_history(scope_id text primary key,previous_diagnostic text not null,previous_role text not null);
 create table batch_owner_model_history(model_id text primary key,previous_status text not null,previous_payload text not null);
 create table batch_owner_review(scope_id text primary key,decision_id text not null unique references owner_decision(id),group_id text not null,payload text not null);
 create table batch_owner_evidence(id text primary key,payload text not null);
 create table batch_owner_evidence_link(scope_id text references batch_owner_review(scope_id),evidence_id text references batch_owner_evidence(id),primary key(scope_id,evidence_id)) without rowid;
 create table batch_owner_lexical_type(id text primary key,payload text not null);
 create table batch_review_state(scope_id text primary key,status text not null,payload text not null);
 create table batch_owner_meta(key text primary key,value text not null);
 ''')
 pool_audits=[];changes={x['scope_id']:x for x in decisions}
 with d:
  d.executemany('insert into batch_owner_evidence values (?,?)',((k,js(evidence[k])) for k in sorted(used)))
  for x in decisions:
   i=x['scope_id'];a=d.execute('select * from archival_diagnostic where id=?',(i,)).fetchone();r=d.execute('select * from owner_role_routing where id=?',(i,)).fetchone();need(r is not None,'role route '+i);d.execute('insert into batch_owner_scope_history values (?,?,?)',(i,js(list(a)),js(list(r))))
   ep=dict(id=x['entry_id'],archive_membership_id=i,language=x['language'],word=x['word'],lexeme_id=x['lexeme_id'],sense_id=x['sense_id'],identity_aliases=[],gloss=x['gloss'],pos=x['pos'],authority='owner_explicit',reading=x['source_readings'],source_scope=i,source_family=x['family_id'],owner_group=x['group'])
   d.execute('insert into owner_entry values (?,?,?,?,?,?)',(x['entry_id'],x['language'],x['word'],x['lexeme_id'],x['sense_id'],js(ep)))
   d.execute('insert into owner_decision values (?,?,?,?,?)',(x['id'],x['entry_id'],x['family_id'],x['status'],js(x)))
   d.execute('insert into batch_owner_review values (?,?,?,?)',(i,x['id'],x['group'],js(x)))
   refs=set(e['id'] for e in x['source_readings'])|set(x['historical_witness_refs'])|set(x['additional_evidence_refs']);d.executemany('insert into batch_owner_evidence_link values (?,?)',((i,k) for k in sorted(refs)))
   state='owner_scope_retained' if x['status']=='eligible' else 'owner_scope_excluded_or_transferred';a1=json.loads(a[-1]);a1.update(effective_state=state,owner_batch_decision=x['id'],prior_effective_state=a[9],scientific_label=None);d.execute('update archival_diagnostic set status=?,payload=? where id=?',(state,js(a1),i))
   rr=json.loads(r[-1]);route='derivative_candidate' if x['status']=='eligible' else 'owner_scope_excluded';rr.update(review_route=route,derivative_review_eligible=x['status']=='eligible',owner_batch_decision=x['id'],model_assignment_validated=False);d.execute('update owner_role_routing set route=?,payload=? where id=?',(route,js(rr),i))
   if x['status']=='eligible':
    p=dict(scope=x['family_id'],lexeme_id=x['lexeme_id'],sense_id=x['sense_id'],identity_aliases=[],archive_membership_id=i,owner_decision=x['id'],source_reading=x['source_readings'],authority='owner_explicit',normative_acceptance='not_assessed',scientific_gold=False,model_status='pending',approved_correspondence=x['approved_correspondence'])
    mid=x['experimental_membership_id'];d.execute('insert into owner_confirmed_membership values (?,?,?,?,?,?,?,?)',(mid,x['id'],x['family_id'],x['language'],x['word'],x['lexeme_id'],x['sense_id'],js(p)))
    mp=dict(membership_id=mid,scope_id=i,family=x['family_id'],language=x['language'],word=x['word'],status='pending_model_validation',model_key=None,archival_model_id=x['archive_model_id'],canonical_model_id=None,selected_representative=None,pool_closed=False,reason='owner approved membership; first derivational event and complete model pool still require validation',frequency_profile=x['frequency_profile']);d.execute('insert into owner_model_proposal values (?,?,?,?,?,?,?)',(stable('stage64:owner-model-review',mid),mid,x['family_id'],x['language'],mp['status'],None,js(mp)))
  for mid,xs in sorted(affected.items()):
   old=d.execute('select family,language,status,payload from archival_model_audit where id=?',(mid,)).fetchone();need(old is not None,'model '+mid);p=json.loads(old[3]);d.execute('insert into batch_owner_model_history values (?,?,?)',(mid,old[2],old[3]));excluded={x['scope_id'] for x in xs if x['status']=='excluded'};included={x['scope_id'] for x in xs if x['status']=='eligible'};active=set(p['active_archive_ids']);need((excluded|included)<=active,'archived pool scope');new=active-excluded;rep=(p.get('old_representative') or {}).get('membership_id');state='empty_after_owner_exclusion' if not new else 'old_representative_excluded_pool_open' if rep in excluded else 'owner_adjudicated_pool_open'
   p.update(status=state,active_archive_ids=sorted(new),excluded_or_transferred_ids=sorted(set(p['excluded_or_transferred_ids'])|excluded),owner_confirmed_archive_ids=sorted(included),selected_membership=None,pool_closed=False);d.execute('update archival_model_audit set status=?,payload=? where id=?',(state,js(p),mid));pool_audits.append(dict(id=mid,family=old[0],language=old[1],status=state,old_active=len(active),new_active=len(new),owner_confirmed=sorted(included),owner_excluded=sorted(excluded),old_representative=rep,selected_membership=None))
  for i,z in sorted(ledger.items()):
   p=dict(z);x=changes.get(i)
   if x:p.update(previous_review_status=z['status'],status='owner_eligible' if x['status']=='eligible' else 'owner_excluded',membership_decision=x['status'],owner_decision=x['id'],approved_correspondence=x['approved_correspondence'],experimental_membership_id=x['experimental_membership_id'],remaining_gate='model_validation' if x['status']=='eligible' else None)
   d.execute('insert into batch_review_state values (?,?,?)',(i,p['status'],js(p)))
  classification={'element':'simular','lexical_type':'internationalism','authority':'owner_explicit','source_group':'Q14','scope_ids':q['Q14']['scope_ids'],'owner_text':'simular - интернационализм','action':'exclude four reviewed readings from simil; no new associative root or inferred new normative approval','other_readings_automatically_changed':False};d.execute('insert into batch_owner_lexical_type values (?,?)',('simular',js(classification)))
  d.executemany('insert into batch_owner_meta values (?,?)',[(k,js(v)) for k,v in {'parent_commit':PARENT,'parent_db_sha256':BASE_PIN,'handoff_sha256':HANDOFF_PIN,'review_tsv_sha256':REVIEW_PIN,'owner_text':OWNER_TEXT,'production_changed':False,'scientific_acceptance':False}.items()])
 new_counts=dict(d.execute('select status,count(*) from effective_decision group by status'));need(new_counts=={k:old_counts.get(k,0)+counts.get(k,0) for k in set(old_counts)|set(counts)},'effective decision totals');need(d.execute('select count(*) from owner_confirmed_membership').fetchone()[0]==oldmembers+78,'memberships');need(d.execute('select count(*) from effective_proposal').fetchone()[0]==oldpairs,'retrieval unchanged')
 states=dict(d.execute('select status,count(*) from batch_review_state group by status'));need(sum(states.values())==654 and states['owner_eligible']==78 and states['owner_excluded']==9,'review census')
 # Verify unchanged tables and finite edits by bidirectional comparisons, rather than only counts.
 d.execute('attach database ? as prior',(ro(base),));original_tables=[r[0] for r in d.execute("select name from prior.sqlite_master where type='table' and name not like 'sqlite_%'")];changed={'owner_entry','owner_decision','owner_confirmed_membership','owner_model_proposal','archival_diagnostic','owner_role_routing','archival_model_audit'};unchanged=[]
 for t in original_tables:
  if t in changed:continue
  need(d.execute(f'select * from main."{t}" except select * from prior."{t}" limit 1').fetchone() is None and d.execute(f'select * from prior."{t}" except select * from main."{t}" limit 1').fetchone() is None,'unchanged '+t);unchanged.append(t)
 for t in ('owner_entry','owner_decision','owner_confirmed_membership','owner_model_proposal'):
  need(d.execute(f'select * from prior.{t} except select * from main.{t} limit 1').fetchone() is None,'prior history '+t)
 for t,ids in [('archival_diagnostic',set(changes)),('owner_role_routing',set(changes)),('archival_model_audit',set(affected))]:
  delta=set(r[0] for r in d.execute(f'select * from main.{t} except select * from prior.{t}'));need(delta==ids,'finite scope '+t)
 for i,_,_ in d.execute('select scope_id,previous_diagnostic,previous_role from batch_owner_scope_history'):
  a,r=d.execute('select previous_diagnostic,previous_role from batch_owner_scope_history where scope_id=?',(i,)).fetchone();need(json.loads(a)==list(d.execute('select * from prior.archival_diagnostic where id=?',(i,)).fetchone()) and json.loads(r)==list(d.execute('select * from prior.owner_role_routing where id=?',(i,)).fetchone()),'history '+i)
 need(d.execute('pragma integrity_check').fetchone()==('ok',) and not d.execute('pragma foreign_key_check').fetchall(),'sqlite integrity');d.close();need(sha(base)==BASE_PIN,'parent preserved');part.rename(target)
 write(out/'owner-batch-decisions.json',decisions);write(out/'owner-batch-model-audit.json',pool_audits);write(out/'owner-lexical-type.json',classification)
 # Compact public ledger contains exact scope and proof binding digest; full evidence in bundle.
 compact=[{k:x[k] for k in ('id','scope_id','group','family_id','language','word','gloss','lexeme_id','sense_id','status','approved_correspondence','component_boundary_status','archive_model_id','experimental_membership_id','canonical_membership_id','reason')}|{'evidence_binding_sha256':digest(x)} for x in decisions]
 write(out/'owner-batch-ledger.json',compact)
 with (out/'owner-review-filled.tsv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t');w.writeheader();w.writerows([dict(r,**{'Решение владельца':'да' if int(r['Группа'][1:]) in YES else 'нет (simular — интернационализм)' if r['Группа']=='Q14' else 'нет'}) for r in rows])
 receipt=dict(schema='stage64-owner-batch-application/1',parent_commit=PARENT,parent_database_sha256=BASE_PIN,review_tsv_sha256=REVIEW_PIN,scope_evidence_sha256=HANDOFF_PIN,original_ledger_sha256=LEDGER_PIN,owner_message=OWNER_TEXT,groups={'yes':len(YES),'no':len(NO)},decisions=dict(counts),exact_reading_bindings=readings,evidence_records=len(used),review_state=states,remaining_owner_questions=0,other_review_records=654-87,experimental_memberships_before=oldmembers,experimental_memberships_after=oldmembers+78,effective_decisions_before=old_counts,effective_decisions_after=new_counts,affected_archival_model_pools=len(pool_audits),model_pool_states=dict(C.Counter(x['status'] for x in pool_audits)),frequency_profiles_reused=len(all_profiles),sense_IPM_certified=False,selected_new_representatives=0,candidate_pairs_unchanged=oldpairs,unchanged_original_tables=sorted(unchanged),original_scope_history_preserved=87,original_model_history_preserved=len(pool_audits),database_sha256=sha(target),database_bytes=target.stat().st_size,integrity=True,reference_changed=False,production_changed=False,scientific_acceptance=False,stage64_complete=False,limitations=['Owner adjudication applies to exact 87 reviewed scopes, never spelling-wide or across families.','Q08 accepts the historical branch in mer; branch spelling is not proof of a new root boundary.','No automatic propagation to other simul forms; lexical type is recorded.','Model pools and final representatives not validated; other review records remain.','No independently annotated sealed holdout.'])
 write(out/'receipt.json',receipt);print(json.dumps(receipt,ensure_ascii=False,indent=2))
if __name__=='__main__':run(*map(P.Path,sys.argv[1:4]))
