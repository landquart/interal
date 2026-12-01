#!/usr/bin/env python3
"""Verify native readings and enforce exact family/meaning/language/sense owner scope."""
import hashlib,json,sqlite3,sys
from pathlib import Path
from compile_readings import sha,check,canon,sid

def owner_decision(d,family,target,language,lemma,reading_id):
 return d.execute('''SELECT t.id,t.decision FROM owner_task t JOIN owner_reading r ON t.id=r.task_id WHERE t.family=? AND t.target=? AND t.language=? AND t.lemma=? AND r.reading_id=? AND r.status='exact_owner_scope' AND t.status='bound_native_reading' ''',(family,target,language,lemma,reading_id)).fetchall()

def run(db,receipt):
 r=json.loads(receipt.read_text());check(sha(db)==r['database_sha256'],'database hash')
 with sqlite3.connect(f'file:{db}?mode=ro',uri=True) as d:
  check(d.execute('pragma integrity_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'integrity')
  n=0
  for line,l,w,p,h,o,b,raw in d.execute('select * from article'):
   x=json.loads(raw);check(hashlib.sha256(raw).hexdigest()==h and len(raw)==b,'native hash')
   got=d.execute('select id,slot,glosses,payload from reading where line=? order by slot',(line,)).fetchall()
   check(got==[(sid(line,i),i,canon(s.get('glosses',[])),canon(s)) for i,s in enumerate(x.get('senses',[]))],'sense preservation');n+=len(got)
  check(n==r['counts']['reading'],'sense count')
  tests=0;bound=0;alternatives=0
  for task,family,target,l,w,decision,reading,status in d.execute('select t.id,t.family,t.target,t.language,t.lemma,t.decision,r.reading_id,r.status from owner_task t join owner_reading r on t.id=r.task_id'):
   res=owner_decision(d,family,target,l,w,reading)
   if status=='exact_owner_scope':check(res==[(task,decision)],'exact decision');bound+=1
   else:check(not res,'alternative wrongly adjudicated');alternatives+=1
   for changed in [(family+'#other',target,l,w,reading),(family,target+'#other',l,w,reading),(family,target,l+'#other',w,reading),(family,target,l,w+'#other',reading),(family,target,l,w,reading+'#other')]:check(not owner_decision(d,*changed),'scope spillover');tests+=1
  check(bound==7 and alternatives==6,'owner decisions')
  result={'schema':'stage61-reading-compiler-verification/1','database_sha256':r['database_sha256'],'reading_slots_verified':n,'bound_owner_decisions':bound,'alternative_readings_not_adjudicated':alternatives,'scope_spillover_negative_controls':tests,'foreign_key_errors':0,'scientific_acceptance':False}
  print(canon(result));return result
if __name__=='__main__':run(*map(Path,sys.argv[1:3]))
