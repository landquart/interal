"""Audit only D78 model references against exact legacy registry, plus all held keys."""
import hashlib
import json
import sqlite3
import sys
import validator as v

db=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro', uri=True)
q={v.indexkey(x):x for x in v.load(sys.argv[2])}
known={v.indexkey(x) for path in sys.argv[3:6] for x in v.load(path) if path!=sys.argv[4] or x.get('research_status')=='documented_model_reference'}
proven=v.load(sys.argv[6])
held=v.load(sys.argv[7])
all_new=[v.indexkey(x) for x in proven+held]
assert len(set(all_new))==len(all_new) and set(all_new)<=q.keys() and set(all_new).isdisjoint(known)
for row in proven+held:
 original=q[v.indexkey(row)]
 assert row['language']==original['language'] and row['reference']==original['reference']
 assert original['slot']['status']=='undecided' and not original['slot']['holds']
 assert row['canonical_changes'] is False
for row in proven:
 m=db.execute('SELECT family, language, payload FROM model WHERE id=?',(row['model_reference'],)).fetchall()
 assert len(m)==1 and m[0][:2]==(row['family'],row['language'])
 p=m[0][2]
 assert hashlib.sha256(p.encode()).hexdigest()==row['anchor_payload_sha256']
 assert sum(j['word']==row['anchor_reference'] and j['scopes']==[row['anchor_membership']] for j in json.loads(p)['candidates'])==1
print(json.dumps(dict(new_model_references=len(proven),held=len(held),unique_new_scope_keys=len(all_new),registry_validated=True),sort_keys=True))
