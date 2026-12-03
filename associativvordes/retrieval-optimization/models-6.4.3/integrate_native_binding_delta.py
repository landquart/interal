"""Integrate verified source bindings into a copy of the pinned experimental catalog.
No canonical grants, independent test data, or production writes.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
from resolve_native_bindings import digest, BASE_PIN, CATALOG_PIN

DELTA_PIN = '4628af58b1b71ee026303008e2ca94a49f3cddf24af44d2451ada41864d2ad81'


def integrate(base, catalog, delta, out):
    base, catalog, delta, out = map(Path, (base, catalog, delta, out))
    if (digest(base), digest(catalog), digest(delta)) != (BASE_PIN, CATALOG_PIN, DELTA_PIN):
        raise ValueError('input pin mismatch')
    if out.resolve() in {p.resolve() for p in (base,catalog,delta)} or out.exists():
        raise ValueError('refuse to overwrite any existing database')
    tmp = out.with_suffix(out.suffix+'.partial')
    if tmp.exists(): raise ValueError('partial output already exists')
    shutil.copyfile(catalog, tmp)
    try:
        d = sqlite3.connect(tmp)
        d.execute('PRAGMA foreign_keys=ON')
        for name,path in [('binding',delta),('original',catalog),('base',base)]:
            d.execute('ATTACH DATABASE ? AS '+name,(path.resolve().as_uri()+'?mode=ro',))
        before=d.execute('SELECT count(*) FROM main.decision').fetchone()[0]
        tables=d.execute("SELECT name FROM original.sqlite_master WHERE type='table' ORDER BY name").fetchall()
        for table in ('source_head','source_binding'):
            schema=d.execute('SELECT sql FROM binding.sqlite_master WHERE name=?',(table,)).fetchone()[0]
            d.execute(schema)
            d.execute(f'INSERT INTO main.{table} SELECT * FROM binding.{table}')
        rows=d.execute('SELECT family,language,word,archive_sha256,line,slot,status,head_ref,payload FROM main.source_binding ORDER BY family,language,archive_sha256,line,slot').fetchall()
        heads={r[0]:json.loads(r[1]) for r in d.execute('SELECT source_ref,payload FROM main.source_head')}
        meanings={('ced',2):'Auxiliary tool/device',('pend',0):'Second-tier brand (Argentine slang adjective)',('rid',0):'Absolute superlative of ridículo',('scrib',2):'Person versed in Scripture',('scrib',3):'Person teaching Scripture',('val',0):'Source spelling of superlative of valioso'}
        for fam,lang,word,pin,line,slot,status,ref,payload in rows:
            r=json.loads(payload); label=fam.rsplit(':',1)[-1]
            if d.execute('SELECT 1 FROM base.query_metadata WHERE id=?',('et11:element:'+label,)).fetchone() is None: raise ValueError('unknown family')
            for w in {word,r['normalized_form']}:
                if d.execute("SELECT 1 FROM base.owner_entry e JOIN base.owner_decision x ON x.entry_id=e.id WHERE e.language=? AND e.word=? AND x.status='excluded' AND x.family_id IN (?,?)",(lang,w,fam,label)).fetchone() or d.execute("SELECT 1 FROM original.decision WHERE language=? AND lemma=? AND family IN (?,?) AND eligibility='excluded'",(lang,w,fam,label)).fetchone() or d.execute("SELECT 1 FROM base.prior_decision WHERE language=? AND word=? AND query=? AND eligibility='excluded'",(lang,w,'et11:element:'+label)).fetchone(): raise ValueError('conflicting prior decision')
            if status=='source_bound':
                assert r['eligible_raw_reading'] is True and ref in heads
                eligibility='eligible'
            else:
                assert r['eligible_raw_reading'] is None
                eligibility='unresolved'
            ident='stage643:source-binding:'+hashlib.sha256(json.dumps([fam,lang,pin,line,slot],separators=(',',':')).encode()).hexdigest()
            d.execute('INSERT INTO main.decision VALUES (?,?,?,?,?,?,?,?,?,?)',(ident,fam,lang,word,meanings[(label,slot)],'assistant_documentary_diagnostic',eligibility,None,0,payload))
        d.execute('''CREATE VIEW stage643_binding_lookup AS SELECT b.family,b.language,b.word,b.archive_sha256,b.line,b.slot,b.status,h.source_ref,h.lemma AS bound_lemma,h.pos AS bound_pos,json_extract(h.payload,'$.lexeme_id') AS existing_lexeme_id,json_extract(h.payload,'$.sense_id') AS existing_sense_id,json_extract(b.payload,'$.normalized_form') AS normalized_form FROM source_binding b LEFT JOIN source_head h ON h.source_ref=b.head_ref''')
        assert d.execute('SELECT count(*) FROM stage643_binding_lookup').fetchone()[0]==6
        assert d.execute('SELECT count(*) FROM stage643_binding_lookup WHERE source_ref IS NOT NULL').fetchone()[0]==5
        assert d.execute("SELECT count(*) FROM main.decision WHERE id LIKE 'stage643:source-binding:%' AND eligibility='eligible'").fetchone()[0]==3
        assert d.execute("SELECT count(*) FROM main.decision WHERE id LIKE 'stage643:source-binding:%' AND eligibility='unresolved'").fetchone()[0]==3
        assert d.execute("SELECT count(*) FROM main.decision WHERE id LIKE 'stage643:source-binding:%' AND (canonical_id IS NOT NULL OR working_membership<>0)").fetchone()[0]==0
        for (t,) in tables:
            quoted='"'+t.replace('"','""')+'"'
            assert d.execute(f'SELECT * FROM original.{quoted} EXCEPT SELECT * FROM main.{quoted} LIMIT 1').fetchone() is None, t
            if t!='decision': assert d.execute(f'SELECT * FROM main.{quoted} EXCEPT SELECT * FROM original.{quoted} LIMIT 1').fetchone() is None, t
        assert d.execute('SELECT count(*) FROM main.decision').fetchone()[0]==before+6
        assert d.execute('PRAGMA main.integrity_check').fetchone()==('ok',)
        assert not d.execute('PRAGMA main.foreign_key_check').fetchone()
        result={'prior_tables_preserved':len(tables),'prior_decisions_preserved':before,'decisions_added':6,'eligible_documentary':3,'unresolved_raw':3,'bound_source_slots':5,'canonical_memberships_added':0,'integrity_check':'ok','foreign_key_check':'ok','production_changed':False,'independent_test_used':False}
        d.commit();d.close();tmp.rename(out)
        assert (digest(base),digest(catalog),digest(delta))==(BASE_PIN,CATALOG_PIN,DELTA_PIN)
        result['output_sha256']=digest(out)
        return result
    except BaseException:
        if 'd' in locals():d.close()
        tmp.unlink(missing_ok=True)
        raise

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('base','catalog','delta','out'): p.add_argument('--'+arg,type=Path,required=True)
    a=p.parse_args(); print(json.dumps(integrate(a.base,a.catalog,a.delta,a.out),indent=2,sort_keys=True))
