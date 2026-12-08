"""Reconcile exact documentary leads with the current residual projection.

Read-only certificates for proposed first formative directions; this never
creates a model, treats semantic evidence as approved membership, or closes a scope.
"""
import json, sqlite3, sys, pathlib
from urllib.parse import urlparse

def run(db, leads, target):
    if target.exists():
        raise FileExistsError(target)
    c=sqlite3.connect(pathlib.Path(db).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
    by={}
    items=[]
    for raw in leads.read_text().splitlines():
        p=json.loads(raw); exact=[]
        for fam,key,source,ref,lang,st in c.execute('SELECT family,census_key,source_identity,reference,language,disposition FROM exact_scope WHERE family=? AND disposition="open"', (p['family'],)):
            i=json.loads(source)
            if i[1:3]==p['source_line_and_slot'] and ref==p['reference']:
                exact.append((fam,key,i,ref,lang))
        if len(exact)!=1:
            raise ValueError(f'not one exact, still-open scope: {p["reference"]} {p["source_line_and_slot"]}')
        fam,key,source,ref,lang=exact[0]
        if (fam,key,tuple(source)) in by:raise ValueError('duplicate lead')
        if not p['reason_open'] or not p['formative_question'] or len(set(p['source_urls']))<2 or any(urlparse(u).scheme!='https' for u in p['source_urls']):
            raise ValueError('incomplete evidence')
        by[fam,key,tuple(source)]=True
        items.append(dict(p,language=lang,census_key=key,source=source,disposition='review_pending',canonical_changes=False))
    with target.open('x') as out:
        for x in sorted(items,key=lambda y:(y['language'],y['family'],y['reference'],y['source'][2])):
            out.write(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps({'pending_evidence_records':len(items),'resolved':0},sort_keys=True))
    c.close()
if __name__=='__main__':
    run(*(pathlib.Path(x) for x in sys.argv[1:]))
