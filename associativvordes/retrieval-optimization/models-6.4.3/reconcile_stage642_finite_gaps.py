"""Integrate the recovered 34-record documentary packet using exact source and archive crosswalks."""
import argparse, pathlib, sqlite3, json, gzip, hashlib, shutil, tempfile, os
from apply_stage642_memberships import canonical,digest,sha
from reconcile_stage642_cross_edition import check
from export_stage642_handoff import export
BASE='6aa9b4f854a1de15ab7a57eba53fd88b1b40cc1bf643b492ff3a239a272b643d'
PACK='0ded00679c58dfc12aefa7797441e09b90acc746cc7e95a1ec9bb34bd928f140'
SOURCE='4ff024c382b19a8da4023eed41c446d3141e3caaf7e3f3e5f10d2c0dd4e1f8d2'
# Exact archived identity, source edition and slot. The archived gloss has been individually compared.
REV={'verídico':(12450,'es',0,'Truthful: exact adjective, also attested in the independent Latin veridicus/dicere analysis; preserve separate ver family history.'),'donación':(3436,'es',0,'Act of giving/donating, not the distinct gift-object reading.'),'donar':(3443,'es',0,'To give without receiving payment.'),'donare':(3456,'en',1,'To donate, matching archived sense; the two other verified original slots cannot be individually aligned without their glosses.'),'panare':(13054,'en',0,'To coat with breadcrumbs, identical existing scope.'),'panforte':(13069,'it',0,'Traditional spiced Siena cake; same existing named baked product.')}
def read(p,expected):
 b=gzip.open(p,'rb').read();check(hashlib.sha256(b).hexdigest()==expected,'input lock');return [json.loads(x) for x in b.splitlines()]
def plan(db,packet,source):
 rows=read(packet,PACK);captures=read(source,SOURCE);check(len(rows)==34,'packet drift');check(sum(bool(x['exact_verified_slots']) for x in rows)==6,'positive count');lookup={(x['language'],x['word'],x['edition']):(i,x) for i,x in enumerate(captures,1) if x['status']=='captured' and x['word'] in REV};M=[];D=[];E=[];R=[]
 for x in rows:
  if x['status']!='documented_exact_reading_do_not_generalize':
   R.append({'prior':x,'status':'held_insufficient_evidence','membership_id':None,'reason':x['reason']});continue
  word=x['word'];lang=x['language'];family=x['family'];idx,edition,slot,reason=REV[word];arcid='et11:membership:'+str(idx);a=db.execute("select family,language,word,lexeme_id,sense_id,payload from archival_diagnostic where id=? and split='development'",(arcid,)).fetchone();check(a and a[1:3]==(lang,word),'archive identity');af,_,_,lid,sid,ap=a;ap=json.loads(ap);n,c=lookup[(lang,word,edition)];check(len(c['articles'])==1,'article identity');art=c['articles'][0];s=art['article']['senses'][slot];pos=art['article']['pos'];check(pos==x['exact_verified_slots'][0]['pos'] and s.get('glosses'),'sense evidence missing');loc=[lang,c['raw_sha256'],art['line'],art['raw_sha256'],slot];owner=None
  if family=='et11:family:don':
   family='stage64:owner-family:don';owner=json.loads(db.execute('select payload from owner_family where id=?',(family,)).fetchone()[0]);check(owner['status']=='owner_authorized_family_scope' and owner['linked_family_id']==af,'owner scope drift')
  existing=db.execute('select id,payload from stage642_model_frequency_handoff where family=? and language=? and word=?',(family,lang,word)).fetchall();check(not db.execute("select 1 from stage642_current_decision_status where json_extract(payload,'$.family')=? and json_extract(payload,'$.language')=? and json_extract(payload,'$.word')=? and status like 'excluded%'",(family,lang,word)).fetchone(),'explicit exclusion')
  proof={'prior_documentary_packet':x,'prior_packet_uncompressed_sha256':PACK,'supplementary_capture_sha256':SOURCE,'capture_row':n,'source_locus':loc,'source_url':c['raw_url'],'sense_sha256':digest(s),'glosses':s['glosses'],'etymology':art['article'].get('etymology_texts',art['article'].get('etymology_text')),'archived_scope':arcid,'archived_family':af,'archived_gloss':ap['gloss'],'owner_family_authority':owner,'editorial_crosswalk':reason,'original_slot_alignment':'article_only' if word=='donare' else 'exact_reading_crosswalk'};eid='s642:finite-gap-evidence:'+digest(proof);E.append({'id':eid,'family':family,'language':lang,'word':word,'kind':'finite_documentary_gap_reconciliation','record':proof})
  if existing:
   check(len(existing)==1 and existing[0][0]==arcid and word in ('panare','panforte'),'unresolved existing reading');mid=arcid;status='linked_existing_exact_reading';old=json.loads(existing[0][1]);head=old['lexical_head_id'];check((old['lexeme_id'],old['sense_id'])==(lid,sid),'identity mismatch')
  else:
   check(word not in ('panare','panforte') and not db.execute('select 1 from effective_decision where family=? and language=? and word=?',(family,lang,word)).fetchone(),'base decision conflict');head='archive:'+lid;mid='s642:membership:'+digest([family,lid,sid]);status='admitted_experimental'
  d={'status':status,'family':family,'language':lang,'word':word,'reason':reason,'evidence_ids':[eid],'membership_id':mid,'source_locus':loc,'archived_scope':arcid};d['id']='s642:decision:'+digest(d);D.append(d)
  if status=='admitted_experimental':M.append({'id':mid,'family':family,'language':lang,'word':word,'pos':pos,'gloss':'; '.join(s['glosses']),'lexical_head_id':head,'lexeme_id':lid,'sense_id':sid,'decision_id':d['id'],'evidence_ids':[eid],'source_loci':[loc],'source_aliases':[],'canonical_id':None,'archive_scope_lineage':{'prior_membership_id':arcid,'prior_family':af,'no_automatic_transfer':True},'frequency_state':'unassessed','model_state':'unassessed','production':False})
  R.append({'prior':x,'status':status,'current_family':family,'membership_id':mid,'decision_id':d['id'],'evidence_id':eid,'reason':reason,'unresolved_original_source_slots':x['exact_verified_slots'] if word=='donare' else []})
 return M,D,E,R

def apply(base,out,packet,source,handoff):
 check(sha(base)==BASE and not out.exists(),'base or output');handoff.mkdir(parents=True,exist_ok=True)
 with sqlite3.connect(base.as_uri()+'?mode=ro',uri=True) as db:M,D,E,R=plan(db,packet,source)
 fd,tmp=tempfile.mkstemp(dir=out.parent);os.close(fd)
 try:
  shutil.copyfile(base,tmp)
  with sqlite3.connect(tmp) as db:
   db.execute('pragma foreign_keys=on');old=dict(db.execute('select id,payload from stage642_model_frequency_handoff'));orig=db.execute('select count(*),sum(working_membership) from effective_decision').fetchone();db.execute('begin immediate');db.execute('create table stage642_finite_gap_reconciliation (query text,language text,word text,payload text not null,primary key(query,language,word))');db.executemany('insert into stage642_membership_evidence values (?,?)',[(x['id'],canonical(x)) for x in E]);db.executemany('insert into stage642_membership_decision values (?,?,?)',[(x['id'],x['status'],canonical(x)) for x in D]);db.executemany('insert into stage642_experimental_membership values (?,?,?,?,?,?,?,?,?)',[(x['id'],x['family'],x['language'],x['word'],x['lexeme_id'],x['sense_id'],x['lexical_head_id'],x['decision_id'],canonical(x)) for x in M]);db.executemany('insert into stage642_finite_gap_reconciliation values (?,?,?,?)',[(x['prior']['query'],x['prior']['language'],x['prior']['word'],canonical(x)) for x in R]);now=dict(db.execute('select id,payload from stage642_model_frequency_handoff'));check(len(now)==len(old)+len(M) and all(now.get(i)==v for i,v in old.items()),'membership loss');check(db.execute('select count(*),sum(working_membership) from effective_decision').fetchone()==orig,'base drift');check(db.execute('select count(*) from stage642_current_intake_disposition').fetchone()[0]==1322,'intake drift');check(db.execute('pragma foreign_key_check').fetchall()==[],'FK failure');check(db.execute('pragma quick_check').fetchall()==[('ok',)],'integrity failure');db.commit()
  check(sha(base)==BASE,'base mutation');os.replace(tmp,out)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
 receipt={'base_sha256':BASE,'output_sha256':sha(out),'active_memberships':len(now),'previous_active_payloads_preserved':len(old),'new_memberships':len(M),'linked_existing':len(D)-len(M),'packet_records':len(R),'remaining_insufficient':len(R)-len(D),'unmapped_donare_original_slots':3,'protected_labels_accessed':False,'production_changed':False,'quick_check':'ok','foreign_key_check':'ok'};delta={'receipt':receipt,'memberships':M,'decisions':D,'evidence':E,'reviews':R};(handoff/'stage642-finite-gap-delta.json').write_text(json.dumps(delta,ensure_ascii=False,indent=2)+'\n');export(out,handoff);print(json.dumps(receipt,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--base',required=True,type=pathlib.Path);p.add_argument('--out',required=True,type=pathlib.Path);p.add_argument('--packet',required=True,type=pathlib.Path);p.add_argument('--source',required=True,type=pathlib.Path);p.add_argument('--handoff',required=True,type=pathlib.Path);a=p.parse_args();apply(a.base,a.out,a.packet,a.source,a.handoff)
