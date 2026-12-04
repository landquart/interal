"""Export exact handoff from the applied experimental SQLite registry."""
import argparse,gzip,hashlib,json,pathlib,sqlite3,collections
from apply_stage642_memberships import canonical,sha

def export(db_path,out):
    p=pathlib.Path(db_path).resolve();out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(p.as_uri()+'?mode=ro',uri=True) as db:
        m=[json.loads(x[0]) for x in db.execute('select payload from stage642_model_frequency_handoff order by id')]
        a=[json.loads(x[0]) for x in db.execute('select payload from stage642_model_frequency_source_links order by id')]
        q=[json.loads(x[0]) for x in db.execute('select payload from stage642_membership_queue order by id')]
        if any(x['production'] or x['frequency_state']!='unassessed' or x['model_state']!='unassessed' for x in m):raise ValueError('unapproved authority')
        if len({x['id'] for x in m})!=len(m):raise ValueError('duplicate membership')
        if len({(x['family'],x['lexeme_id'],x['sense_id']) for x in m})!=len(m):raise ValueError('duplicate scope')
        if any(x['status']=='pending_current_admissibility' for x in q):raise ValueError('unreviewed development queue')
        if db.execute('pragma quick_check').fetchall()!=[('ok',)]:raise ValueError('invalid database')
        evidence={i for i, in db.execute('select id from stage642_membership_evidence')}
        if any(not set(x['evidence_ids'])<=evidence for x in m+a):raise ValueError('missing evidence')
    files={}
    for name,rows in [('stage642-model-frequency-handoff.jsonl.gz',m),('stage642-source-links-handoff.jsonl.gz',a),('stage642-final-development-queue.jsonl.gz',q)]:
        raw=(''.join(canonical(x)+'\n' for x in rows)).encode();f=out/name;f.write_bytes(gzip.compress(raw,mtime=0));files[name]={'rows':len(rows),'sha256':sha(f),'uncompressed_sha256':hashlib.sha256(raw).hexdigest()}
    r=dict(schema='stage642-handoff/1',database_sha256=sha(p),files=files,memberships=len(m),language_counts=dict(collections.Counter(x['language'] for x in m)),development_queue=dict(collections.Counter(x['status'] for x in q)),alias_links=len(a),protected_labels_accessed=False,production_changed=False,global_canonical_ids_assigned=False,model_frequency_assigned=False)
    (out/'stage642-handoff-receipt.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');return r
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--db',required=True);p.add_argument('--out',required=True);a=p.parse_args();print(json.dumps(export(a.db,a.out),sort_keys=True,indent=2))
