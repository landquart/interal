"""Integrity checks only. Keep the whole ET1.1 reference outside the working database."""
import json,sqlite3,sys,tarfile,hashlib
from pathlib import Path
from unpack import checksum
def verify(archive,index):
    if not __debug__ or checksum(archive)!='59929a0b7f5fe378d501fe8ec77909bea5b95040a0c0a5128f1c71e46231aecb':
        raise ValueError('reference checksum')
    tables={}
    names='families lexemes senses memberships models decisions evidence'.split()
    with tarfile.open(archive,'r|xz') as t:
        for member in t:
            name=Path(member.name).stem
            if name not in names or not member.isfile():continue
            table=tables[name]={}
            for line in t.extractfile(member):
                r=json.loads(line)
                assert r['id'] not in table
                if name=='evidence':table[r['id']]=r['membership_id']
                else:table[r['id']]=r
    f,l,s,m,models,d,e=(tables[k] for k in names)
    counts=list(map(len,(f,l,s,m,models,d,e)))
    assert counts==[140,13240,13240,13240,4362,13240,50851]
    assert set(r['membership_id'] for r in d.values())==set(m)
    for k,r in m.items():
        assert r['family_id'] is None or r['family_id'] in f
        assert r['lexeme_id'] in l and s[r['sense_id']]['lexeme_id']==r['lexeme_id']
        assert r['model_id'] is None or models[r['model_id']]['family_id']==r['family_id']
        assert all(e[i]==k for i in r['evidence_ids'])
    c=sqlite3.connect(index.resolve().as_uri()+'?mode=ro',uri=True)
    dev={i for i, in c.execute("select id from family where origin='development'")}
    assert len(dev)==112 and len(f.keys()-dev)==28
    original={k for k,r in m.items() if r['family_id'] in dev}
    assert len(original)==7106
    assert original=={i for i, in c.execute('select id from history where family is not null')}
    assert not {k for k,r in m.items() if r['family_id'] in f.keys()-dev}.intersection(i for i, in c.execute('select id from catalogue'))
    print(json.dumps(dict(zip(names,counts)),sort_keys=True))
if __name__=='__main__':verify(*map(Path,sys.argv[1:]))
