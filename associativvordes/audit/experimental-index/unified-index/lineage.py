"""Reconcile D414 non-direct ET1.1 development scopes without overriding decisions."""
import sqlite3,json,hashlib,sys,collections
from pathlib import Path
src,dev=map(Path,sys.argv[1:3])
with src.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='43f84c544a47c17993f2e11ef9e4ebc50151896588b35f67f28b917ec29e7081'
q=sqlite3.connect(src.resolve().as_uri()+'?mode=ro',uri=True).execute
q('attach ? as d',(dev.resolve().as_uri()+'?mode=ro',))
assert q("select count(*) from d.d414_history h join archival_diagnostic a on a.id=h.id where a.split!='development'").fetchone()==(0,)
assert q("select count(*) from d.d414_sense_input s join archival_diagnostic a on a.lexeme_id=s.lexeme where a.split!='development'").fetchone()==(0,)
for t in ('scope','rank','history','archive_rank'):
    assert q("select count(*) from d.d414_"+t+" where family in (select family from archival_diagnostic where split='internal_validation')").fetchone()==(0,)
owner=collections.defaultdict(list)
for i,s,l,p in q('select id,sense_id,lexeme_id,payload from d.membership order by id'):
    key=json.loads(p).get('archive_membership_id')
    if key:owner[key].append([i,s,l])
unbound=dict(q("select id,lexeme_id from d.ipm_scope where kind='admitted_unbound'"))
rows=q("""select h.id,h.lexeme,h.sense,h.family,h.language,h.word,h.role,json_extract(a.payload,'$.effective_state'),z.payload,qu.status
 from d.d414_history h join archival_diagnostic a on h.id=a.id
 left join d.residual z on z.id=h.id left join stage642_membership_queue qu on qu.id=h.id
 where h.disposition='archive_unlinked' order by h.id""").fetchall()
assert len(rows)==len(set(x[0] for x in rows))==568
for i,l,s,f,lang,w,r,st,z,queue in rows:
    assert i not in unbound or unbound[i]==l
    assert all(x[1:]==[s,l] for x in owner[i])
    print(json.dumps(dict(id=i,lexeme=l,sense=s,family=f,language=lang,word=w,role=r,state=st,
        owner_successors=[x[0] for x in owner[i]],frozen_unbound=i in unbound,queue=queue,
        residual=json.loads(z)['disposition'] if z else None),ensure_ascii=False,sort_keys=True,separators=(',',':')))
