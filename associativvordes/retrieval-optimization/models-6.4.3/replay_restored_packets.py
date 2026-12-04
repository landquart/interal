"""Validate and replay exact, source-reviewed deltas. No automatic admissions."""
import argparse, base64, collections, gzip, hashlib, json, os, pathlib, shutil, sqlite3, tempfile
BASE='014c7da91e162142ffacd5193363ad4853cdbaf44a5162936ca632289be3aa97'
DEV='3d452f11fa77d3eb4752dd728c3ff0db3baed370b1d6aafacb07d9e3deb47fcf'
IND='50a9f2b4e5ff0b895b99c120134c0a541ca739aea313ac69b88160a1f09df1db'
OUT='a5ae8557dcfb717d81d378f7bb865d2f7ce881fdb10f6c39f33345288643568d'
def check(ok,msg):
 if not ok: raise ValueError(msg)
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def packet(path,pin):
 b=path.read_bytes()
 if path.suffix=='.b64':b=base64.b64decode(b''.join(b.split()),validate=True)
 check(hashlib.sha256(b).hexdigest()==pin,'packet hash mismatch: '+str(path));return gzip.decompress(b)
def validate(dev=None,ind=None):
 d=json.loads(packet(dev,DEV)) if dev else None
 r=[json.loads(l) for l in packet(ind,IND).splitlines()] if ind else []
 if d:
  M,E,D,C=(d[k] for k in ('memberships','evidence','decisions','prior_gate_crosswalk')); em={x['id']:x for x in E};dm={x['id']:x for x in D}
  check(len(M)==len({x['id'] for x in M})==len(E)==len(em)==len(D)==len(dm)==88,'development scope count')
  check(len(C)==len({(x['query'],x['language'],x['word']) for x in C})==423 and sum(bool(x['links']) for x in C)==305,'gate count')
  for m in M:
   check(not m['production'] and m['canonical_id'] is None and m['frequency_state']==m['model_state']=='unassessed','unsupported state')
   check((m['family'],m['language'],m['word']) not in {('et11:family:tex','es','tejerse'),('et11:family:fac','es','hacible')},'owner restriction')
   q=dm[m['decision_id']];check(q['membership_id']==m['id'] and q['evidence_ids']==m['evidence_ids'],'decision link')
   for e in m['evidence_ids']:
    p=em[e]['record'];check(p['archive_id']==m['id'] and p['archive_sense_id']==m['sense_id'],'evidence scope')
    a,b=p['correspondence']['span'];check(m['word'][a:b]==p['correspondence']['national'],'localized form')
 if ind:
  check(len(r)==len({x['id'] for x in r})==1615,'independent universe')
  check(collections.Counter(x['status'] for x in r)=={'documented_independent_admission':1190,'held':425},'independent disposition count')
  for x in r:
   check(x['split']=='internal_validation','partition drift')
   if x['proof']:
    p=x['proof'];a,b=p['correspondence']['span'];check(p['scope']==x['id'] and x['word'][a:b]==p['correspondence']['national'] and p['correspondence']['normative']==x['family'].split(':')[-1] and p['primary']['raw_sha256'] and p['primary']['etymology'],'independent proof')
   else:check(x['status']=='held' and x['reason'],'held reason')
 if d and r:check(not {x['id'] for x in M}&{x['id'] for x in r},'partition contamination')
 return d,r
def apply(base,out,d,r):
 check(d is not None,'development delta required for replay');check(sha(base)==BASE,'base pin');check(not out.exists(),'output exists')
 M,E,D,C=(d[k] for k in ('memberships','evidence','decisions','prior_gate_crosswalk'))
 fd,tmp=tempfile.mkstemp(dir=out.parent);os.close(fd)
 try:
  shutil.copyfile(base,tmp)
  with sqlite3.connect(tmp) as db:
   db.execute('pragma foreign_keys=on');old=dict(db.execute('select id,payload from stage642_model_frequency_handoff'));orig=db.execute('select count(*),sum(working_membership) from effective_decision').fetchone();db.execute('begin immediate')
   for x in M:
    check(db.execute('select family,language,word,lexeme_id,sense_id,model_id,split,json_extract(payload,"$.gloss") from archival_diagnostic where id=?',(x['id'],)).fetchone()==tuple(x[k] for k in ('family','language','word','lexeme_id','sense_id','archive_group'))+('development',x['gloss']),'archive identity')
   db.executemany('insert into stage642_membership_evidence values (?,?)',[(x['id'],canon(x)) for x in E]);db.executemany('insert into stage642_membership_decision values (?,?,?)',[(x['id'],x['status'],canon(x)) for x in D]);db.executemany('insert into stage642_experimental_membership values (?,?,?,?,?,?,?,?,?)',[(x['id'],x['family'],x['language'],x['word'],x['lexeme_id'],x['sense_id'],x['lexical_head_id'],x['decision_id'],canon(x)) for x in M]);db.execute('create table stage642_prior_gate_crosswalk_v3(query text,language text,word text,payload text not null,primary key(query,language,word))');db.executemany('insert into stage642_prior_gate_crosswalk_v3 values (?,?,?,?)',[(x['query'],x['language'],x['word'],canon(x)) for x in C]);db.execute("create view stage642_current_intake_disposition_v3 as select d.query,d.language,d.word,case when c.payload is null then d.payload else json_set(d.payload,'$.prior_gate_reconciliation_v3',json(c.payload)) end payload from stage642_current_intake_disposition_v2 d left join stage642_prior_gate_crosswalk_v3 c using(query,language,word)")
   if r:
    for x in r:check(db.execute('select family,language,word,lexeme_id,sense_id,model_id,split,json_extract(payload,"$.gloss") from archival_diagnostic where id=?',(x['id'],)).fetchone()==tuple(x[k] for k in ('family','language','word','lexeme_id','sense_id','group','split','gloss')),'independent scope identity')
    db.execute('create table stage642_independent_review_v3(id text primary key references archival_diagnostic(id),status text not null,payload text not null)');db.executemany('insert into stage642_independent_review_v3 values (?,?,?)',[(x['id'],x['status'],canon(x)) for x in r]);db.execute("create view stage642_independent_membership_handoff_v3 as select id,payload from stage642_independent_review_v3 where status='documented_independent_admission'");check(db.execute('select count(*) from stage642_model_frequency_handoff h join stage642_independent_review_v3 r using(id)').fetchone()[0]==0,'partition contamination')
   now=dict(db.execute('select id,payload from stage642_model_frequency_handoff'));check(len(now)==1974 and len(old)==1886 and all(now.get(i)==v for i,v in old.items()),'membership loss');check(db.execute('select count(*),sum(working_membership) from effective_decision').fetchone()==orig,'base drift');check(db.execute('select count(*) from stage642_current_intake_disposition_v3').fetchone()[0]==1322,'intake drift');check(not db.execute('pragma foreign_key_check').fetchall(),'FK failure');check(db.execute('pragma quick_check').fetchall()==[('ok',)],'integrity failure');db.commit()
  check(sha(base)==BASE,'base mutation');h=sha(tmp);check(not r or h==OUT,'combined replay hash');os.replace(tmp,out);print('Replay SHA256:',h)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--development',type=pathlib.Path);p.add_argument('--independent',type=pathlib.Path);p.add_argument('--base',type=pathlib.Path);p.add_argument('--out',type=pathlib.Path);a=p.parse_args();check(a.development or a.independent,'specify packet');d,r=validate(a.development,a.independent);print('Packet checks passed');
 if a.base:check(a.out is not None,'output required');apply(a.base,a.out,d,r)
