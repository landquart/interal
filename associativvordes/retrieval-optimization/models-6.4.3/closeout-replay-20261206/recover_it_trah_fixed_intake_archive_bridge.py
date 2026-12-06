"""Model-only proof for four re-admitted 6.4.2 Italian trah lexemes, not archived restoration."""
import gzip,json,sys
from zipfile import ZipFile
from recover import C,F,H,I,DB,R,Path,source
SOURCE_SHA='075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80'
HANDOFF_SHA='1d4dd4be6ec974066f2e53e61fb59d6c99e4a2caa5e4b61b87294958f25039a2'
OWNER_SHA='dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'
HANDOFF_MEMBER='stage642-model-frequency-handoff.jsonl.gz'
TABLE={
 12202: ('attrarre','attirare a sè',451821,'ad-','attrahĕre','direction:ad','1.a.','Attirare, tirare a sé',12203),
 12204: ('estrarre','tirare fuori da qualcosa',8915,'ex-','extràhere','out:ex','1.','Cavare, tirare fuori',12205),
 12208: ('ritrarre',"trarre, tirare (qualcosa) via o all'indietro",415711,'re-','retrahĕre','back:re','1.a.','Trarre indietro o tirare via',12209),
 12210: ('distrarre',"distogliere l'attenzione",8862,'dis-','distrahĕre','apart:dis','2.','sviare la sua attenzione',12211),
}
q,f,z,out=map(Path,sys.argv[1:]);owner_file=R/'Interal_6.4_owner_batch_applied/effective-index.sqlite'
assert F(z)==HANDOFF_SHA and F(owner_file)==OWNER_SHA
owner,db=DB(owner_file),DB(q/'index.sqlite')
raw=source(f,{r[2] for r in TABLE.values()},SOURCE_SHA)
pending={x['id']:x for x in map(json.loads,gzip.open(q/'remaining.jsonl.gz','rt')) if x['id'] in {I(n) for n in TABLE}}
with ZipFile(z) as archive:
 packed=archive.read(HANDOFF_MEMBER)
 intake={x['id']:x for x in map(json.loads,gzip.decompress(packed).splitlines()) if x['id'] in pending}
assert len(intake)==len(pending)==len(TABLE)
result=[]; family='et11:family:trah'
for n,(w,gloss,line,comp,latin,key,heading,ptext,sibling) in TABLE.items():
 scope=I(n); p=pending[scope]; x=intake[scope]
 assert x['gloss']==gloss
 y=json.loads(db.execute('select payload from intake_identity where id=?',(scope,)).fetchone()[0])
 assert y=={k:v for k,v in x.items() if k!='gloss'}
 assert not y['source_loci'] and y['decision_id'].startswith('s642:decision:') and len(y['evidence_ids'])==1 and not y['production'] and y['pos']=='verb'
 assert p['authority']=='fixed_642_intake' and not p['protected'] and p['word']==w and p['family']==family and p['language']=='it'
 assert (y['id'],y['family'],y['language'],y['lexeme_id'],y['word'])==(scope,family,'it',p['lexeme'],w)
 a=json.loads(owner.execute('select payload from archival_diagnostic where id=?',(scope,)).fetchone()[0])
 assert (a['id'],a['language'],a['lexeme_id'],a['sense_id'],a['word'],a['gloss'])==(scope,'it',y['lexeme_id'],y['sense_id'],w,gloss)
 assert (a['source_status'],a['effective_state'],a['status'],a['family_id'])==('confirmed','role_unresolved','excluded_from_working_register',None)
 assert a['locator']['file']=='removed_ipm_updated.tsv' and a['family_label_id']=='et11:archive-family:tract'
 # Prior archive supplies same original sense, not authority to restore. Negative owner rows block even across family IDs.
 assert not owner.execute("select 1 from owner_decision d join owner_entry e on e.id=d.entry_id where e.language='it' and e.word=? and d.status='excluded'",(w,)).fetchone()
 assert not owner.execute('select 1 from batch_owner_review where scope_id=?',(scope,)).fetchone()
 assert not owner.execute('select 1 from catalog_owner_decision_history where id=?',(scope,)).fetchone()
 for sql in ('select 1 from residual where id=?','select 1 from binding where membership_id=?','select 1 from owner_model_resolution where scope=?'):
  assert not db.execute(sql,(scope,)).fetchone()
 j,h,htrim=raw[line]; sj=j['senses'][0]
 assert j['lang_code']=='it' and j['word']==w and j['pos']=='verb'
 assert sj['glosses']==[gloss] and not (sj.get('form_of') or sj.get('alt_of'))
 assert len(j['etymology_texts'])==1 and latin in j['etymology_texts'][0]
 model='stage643:model:trah:it:prefix:'+key
 parent=db.execute('select m.payload,m.family,m.language,b.model_id from membership m join binding b on b.membership_id=m.id where m.id=?',(I(sibling),)).fetchone()
 assert parent[1:]==(family,'it',model)
 prof=json.loads(parent[0]); assert prof['documented_first_component']==comp
 ipm=db.execute('select language,word,F_lower,F_upper from ipm_lexeme where id=?',(y['lexeme_id'],)).fetchone()
 assert ipm[:2]==('it',w)
 evidence={'publisher':f'https://www.treccani.it/vocabolario/{w}/','published_section':heading,'published_matching_sense':ptext,
  'reason':'Exact archive and subsequently admitted 6.4.2 scope agree word-for-word with the separately pinned modern article. Treccani documents the same verb and sense with explicit Latin component. Older archive-only role history remains unchanged; only the currently admitted experimental scope gets a model.',
  'witness_scope':I(sibling),'witness_payload_sha256':H(C(prof).encode()),'authority_basis':'current_fixed_642_intake_from_dated_v26_handoff',
  'intake_decision_id':y['decision_id'],'intake_evidence_ids':y['evidence_ids'],'intake_handoff_sha256':HANDOFF_SHA,'intake_member_sha256':H(packed),
  'intake_handoff_row_sha256':H(C(x).encode()),'archive_gloss':gloss,'archive_locus':a['locator'],'archive_identity_sha256':H(C(a).encode()),
  'legacy_record_role_state':a['effective_state'],'native_source_sha256':SOURCE_SHA,'native_original_line':line,'native_source_pos':'verb',
  'native_raw_sha256':h,'native_trimmed_raw_sha256':htrim,'native_exact_sense_slot':0,'native_glosses':sj['glosses'],'stated_etymology':j['etymology_texts']}
 result.append(dict(p,scope=scope,lexeme=y['lexeme_id'],sense=y['sense_id'],documented_model=model,documented_first_component=comp,first_component_proven=True,
  development_only=True,frequency_transferred=False,membership_changed=False,
  frequency_F=list(ipm[2:]),exact_identity_payload_sha256=H(C(y).encode()),proof=evidence,authority='reviewed_exact_recipient_reuse_v1'))
assert len(result)==len(TABLE)
blob=gzip.compress(''.join(C(x)+'\n' for x in sorted(result,key=lambda r:r['scope'])).encode(),mtime=0)
out.write_bytes(blob)
print(len(result),H(blob))
