"""Export project evidence only. This is a field allow-list, never SELECT * from dictionary/corpus tables."""
from pathlib import Path
import sqlite3,hashlib,json,zlib,struct,subprocess as sp,sys,zipfile
from tools.action import chainsets
J=lambda v:json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'))
H=lambda v:hashlib.sha256(v.encode() if isinstance(v,str) else v).hexdigest()
def build(db,prior,checkout,out):
 src=sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro&immutable=1',uri=True);src.row_factory=sqlite3.Row
 hist=sqlite3.connect(Path(prior).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 if Path(out).exists():raise FileExistsError(out)
 dst=sqlite3.connect(out)
 def copy(name,columns,sql,args=(),con=src):
  dst.execute('create table '+name+'('+','.join(columns)+')');data=con.execute(sql,args)
  dst.executemany('insert into '+name+' values('+','.join('?' for _ in columns)+')',data)
 with dst:
  dst.execute('create table release(k text primary key,v text not null)');snap='b86ce188719d6ed257300f54e4261677b781b7af';git=['git','-C',str(checkout)];assert sp.check_output([*git,'rev-parse','HEAD'],text=True).strip()==snap
  for k,v in {'format':'Interal project evidence + pinned Git indexes v1','production':snap,'search_tree':'391b2c65b7826eb03c9cbcb828da66fe6c1e1b43','v5_tree':'cbe28896ae4eeca1344a61306ac17db686b7dac5','private_complete_db_receipt':json.loads((Path(__file__).parent/'acceptance.json').read_text())['unified_sqlite_sha'],'metod':'Interal methodology primary pp26–29 (25 Dec 2026); derivative support membership only; no A or Pe','initial_canonical':'1196','new_canonical':'4'}.items():dst.execute('insert into release values(?,?)',(k,v))
  dst.execute('create table snapshot_file(role text,path text,blob text,primary key(role,path))')
  for role in ('search-index','family-index-v5'):
   ls=sp.check_output(git+['ls-tree','-rz',snap+':associativvordes/'+role])
   dst.executemany('insert into snapshot_file values(?,?,?)',[(role,q.split(b'\t',1)[1].decode(),q.split(None,3)[2].decode()) for q in ls.split(b'\0') if q])
  copy('search_block',['language text','path text','first_id integer','n integer','git_blob text'],'select lang,file,first_id,n,git from rg_searchblock order by lang,first_id')
  copy('member_block',['path text primary key','previous_blob text','current_blob text','address_order_sha text','n integer','component_only integer','family_evidence integer','named integer','manual integer','classbits blob'],'select path,base_blob,live_blob,route_order_sha256,N,C0,C1,C2,C3,classbits from v5_evidence_shard order by path')
  copy('family_reference',['family text primary key','root text','target text'],'select id,form,target from family order by id')
  copy('historic_family',['label text','source_rows integer','status text','mapped_target text','mapping_counts text'],'select label,original_rows,canonical_label_status,declared_target,mapped_record_counts from historical_family_coverage order by label')
  copy('historic_key',['source_id text','historic_family text','language text','word text','pos text','old_status text','old_model text','scope_hash text'],'select id,family,label_language,spelling,pos,old_status,old_model,scope_hash from legacy180_row order by id',con=hist)
  copy('historic_bridge',['source_id text','family text','prior_family text','language text','word text','membership text','correction text','status text','model text','old_model text','scope_hash text'],'select original_id,family,prior_family,language,spelling,et_membership,correction,et_status,et_model,old_model,scope_hash from et11_bridge order by original_id,family,et_membership',con=hist)
  copy('archived_disposition',['id text','old_family text','family text','status text','source_hash text'],'select id,old_family,family,status,source_hash from archive_decision order by id',con=hist)
  copy('project_decision',['id text','owner_entry text','status text','family text','lang text','word text','lexeme text','sense text','decision_hash text','membership_hash text'],'select id,owner_entry,status,family,language,word,lexeme,sense,decision_hash,membership_hash from decision order by id',con=hist)
  copy('specific_correction',['target text','status text','source_hash text'],'select target,status,source_hash from correction order by target',con=hist)
  copy('historic_source_decision',['ref text','word text','canonical text','lemma_id text','identity_status text','family text','model text','decision_id text','disposition text','correction text','exclusion_class text','source_status text'],'select id,original_spelling,canonical_id,lemma_id,identity_status,family_label,archived_model,decision_id,working_decision,correction_status,exclusion_class,source_status from et_record order by id',con=hist)
  copy('approved_model',['lang text','family text','membership text','word text','sense text','model text'],'select language,family,membership_id,word,sense_id,model_id from reviewed_derivative_route order by membership_id')
  copy('sources',['id text primary key','lang text','category text','file text','blob text','sha256 text'],'select id,language,category,file,git_blob,sha256 from source order by id')
  copy('frequency_observation',['id integer','corpus text','scope text','eligible integer','n integer','k integer','corpus_N integer','floor real','threshold real','passed integer','panel text'],'select id,corpus,target_scope,eligible_occurrences,n,k,corpus_N,lower_ipm,min_ipm,passes_lower,panel from sense_frequency order by id,corpus,target_scope,panel')
  dst.execute('create table primary_record(id text primary key,generation text,lang text,family text,word text,pos text,evidence text,proof_scope text)')
  for k,gen,stat in src.execute('select id,generation,disposition from current_primary_v2 where id=canonical_key order by generation,id'):
   if gen=='original_1196':
    l,f,w,p=src.execute('select lang,family,lemma,pos from candidate where id=?',(int(k),)).fetchone()
   else:l,f,w,p=src.execute('select language,family,lemma,pos from closeout_reading where key=?',(k,)).fetchone()
   sc=set(x[0] for x in src.execute('select scope from closeout_reading where key=? union select scope from final_decisions where id=? union select scope from reading_status where id=? union select scope from s2_primary where id=? union select scope from s35_primary where id=? union select scope from terminal_scope where id=?',(k,k,k,k,k,k)))
   if not sc and k.isdigit():sc.update(x[0] for x in src.execute('select distinct target_scope from sense_frequency where id=?',(k,)))
   dst.execute('insert into primary_record values(?,?,?,?,?,?,?,?)',(k,gen,l,f,w,p,stat,J(sorted(sc))))
  copy('legacy_alias',['source_id integer','canonical_id integer'],'select id,canonical_key from final_key_ledger where id!=canonical_key order by id')
  # Other approved-source corpus receipts required by scoped chain logic, not extra additions to the 30 spelling lists.
  dst.execute('create table scoped_proof(id text,scope text,source text,verdict text,receipt text)')
  for k,sc,src_id,v,r in src.execute('select key,scope,json_extract(receipt,"$.source"),evidence,receipt from closeout_reading order by key'):
   dst.execute('insert into scoped_proof values(?,?,?,?,?)',(k,sc,src_id,v,r))
  for k,sc,so,p,r in src.execute('select id,scope,source,positive,receipt from terminal_scope order by id'):dst.execute('insert into scoped_proof values(?,?,?,?,?)',(str(k),sc,so,'confirmed' if p else 'insufficient',r))
  for t,k,sc,source,body in [('s35_exact_floor','id','scope','source','select id,scope,source,matched_pos_tokens,distinct_documents,denominator,threshold,guaranteed_ipm,address_digest from s35_exact_floor'),('final_decisions','id','scope','source','select id,scope,source,quantitative_or_form_receipt from final_decisions where id=125')]:
   for a in src.execute(body):
    if t=='s35_exact_floor':r=dict(tokens=a[3],distinct_documents=a[4],N=a[5],threshold=a[6],ipm_floor=a[7],address_hash=a[8]);so=a[2]
    else:r=json.loads(a[3]);so=r['dataset']
    dst.execute('insert into scoped_proof values(?,?,?,?,?)',(str(a[0]),a[1],so,'confirmed',J(r)))
  copy('freq_queue',['id integer','lang text','word text','pos text','family text','target text','category text'],'select id,lang,lemma,pos,family,target,ready_class from current_frequency_queue_v2 order by id')
  copy('missing_source',['id integer','language text','word text','pos text','source text','known_addresses integer','positive_subsample integer','disposition text','specific_gap text'],'select id,lang,lemma,pos,release_needed,verified_pos_addrs,positive_read,scope_status,source_status from migration_blocked_source order by id')
  copy('source_requirement',['name text','sha256 text','role text'],'select name,sha256,role from migration_source_requirement order by name')
  dst.execute('create table explicit_verdict(id text,scope text,reason_code text,receipt_hash text)')
  for i,loc,s,why in src.execute('select id,locator,sense,reason from s2_counterreading order by id,locator,sense'):dst.execute("insert into explicit_verdict values(?,?,?,?)",(str(i),s,'counterreading:'+loc,H(why)))
  for i,s,ev in src.execute('select id,sense,evidence from d425_primary_counterreading order by id,sense'):dst.execute('insert into explicit_verdict values(?,?,?,?)',(str(i),s,'d425_counterreading',H(ev)))
  for i,scope,ver,why in src.execute('select id,scope,disposition,basis from s35_primary union all select id,scope,verdict,basis from final_decisions order by 1,2'):dst.execute('insert into explicit_verdict values(?,?,?,?)',(str(i),scope,ver,H(why)))
  dst.execute('create table derivative_decision(language text,family text,word text,project_ref text,part_of_speech text,sense_identifier text,role text,disposition text,private_receipt_sha text)')
  for l,w,f,ref,p,s,role,ev,loc in src.execute("select l,w,family,ref,pos,sense,role,decision,source_loc from rg_scope where role!='candidate_primary' order by role,ref,sense"):
   dst.execute('insert into derivative_decision values(?,?,?,?,?,?,?,?,?)',(l,f,w,ref,p,s,role,ev,H(loc or '')))
  for k,ver,f,l,w,s,pp,v,rec in src.execute('select k,version,family,lang,word,sense,pp,verdict,receipt from vr_current_decisions order by k'):dst.execute('insert into derivative_decision values(?,?,?,?,?,?,?,?,?)',(l,f,w,k,pp,s,'on_demand:'+ver,v,H(rec)))
  # Concrete addresses of proven links & guards; no definitions, copied dictionary entries, donor lists or contexts.
  dst.execute('create table derivative_address(source_stage text,record_ref text,shard text,child_ordinal integer,parent_ordinal integer)')
  for table,k in [('derivative_search_locator_r22','child_reading'),('derivative_definition_locator_r23','id'),('derivative_lookup_r24','id'),('derivative_context_addr_r25','id'),('scoped_chain_locator_r26','id')]:
   for x in src.execute('select '+k+',shard,child_ordinal,parent_ordinal from '+table+' order by 2,3,4,1'):dst.execute('insert into derivative_address values(?,?,?,?,?)',(table,str(x[0]),*x[1:]))
  dst.execute('create table witness_guard(shard text,ordinal integer,component integer,witness integer,kind text,local_receipt_hash text)')
  for table,columns in [('inflection_geometry_r27','component_ordinal,evidence_ordinal'),('inflection_geometry_r28','component_ordinal,evidence_ordinal'),('d425_route_guard','component,witness'),('sense_guard_r20','null,null')]:
   for x in src.execute('select shard,ordinal,'+columns+' from '+table+' order by 1,2,3,4'):dst.execute('insert into witness_guard values(?,?,?,?,?,?)',(*x,table,H(J([table,*x]))))
  copy('original_weak',['language text','surface_family text','lemma_id text','disposition text'],'select language,surface_family_id,lemma_id,status from weak_inflection_witness order by 1,2,3')
  dst.execute('create table national_chain(family text,language text,scope text,n_app text,v_app text,operands text,source_version text,primary key(family,language,scope))')
  for f,l in src.execute('select distinct family,language from current_national_v2 order by 1,2'):
   for ch in chainsets(src,f,l):dst.execute('insert into national_chain values(?,?,?,?,?,?,?)',(f,l,ch['scope'],ch['n'],ch['v'],J(ch['ops']),ch['basis']))
  copy('actions',['n text','v text','exact_scope integer','preposition integer','valid_sources integer','derivative integer','fully_primary integer','exclude_national_associative integer','admit_associative_search integer','return_confirmed_derivative integer','retain_full_lookup integer'],'select * from closeout_actions order by 1,2,3,4,5,6')
  copy('generation_coverage',['family text','language text','pos text','lookup_keys integer','prior_reference_records integer','source_families text'],'select family,lang,pos,source_keys,old_overlaps,source_categories from closeout_generation_slot order by 1,2,3')
  copy('migration_counts',['old text','new text','lang text','counts text'],'select old,new,lang,counts from migration_lang_epoch order by 1,2,3')
  copy('source_version',['dataset text','sha text'],'select src,hash from rg_refsnap order by 1')
  for x in ['create index primary_lookup on primary_record(family,lang,word,pos)','create index derivative_lookup on derivative_decision(family,language,word)','create index witness_lookup on witness_guard(shard,ordinal)','create index historic_ref on historic_source_decision(ref)','create index block_find on search_block(language,first_id)']:dst.execute(x)
 assert dst.execute('pragma integrity_check').fetchone()==('ok',);dst.close();src.close();hist.close()
if __name__=='__main__':build(*sys.argv[1:])
