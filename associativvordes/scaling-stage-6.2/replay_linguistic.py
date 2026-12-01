#!/usr/bin/env python3
"""Replay source relation and formation overlays on the original native 5% archive.
Only the outer container pin differs: the source-native table contents must exactly
match the previously measured local mass-index projection. No fixture substitution.
"""
import hashlib,json,sqlite3,sys
from pathlib import Path
import relation_context as rc
import formation_frontier as ff

def table_digests(path):
    d=sqlite3.connect(path)
    tables={}
    for (table,) in d.execute("select name from sqlite_master where type='table' and name<>'meta' order by name"):
        cols=[x[1] for x in d.execute('pragma table_info('+table+')')]
        order=','.join('"'+c+'"' for c in cols)
        n=0;t=hashlib.sha256()
        for row in d.execute(f'select * from "{table}" order by {order}'):
            line=json.dumps([{'bytes_sha256':hashlib.sha256(x).hexdigest(),'bytes':len(x)} if isinstance(x,bytes) else x for x in row],ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()+b'\n'
            t.update(line);n+=1
        tables[table]={'rows':n,'sha256':t.hexdigest()}
    d.close()
    return tables

def run(native,sources,out):
    expected=json.loads(Path(__file__).with_name('linguistic-content-digests.json').read_text())
    out.mkdir(exist_ok=True,parents=True)
    projection=out/'source-projection.sqlite'
    assert not projection.exists()
    with sqlite3.connect(projection) as d:
        d.execute('attach database ? as prior',(str(native),))
        for t in ('candidate','evidence','completed'):
            d.execute(f'create table native_{t} as select * from prior.{t}')
        assert d.execute('select count(*) from native_candidate').fetchone()[0]==42412
        assert d.execute('select count(*) from native_evidence').fetchone()[0]==69333
        assert d.execute('select count(*) from native_completed').fetchone()[0]==10981
    # Change only the container pin for this explicit replay; all source file pins remain intact.
    rc.PINS['index']=rc.sha(projection)
    rc.run(projection,sources,out/'relation')
    relation=out/'relation/relation-context.sqlite'
    assert table_digests(relation)==expected['relation'],'relation content differs'
    ff.PIN=ff.sha(relation)
    ff.run(relation,out/'formation')
    assert table_digests(out/'formation/formation-frontier.sqlite')==expected['formation'],'formation content differs'
    (out/'replay-receipt.json').write_text(json.dumps({'source_projection_sha256':rc.sha(projection),'relation_and_formation_tables_exact':True,'tables':expected,'scientific_acceptance':False},indent=2)+'\n')
    print('All ten source-native tables match exact local content hashes.')
if __name__=='__main__':run(*map(Path,sys.argv[1:4]))
