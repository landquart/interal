#!/usr/bin/env python3
"""Apply the two exact owner decisions; original diagnostic payload retained for rollback."""
import json, sqlite3, hashlib
from pathlib import Path
R=Path(__file__).resolve().parent; O=R/'result'; P=O/'experimental-index.sqlite'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
ids={'E:26501:826251':('sal','ru','сосиска'),'E:2405:83044':('fac','en','fetish')}
oldsha=sha(P);d=sqlite3.connect(P);d.execute('pragma foreign_keys=on');result=[]
with d:
 d.execute('create table if not exists owner_decision_history(id text primary key, previous_payload text not null, previous_authority text not null, previous_eligibility text not null, decision_id text not null references decision(id))')
 for cid,(family,lang,word) in ids.items():
  i='stage64-diagnostic:'+cid
  row=d.execute('select family,language,lemma,authority,eligibility,payload,working_membership from decision where id=?',(i,)).fetchone()
  assert row[:3]==(family,lang,word) and row[3:5]==('assistant_documentary_diagnostic','unresolved') and row[6]==0
  orig=json.loads(row[5]);assert orig['candidate']==cid
  assert d.execute('select candidate from decision_candidate where decision=?',(i,)).fetchall()==[(cid,)]
  for loc in orig['locators']:
   assert d.execute('select language,raw_sha256 from source_article where edition=? and line=?',(loc['edition'],loc['line'])).fetchone()==(lang,loc['raw_sha256'])
   assert d.execute('select 1 from decision_reading where decision=? and edition=? and line=? and slot=?',(i,loc['edition'],loc['line'],loc['slot'])).fetchone()
  record={**orig,'decision':'excluded','authority':'owner_explicit','owner_instruction':'оба исключить','reason':'owner_exclusion_of_correspondence','previous_diagnostic':orig}
  d.execute('insert into owner_decision_history values (?,?,?,?,?)',('owner64:'+cid,row[5],row[3],row[4],i))
  d.execute('update decision set authority=?,eligibility=?,payload=? where id=?',('owner_explicit','excluded',json.dumps(record,ensure_ascii=False,sort_keys=True),i))
  result.append(record)
 assert d.execute('select count(*) from owner_decision_history').fetchone()==(2,)
 assert d.execute('pragma integrity_check').fetchone()==('ok',) and not d.execute('pragma foreign_key_check').fetchall()
counts=dict(d.execute('select eligibility,count(*) from decision group by eligibility'));d.close()
assert counts=={'eligible':127,'excluded':78,'unresolved':14},counts
receipt={'schema':'stage64-owner-review/1','policy':'owner-2026-12-02-index','owner_review_complete':True,'owner_tasks_remaining':0,'catalog_sha256_before':oldsha,'catalog_sha256_after':sha(P),'decisions':result,'scoped_decision_counts':counts,'history_preserved':True,'production_changed':False,'stage64_complete':False,'remaining':'Normative element classification, proof of remaining memberships, full model and representative evaluation, and quality acceptance are incomplete.'}
for p in (O/'owner-decisions.json',Path('/mnt/data/Interal_6.4_Решения.json')):p.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in receipt.items() if k!='decisions'},ensure_ascii=False,indent=2))
